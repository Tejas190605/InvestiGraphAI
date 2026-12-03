import datetime
import logging
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.anomaly import AnomalyScore, MLRun
from app.models.entity import CanonicalEntity, EntityCandidate, EntityIdentifier
from app.models.evidence import Evidence, EvidenceRecord
from app.models.findings import FindingSeverity, FindingStatus, FindingType, InvestigationFinding
from app.repositories.findings import FindingRepository
from app.services.anomaly_detection import AnomalyDetectionService
from app.services.finding_validator import FindingValidator
from app.services.graph_analytics import GraphAnalyticsService

logger = logging.getLogger(__name__)


class FindingEngine:
    """Deterministic Finding Engine generating evidence-grounded observations from analytics, ML, and pipeline outputs."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate_case_findings(
        self,
        db: Session,
        case_id: uuid.UUID,
        user: Any,
        max_findings: int = 50,
    ) -> list[InvestigationFinding]:
        """Inspect case evidence, entities, graph analytics, anomaly scores, and data quality to generate findings."""
        repo = FindingRepository(db)
        validator = FindingValidator(db)
        created_findings: list[InvestigationFinding] = []

        # 1. High Centrality Findings (Phase 7 Graph Analytics)
        try:
            analytics_svc = GraphAnalyticsService(self.settings)
            overview = analytics_svc.get_analytics_overview(db, case_id, user)

            if hasattr(overview, "pagerank"):
                pr_list = overview.pagerank
            elif isinstance(overview, dict):
                pr_list = overview.get("pagerank", [])
            else:
                pr_list = getattr(overview, "pagerank", [])

            for item in pr_list[:3]:
                ent_id = item.get("entity_id") if isinstance(item, dict) else getattr(item, "entity_id", None)
                score = item.get("score", 0) if isinstance(item, dict) else getattr(item, "score", 0)
                name = item.get("name", "Unknown") if isinstance(item, dict) else getattr(item, "name", "Unknown")

                if not ent_id or score < 0.05:
                    continue

                fp = repo.calculate_fingerprint(case_id, FindingType.HIGH_CENTRALITY.value, ent_id)
                if repo.find_by_fingerprint(case_id, fp):
                    continue

                title = f"High Centrality Entity Observed: {name}"
                summary = (
                    f"Entity {name} ({ent_id}) ranks highly in graph structural centrality "
                    f"with a PageRank score of {score:.4f}, indicating significant connectivity within the case network."
                )
                rec = f"Review direct relationships and transaction records linked to {name} ({ent_id})."
                basis = {"pagerank_score": score, "rank": "top_ranked"}
                sources = [{"source_type": "ENTITY", "reference_id": ent_id, "source_metadata": {"score": score}}]

                validator.validate_finding_data(case_id, FindingType.HIGH_CENTRALITY.value, FindingSeverity.MODERATE.value, 0.85, title, summary, rec, sources)
                finding = repo.create(
                    case_id=case_id,
                    title=title,
                    summary=summary,
                    finding_type=FindingType.HIGH_CENTRALITY.value,
                    severity=FindingSeverity.MODERATE.value,
                    confidence=0.85,
                    status=FindingStatus.PENDING_REVIEW.value,
                    fingerprint=fp,
                    analytical_basis=basis,
                    recommended_review=rec,
                    is_ai_generated=False,
                    created_by_id=getattr(user, "id", None),
                    sources=sources,
                )
                created_findings.append(finding)
        except Exception as e:
            logger.warning(f"FindingEngine high centrality rule error: {e}")

        # 2. Anomaly Signal Findings (Phase 8 ML)
        try:
            anomaly_svc = AnomalyDetectionService(self.settings)
            latest_run = db.scalars(
                select(MLRun)
                .where(MLRun.case_id == case_id)
                .order_by(MLRun.created_at.desc())
            ).first()

            if latest_run:
                scores = list(
                    db.scalars(
                        select(AnomalyScore)
                        .where(AnomalyScore.ml_run_id == latest_run.id)
                        .order_by(AnomalyScore.anomaly_score.desc())
                    ).all()
                )

                for sc in scores[:5]:
                    if sc.anomaly_score < 0.6:
                        continue

                    ent = sc.entity
                    ent_ref = ent.entity_id if ent else str(sc.entity_id)
                    ent_name = ent.canonical_name if ent else "Unknown Entity"

                    fp = repo.calculate_fingerprint(case_id, FindingType.ANOMALY_SIGNAL.value, ent_ref)
                    if repo.find_by_fingerprint(case_id, fp):
                        continue

                    prio = getattr(sc, "priority", getattr(sc, "investigation_priority", "HIGH"))
                    risk_inds = getattr(sc, "risk_indicators_json", getattr(sc, "risk_indicators", []))
                    sev = FindingSeverity.HIGH.value if sc.anomaly_score >= 0.8 else FindingSeverity.MODERATE.value
                    title = f"Statistical Anomaly Signal: {ent_name}"
                    summary = (
                        f"Entity {ent_name} ({ent_ref}) exhibited a high Isolation Forest anomaly score "
                        f"({sc.anomaly_score:.2f}) with investigation priority '{prio}'."
                    )
                    rec = f"Examine feature explanations and behavioral indicators for {ent_name}."
                    basis = {
                        "anomaly_score": sc.anomaly_score,
                        "investigation_priority": prio,
                        "risk_indicators": risk_inds or [],
                    }
                    sources = [{"source_type": "ENTITY", "reference_id": ent_ref, "source_metadata": {"anomaly_score": sc.anomaly_score}}]

                    validator.validate_finding_data(case_id, FindingType.ANOMALY_SIGNAL.value, sev, round(sc.anomaly_score, 2), title, summary, rec, sources)
                    finding = repo.create(
                        case_id=case_id,
                        title=title,
                        summary=summary,
                        finding_type=FindingType.ANOMALY_SIGNAL.value,
                        severity=sev,
                        confidence=round(sc.anomaly_score, 2),
                        status=FindingStatus.PENDING_REVIEW.value,
                        fingerprint=fp,
                        analytical_basis=basis,
                        recommended_review=rec,
                        is_ai_generated=False,
                        created_by_id=getattr(user, "id", None),
                        sources=sources,
                    )
                    created_findings.append(finding)
        except Exception as e:
            logger.warning(f"FindingEngine anomaly signal rule error: {e}")

        # 3. Entity Resolution & Cross-Evidence Shared Identifiers (Phase 5)
        try:
            shared_ids = list(
                db.execute(
                    select(EntityIdentifier.normalized_value, func.count(EntityIdentifier.id))
                    .join(CanonicalEntity)
                    .where(CanonicalEntity.case_id == case_id)
                    .group_by(EntityIdentifier.normalized_value)
                    .having(func.count(EntityIdentifier.id) > 1)
                ).all()
            )

            for val, count in shared_ids[:5]:
                fp = repo.calculate_fingerprint(case_id, FindingType.SHARED_IDENTIFIER.value, val)
                if repo.find_by_fingerprint(case_id, fp):
                    continue

                title = f"Shared Identifier Across Sources: {val}"
                summary = f"The normalized identifier '{val}' appears across {count} entity associations in the evidence database."
                rec = "Verify whether linked entities should be merged or confirmed as single canonical identity."
                basis = {"shared_identifier": val, "occurrence_count": count}
                sources = [{"source_type": "ANALYTICS", "reference_id": val, "source_metadata": {"occurrence_count": count}}]

                validator.validate_finding_data(case_id, FindingType.SHARED_IDENTIFIER.value, FindingSeverity.MODERATE.value, 0.90, title, summary, rec, sources)
                finding = repo.create(
                    case_id=case_id,
                    title=title,
                    summary=summary,
                    finding_type=FindingType.SHARED_IDENTIFIER.value,
                    severity=FindingSeverity.MODERATE.value,
                    confidence=0.90,
                    status=FindingStatus.PENDING_REVIEW.value,
                    fingerprint=fp,
                    analytical_basis=basis,
                    recommended_review=rec,
                    is_ai_generated=False,
                    created_by_id=getattr(user, "id", None),
                    sources=sources,
                )
                created_findings.append(finding)
        except Exception as e:
            logger.warning(f"FindingEngine shared identifier rule error: {e}")

        # 4. Data Quality & Evidence Gap Findings
        try:
            unresolved_count = (
                db.scalar(
                    select(func.count(EntityCandidate.id))
                    .join(CanonicalEntity, EntityCandidate.target_entity_id == CanonicalEntity.id)
                    .where(CanonicalEntity.case_id == case_id, EntityCandidate.status == "CANDIDATE")
                )
                or 0
            )

            if unresolved_count > 0:
                fp = repo.calculate_fingerprint(case_id, FindingType.DATA_QUALITY.value, "unresolved_candidates")
                if not repo.find_by_fingerprint(case_id, fp):
                    title = f"Unresolved Entity Match Candidates: {unresolved_count} Pending"
                    summary = f"There are {unresolved_count} unresolved candidate entity matches pending analyst review."
                    rec = "Open Entity Resolution workspace to accept or reject candidate entity merges."
                    basis = {"unresolved_candidate_count": unresolved_count}

                    validator.validate_finding_data(case_id, FindingType.DATA_QUALITY.value, FindingSeverity.LOW.value, 0.95, title, summary, rec, [])
                    finding = repo.create(
                        case_id=case_id,
                        title=title,
                        summary=summary,
                        finding_type=FindingType.DATA_QUALITY.value,
                        severity=FindingSeverity.LOW.value,
                        confidence=0.95,
                        status=FindingStatus.PENDING_REVIEW.value,
                        fingerprint=fp,
                        analytical_basis=basis,
                        recommended_review=rec,
                        is_ai_generated=False,
                        created_by_id=getattr(user, "id", None),
                        sources=[],
                    )
                    created_findings.append(finding)
        except Exception as e:
            logger.warning(f"FindingEngine data quality rule error: {e}")

        # 5. Rapid Transaction Chain / Transaction Pattern (Phase 4/7)
        try:
            records = list(
                db.scalars(
                    select(EvidenceRecord)
                    .where(EvidenceRecord.case_id == case_id, EvidenceRecord.timestamp.isnot(None))
                    .order_by(EvidenceRecord.timestamp.asc())
                    .limit(100)
                ).all()
            )

            if len(records) >= 3:
                # Find transactions occurring within 60 minutes
                for i in range(len(records) - 2):
                    r1, r2, r3 = records[i], records[i + 1], records[i + 2]
                    if r1.timestamp and r3.timestamp:
                        time_delta = (r3.timestamp - r1.timestamp).total_seconds()
                        if 0 < time_delta <= 3600:
                            chain_key = f"{r1.entity}_{r2.entity}_{r3.entity}"
                            fp = repo.calculate_fingerprint(case_id, FindingType.RAPID_TRANSACTION_CHAIN.value, chain_key)
                            if repo.find_by_fingerprint(case_id, fp):
                                continue

                            title = f"Rapid Sequence Observed: {r1.entity} → {r2.entity} → {r3.entity}"
                            summary = (
                                f"A sequence of 3 transfers involving entities {r1.entity}, {r2.entity}, and {r3.entity} "
                                f"occurred within {int(time_delta / 60)} minutes."
                            )
                            rec = "Inspect timestamp sequence and transaction amounts across these records."
                            basis = {"sequence_entities": [r1.entity, r2.entity, r3.entity], "window_seconds": time_delta}
                            evd_ref = r1.evidence.evidence_id if getattr(r1, "evidence", None) else str(r1.evidence_id)
                            sources = [
                                {"source_type": "EVIDENCE", "reference_id": evd_ref, "source_metadata": {"row": r1.source_row}},
                            ]

                            validator.validate_finding_data(case_id, FindingType.RAPID_TRANSACTION_CHAIN.value, FindingSeverity.HIGH.value, 0.88, title, summary, rec, sources)
                            finding = repo.create(
                                case_id=case_id,
                                title=title,
                                summary=summary,
                                finding_type=FindingType.RAPID_TRANSACTION_CHAIN.value,
                                severity=FindingSeverity.HIGH.value,
                                confidence=0.88,
                                status=FindingStatus.PENDING_REVIEW.value,
                                fingerprint=fp,
                                analytical_basis=basis,
                                recommended_review=rec,
                                is_ai_generated=False,
                                created_by_id=getattr(user, "id", None),
                                sources=sources,
                            )
                            created_findings.append(finding)
                            break
        except Exception as e:
            logger.warning(f"FindingEngine rapid chain rule error: {e}")

        return created_findings[:max_findings]
