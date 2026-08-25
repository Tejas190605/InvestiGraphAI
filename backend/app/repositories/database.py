from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings


class DatabaseSessionManager:
    """Lazily initializes PostgreSQL-compatible SQLAlchemy sessions."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None

    @property
    def configured(self) -> bool:
        return bool(self._settings.database_url)

    def engine(self) -> Engine | None:
        if not self.configured:
            return None
        if self._engine is None:
            options: dict[str, object] = {"pool_pre_ping": True}
            if self._settings.database_url.startswith("sqlite"):
                options.update({"connect_args": {"check_same_thread": False}, "poolclass": StaticPool})
            self._engine = create_engine(self._settings.database_url, **options)
        return self._engine

    def session(self) -> Generator[Session, None, None]:
        engine = self.engine()
        if engine is None:
            raise RuntimeError("Database is not configured.")
        if self._session_factory is None:
            self._session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()

    def check_connection(self) -> str:
        engine = self.engine()
        if engine is None:
            return "not_configured"
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return "unavailable"
        return "connected"
