"""Controlled Retrieval Tool Registry for InvestiGraph AI Assistant."""

import logging
import uuid
from typing import Any, Callable
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.auth import User

from app.ai.tools.case_tools import get_case_overview
from app.ai.tools.entity_tools import get_entity_detail, search_entities
from app.ai.tools.graph_tools import find_shortest_path, get_entity_neighbors
from app.ai.tools.evidence_tools import get_entity_evidence, search_case_evidence
from app.ai.tools.analytics_tools import get_entity_analytics, get_timeline, get_transaction_patterns
from app.ai.tools.anomaly_tools import get_anomaly_detail, get_anomaly_summary
from app.ai.tools.finding_tools import (
    get_confirmed_findings,
    get_finding_detail,
    get_pending_findings,
    search_findings,
)

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry mapping explicit tool names to safe, typed python retrieval functions."""

    def __init__(self):
        self._tools: dict[str, Callable] = {
            "get_case_overview": get_case_overview,
            "search_entities": search_entities,
            "get_entity_detail": get_entity_detail,
            "get_entity_neighbors": get_entity_neighbors,
            "find_shortest_path": find_shortest_path,
            "get_entity_evidence": get_entity_evidence,
            "search_case_evidence": search_case_evidence,
            "get_entity_analytics": get_entity_analytics,
            "get_transaction_patterns": get_transaction_patterns,
            "get_timeline": get_timeline,
            "get_anomaly_summary": get_anomaly_summary,
            "get_anomaly_detail": get_anomaly_detail,
            "search_findings": search_findings,
            "get_finding_detail": get_finding_detail,
            "get_confirmed_findings": get_confirmed_findings,
            "get_pending_findings": get_pending_findings,
        }

    def execute_tool(
        self,
        tool_name: str,
        db: Session,
        settings: Settings,
        case_id: uuid.UUID,
        user: User,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        if tool_name not in self._tools:
            logger.warning(f"Attempted execution of unknown or unregistered tool: {tool_name}")
            return {"error": f"Unknown retrieval tool '{tool_name}'"}

        fn = self._tools[tool_name]
        params = kwargs or {}

        try:
            if tool_name in [
                "get_case_overview",
                "search_entities",
                "get_entity_detail",
                "get_entity_evidence",
                "search_case_evidence",
                "search_findings",
                "get_finding_detail",
                "get_confirmed_findings",
                "get_pending_findings",
            ]:
                return fn(db, case_id=case_id, **params)
            elif tool_name in ["get_anomaly_summary", "get_anomaly_detail", "get_entity_analytics", "get_transaction_patterns", "get_timeline"]:
                return fn(db, settings=settings, case_id=case_id, user=user, **params)
            else:
                # Graph tools requiring settings
                return fn(db, settings=settings, case_id=case_id, **params)
        except Exception as err:
            logger.error(f"Error executing tool '{tool_name}': {err}")
            return {"error": f"Tool execution error in '{tool_name}': {str(err)}"}
