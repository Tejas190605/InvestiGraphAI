import re
import logging
from app.schemas.assistant import CitationItem

logger = logging.getLogger(__name__)

PROHIBITED_TERMS = [
    r"\bcriminal\b",
    r"\bguilty\b",
    r"\bfraudster\b",
    r"\bconfirmed fraud\b",
    r"\bcriminal network\b",
    r"\bproved wrongdoing\b",
]


class GroundednessValidator:
    """Post-generation validator ensuring answer contains no prohibited terminology or ungrounded IDs."""

    def validate(
        self, text: str, citations: list[CitationItem]
    ) -> tuple[str, bool, list[str]]:
        """Validate LLM response text against retrieved citations and language rules.

        Returns:
            (sanitized_text, is_grounded, validation_warnings)
        """
        warnings: list[str] = []
        sanitized_text = text

        # 1. Neutralize prohibited accusatory terminology
        for pat in PROHIBITED_TERMS:
            if re.search(pat, sanitized_text, re.IGNORECASE):
                logger.warning(f"Prohibited term match in LLM response: {pat}")
                warnings.append(f"Neutralized prohibited terminology matching '{pat}'")
                sanitized_text = re.sub(pat, "analytical anomaly", sanitized_text, flags=re.IGNORECASE)

        # 2. Check referenced Entity IDs (ENT-\d+) against retrieved citations
        valid_entity_ids = {cit.target_id for cit in citations if cit.citation_type == "ENTITY"}
        mentioned_entities = set(re.findall(r"\bENT-\d+\b", sanitized_text))

        unsupported_entities = mentioned_entities - valid_entity_ids
        if unsupported_entities:
            logger.warning(f"Response mentions ungrounded entity IDs: {unsupported_entities}")
            warnings.append(
                f"Model referenced entity IDs not found in retrieved context: {', '.join(unsupported_entities)}"
            )

        is_grounded = len(unsupported_entities) == 0
        return sanitized_text, is_grounded, warnings
