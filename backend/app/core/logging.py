import json
import logging
import sys
from datetime import UTC, datetime

from app.core.request_id import get_request_id


class JsonFormatter(logging.Formatter):
    """Emit a bounded, secret-safe set of structured application log fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": getattr(record, "service", "investigraph-api"),
            "request_id": get_request_id(),
            "operation": getattr(record, "operation", record.getMessage()),
            "duration_ms": getattr(record, "duration_ms", None),
            "status": getattr(record, "status", None),
        }
        return json.dumps({key: value for key, value in payload.items() if value is not None})


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
