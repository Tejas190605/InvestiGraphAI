import re
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence
from app.models.findings import FindingSeverity, FindingType

# Non-neutral / accusatory / criminal culpability terms forbidden by safety specification
FORBIDDEN_ACCUSATORY_TERMS = [
    r"\bguilty\b",
    r"\bcriminal\b",
    r"\bfraud_confirmed\b",
    r"\bmalicious\b",
    r"\bthreat_actor\b",
    r"\bperpetrator\b",
    r"\bculprit\b",
]


class FindingValidator:
    """Validator ensuring findings adhere to safety, neutrality, and case provenance bounds."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def validate_finding_data(
        self,
        case_id: uuid.UUID,
        finding_type: str,
        severity: str,
        confidence: float,
        title: str,
        summary: str,
        recommended_review: str | None = None,
        sources: list[dict[str, Any]] | None = None,
    ) -> None:
        """Validate finding fields for controlled enum types, confidence range, neutrality, and valid source references."""
        # 1. Controlled Finding Type
        valid_types = {t.value for t in FindingType}
        if finding_type not in valid_types:
            raise ApplicationError(
                "INVALID_FINDING_TYPE",
                f"Finding type '{finding_type}' is not supported. Must be one of {sorted(valid_types)}.",
                400,
            )

        # 2. Controlled Severity
        valid_severities = {s.value for s in FindingSeverity}
        if severity not in valid_severities:
            raise ApplicationError(
                "INVALID_FINDING_SEVERITY",
                f"Finding severity '{severity}' is invalid. Must be one of {sorted(valid_severities)}.",
                400,
            )

        # 3. Confidence range [0.0, 1.0]
        if not isinstance(confidence, (int, float)) or confidence < 0.0 or confidence > 1.0:
            raise ApplicationError(
                "INVALID_FINDING_CONFIDENCE",
                f"Finding confidence score ({confidence}) must be a float between 0.0 and 1.0.",
                400,
            )

        # 4. Neutral Language & Non-Accusatory Terminology Check
        text_to_check = f"{title} {summary} {recommended_review or ''}"
        for pattern in FORBIDDEN_ACCUSATORY_TERMS:
            if re.search(pattern, text_to_check, re.IGNORECASE):
                matched_term = pattern.replace(r"\b", "")
                raise ApplicationError(
                    "ACCUSATORY_LANGUAGE_REJECTED",
                    f"Finding text contains non-neutral or accusatory terminology ('{matched_term}'). Findings must remain neutral analytical observations.",
                    400,
                )

        # 5. Case-Scoped Source Citation Validation (prevents cross-case citations & hallucinated references)
        if sources:
            for src in sources:
                src_type = src.get("source_type", "").upper()
                ref_id = str(src.get("reference_id", "")).strip()

                if not ref_id:
                    continue

                if src_type == "ENTITY":
                    self._validate_entity_reference(case_id, ref_id)
                elif src_type == "EVIDENCE":
                    self._validate_evidence_reference(case_id, ref_id)

    def _validate_entity_reference(self, case_id: uuid.UUID, ref_id: str) -> None:
        """Ensure entity reference exists within the current case boundaries."""
        stmt = select(CanonicalEntity).where(
            (CanonicalEntity.entity_id == ref_id) | (CanonicalEntity.id == self._parse_uuid(ref_id))
        )
        ent = self.db.scalars(stmt).first()
        if not ent:
            raise ApplicationError(
                "INVALID_SOURCE_CITATION",
                f"Referenced entity '{ref_id}' does not exist in the system.",
                400,
            )
        if ent.case_id != case_id:
            raise ApplicationError(
                "CROSS_CASE_CITATION_REJECTED",
                f"Referenced entity '{ref_id}' belongs to a different case ({ent.case_id}). Cross-case citations are forbidden.",
                403,
            )

    def _validate_evidence_reference(self, case_id: uuid.UUID, ref_id: str) -> None:
        """Ensure evidence reference exists within the current case boundaries."""
        stmt = select(Evidence).where(
            (Evidence.evidence_id == ref_id) | (Evidence.id == self._parse_uuid(ref_id))
        )
        evd = self.db.scalars(stmt).first()
        if not evd:
            raise ApplicationError(
                "INVALID_SOURCE_CITATION",
                f"Referenced evidence file '{ref_id}' does not exist in the system.",
                400,
            )
        if evd.case_id != case_id:
            raise ApplicationError(
                "CROSS_CASE_CITATION_REJECTED",
                f"Referenced evidence '{ref_id}' belongs to a different case ({evd.case_id}). Cross-case citations are forbidden.",
                403,
            )

    @staticmethod
    def _parse_uuid(val: str) -> uuid.UUID | None:
        try:
            return uuid.UUID(val)
        except ValueError:
            return None
