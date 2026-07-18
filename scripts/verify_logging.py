# Run this script to verify that the logging system is working correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_logging
# -----------------------------------------------------------------------

from infrastructure.logging import get_logger, initialize_logging


def verify() -> None:
    initialize_logging()

    logger = get_logger(__name__)

    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    logger.critical("Critical message")


if __name__ == "__main__":
    verify()
