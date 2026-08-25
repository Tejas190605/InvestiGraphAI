import re
from typing import NamedTuple


class ClassifiedIntent(NamedTuple):
    intent: str
    extracted_entities: list[str]
    suggested_tools: list[str]


class IntentClassifier:
    """Deterministic keyword & pattern intent classifier."""

    INTENT_RULES = [
        (
            "GRAPH_PATH",
            [r"\bpath\b", r"\bconnects?\b", r"\bconnection between\b", r"\bshortest path\b", r"\blink between\b"],
            ["find_shortest_path", "get_entity_neighbors"],
        ),
        (
            "ANOMALY_QUERY",
            [r"\banomal(y|ies|ous)\b", r"\bpriority\b", r"\brisk\b", r"\bisolation forest\b", r"\branked highly\b", r"\bleads?\b"],
            ["get_anomaly_summary", "get_anomaly_detail"],
        ),
        (
            "TRANSACTION_QUERY",
            [r"\btransactions?\b", r"\btransfers?\b", r"\bhigh value\b", r"\bfan in\b", r"\bfan out\b", r"\bburst\b"],
            ["get_transaction_patterns", "search_case_evidence"],
        ),
        (
            "TIMELINE_QUERY",
            [r"\btimeline\b", r"\bdate\b", r"\bwhen\b", r"\bchronological\b", r"\bmay 12\b", r"\bactivity around\b"],
            ["get_timeline", "search_case_evidence"],
        ),
        (
            "ANALYTICS_QUERY",
            [r"\bpagerank\b", r"\bcentrality\b", r"\bcommunit(y|ies)\b", r"\bstructurally important\b", r"\bdegree\b"],
            ["get_entity_analytics", "get_case_overview"],
        ),
        (
            "EVIDENCE_SEARCH",
            [r"\bevidence\b", r"\bsource\b", r"\bcsv\b", r"\bjson\b", r"\brow\b", r"\bfile\b", r"\bsupporting\b"],
            ["search_case_evidence", "get_entity_evidence"],
        ),
        (
            "ENTITY_RELATIONSHIPS",
            [r"\bneighbors?\b", r"\bconnected to\b", r"\bwho is connected\b", r"\brelationships?\b", r"\binteracted\b"],
            ["get_entity_neighbors", "get_entity_detail"],
        ),
        (
            "ENTITY_LOOKUP",
            [r"\bwho is\b", r"\bwhat is\b", r"\bentity\b", r"\bperson\b", r"\bwallet\b", r"\bphone\b", r"\bemail\b"],
            ["search_entities", "get_entity_detail"],
        ),
        (
            "CASE_OVERVIEW",
            [r"\bsummarize\b", r"\boverview\b", r"\bcase summary\b", r"\bwhat is this case\b", r"\babout\b"],
            ["get_case_overview", "get_anomaly_summary", "get_entity_analytics"],
        ),
    ]

    def classify(self, question: str) -> ClassifiedIntent:
        q_lower = question.lower()

        # Extract entity IDs matching ENT-\d+ or P\d+ or WALLET-\d+ or UUID-like strings
        entity_matches = re.findall(r"\b(ENT-\d+|P\d+|WALLET-\d+|DEVICE-\d+|IP-\d+|[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})\b", question, re.IGNORECASE)
        extracted_entities = list(dict.fromkeys(entity_matches))  # deduplicate preserving order

        for intent, patterns, tools in self.INTENT_RULES:
            for pat in patterns:
                if re.search(pat, q_lower):
                    suggested = list(tools)
                    if extracted_entities and "get_entity_detail" not in suggested:
                        suggested.append("get_entity_detail")
                    return ClassifiedIntent(
                        intent=intent,
                        extracted_entities=extracted_entities,
                        suggested_tools=suggested,
                    )

        # Default fallback intent
        fallback_tools = ["get_case_overview", "search_entities"]
        if extracted_entities:
            fallback_tools.append("get_entity_detail")

        return ClassifiedIntent(
            intent="GENERAL_CASE_QUESTION",
            extracted_entities=extracted_entities,
            suggested_tools=fallback_tools,
        )
