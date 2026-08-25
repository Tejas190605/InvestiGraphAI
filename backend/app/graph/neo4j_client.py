import logging
from typing import Any
from neo4j import Driver, GraphDatabase, Session as Neo4jDriverSession

from app.core.config import Settings

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Lazy Neo4j connection & session abstraction for InvestiGraph AI graph engine."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._driver: Driver | None = None

    @property
    def configured(self) -> bool:
        return bool(self._settings.neo4j_uri and self._settings.neo4j_username and self._settings.neo4j_password)

    def get_driver(self) -> Driver | None:
        if not self.configured:
            return None
        if self._driver is None:
            try:
                self._driver = GraphDatabase.driver(
                    self._settings.neo4j_uri,
                    auth=(self._settings.neo4j_username, self._settings.neo4j_password),
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Neo4j driver: {e}")
                return None
        return self._driver

    def check_connection(self) -> str:
        if not self.configured:
            return "not_configured"
        try:
            driver = self.get_driver()
            if driver is None:
                return "unavailable"
            driver.verify_connectivity()
        except Exception:
            return "unavailable"
        return "connected"

    def get_session(self, database: str | None = None) -> Neo4jDriverSession | None:
        driver = self.get_driver()
        if driver is None:
            return None
        target_db = database or self._settings.neo4j_database
        try:
            driver.verify_connectivity()
            return driver.session(database=target_db)
        except Exception as e:
            logger.warning(f"Failed to open Neo4j session: {e}")
            return None

    def close(self) -> None:
        if self._driver is not None:
            try:
                self._driver.close()
            except Exception:
                pass
            self._driver = None
