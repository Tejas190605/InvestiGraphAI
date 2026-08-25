import csv
import io
from typing import Any

from app.core.errors import ApplicationError


def parse_csv_bytes(content_bytes: bytes) -> list[tuple[int, dict[str, Any]]]:
    if not content_bytes or not content_bytes.strip():
        raise ApplicationError("EMPTY_FILE", "CSV file content is empty.", 400)

    # Detect encoding
    decoded_text: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            decoded_text = content_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded_text is None:
        raise ApplicationError("DECODING_ERROR", "Failed to decode CSV text file.", 400)

    reader = csv.DictReader(io.StringIO(decoded_text))
    if not reader.fieldnames:
        raise ApplicationError("INVALID_SCHEMA", "CSV file header line is missing or invalid.", 400)

    # Clean header fieldnames
    clean_fieldnames = [f.strip().lower() if f else "" for f in reader.fieldnames]

    records: list[tuple[int, dict[str, Any]]] = []
    row_num = 1  # 1-indexed (row 0 is header)

    for raw_row in reader:
        row_num += 1
        if not raw_row or not any(v.strip() for v in raw_row.values() if isinstance(v, str)):
            continue

        clean_row: dict[str, Any] = {}
        for k, v in raw_row.items():
            if k is not None:
                key = k.strip().lower()
                val = v.strip() if isinstance(v, str) else v
                clean_row[key] = val

        records.append((row_num, clean_row))

    if not records:
        raise ApplicationError("EMPTY_FILE", "CSV file contains header only with no data rows.", 400)

    return records
