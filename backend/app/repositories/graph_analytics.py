import logging
from typing import Any
from neo4j import Session as Neo4jDriverSession

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.graph.neo4j_client import Neo4jClient

logger = logging.getLogger(__name__)

ALLOWED_RELATIONSHIPS = {
    "CONNECTED_TO",
    "LOGGED_FROM",
    "TRANSFERRED_TO",
    "INTERACTED_WITH",
    "LOCATED_AT",
    "ASSOCIATED_WITH",
    "SUPPORTED_BY",
    "OWNS",
    "USES",
}


class GraphAnalyticsRepository:
    """Repository managing GDS procedure execution and graph topology extractions."""

    def __init__(self, settings: Settings, neo4j_client: Neo4jClient | None = None) -> None:
        self.settings = settings
        self.client = neo4j_client or Neo4jClient(settings)

    def _get_session(self) -> Neo4jDriverSession | None:
        return self.client.get_session()

    def check_gds_available(self) -> bool:
        """Check if Neo4j Graph Data Science (GDS) library is installed and active."""
        if not self.client.configured:
            return False
        session = self._get_session()
        if session is None:
            return False
        try:
            with session:
                res = session.run("SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'gds.' RETURN count(name) AS c").single()
                return bool(res and res.get("c", 0) > 0)
        except Exception as e:
            logger.debug(f"GDS connectivity test failed: {e}")
            return False

    def fetch_graph_topology(self, case_id: str) -> dict[str, Any]:
        """Fetch all Entity nodes and relationships for a case to build NetworkX fallback or GDS projection."""
        session = self._get_session()
        if session is None:
            return {"nodes": [], "edges": []}

        try:
            with session:
                res = session.execute_read(
                    lambda tx: tx.run(
                        """
                        MATCH (n:Entity {case_id: $case_id})
                        OPTIONAL MATCH (n)-[r {case_id: $case_id}]->(m:Entity {case_id: $case_id})
                        RETURN n, r, m
                        """,
                        case_id=case_id,
                    ).data()
                )

                nodes_dict: dict[str, dict[str, Any]] = {}
                edges_list: list[dict[str, Any]] = []

                for row in res:
                    n = row.get("n")
                    if n and "entity_id" in n:
                        nodes_dict[n["entity_id"]] = {
                            "id": n["entity_id"],
                            "canonical_name": n.get("canonical_name", n["entity_id"]),
                            "entity_type": n.get("entity_type", "ENTITY"),
                            "properties": dict(n),
                        }

                    m = row.get("m")
                    if m and "entity_id" in m:
                        nodes_dict[m["entity_id"]] = {
                            "id": m["entity_id"],
                            "canonical_name": m.get("canonical_name", m["entity_id"]),
                            "entity_type": m.get("entity_type", "ENTITY"),
                            "properties": dict(m),
                        }

                    r = row.get("r")
                    if r and n and m:
                        src_id = n.get("entity_id")
                        tgt_id = m.get("entity_id")
                        if src_id and tgt_id:
                            edges_list.append({
                                "id": f"{src_id}-{r.get('source_record_id', 'rel')}-{tgt_id}",
                                "source": src_id,
                                "target": tgt_id,
                                "type": r.type if hasattr(r, "type") else "CONNECTED_TO",
                                "properties": dict(r),
                            })

                return {
                    "nodes": list(nodes_dict.values()),
                    "edges": edges_list,
                }
        except Exception as e:
            logger.warning(f"Failed to fetch Neo4j graph topology: {e}")
            return {"nodes": [], "edges": []}

    def fetch_transaction_records(self, case_id: str) -> list[dict[str, Any]]:
        """Fetch transaction relationships with amount and timestamp properties."""
        session = self._get_session()
        if session is None:
            return []

        try:
            with session:
                res = session.execute_read(
                    lambda tx: tx.run(
                        """
                        MATCH (src:Entity {case_id: $case_id})-[r:TRANSFERRED_TO {case_id: $case_id}]->(tgt:Entity {case_id: $case_id})
                        RETURN src, r, tgt
                        """,
                        case_id=case_id,
                    ).data()
                )

                records = []
                for row in res:
                    src = row.get("src", {})
                    r = row.get("r", {})
                    tgt = row.get("tgt", {})
                    
                    props = dict(r) if hasattr(r, "items") else (r if isinstance(r, dict) else {})
                    amount_val = props.get("amount") or props.get("confidence", 1.0)
                    try:
                        amount = float(amount_val)
                    except (ValueError, TypeError):
                        amount = 1.0

                    records.append({
                        "source_entity_id": src.get("entity_id"),
                        "source_name": src.get("canonical_name", src.get("entity_id")),
                        "target_entity_id": tgt.get("entity_id"),
                        "target_name": tgt.get("canonical_name", tgt.get("entity_id")),
                        "amount": amount,
                        "timestamp": props.get("timestamp"),
                        "evidence_id": props.get("evidence_id"),
                        "source_record_id": props.get("source_record_id"),
                    })
                return records
        except Exception as e:
            logger.warning(f"Failed to fetch Neo4j transaction records: {e}")
            return []

    def fetch_relationship_timestamps(self, case_id: str) -> list[dict[str, Any]]:
        """Fetch all relationships with timestamps for timeline analysis."""
        session = self._get_session()
        if session is None:
            return []

        try:
            with session:
                res = session.execute_read(
                    lambda tx: tx.run(
                        """
                        MATCH (src:Entity {case_id: $case_id})-[r {case_id: $case_id}]->(tgt {case_id: $case_id})
                        RETURN r.timestamp AS timestamp, type(r) AS rel_type
                        """,
                        case_id=case_id,
                    ).data()
                )
                return [row for row in res if row.get("timestamp")]
        except Exception as e:
            logger.warning(f"Failed to fetch timeline records: {e}")
            return []
