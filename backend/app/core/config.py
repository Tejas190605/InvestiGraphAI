from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_log_level: str = "INFO"
    app_service_name: str = "investigraph-api"
    database_url: str = Field(default="sqlite:///./data/investigraph.db", repr=False)
    neo4j_uri: str | None = None
    neo4j_username: str | None = None
    neo4j_password: str | None = Field(default=None, repr=False)
    neo4j_database: str = "neo4j"
    ollama_base_url: str | None = None
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: int = 30
    jwt_secret: str | None = Field(default=None, repr=False)
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    auth_cookie_name: str = "investigraph_refresh"
    auth_cookie_secure: bool = False
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    evidence_storage_path: str = "./data/storage/evidence"
    max_upload_size_mb: int = 50

    @property
    def allowed_cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
