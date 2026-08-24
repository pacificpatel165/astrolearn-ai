# Run this script to verify that Celery's broker (Redis) is reachable.
# Deliberately does NOT require a running worker — `ensure_connection()`
# only proves the broker itself accepts a connection, which is this
# batch's whole scope (see docker-compose.yml's comment on why there's
# no `worker` service yet: nothing exists for one to consume until
# Batch 04's ProcessDocument task).
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_celery
# -----------------------------------------------------------------------

from infrastructure.background import celery_app
from infrastructure.logging import initialize_logging


def verify() -> None:
    initialize_logging()

    with celery_app.connection() as connection:
        connection.ensure_connection(max_retries=3)

    print(f"Celery broker reachable at {celery_app.conf.broker_url}.")


if __name__ == "__main__":
    verify()
