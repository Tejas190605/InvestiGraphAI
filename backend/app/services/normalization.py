from uuid import UUID
from typing import Any

from app.models.evidence import EvidenceRecord, EvidenceType, SourceType
from app.services.validation import parse_utc_timestamp, validate_ip_address


class NormalizationEngine:
    @staticmethod
    def normalize_record(
        evidence_id: UUID,
        case_id: UUID,
        source_filename: str,
        source_type: SourceType,
        row_num: int,
        raw_dict: dict[str, Any],
    ) -> EvidenceRecord:
        ts = parse_utc_timestamp(raw_dict.get("timestamp") or raw_dict.get("date"))

        # Default values
        entity = "UNKNOWN"
        entity_type = EvidenceType.UNKNOWN.value
        target = "UNKNOWN"
        target_type = EvidenceType.UNKNOWN.value
        relationship = "ASSOCIATED_WITH"
        source_record_id = raw_dict.get("id") or raw_dict.get("transaction_id") or raw_dict.get("call_id")

        if source_type == SourceType.CDR:
            entity = str(raw_dict.get("caller") or raw_dict.get("source") or "UNKNOWN").strip()
            entity_type = EvidenceType.PHONE.value if ("phone" in entity.lower() or entity.startswith("+") or entity.isdigit()) else EvidenceType.PERSON.value

            target = str(raw_dict.get("receiver") or raw_dict.get("callee") or raw_dict.get("target") or "UNKNOWN").strip()
            target_type = EvidenceType.PHONE.value if ("phone" in target.lower() or target.startswith("+") or target.isdigit()) else EvidenceType.PERSON.value

            relationship = "CONNECTED_TO"

        elif source_type == SourceType.IP_LOG:
            entity = str(
                raw_dict.get("account_id") or raw_dict.get("user_id") or raw_dict.get("device_id") or "UNKNOWN"
            ).strip()
            entity_type = EvidenceType.SOCIAL_ACCOUNT.value if "acc" in entity.lower() else EvidenceType.DEVICE.value

            raw_ip = raw_dict.get("ip_address") or raw_dict.get("ip") or "UNKNOWN"
            target = validate_ip_address(raw_ip) or str(raw_ip).strip()
            target_type = EvidenceType.IP.value

            relationship = "LOGGED_FROM"

        elif source_type == SourceType.TRANSACTION:
            entity = str(
                raw_dict.get("source_wallet")
                or raw_dict.get("from_wallet")
                or raw_dict.get("sender")
                or raw_dict.get("source")
                or "UNKNOWN"
            ).strip()
            entity_type = EvidenceType.WALLET.value

            target = str(
                raw_dict.get("destination_wallet")
                or raw_dict.get("to_wallet")
                or raw_dict.get("receiver")
                or raw_dict.get("target")
                or "UNKNOWN"
            ).strip()
            target_type = EvidenceType.WALLET.value

            relationship = "TRANSFERRED_TO"

        elif source_type == SourceType.SOCIAL_MEDIA:
            entity = str(raw_dict.get("account_id") or raw_dict.get("username") or "UNKNOWN").strip()
            entity_type = EvidenceType.SOCIAL_ACCOUNT.value

            target = str(raw_dict.get("target_account") or raw_dict.get("target") or "UNKNOWN").strip()
            target_type = EvidenceType.SOCIAL_ACCOUNT.value

            relationship = str(raw_dict.get("interaction_type") or "INTERACTED_WITH").upper().replace(" ", "_")

        elif source_type == SourceType.DEVICE:
            entity = str(raw_dict.get("owner") or raw_dict.get("user_id") or "UNKNOWN").strip()
            entity_type = EvidenceType.PERSON.value

            target = str(raw_dict.get("device_id") or "UNKNOWN").strip()
            target_type = EvidenceType.DEVICE.value

            relationship = "OWNS"

        elif source_type == SourceType.LOCATION:
            entity = str(raw_dict.get("entity") or raw_dict.get("person_id") or raw_dict.get("device_id") or "UNKNOWN").strip()
            entity_type = EvidenceType.PERSON.value

            target = str(raw_dict.get("location") or raw_dict.get("cell_id") or raw_dict.get("coordinates") or "UNKNOWN").strip()
            target_type = EvidenceType.LOCATION.value

            relationship = "LOCATED_AT"

        else:
            entity = str(raw_dict.get("source") or raw_dict.get("entity") or "UNKNOWN").strip()
            target = str(raw_dict.get("target") or raw_dict.get("destination") or "UNKNOWN").strip()

        return EvidenceRecord(
            evidence_id=evidence_id,
            case_id=case_id,
            source=source_filename,
            source_type=source_type.value,
            timestamp=ts,
            entity=entity,
            entity_type=entity_type,
            target=target,
            target_type=target_type,
            relationship=relationship,
            confidence=1.0,
            metadata_json=raw_dict,
            source_row=row_num,
            source_record_id=str(source_record_id) if source_record_id is not None else None,
        )
