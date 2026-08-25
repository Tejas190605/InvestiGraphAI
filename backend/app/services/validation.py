from datetime import datetime, timezone
import hashlib
import ipaddress
from typing import Any

from app.models.evidence import EvidenceType, SourceType


def parse_utc_timestamp(val: Any) -> datetime | None:
    if not val:
        return None
    val_str = str(val).strip()
    if not val_str:
        return None

    # Try ISO format
    try:
        dt = datetime.fromisoformat(val_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass

    # Try common formats
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%d-%m-%Y %H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            dt = datetime.strptime(val_str, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    return None


def validate_ip_address(ip_str: Any) -> str | None:
    if not ip_str:
        return None
    cleaned = str(ip_str).strip()
    try:
        obj = ipaddress.ip_address(cleaned)
        return str(obj)
    except ValueError:
        return None


def detect_source_and_evidence_type(
    sample_record: dict[str, Any]
) -> tuple[SourceType, EvidenceType]:
    keys = {k.lower().strip() for k in sample_record.keys()}

    if {"caller", "receiver"}.issubset(keys) or {"caller", "callee"}.issubset(keys):
        return SourceType.CDR, EvidenceType.PHONE

    if {"ip_address", "account_id"}.issubset(keys) or {"ip", "user_id"}.issubset(keys) or "ip_address" in keys:
        return SourceType.IP_LOG, EvidenceType.IP

    if (
        {"source_wallet", "destination_wallet"}.issubset(keys)
        or {"sender", "receiver", "amount"}.issubset(keys)
        or {"from_wallet", "to_wallet"}.issubset(keys)
    ):
        return SourceType.TRANSACTION, EvidenceType.TRANSACTION

    if {"platform", "interaction_type"}.issubset(keys) or {"social_account", "target_account"}.issubset(keys):
        return SourceType.SOCIAL_MEDIA, EvidenceType.SOCIAL_ACCOUNT

    if "device_id" in keys:
        return SourceType.DEVICE, EvidenceType.DEVICE

    if {"cell_id", "location"}.intersection(keys) or {"latitude", "longitude"}.issubset(keys):
        return SourceType.LOCATION, EvidenceType.LOCATION

    return SourceType.GENERIC, EvidenceType.UNKNOWN


class ValidationResult:
    def __init__(self) -> None:
        self.total_records: int = 0
        self.valid_records: int = 0
        self.invalid_records: int = 0
        self.duplicate_records: int = 0
        self.errors: list[dict[str, Any]] = []
        self.valid_data: list[tuple[int, dict[str, Any]]] = []

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "duplicate_records": self.duplicate_records,
            "errors": self.errors[:50],  # Return top 50 errors
        }


class ValidationEngine:
    @staticmethod
    def validate_records(
        parsed_records: list[tuple[int, dict[str, Any]]],
        source_type: SourceType,
    ) -> ValidationResult:
        result = ValidationResult()
        result.total_records = len(parsed_records)

        fingerprints: set[str] = set()

        for row_num, record in parsed_records:
            errors_for_row: list[str] = []

            # Specific source type validation rules
            if source_type == SourceType.CDR:
                caller = record.get("caller") or record.get("source")
                receiver = record.get("receiver") or record.get("target") or record.get("callee")
                ts_val = record.get("timestamp") or record.get("date")

                if not caller:
                    errors_for_row.append("Missing required field 'caller'")
                if not receiver:
                    errors_for_row.append("Missing required field 'receiver'")

                ts = parse_utc_timestamp(ts_val)
                if ts_val and not ts:
                    errors_for_row.append(f"Invalid timestamp format '{ts_val}'")

            elif source_type == SourceType.IP_LOG:
                ip_val = record.get("ip_address") or record.get("ip")
                ts_val = record.get("timestamp") or record.get("date")

                if not ip_val:
                    errors_for_row.append("Missing required field 'ip_address'")
                else:
                    valid_ip = validate_ip_address(ip_val)
                    if not valid_ip:
                        errors_for_row.append(f"Invalid IP address format '{ip_val}'")

                ts = parse_utc_timestamp(ts_val)
                if ts_val and not ts:
                    errors_for_row.append(f"Invalid timestamp format '{ts_val}'")

            elif source_type == SourceType.TRANSACTION:
                source_wallet = (
                    record.get("source_wallet")
                    or record.get("from_wallet")
                    or record.get("sender")
                    or record.get("source")
                )
                dest_wallet = (
                    record.get("destination_wallet")
                    or record.get("to_wallet")
                    or record.get("receiver")
                    or record.get("target")
                )
                amount_val = record.get("amount")
                ts_val = record.get("timestamp") or record.get("date")

                if not source_wallet:
                    errors_for_row.append("Missing required field 'source_wallet'")
                if not dest_wallet:
                    errors_for_row.append("Missing required field 'destination_wallet'")

                if amount_val is not None:
                    try:
                        amt = float(amount_val)
                        if amt < 0:
                            errors_for_row.append("Transaction amount cannot be negative")
                    except (ValueError, TypeError):
                        errors_for_row.append(f"Invalid non-numeric transaction amount '{amount_val}'")

                ts = parse_utc_timestamp(ts_val)
                if ts_val and not ts:
                    errors_for_row.append(f"Invalid timestamp format '{ts_val}'")

            if errors_for_row:
                result.invalid_records += 1
                result.errors.append({"row": row_num, "errors": errors_for_row})
                continue

            # Check duplicate row fingerprint
            fp_str = f"{source_type.value}:" + "|".join(f"{k}={v}" for k, v in sorted(record.items()))
            fp_hash = hashlib.sha256(fp_str.encode("utf-8")).hexdigest()

            if fp_hash in fingerprints:
                result.duplicate_records += 1
            else:
                fingerprints.add(fp_hash)
                result.valid_records += 1
                result.valid_data.append((row_num, record))

        return result
