"""Integration tests for the Celery app singleton (Batch 00, ADR-013).

Same non-hermetic, skip-if-unreachable pattern
tests/infrastructure/persistence/test_sqlalchemy_quiz_attempt_repository.py
already established — the Redis broker has to actually be up for this
to mean anything.

Deliberately does NOT call `ping.delay()` and wait on the result — this
batch has no `worker` service (see docker-compose.yml's own comment on
why), so there is nothing to consume a queued task yet. That's Batch
04's scope, once ProcessDocument gives the worker a real job to run.
This only proves the broker connection itself works, same scope
`scripts.verify_celery` already covers.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from kombu.exceptions import OperationalError

from infrastructure.background import celery_app, ping


@pytest.fixture(scope="module")
def broker_connection() -> Iterator[None]:
    try:
        with celery_app.connection() as connection:
            connection.ensure_connection(max_retries=1)
    except OperationalError:
        pytest.skip(
            "Redis is not reachable at the CACHE__* settings configured "
            "in .env — skipping Celery broker integration tests."
        )

    yield


def test_broker_connection_is_reachable(broker_connection: None) -> None:
    with celery_app.connection() as connection:
        connection.ensure_connection(max_retries=1)


def test_ping_task_is_registered(broker_connection: None) -> None:
    # Confirms `celery_app.task(...)` actually registered `ping` under
    # its declared name — the thing `celery -A ...worker` will look
    # up once a worker exists (Batch 04).
    assert ping.name == "astrolearn.ping"
    assert celery_app.tasks[ping.name] is not None
