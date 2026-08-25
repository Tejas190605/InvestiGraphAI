import json
import logging
from typing import Any
from app.schemas.assistant import CitationItem

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Assembles retrieved structured data into grounded LLM prompt context and citation maps."""

    def __init__(self, max_context_chars: int = 12000):
        self.max_context_chars = max_context_chars

    def build_context(
        self, tool_results: dict[str, Any]
    ) -> tuple[str, list[CitationItem], list[str], list[str]]:
        """Combine tool outputs into formatted context string, citations list, retrieval summary, and limitations list.

        Returns:
            (context_text, citations, retrieval_summary, limitations)
        """
        citations: list[CitationItem] = []
        retrieval_summary: list[str] = []
        limitations: list[str] = []
        context_blocks: list[str] = []

        for tool_name, result in tool_results.items():
            if not result or (isinstance(result, dict) and result.get("error")):
                err_msg = result.get("error") if isinstance(result, dict) else "No data returned"
                limitations.append(f"Tool {tool_name}: {err_msg}")
                continue

            retrieval_summary.append(f"Retrieved structured context via {tool_name}")

            if tool_name == "get_case_overview":
                context_blocks.append(f"### CASE OVERVIEW:\n{json.dumps(result, indent=2)}")

            elif tool_name in ["search_entities", "get_entity_detail"]:
                context_blocks.append(f"### ENTITY DATA ({tool_name}):\n{json.dumps(result, indent=2)}")
                entities = result if isinstance(result, list) else [result]
                for ent in entities:
                    if isinstance(ent, dict) and ent.get("entity_id"):
                        citations.append(
                            CitationItem(
                                citation_type="ENTITY",
                                target_id=ent["entity_id"],
                                label=f"Entity {ent['entity_id']} ({ent.get('canonical_name', 'Unknown')})",
                                metadata={"entity_type": ent.get("entity_type")},
                            )
                        )

            elif tool_name in ["get_entity_neighbors", "find_shortest_path"]:
                context_blocks.append(f"### GRAPH STRUCTURE ({tool_name}):\n{json.dumps(result, indent=2)}")
                citations.append(
                    CitationItem(
                        citation_type="GRAPH",
                        target_id=tool_name,
                        label=f"Graph Topology ({tool_name})",
                    )
                )

            elif tool_name in ["get_entity_evidence", "search_case_evidence"]:
                context_blocks.append(f"### EVIDENCE RECORDS ({tool_name}):\n{json.dumps(result, indent=2)}")
                records = result if isinstance(result, list) else []
                for rec in records:
                    if isinstance(rec, dict) and rec.get("evidence_id"):
                        citations.append(
                            CitationItem(
                                citation_type="EVIDENCE",
                                target_id=rec["evidence_id"],
                                label=f"Evidence {rec.get('source', 'Record')}",
                                source=rec.get("source"),
                                metadata={"record_id": rec.get("record_id")},
                            )
                        )

            elif tool_name in ["get_entity_analytics", "get_transaction_patterns", "get_timeline"]:
                context_blocks.append(f"### GRAPH ANALYTICS ({tool_name}):\n{json.dumps(result, indent=2)}")
                citations.append(
                    CitationItem(
                        citation_type="ANALYTICS",
                        target_id=tool_name,
                        label=f"Graph Analytics ({tool_name})",
                    )
                )

            elif tool_name in ["get_anomaly_summary", "get_anomaly_detail"]:
                context_blocks.append(f"### ML ANOMALY INTELLIGENCE ({tool_name}):\n{json.dumps(result, indent=2)}")
                citations.append(
                    CitationItem(
                        citation_type="ANOMALY",
                        target_id=tool_name,
                        label=f"ML Anomaly Intelligence ({tool_name})",
                    )
                )

        full_context = "\n\n".join(context_blocks)
        if len(full_context) > self.max_context_chars:
            full_context = full_context[: self.max_context_chars] + "\n... [Truncated for length]"
            limitations.append("Retrieved context truncated to fit model token limits.")

        # Deduplicate citations preserving order
        unique_citations: list[CitationItem] = []
        seen_keys: set[str] = set()
        for cit in citations:
            key = f"{cit.citation_type}:{cit.target_id}"
            if key not in seen_keys:
                seen_keys.add(key)
                unique_citations.append(cit)

        return full_context, unique_citations, retrieval_summary, limitations
