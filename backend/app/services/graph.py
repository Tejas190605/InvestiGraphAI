import logging
from typing import Any
import uuid

import networkx as nx
from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence
from app.repositories.graph import GraphRepository
from app.services.graph_projection import GraphProjectionService

logger = logging.getLogger(__name__)


class GraphService:
    """Core service for graph queries, graph projection, and neighborhood traversal."""

    def __init__(
        self,
        settings: Settings,
        graph_repo: GraphRepository | None = None,
        projection_service: GraphProjectionService | None = None,
    ) -> None:
        self.settings = settings
        self.repo = graph_repo or GraphRepository(settings)
        self.projection = projection_service or GraphProjectionService(settings, self.repo)

    def _authorize_case_access(
        self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any, require_write: bool = False
    ) -> Case:
        """Enforce case membership authorization & IDOR protection."""
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise ApplicationError("CASE_NOT_FOUND", f"Case {case_id} not found.", 404)

        user_role = getattr(current_user, "role", "ANALYST")
        if user_role == "ADMIN":
            if require_write and case.status == CaseStatus.ARCHIVED.value:
                raise ApplicationError("CASE_ARCHIVED", "Archived cases cannot be modified.", 400)
            return case

        membership = (
            db.query(CaseMember)
            .filter(CaseMember.case_id == case_id, CaseMember.user_id == current_user.id)
            .first()
        )

        if not membership and case.created_by_id != current_user.id:
            raise ApplicationError("FORBIDDEN", "Access denied for this case.", 403)

        if require_write:
            if case.status == CaseStatus.ARCHIVED.value:
                raise ApplicationError("CASE_ARCHIVED", "Archived cases cannot be modified.", 400)
            member_role = membership.role if membership else CaseMemberRole.INVESTIGATOR.value
            if member_role == CaseMemberRole.VIEWER.value:
                raise ApplicationError("FORBIDDEN", "Read-only access cannot project graph data.", 403)

        return case

    def _build_pg_graph(self, db: SQLAlchemySession, case_id: uuid.UUID, limit: int = 200) -> tuple[nx.Graph, list[dict[str, Any]], list[dict[str, Any]]]:
        """Build a case-scoped NetworkX graph directly from PostgreSQL entities and evidence."""
        entities = (
            db.query(CanonicalEntity)
            .filter(CanonicalEntity.case_id == case_id)
            .limit(limit)
            .all()
        )
        evidences = (
            db.query(Evidence)
            .filter(Evidence.case_id == case_id)
            .limit(max(20, limit // 2))
            .all()
        )
        g = nx.Graph()
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        seen_edges: set[tuple[str, str, str]] = set()

        for ent in entities:
            nid = ent.entity_id
            g.add_node(nid)
            nodes.append({
                "id": nid,
                "label": ent.canonical_name,
                "type": ent.entity_type,
                "properties": {
                    "status": ent.status,
                    "confidence": ent.confidence,
                    **(ent.metadata_json or {}),
                },
            })

        for ev in evidences:
            ev_id = getattr(ev, "evidence_id", None) or str(ev.id)
            g.add_node(ev_id)
            nodes.append({
                "id": ev_id,
                "label": getattr(ev, "filename", None) or getattr(ev, "title", None) or ev_id,
                "type": "EVIDENCE",
                "properties": {"source_type": getattr(ev, "source_type", "DOCUMENT")},
            })

        node_ids = {n["id"] for n in nodes}
        for ent in entities:
            rels = (ent.metadata_json or {}).get("relationships", [])
            for rel in rels:
                target = rel.get("target")
                rel_type = rel.get("type", "CONNECTED_TO")
                if target and target in node_ids:
                    key = (ent.entity_id, target, rel_type)
                    if key not in seen_edges:
                        seen_edges.add(key)
                        g.add_edge(ent.entity_id, target, type=rel_type)
                        edges.append({
                            "id": f"{ent.entity_id}-{rel_type}-{target}",
                            "source": ent.entity_id,
                            "target": target,
                            "type": rel_type,
                            "properties": {"source": "postgresql_fallback"},
                        })

        return g, nodes, edges

    def project_graph(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any) -> dict[str, Any]:
        """Authorize user and project PostgreSQL entities & evidence into Neo4j or NetworkX fallback."""
        self._authorize_case_access(db, case_id, current_user, require_write=True)
        try:
            return self.projection.project_case_graph(db, case_id)
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            _, nodes, edges = self._build_pg_graph(db, case_id)
            return {
                "nodes_created": len(nodes),
                "nodes_updated": 0,
                "relationships_created": len(edges),
                "relationships_updated": 0,
                "evidence_projected": sum(1 for n in nodes if n["type"] == "EVIDENCE"),
                "duration_ms": 1.0,
                "projection_status": "postgresql_networkx_fallback",
            }

    def get_case_graph(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any, limit: int = 200) -> dict[str, Any]:
        """Retrieve case-scoped graph nodes & edges from Neo4j or PostgreSQL NetworkX fallback."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        try:
            return self.repo.get_case_graph(str(case_id), limit=limit)
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            _, nodes, edges = self._build_pg_graph(db, case_id, limit=limit)
            return {"nodes": nodes, "edges": edges}

    def get_entity_node(self, db: SQLAlchemySession, case_id: uuid.UUID, entity_id: str, current_user: Any) -> dict[str, Any]:
        """Fetch single entity node & direct connections."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        try:
            return self.repo.get_neighborhood(str(case_id), entity_id, depth=1)
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            return self.get_neighborhood(db, case_id, entity_id, current_user, depth=1)

    def get_neighborhood(
        self, db: SQLAlchemySession, case_id: uuid.UUID, entity_id: str, current_user: Any, depth: int = 1
    ) -> dict[str, Any]:
        """Fetch entity neighborhood subgraph up to depth 3."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        try:
            return self.repo.get_neighborhood(str(case_id), entity_id, depth=depth)
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            g, nodes, edges = self._build_pg_graph(db, case_id)
            if entity_id not in g:
                return {"nodes": [], "edges": []}
            sub_nodes = set(nx.single_source_shortest_path_length(g, entity_id, cutoff=depth).keys())
            return {
                "nodes": [n for n in nodes if n["id"] in sub_nodes],
                "edges": [e for e in edges if e["source"] in sub_nodes and e["target"] in sub_nodes],
            }

    def find_shortest_path(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        source_entity_id: str,
        target_entity_id: str,
        current_user: Any,
        max_depth: int = 5,
    ) -> dict[str, Any]:
        """Find shortest investigation path between two entities."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        try:
            return self.repo.find_shortest_path(
                str(case_id), source_entity_id, target_entity_id, max_depth=max_depth
            )
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            g, nodes, edges = self._build_pg_graph(db, case_id)
            if source_entity_id not in g or target_entity_id not in g:
                return {"nodes": [], "edges": [], "path_length": 0}
            try:
                path = nx.shortest_path(g, source=source_entity_id, target=target_entity_id)
            except nx.NetworkXNoPath:
                return {"nodes": [], "edges": [], "path_length": 0}
            path_set = set(path)
            return {
                "nodes": [n for n in nodes if n["id"] in path_set],
                "edges": [e for e in edges if e["source"] in path_set and e["target"] in path_set],
                "path_length": max(0, len(path) - 1),
            }

    def get_graph_stats(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any) -> dict[str, Any]:
        """Retrieve node & relationship counts for a case graph and check projection freshness."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        try:
            stats = self.repo.get_graph_stats(str(case_id))
        except ApplicationError as exc:
            if exc.status_code != 503:
                raise
            _, nodes, edges = self._build_pg_graph(db, case_id)
            return {
                "node_count": len(nodes),
                "relationship_count": len(edges),
                "entity_count": sum(1 for n in nodes if n["type"] != "EVIDENCE"),
                "evidence_count": sum(1 for n in nodes if n["type"] == "EVIDENCE"),
                "relationship_types": sorted({e["type"] for e in edges}),
                "entity_types": sorted({n["type"] for n in nodes if n["type"] != "EVIDENCE"}),
                "is_stale": False,
            }

        pg_entity_count = db.query(CanonicalEntity).filter(CanonicalEntity.case_id == case_id).count()
        pg_evidence_count = db.query(Evidence).filter(Evidence.case_id == case_id).count()

        is_stale = (pg_entity_count + pg_evidence_count) > stats.get("node_count", 0)
        stats["is_stale"] = is_stale
        return stats
