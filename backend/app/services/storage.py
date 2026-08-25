import hashlib
import os
from pathlib import Path
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.errors import ApplicationError


class StorageService:
    def __init__(self, base_path: str | None = None) -> None:
        settings = get_settings()
        self._base_path = Path(base_path or settings.evidence_storage_path).resolve()
        self._max_bytes = settings.max_upload_size_mb * 1024 * 1024
        self._ensure_storage_directory()

    def _ensure_storage_directory(self) -> None:
        self._base_path.mkdir(parents=True, exist_ok=True)

    def save_file(
        self, case_id: UUID, file_bytes: bytes, original_filename: str
    ) -> tuple[str, str, int]:
        file_size = len(file_bytes)
        if file_size == 0:
            raise ApplicationError("EMPTY_FILE", "Uploaded evidence file is empty.", 400)

        if file_size > self._max_bytes:
            max_mb = self._max_bytes // (1024 * 1024)
            raise ApplicationError(
                "FILE_TOO_LARGE",
                f"File size ({file_size / (1024*1024):.2f} MB) exceeds maximum allowed size of {max_mb} MB.",
                400,
            )

        # Sanitize extension
        ext = Path(original_filename).suffix.lower()
        if ext not in {".csv", ".json"}:
            raise ApplicationError(
                "UNSUPPORTED_FILE_TYPE",
                "Only CSV and JSON evidence files are supported.",
                400,
            )

        # Compute SHA-256 hash
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # Safe directory and filename allocation
        case_dir = self._base_path / str(case_id)
        case_dir.mkdir(parents=True, exist_ok=True)

        file_uuid = uuid4().hex
        safe_filename = f"{file_uuid}{ext}"
        storage_path = case_dir / safe_filename

        # Prevent path traversal
        if not storage_path.resolve().is_relative_to(self._base_path):
            raise ApplicationError("INVALID_PATH", "Invalid target storage path.", 400)

        with open(storage_path, "wb") as f:
            f.write(file_bytes)

        relative_storage_path = str(storage_path.relative_to(self._base_path))
        return relative_storage_path, file_hash, file_size

    def read_file(self, relative_storage_path: str) -> bytes:
        full_path = (self._base_path / relative_storage_path).resolve()
        if not full_path.is_relative_to(self._base_path):
            raise ApplicationError("INVALID_PATH", "Invalid storage path access.", 400)

        if not full_path.exists():
            raise ApplicationError("FILE_NOT_FOUND", "Evidence file storage artifact not found.", 404)

        with open(full_path, "rb") as f:
            return f.read()

    def delete_file(self, relative_storage_path: str) -> None:
        full_path = (self._base_path / relative_storage_path).resolve()
        if full_path.is_relative_to(self._base_path) and full_path.exists():
            try:
                os.remove(full_path)
            except OSError:
                pass
