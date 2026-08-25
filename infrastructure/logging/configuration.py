import logging

from infrastructure.config import get_settings

from .formatters import create_formatter


def initialize_logging() -> None:
    """Initialize the application logging."""

    settings = get_settings()

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.logging.level)

    # Avoid duplicate handlers
    if root_logger.handlers:
        root_logger.handlers.clear()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(create_formatter())

    root_logger.addHandler(console_handler)
