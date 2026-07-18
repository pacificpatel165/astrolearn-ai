# Run this script to verify that the infrastructure exception hierarchy is correct.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_exceptions
# -----------------------------------------------------------------------

from infrastructure.exceptions import (
    ConfigurationException,
    InfrastructureException,
    LoggingException,
    PersistenceException,
)


def verify() -> None:
    """Verify the infrastructure exception hierarchy."""

    assert issubclass(ConfigurationException, InfrastructureException)

    assert issubclass(LoggingException, InfrastructureException)

    assert issubclass(PersistenceException, InfrastructureException)

    print("Infrastructure exception hierarchy verified successfully.")


if __name__ == "__main__":
    verify()
