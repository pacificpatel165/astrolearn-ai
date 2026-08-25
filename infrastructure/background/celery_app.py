from celery import Celery
from celery.signals import worker_process_init

from infrastructure.config import get_settings

# Batch 00 (ADR-013): unlike every other infra adapter in this project
# (MinioObjectStorageClient, QdrantVectorStoreClient, the persistence
# engine/session factory), this one is a module-level singleton built
# eagerly at import time, not a class instantiated by composition.py
# with settings passed in explicitly. That's a deliberate exception, not
# a drift from the project's own convention: Celery's own CLI
# (`celery -A infrastructure.background.celery_app worker`, used from
# Batch 04 onward once there's a real task to run) needs a plain,
# importable `app` object to discover — there's no composition root in
# the loop when the `celery` command itself does the importing.
#
# `get_settings()` is safe to call here at import time the same way
# apps/api/main.py already calls it before building the FastAPI app —
# it just reads `.env` (via ApplicationSettings) and validates, no
# network I/O, so nothing here forces a real Redis connection just by
# importing this module.
#
# Broker and result backend both point at the same Redis instance
# `CacheSettings` already configures, just different logical Redis
# databases (`CelerySettings.broker_db`/`result_backend_db`) — see that
# class's own docstring for why. Building the two URLs is this module's
# job specifically because it's the one place both `CacheSettings` and
# `CelerySettings` are needed together; neither settings class owns the
# other.
_settings = get_settings()

_broker_url = (
    f"redis://{_settings.cache.host}:{_settings.cache.port}/"
    f"{_settings.celery.broker_db}"
)
_result_backend_url = (
    f"redis://{_settings.cache.host}:{_settings.cache.port}/"
    f"{_settings.celery.result_backend_db}"
)

celery_app = Celery(
    "astrolearn",
    broker=_broker_url,
    backend=_result_backend_url,
)

# Batch 03: reserved here, not defined as a task yet — Batch 03's
# CeleryDocumentProcessingQueue (celery_document_processing_queue.py)
# enqueues under this exact name via `celery_app.send_task`, before any
# `@celery_app.task(name=PROCESS_DOCUMENT_TASK_NAME)` function exists to
# receive it. That's safe: `send_task` only needs the name as a string,
# not a registered handler, and no worker is running yet anyway
# (docker-compose.yml has no `worker` service until Batch 04) — the
# message just waits in Redis. Batch 04's real ProcessDocument task
# wrapper must register itself under this exact string, or messages
# already enqueued (and any queued during the gap between batches) would
# never be picked up.
PROCESS_DOCUMENT_TASK_NAME = "astrolearn.process_document"

# Batch 05: same reserve-before-the-task-exists pattern as
# PROCESS_DOCUMENT_TASK_NAME above — CeleryFactIndexingQueue.enqueue()
# sends under this exact name before index_fact_task.py's real task
# registers itself under it (imported at the bottom of this module,
# same reasoning).
INDEX_FACT_TASK_NAME = "astrolearn.index_fact"


@celery_app.task(name="astrolearn.ping")
def ping() -> str:
    """
    Batch 00's own proof task — deliberately trivial (no domain logic,
    per ADR-003: workers execute jobs, not business logic). Confirms a
    worker can actually pick up and run a task end to end, distinct from
    `scripts.verify_celery`'s broker-connection-only check (which needs
    no running worker at all). Real tasks start at Batch 04's
    ProcessDocument wrapper.
    """
    return "pong"


@worker_process_init.connect
def _initialize_worker_process(**kwargs: object) -> None:
    """Batch 04: a Celery worker process never goes through
    `apps/api/main.py`'s FastAPI startup — nothing else calls
    `initialize_logging()`/`initialize_persistence()` for it. This fires
    once per worker process (not per task), the Celery-native
    equivalent of FastAPI's own startup event, so
    `infrastructure.persistence.get_session()` and real logging are
    both ready before the first task runs.
    """
    from infrastructure.logging import initialize_logging
    from infrastructure.persistence import initialize_persistence

    initialize_logging()
    initialize_persistence()


# Batch 04/05: task modules are deliberately NOT imported here, even
# though they need to be imported *somewhere* for their
# `@celery_app.task(...)` decorators to actually register with
# `celery_app` above. Each task module does
# `from .celery_app import celery_app, <TASK_NAME>` — importing them
# from this file would need to happen below `celery_app`/the TASK_NAME
# constants (an `E402` violation with no clean fix, since Python
# genuinely requires that ordering here). `infrastructure/background/
# __init__.py` — this package's own public-API entry point (ADR-007) —
# imports this module first, then the task modules, as its last import;
# by then `celery_app.py` has already finished executing top to bottom,
# so the task modules' own `from .celery_app import ...` resolves
# against the fully-loaded module in `sys.modules`, no partial-init
# risk. See that file's own comment for the registration import itself.
