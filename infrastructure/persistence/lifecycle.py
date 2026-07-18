from infrastructure.config import get_settings
from infrastructure.logging import get_logger

from .engine import initialize_engine, shutdown_engine
from .session import initialize_session_factory

logger = get_logger(__name__)


def initialize_persistence() -> None:
    settings = get_settings()

    initialize_engine(settings.persistence.database_url)
    initialize_session_factory()

    logger.info("Persistence initialized.")


def shutdown_persistence() -> None:
    shutdown_engine()
    logger.info("Persistence shutdown.")
