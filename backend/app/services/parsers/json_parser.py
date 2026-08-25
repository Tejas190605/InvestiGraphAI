import json
from typing import Any

from app.core.errors import ApplicationError


def parse_json_bytes(content_bytes: bytes) -> list[tuple[int, dict[str, Any]]]:
    if not content_bytes or not content_bytes.strip():
        raise ApplicationError("EMPTY_FILE", "JSON file content is empty.", 400)

    try:
        data = json.loads(content_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ApplicationError(
            "MALFORMED_JSON", f"Failed to parse JSON file structure: {str(e)}", 400
        )

    records_list: list[Any] = []
    if isinstance(data, list):
        records_list = data
    elif isinstance(data, dict):
        if "records" in data and isinstance(data["records"], list):
            records_list = data["records"]
        elif "items" in data and isinstance(data["items"], list):
            records_list = data["items"]
        elif "data" in data and isinstance(data["data"], list):
            records_list = data["data"]
        else:
            raise ApplicationError(
                "UNSUPPORTED_JSON_STRUCTURE",
                "JSON payload must be an array of objects or an object with a 'records', 'items', or 'data' array.",
                400,
            )
    else:
        raise ApplicationError(
            "UNSUPPORTED_JSON_STRUCTURE",
            "Root JSON element must be an array or record container object.",
            400,
        )

    if not records_list:
        raise ApplicationError("EMPTY_FILE", "JSON payload contains no records.", 400)

    results: list[tuple[int, dict[str, Any]]] = []
    for idx, item in enumerate(records_list, start=1):
        if not isinstance(item, dict):
            continue

        clean_dict: dict[str, Any] = {}
        for k, v in item.items():
            if isinstance(k, str):
                key = k.strip().lower()
                clean_dict[key] = v

        results.append((idx, clean_dict))

    if not results:
        raise ApplicationError("EMPTY_FILE", "JSON array contains no valid dictionary objects.", 400)

    return results
