"""
Background processing infrastructure capability (Celery).

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).

Unlike the other infra capabilities' `__init__.py` (which re-export a
class), this re-exports the module-level `celery_app` singleton itself
— see `celery_app.py`'s own docstring for why Celery's app object can't
follow the class-plus-composition.py pattern the rest of this project
uses.
"""

from .celery_app import (
    INDEX_FACT_TASK_NAME,
    PROCESS_DOCUMENT_TASK_NAME,
    celery_app,
    ping,
)
from .celery_document_processing_queue import CeleryDocumentProcessingQueue
from .celery_fact_indexing_queue import CeleryFactIndexingQueue

# Batch 04/05: imported last, purely for their registration side effect
# — each `@celery_app.task(...)` decorator only takes effect once its
# module is actually imported somewhere. Genuinely has to come after
# `from .celery_app import ...` above (each task module does
# `from .celery_app import celery_app, <TASK_NAME>` itself, so
# `celery_app.py` must have already finished executing), but this is
# still a clean, ordinary top-level import — no `noqa` needed — because
# nothing in this file except imports precedes it. `celery_app.py`
# itself deliberately does NOT do this import (see that file's own
# comment): doing it there would put a task-module import below
# module-level code by construction, which is exactly the ordering this
# package's own `__init__.py` exists to hold instead.
from . import index_fact_task, process_document_task  # noqa: F401

__all__ = [
    "INDEX_FACT_TASK_NAME",
    "PROCESS_DOCUMENT_TASK_NAME",
    "CeleryDocumentProcessingQueue",
    "CeleryFactIndexingQueue",
    "celery_app",
    "ping",
]
