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

from .celery_app import PROCESS_DOCUMENT_TASK_NAME, celery_app, ping
from .celery_document_processing_queue import CeleryDocumentProcessingQueue

__all__ = [
    "celery_app",
    "ping",
    "PROCESS_DOCUMENT_TASK_NAME",
    "CeleryDocumentProcessingQueue",
]
