# Run this script to verify that the logging system is working correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_logging
# -----------------------------------------------------------------------

from infrastructure.logging import initialize_logging, get_logger

initialize_logging()

logger = get_logger(__name__)

logger.debug("Debug message")
logger.info("Application started")
logger.warning("Warning message")
logger.error("Error message")
logger.critical("Critical message")
