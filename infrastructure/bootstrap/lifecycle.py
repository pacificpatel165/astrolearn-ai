from infrastructure.logging import initialize_logging, get_logger

from infrastructure.persistence import initialize_persistence, shutdown_persistence

_logger = get_logger(__name__)

_initialized = False


def initialize_application() -> None:
    """Initialize all infrastructure capabilities."""

    global _initialized

    if _initialized:
        return

    initialize_logging()

    initialize_persistence()

    _initialized = True

    _logger.info("Application initialized.")


def shutdown_application() -> None:
    """Shutdown all infrastructure capabilities."""

    global _initialized

    if not _initialized:
        return

    shutdown_persistence()

    _initialized = False

    _logger.info("Application shutdown.")
