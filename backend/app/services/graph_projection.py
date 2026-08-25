import logging
import time
from typing import Any
import uuid

from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.config import Settings
from app.models.entity import CanonicalEntity, EntityIdentifier
from app.models.evidence import Evidence, EvidenceRecord
from app.repositories.graph import GraphRepository

logger = logging.getLogger(__name__)


class GraphProjectionService:
    """Service projecting PostgreSQL canonical entities & evidence records into Neo4j graph."""

    def __init__(self, settings: Settings, graph_repo: GraphRepository | None = None) -> None:
        self.settings = settings
        self.repo = graph_repo or GraphRepository(settings)

    def project_case_graph(self, db: SQLAlchemySession, case_id: uuid.UUID) -> dict[str, Any]:
        """Load resolved entities, evidence, and evidence records from PostgreSQL and project into Neo4j."""
        start_time = time.perf_counter()
        case_id_str = str(case_id)

        # 1. Load Entities from PostgreSQL
        entities = (
            db.query(CanonicalEntity)
            .filter(CanonicalEntity.case_id == case_id)
            .all()
        )

        entities_data = [
            {
                "id": str(ent.id),
                "entity_id": ent.entity_id,
                "case_id": case_id_str,
                "entity_type": ent.entity_type,
                "canonical_name": ent.canonical_name,
                "status": ent.status,
                "confidence": ent.confidence,
                "created_at": ent.created_at.isoformat() if ent.created_at else None,
                "updated_at": ent.updated_at.isoformat() if ent.updated_at else None,
            }
            for ent in entities
        ]

        # Build lookup map from normalized value / canonical name -> entity_id
        entity_lookup: dict[str, str] = {}
        for ent in entities:
            entity_lookup[ent.entity_id] = ent.entity_id
            entity_lookup[ent.canonical_name.lower().strip()] = ent.entity_id

        identifiers = (
            db.query(EntityIdentifier)
            .filter(EntityIdentifier.case_id == case_id)
            .all()
        )
        for ident in identifiers:
            if ident.normalized_value:
                entity_lookup[ident.normalized_value.lower().strip()] = ident.entity.entity_id

        # 2. Load Evidence files from PostgreSQL
        evidence_files = (
            db.query(Evidence)
            .filter(Evidence.case_id == case_id)
            .all()
        )

        evidence_map: dict[uuid.UUID, Evidence] = {ev.id: ev for ev in evidence_files}

        evidence_data = [
            {
                "id": str(ev.id),
                "evidence_id": ev.evidence_id,
                "case_id": case_id_str,
                "filename": ev.filename,
                "source_type": ev.source_type,
                "processing_status": ev.processing_status,
                "validation_status": ev.validation_status,
            }
            for ev in evidence_files
        ]

        # 3. Load EvidenceRecords & construct relationships with provenance
        records = (
            db.query(EvidenceRecord)
            .filter(EvidenceRecord.case_id == case_id)
            .all()
        )

        relationships_data: list[dict[str, Any]] = []

        for rec in records:
            if not rec.target:
                continue

            src_val = rec.entity.lower().strip() if rec.entity else ""
            tgt_val = rec.target.lower().strip() if rec.target else ""

            src_entity_id = entity_lookup.get(src_val) or entity_lookup.get(rec.entity or "")
            tgt_entity_id = entity_lookup.get(tgt_val) or entity_lookup.get(rec.target or "")

            if src_entity_id and tgt_entity_id and src_entity_id != tgt_entity_id:
                ev_file = evidence_map.get(rec.evidence_id)
                ev_human_id = ev_file.evidence_id if ev_file else "EVD-UNKNOWN"
                filename = ev_file.filename if ev_file else "unknown_source"

                source_row = (
                    rec.metadata_json.get("source_row")
                    or rec.metadata_json.get("row")
                    or 1
                    if rec.metadata_json
                    else 1
                )

                relationships_data.append({
                    "source_entity_id": src_entity_id,
                    "target_entity_id": tgt_entity_id,
                    "relationship": rec.relationship or "CONNECTED_TO",
                    "case_id": case_id_str,
                    "evidence_id": ev_human_id,
                    "evidence_record_id": str(rec.id),
                    "source": filename,
                    "source_row": source_row,
                    "source_record_id": str(rec.id),
                    "timestamp": rec.timestamp.isoformat() if rec.timestamp else "",
                    "confidence": rec.confidence,
                })

        # 4. Initialize schema and project into Neo4j
        self.repo.init_schema()
        node_stats = self.repo.project_nodes(case_id_str, entities_data, evidence_data)
        rel_count = self.repo.project_relationships(case_id_str, relationships_data)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return {
            "nodes_created": node_stats.get("entities_projected", 0) + node_stats.get("evidence_projected", 0),
            "nodes_updated": 0,
            "relationships_created": rel_count,
            "relationships_updated": 0,
            "evidence_projected": len(evidence_data),
            "duration_ms": elapsed_ms,
            "projection_status": "SUCCESS",
        }
