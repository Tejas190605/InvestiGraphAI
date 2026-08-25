import logging
from typing import Any
from neo4j import Session as Neo4jDriverSession

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.graph.neo4j_client import Neo4jClient

logger = logging.getLogger(__name__)

# Strict allowlist for dynamic relationship types to prevent Cypher injection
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

# Strict allowlist for entity subtype labels
ALLOWED_SUBTYPES = {
    "PERSON": "Person",
    "PHONE": "Phone",
    "EMAIL": "Email",
    "WALLET": "Wallet",
    "DEVICE": "Device",
    "IP": "IP",
    "SOCIAL_ACCOUNT": "SocialAccount",
    "LOCATION": "Location",
    "ORGANIZATION": "Organization",
    "ACCOUNT": "Account",
}


class GraphRepository:
    """Repository managing parameterized Cypher queries for InvestiGraph AI."""

    def __init__(self, settings: Settings, neo4j_client: Neo4jClient | None = None) -> None:
        self.settings = settings
        self.client = neo4j_client or Neo4jClient(settings)

    def _get_session(self) -> Neo4jDriverSession:
        session = self.client.get_session()
        if session is None:
            raise ApplicationError(
                "DEPENDENCY_UNAVAILABLE",
                "Neo4j graph database service is unavailable or not configured.",
                503,
            )
        return session

    def init_schema(self) -> bool:
        """Initialize Neo4j uniqueness constraints and indexes if database is available."""
        if not self.client.configured:
            return False
        try:
            with self.client.get_session() as session:
                if session is None:
                    return False
                # Parameter-free DDL for constraints & indexes
                session.run(
                    "CREATE CONSTRAINT entity_id_case_id_unique IF NOT EXISTS "
                    "FOR (e:Entity) REQUIRE (e.entity_id, e.case_id) IS UNIQUE"
                )
                session.run(
                    "CREATE CONSTRAINT evidence_id_case_id_unique IF NOT EXISTS "
                    "FOR (ev:Evidence) REQUIRE (ev.evidence_id, ev.case_id) IS UNIQUE"
                )
                return True
        except Exception as e:
            logger.warning(f"Failed to initialize Neo4j schema constraints: {e}")
            return False

    def project_nodes(self, case_id: str, entities_data: list[dict[str, Any]], evidence_data: list[dict[str, Any]]) -> dict[str, int]:
        """Idempotently project Entity and Evidence nodes into Neo4j."""
        with self._get_session() as session:
            # Project Evidence Nodes
            if evidence_data:
                session.execute_write(
                    lambda tx: tx.run(
                        """
                        UNWIND $evidence_list AS item
                        MERGE (ev:Evidence {evidence_id: item.evidence_id, case_id: $case_id})
                        SET ev.id = item.id,
                            ev.filename = item.filename,
                            ev.source_type = item.source_type,
                            ev.processing_status = item.processing_status,
                            ev.validation_status = item.validation_status
                        """,
                        case_id=case_id,
                        evidence_list=evidence_data,
                    )
                )

            # Project Entity Nodes
            if entities_data:
                session.execute_write(
                    lambda tx: tx.run(
                        """
                        UNWIND $entity_list AS item
                        MERGE (e:Entity {entity_id: item.entity_id, case_id: $case_id})
                        SET e.id = item.id,
                            e.entity_type = item.entity_type,
                            e.canonical_name = item.canonical_name,
                            e.status = item.status,
                            e.confidence = item.confidence,
                            e.created_at = item.created_at,
                            e.updated_at = item.updated_at
                        """,
                        case_id=case_id,
                        entity_list=entities_data,
                    )
                )

                # Add specific subtype label per entity type cleanly
                for item in entities_data:
                    subtype_label = ALLOWED_SUBTYPES.get(str(item.get("entity_type")).upper())
                    if subtype_label:
                        session.execute_write(
                            lambda tx, eid=item["entity_id"], label=subtype_label: tx.run(
                                f"MATCH (e:Entity {{entity_id: $eid, case_id: $case_id}}) SET e:{label}",
                                case_id=case_id,
                                eid=eid,
                            )
                        )

            return {
                "entities_projected": len(entities_data),
                "evidence_projected": len(evidence_data),
            }

    def project_relationships(self, case_id: str, relationships_data: list[dict[str, Any]]) -> int:
        """Idempotently project evidence-backed relationships into Neo4j with provenance properties."""
        if not relationships_data:
            return 0

        # Group by relationship type
        by_rel_type: dict[str, list[dict[str, Any]]] = {}
        for rel in relationships_data:
            rel_type = str(rel.get("relationship", "ASSOCIATED_WITH")).upper()
            if rel_type not in ALLOWED_RELATIONSHIPS:
                rel_type = "ASSOCIATED_WITH"
            by_rel_type.setdefault(rel_type, []).append(rel)

        created_count = 0
        with self._get_session() as session:
            for rel_type, rels in by_rel_type.items():
                query = f"""
                UNWIND $rels AS r
                MATCH (src:Entity {{entity_id: r.source_entity_id, case_id: $case_id}})
                MATCH (tgt:Entity {{entity_id: r.target_entity_id, case_id: $case_id}})
                MERGE (src)-[rel:{rel_type} {{source_record_id: r.source_record_id}}]->(tgt)
                SET rel.case_id = $case_id,
                    rel.evidence_id = r.evidence_id,
                    rel.evidence_record_id = r.evidence_record_id,
                    rel.source = r.source,
                    rel.source_row = r.source_row,
                    rel.timestamp = r.timestamp,
                    rel.confidence = r.confidence
                """
                session.execute_write(
                    lambda tx, q=query, items=rels: tx.run(q, case_id=case_id, rels=items)
                )
                created_count += len(rels)

            # Link Entities to Evidence nodes for SUPPORTED_BY provenance
            session.execute_write(
                lambda tx: tx.run(
                    """
                    UNWIND $rels AS r
                    MATCH (src:Entity {entity_id: r.source_entity_id, case_id: $case_id})
                    MATCH (ev:Evidence {evidence_id: r.evidence_id, case_id: $case_id})
                    MERGE (src)-[:SUPPORTED_BY]->(ev)
                    """,
                    case_id=case_id,
                    rels=relationships_data,
                )
            )

        return created_count

    def get_case_graph(self, case_id: str, limit: int = 200) -> dict[str, Any]:
        """Fetch nodes and relationships for a case with strict case isolation."""
        with self._get_session() as session:
            result = session.execute_read(
                lambda tx: tx.run(
                    """
                    MATCH (n {case_id: $case_id})
                    OPTIONAL MATCH (n)-[r {case_id: $case_id}]->(m {case_id: $case_id})
                    RETURN n, r, m
                    LIMIT $limit
                    """,
                    case_id=case_id,
                    limit=limit,
                ).data()
            )

            nodes_dict: dict[str, dict[str, Any]] = {}
            edges_list: list[dict[str, Any]] = []

            for row in result:
                n = row.get("n")
                if n and "entity_id" in n:
                    nodes_dict[n["entity_id"]] = {
                        "id": n["entity_id"],
                        "label": n.get("canonical_name", n["entity_id"]),
                        "type": n.get("entity_type", "ENTITY"),
                        "properties": dict(n),
                    }
                elif n and "evidence_id" in n:
                    nodes_dict[n["evidence_id"]] = {
                        "id": n["evidence_id"],
                        "label": n.get("filename", n["evidence_id"]),
                        "type": "EVIDENCE",
                        "properties": dict(n),
                    }

                m = row.get("m")
                if m and "entity_id" in m:
                    nodes_dict[m["entity_id"]] = {
                        "id": m["entity_id"],
                        "label": m.get("canonical_name", m["entity_id"]),
                        "type": m.get("entity_type", "ENTITY"),
                        "properties": dict(m),
                    }
                elif m and "evidence_id" in m:
                    nodes_dict[m["evidence_id"]] = {
                        "id": m["evidence_id"],
                        "label": m.get("filename", m["evidence_id"]),
                        "type": "EVIDENCE",
                        "properties": dict(m),
                    }

                r = row.get("r")
                if r and n and m:
                    src_id = n.get("entity_id") or n.get("evidence_id")
                    tgt_id = m.get("entity_id") or m.get("evidence_id")
                    if src_id and tgt_id:
                        edge_id = f"{src_id}-{r.get('source_record_id', 'rel')}-{tgt_id}"
                        edges_list.append({
                            "id": edge_id,
                            "source": src_id,
                            "target": tgt_id,
                            "type": r.type if hasattr(r, "type") else "CONNECTED_TO",
                            "properties": dict(r),
                        })

            return {
                "nodes": list(nodes_dict.values()),
                "edges": edges_list,
            }

    def get_neighborhood(self, case_id: str, entity_id: str, depth: int = 1) -> dict[str, Any]:
        """Fetch neighborhood subgraph bounded by depth (1 to 3)."""
        bounded_depth = max(1, min(3, depth))
        with self._get_session() as session:
            query = f"""
            MATCH (src:Entity {{entity_id: $entity_id, case_id: $case_id}})
            MATCH path = (src)-[*1..{bounded_depth}]-(tgt {{case_id: $case_id}})
            RETURN path
            LIMIT 200
            """
            result = session.execute_read(
                lambda tx: tx.run(query, case_id=case_id, entity_id=entity_id).data()
            )

            nodes_dict: dict[str, dict[str, Any]] = {}
            edges_list: list[dict[str, Any]] = []

            for row in result:
                path = row.get("path")
                if path:
                    for node in path.nodes:
                        nid = node.get("entity_id") or node.get("evidence_id")
                        if nid:
                            nodes_dict[nid] = {
                                "id": nid,
                                "label": node.get("canonical_name") or node.get("filename") or nid,
                                "type": node.get("entity_type", "EVIDENCE" if "filename" in node else "ENTITY"),
                                "properties": dict(node),
                            }
                    for rel in path.relationships:
                        src_id = rel.start_node.get("entity_id") or rel.start_node.get("evidence_id")
                        tgt_id = rel.end_node.get("entity_id") or rel.end_node.get("evidence_id")
                        if src_id and tgt_id:
                            edge_id = f"{src_id}-{rel.get('source_record_id', 'rel')}-{tgt_id}"
                            edges_list.append({
                                "id": edge_id,
                                "source": src_id,
                                "target": tgt_id,
                                "type": rel.type,
                                "properties": dict(rel),
                            })

            return {
                "nodes": list(nodes_dict.values()),
                "edges": edges_list,
            }

    def find_shortest_path(self, case_id: str, source_entity_id: str, target_entity_id: str, max_depth: int = 5) -> dict[str, Any]:
        """Find shortest investigation path between two entities in Neo4j."""
        bounded_depth = max(1, min(5, max_depth))
        with self._get_session() as session:
            query = f"""
            MATCH (src:Entity {{entity_id: $src_id, case_id: $case_id}}),
                  (tgt:Entity {{entity_id: $tgt_id, case_id: $case_id}})
            MATCH path = shortestPath((src)-[*..{bounded_depth}]-(tgt))
            RETURN path
            """
            result = session.execute_read(
                lambda tx: tx.run(
                    query, case_id=case_id, src_id=source_entity_id, tgt_id=target_entity_id
                ).single()
            )

            if not result or not result.get("path"):
                return {"nodes": [], "edges": [], "path_length": 0}

            path = result["path"]
            nodes_list = []
            for node in path.nodes:
                nid = node.get("entity_id") or node.get("evidence_id")
                nodes_list.append({
                    "id": nid,
                    "label": node.get("canonical_name") or node.get("filename") or nid,
                    "type": node.get("entity_type", "EVIDENCE" if "filename" in node else "ENTITY"),
                    "properties": dict(node),
                })

            edges_list = []
            for rel in path.relationships:
                src_id = rel.start_node.get("entity_id") or rel.start_node.get("evidence_id")
                tgt_id = rel.end_node.get("entity_id") or rel.end_node.get("evidence_id")
                edges_list.append({
                    "id": f"{src_id}-{rel.get('source_record_id', 'rel')}-{tgt_id}",
                    "source": src_id,
                    "target": tgt_id,
                    "type": rel.type,
                    "properties": dict(rel),
                })

            return {
                "nodes": nodes_list,
                "edges": edges_list,
                "path_length": len(edges_list),
            }

    def get_graph_stats(self, case_id: str) -> dict[str, Any]:
        """Retrieve node and relationship statistics for a case graph in Neo4j."""
        with self._get_session() as session:
            res = session.execute_read(
                lambda tx: tx.run(
                    """
                    MATCH (n {case_id: $case_id})
                    OPTIONAL MATCH (n)-[r {case_id: $case_id}]->()
                    RETURN count(DISTINCT n) AS node_count,
                           count(DISTINCT r) AS relationship_count,
                           collect(DISTINCT labels(n)) AS node_labels,
                           collect(DISTINCT type(r)) AS rel_types
                    """,
                    case_id=case_id,
                ).single()
            )

            if not res:
                return {
                    "node_count": 0,
                    "relationship_count": 0,
                    "entity_count": 0,
                    "evidence_count": 0,
                    "relationship_types": [],
                    "entity_types": [],
                }

            # Flatten labels & types
            raw_labels = set()
            for lbls in res.get("node_labels", []):
                if isinstance(lbls, list):
                    raw_labels.update(lbls)

            rel_types = [t for t in set(res.get("rel_types", [])) if t]

            return {
                "node_count": res.get("node_count", 0),
                "relationship_count": res.get("relationship_count", 0),
                "entity_count": res.get("node_count", 0),
                "evidence_count": 0,
                "relationship_types": rel_types,
                "entity_types": list(raw_labels),
            }
