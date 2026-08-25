import datetime
import logging
import os
import uuid
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.anomaly import AnomalyScore, MLRun
from app.models.auth import User
from app.models.case import Case
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence, EvidenceRecord
from app.models.reports import InvestigationReport, ReportStatus
from app.repositories.findings import FindingRepository
from app.repositories.reports import ReportRepository
from app.ai.assistant import AIAssistantService
from app.services.anomaly_detection import AnomalyDetectionService
from app.services.entity_resolution import EntityResolutionService
from app.services.graph import GraphService
from app.services.graph_analytics import GraphAnalyticsService
from app.services.pdf_generator import PDFReportGenerator

logger = logging.getLogger(__name__)


class ReportBuilderService:
    """Orchestrates data snapshot collection, AI synthesis, PDF rendering, SHA-256 calculation, and report storage."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.pdf_generator = PDFReportGenerator()

    def generate_report(
        self,
        db: Session,
        case_id: uuid.UUID,
        user: User,
        title: str = "Investigation Intelligence Report",
        include_ai_summary: bool = True,
        entity_limit: int = 50,
    ) -> InvestigationReport:
        """Create report record, snapshot case data, generate PDF, and save report."""
        repo = ReportRepository(db)

        # 1. Create initial report record in DRAFT status
        report = InvestigationReport(
            id=uuid.uuid4(),
            case_id=case_id,
            report_id=repo.generate_next_report_id(),
            version=repo.get_next_version(case_id),
            status=ReportStatus.GENERATING.value,
            title=title,
            generated_by_id=user.id,
            generated_at=datetime.datetime.now(datetime.timezone.utc),
            methodology_version="v1.0",
            configuration_json={
                "include_ai_summary": include_ai_summary,
                "entity_limit": entity_limit,
            },
        )
        report = repo.create(report)

        try:
            # 2. Collect Data Snapshot
            snapshot = self._build_data_snapshot(db, case_id, user, report, include_ai_summary, entity_limit)

            # 3. Render PDF & Calculate SHA-256 Hash
            pdf_bytes, report_hash = self.pdf_generator.generate_pdf(snapshot)

            # 4. Save PDF to Filesystem Storage Path
            base_storage = getattr(self.settings, "storage_path", getattr(self.settings, "evidence_storage_path", "./data/storage"))
            storage_dir = os.path.join(base_storage, "reports", str(case_id))
            os.makedirs(storage_dir, exist_ok=True)
            pdf_filename = f"{report.report_id}_v{report.version}.pdf"
            file_path = os.path.join(storage_dir, pdf_filename)

            with open(file_path, "wb") as f:
                f.write(pdf_bytes)

            # 5. Update Report Status to COMPLETED
            report.status = ReportStatus.COMPLETED.value
            report.completed_at = datetime.datetime.now(datetime.timezone.utc)
            report.report_hash = report_hash
            report.storage_path = file_path
            report.file_size = len(pdf_bytes)
            report.data_snapshot = snapshot
            report.model_name = snapshot.get("ai_summary", {}).get("model", self.settings.ollama_model)
            report.model_version = "v1.0"
            report = repo.update(report)

            logger.info(f"Successfully generated investigation report {report.report_id} v{report.version} for case {case_id}")
            return report

        except Exception as err:
            logger.error(f"Error generating investigation report for case {case_id}: {err}", exc_info=True)
            report.status = ReportStatus.FAILED.value
            report.error_code = "REPORT_GENERATION_FAILED"
            report.error_message = str(err)[:500]
            repo.update(report)
            return report

    def _build_data_snapshot(
        self,
        db: Session,
        case_id: uuid.UUID,
        user: User,
        report: InvestigationReport,
        include_ai_summary: bool,
        entity_limit: int,
    ) -> dict[str, Any]:
        """Assemble comprehensive case data snapshot for PDF generation and reproducible archiving."""
        # A. Case Overview
        case = db.scalars(select(Case).where(Case.id == case_id)).first()
        if not case:
            raise ValueError(f"Case {case_id} not found")

        case_overview = {
            "case_id": str(case.id),
            "case_number": case.case_id,
            "name": case.name,
            "description": case.description,
            "status": case.status,
            "priority": case.priority,
            "investigation_type": case.investigation_type,
            "created_at": case.created_at.isoformat() if case.created_at else "",
        }

        # B. Evidence Inventory
        evidence_files = list(db.scalars(select(Evidence).where(Evidence.case_id == case_id)).all())
        evidence_inventory = [
            {
                "evidence_id": ev.evidence_id,
                "filename": ev.filename,
                "source_type": ev.source_type,
                "evidence_type": ev.evidence_type,
                "status": getattr(ev, "processing_status", "PROCESSED"),
                "records_count": getattr(ev, "record_count", 0),
                "sha256_hash": getattr(ev, "file_hash", ""),
                "uploaded_at": ev.created_at.isoformat() if getattr(ev, "created_at", None) else "",
            }
            for ev in evidence_files
        ]

        # C. Entities & ER Stats
        er_service = EntityResolutionService(db)
        er_stats = er_service.get_stats(user, str(case_id))
        entities = list(
            db.scalars(select(CanonicalEntity).where(CanonicalEntity.case_id == case_id))
            .all()
        )
        top_entities = [
            {
                "entity_id": ent.entity_id,
                "name": ent.canonical_name,
                "type": ent.entity_type,
                "confidence": ent.confidence,
                "identifier_count": len(ent.identifiers),
            }
            for ent in sorted(entities, key=lambda e: len(e.identifiers), reverse=True)[:entity_limit]
        ]

        # D. Evidence Provenance Records
        prov_stmt = select(EvidenceRecord).where(EvidenceRecord.case_id == case_id).limit(30)
        prov_records = list(db.scalars(prov_stmt).all())
        provenance_list = [
            {
                "record_id": str(rec.id),
                "source": rec.source,
                "source_row": rec.source_row,
                "entity": rec.entity,
                "relationship": rec.relationship,
                "target": rec.target,
                "timestamp": rec.timestamp.isoformat() if rec.timestamp else "",
            }
            for rec in prov_records
        ]

        # E. Graph Topology Overview
        graph_service = GraphService(self.settings)
        try:
            graph_stats = graph_service.get_graph_stats(db, case_id, user)
            graph_data = graph_service.get_case_graph(db, case_id, user)
            graph_nodes = graph_data.get("nodes", [])
            graph_edges = graph_data.get("edges", [])
            graph_overview = {
                "node_count": graph_stats.get("node_count", len(graph_nodes)),
                "relationship_count": graph_stats.get("relationship_count", len(graph_edges)),
                "is_stale": graph_stats.get("is_stale", False),
            }
        except Exception as graph_err:
            logger.warning(f"Graph service unavailable for report snapshot: {graph_err}")
            graph_overview = {
                "node_count": len(entities),
                "relationship_count": len(provenance_list),
                "is_stale": True,
                "notice": "Neo4j graph service offline during snapshot.",
            }

        # E. Graph Analytics
        analytics_service = GraphAnalyticsService(self.settings)
        try:
            overview_obj = analytics_service.get_analytics_overview(db, case_id, user)
            if hasattr(overview_obj, "model_dump"):
                analytics_overview = overview_obj.model_dump()
            elif isinstance(overview_obj, dict):
                analytics_overview = overview_obj
            else:
                analytics_overview = dict(overview_obj)
        except Exception as analytics_err:
            logger.warning(f"Analytics service unavailable for report snapshot: {analytics_err}")
            analytics_overview = {
                "engine": "networkx-fallback",
                "pagerank": [],
                "centrality": {},
                "communities": [],
                "transactions": {},
                "timeline": {},
            }

        # F. Anomaly Detection Results
        anomaly_service = AnomalyDetectionService(self.settings)
        latest_run = db.scalars(
            select(MLRun)
            .where(MLRun.case_id == case_id)
            .order_by(MLRun.created_at.desc())
        ).first()

        top_anomalies = []
        anomaly_overview = {"total_scored": 0, "run_id": "N/A"}
        if latest_run:
            scores = list(
                db.scalars(
                    select(AnomalyScore)
                    .where(AnomalyScore.ml_run_id == latest_run.id)
                    .order_by(AnomalyScore.anomaly_score.desc())
                ).all()
            )
            anomaly_overview = {
                "total_scored": len(scores),
                "run_id": str(latest_run.id),
                "created_at": latest_run.created_at.isoformat() if latest_run.created_at else "",
            }
            for sc in scores[:10]:
                top_anomalies.append({
                    "entity_id": sc.entity.entity_id if sc.entity else "N/A",
                    "name": sc.entity.canonical_name if sc.entity else "Unknown",
                    "anomaly_score": sc.anomaly_score,
                    "investigation_priority": getattr(sc, "priority", getattr(sc, "investigation_priority", "HIGH")),
                    "risk_indicators": [i if isinstance(i, str) else i.get("indicator", str(i)) for i in getattr(sc, "indicators_json", getattr(sc, "risk_indicators", []))],
                    "explanations": [e if isinstance(e, str) else e.get("explanation", str(e)) for e in getattr(sc, "explanations_json", getattr(sc, "explanations", []))],
                })

        # G. Evidence Provenance Records
        prov_stmt = select(EvidenceRecord).where(EvidenceRecord.case_id == case_id).limit(30)
        prov_records = list(db.scalars(prov_stmt).all())
        provenance_list = [
            {
                "record_id": str(rec.id),
                "source": rec.source,
                "source_row": rec.source_row,
                "entity": rec.entity,
                "relationship": rec.relationship,
                "target": rec.target,
                "timestamp": rec.timestamp.isoformat() if rec.timestamp else "",
            }
            for rec in prov_records
        ]

        # H. AI-Assisted Analytical Synthesis (Reusing Phase 9 Assistant)
        ai_summary = {"available": False, "text": "AI-assisted analysis unavailable during report generation."}
        ai_details = {"observations": []}

        if include_ai_summary:
            try:
                assistant = AIAssistantService(self.settings)
                prompt = (
                    "Summarize key analytical findings, top structural entities, anomaly signals, "
                    "and overall evidence relationships for this report."
                )
                res = assistant.process_chat(db, case_id, user, prompt)
                if res.status == "COMPLETED" and res.answer:
                    ai_summary = {
                        "available": True,
                        "text": res.answer,
                        "model": self.settings.ollama_model,
                    }
                    ai_details = {
                        "observations": [
                            f"Analyzed {len(evidence_files)} evidence sources and {len(entities)} entities.",
                            f"Identified {len(top_anomalies)} high-priority anomaly leads for analyst investigation.",
                        ]
                    }
            except Exception as ai_err:
                logger.warning(f"AI synthesis unavailable for report {report.report_id}: {ai_err}")

        # H. Investigation Findings (Phase 11)
        findings_overview = {"total": 0, "findings": []}
        try:
            finding_repo = FindingRepository(db)
            case_findings, _ = finding_repo.get_by_case(case_id, limit=50)
            findings_overview = {
                "total": len(case_findings),
                "confirmed_count": sum(1 for f in case_findings if f.status == "CONFIRMED"),
                "pending_count": sum(1 for f in case_findings if f.status == "PENDING_REVIEW"),
                "rejected_count": sum(1 for f in case_findings if f.status == "REJECTED"),
                "findings": [
                    {
                        "finding_id": f.finding_id,
                        "title": f.title,
                        "finding_type": f.finding_type,
                        "severity": f.severity,
                        "confidence": f.confidence,
                        "status": f.status,
                        "summary": f.summary,
                        "sources_count": len(f.sources or []),
                    }
                    for f in case_findings[:15]
                ],
            }
        except Exception as fnd_err:
            logger.warning(f"Findings overview unavailable for report {report.report_id}: {fnd_err}")

        # Assemble Snapshot Dict
        return {
            "report_meta": {
                "report_id": report.report_id,
                "version": report.version,
                "generated_at": report.generated_at.isoformat() if report.generated_at else "",
                "generated_by": user.username,
            },
            "case_overview": case_overview,
            "evidence_count": len(evidence_files),
            "evidence_inventory": evidence_inventory,
            "entity_count": len(entities),
            "entity_resolution_stats": er_stats,
            "top_entities": top_entities,
            "graph_overview": graph_overview,
            "graph_analytics": analytics_overview,
            "anomaly_overview": anomaly_overview,
            "top_anomalies": top_anomalies,
            "findings_overview": findings_overview,
            "provenance_records": provenance_list,
            "ai_summary": ai_summary,
            "ai_analysis_details": ai_details,
        }
