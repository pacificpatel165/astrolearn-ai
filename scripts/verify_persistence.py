# Run this script to verify that the persistence system is working correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_persistence
# -----------------------------------------------------------------------

from infrastructure.logging import initialize_logging
from infrastructure.persistence import (
    get_session,
    initialize_persistence,
    shutdown_persistence,
)


def verify() -> None:
    initialize_logging()
    initialize_persistence()

    session = get_session()

    print(type(session))

    session.close()

    shutdown_persistence()


if __name__ == "__main__":
    verify()
