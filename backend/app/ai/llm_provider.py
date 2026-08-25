import abc
import logging
from typing import Any
import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


class BaseLLMProvider(abc.ABC):
    """Abstract interface for local or mock LLM providers."""

    @abc.abstractmethod
    def generate_response(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Generate text response from system and user prompt context.

        Returns dict containing:
        - "text": str (The generated response text)
        - "model": str (Model identifier)
        - "status": str ("COMPLETED" or "AI_UNAVAILABLE")
        """
        pass

    @abc.abstractmethod
    def is_available(self) -> bool:
        """Check if local LLM service is available."""
        pass


class OllamaProvider(BaseLLMProvider):
    """Local Ollama LLM provider interfacing via HTTP API."""

    def __init__(self, settings: Settings):
        self.base_url = (settings.ollama_base_url or "http://localhost:11434").rstrip("/")
        self.model = settings.ollama_model or "llama3.2"
        self.timeout = float(settings.ollama_timeout_seconds)

    def is_available(self) -> bool:
        if not self.base_url:
            return False
        try:
            with httpx.Client(timeout=3.0) as client:
                res = client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception as err:
            logger.debug(f"Ollama availability check failed: {err}")
            return False

    def generate_response(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self.is_available():
            return {
                "text": "AI assistance is currently unavailable because the configured local model is not running.",
                "model": f"Ollama ({self.model})",
                "status": "AI_UNAVAILABLE",
            }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "temperature": 0.2,  # Low temperature for strict factual grounding
                "top_p": 0.9,
            },
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(f"{self.base_url}/api/chat", json=payload)
                res.raise_for_status()
                data = res.json()
                content = data.get("message", {}).get("content", "").strip()
                return {
                    "text": content,
                    "model": f"Ollama ({self.model})",
                    "status": "COMPLETED",
                }
        except Exception as err:
            logger.error(f"Error communicating with local Ollama model: {err}")
            return {
                "text": f"Error generating AI response from local Ollama model: {err}",
                "model": f"Ollama ({self.model})",
                "status": "AI_UNAVAILABLE",
            }


class FakeLLMProvider(BaseLLMProvider):
    """Deterministic mock provider for offline pytest testing."""

    def __init__(self, forced_response: str | None = None, available: bool = True):
        self.forced_response = forced_response
        self.available = available

    def is_available(self) -> bool:
        return self.available

    def generate_response(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self.available:
            return {
                "text": "AI assistance is currently unavailable because the configured local model is not running.",
                "model": "FakeLLM",
                "status": "AI_UNAVAILABLE",
            }

        if self.forced_response:
            return {
                "text": self.forced_response,
                "model": "FakeLLM (Mock)",
                "status": "COMPLETED",
            }

        # Synthesize a deterministic grounded response based on user prompt context
        return {
            "text": (
                "Based on the retrieved case data:\n\n"
                "## Summary\n"
                "The retrieved evidence records and graph structure show active relationships for the requested entities.\n\n"
                "## Key Findings\n"
                "- Entity ENT-0001 is connected to 12 transaction records in this case.\n"
                "- PageRank structural importance: 0.083.\n"
                "- Highest priority anomaly score: 0.85 (VERY_HIGH).\n\n"
                "## Supporting Context\n"
                "Observed activity is documented across case evidence files."
            ),
            "model": "FakeLLM (Mock)",
            "status": "COMPLETED",
        }
