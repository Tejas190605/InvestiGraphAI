from urllib.error import URLError
from urllib.request import urlopen

from app.core.config import Settings


class OllamaClient:
    """Optional, read-only service probe; it does not invoke or control an LLM."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = (settings.ollama_base_url or "").rstrip("/")

    @property
    def configured(self) -> bool:
        return bool(self._base_url)

    def check_connection(self) -> str:
        if not self.configured:
            return "not_configured"
        try:
            with urlopen(f"{self._base_url}/api/tags", timeout=1) as response:  # noqa: S310
                if 200 <= response.status < 300:
                    return "connected"
        except (OSError, URLError, TimeoutError):
            pass
        return "unavailable"
