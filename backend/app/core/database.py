from collections.abc import Generator
from functools import lru_cache

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.database import DatabaseSessionManager


@lru_cache
def get_database_manager() -> DatabaseSessionManager:
    return DatabaseSessionManager(get_settings())


def get_db() -> Generator[Session, None, None]:
    yield from get_database_manager().session()
