import logging
from typing import Any
import uuid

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

    def project_graph(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any) -> dict[str, Any]:
        """Authorize user and project PostgreSQL entities & evidence into Neo4j."""
        self._authorize_case_access(db, case_id, current_user, require_write=True)
        return self.projection.project_case_graph(db, case_id)

    def get_case_graph(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any, limit: int = 200) -> dict[str, Any]:
        """Retrieve case-scoped graph nodes & edges from Neo4j."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        return self.repo.get_case_graph(str(case_id), limit=limit)

    def get_entity_node(self, db: SQLAlchemySession, case_id: uuid.UUID, entity_id: str, current_user: Any) -> dict[str, Any]:
        """Fetch single entity node & direct connections from Neo4j."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        return self.repo.get_neighborhood(str(case_id), entity_id, depth=1)

    def get_neighborhood(
        self, db: SQLAlchemySession, case_id: uuid.UUID, entity_id: str, current_user: Any, depth: int = 1
    ) -> dict[str, Any]:
        """Fetch entity neighborhood subgraph up to depth 3."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        return self.repo.get_neighborhood(str(case_id), entity_id, depth=depth)

    def find_shortest_path(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        source_entity_id: str,
        target_entity_id: str,
        current_user: Any,
        max_depth: int = 5,
    ) -> dict[str, Any]:
        """Find shortest investigation path between two entities in Neo4j."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        return self.repo.find_shortest_path(
            str(case_id), source_entity_id, target_entity_id, max_depth=max_depth
        )

    def get_graph_stats(self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any) -> dict[str, Any]:
        """Retrieve node & relationship counts for a case graph in Neo4j and check projection freshness."""
        self._authorize_case_access(db, case_id, current_user, require_write=False)
        stats = self.repo.get_graph_stats(str(case_id))

        pg_entity_count = db.query(CanonicalEntity).filter(CanonicalEntity.case_id == case_id).count()
        pg_evidence_count = db.query(Evidence).filter(Evidence.case_id == case_id).count()

        is_stale = (pg_entity_count + pg_evidence_count) > stats.get("node_count", 0)
        stats["is_stale"] = is_stale
        return stats
