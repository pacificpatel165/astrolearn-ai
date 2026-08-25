"""IndexFact Celery task — thin wrapper, per ADR-003.

Contains no business logic — every real decision (embedding, indexing)
lives in `apps.ai_intelligence.use_cases.IndexFact`, which this task
only calls. Same shape as `process_document_task.py`, for the same
reason.
"""

from __future__ import annotations

import logging

from domains.knowledge.src.value_objects.fact_id import FactId
from infrastructure.persistence import get_session

from .celery_app import INDEX_FACT_TASK_NAME, celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name=INDEX_FACT_TASK_NAME)
def index_fact_task(fact_id: str) -> None:
    """Embed and index one Fact.

    Opens and closes its own Session, same reasoning
    `process_document_task`'s own docstring gives. Deliberately does
    not re-raise past logging on the expected failure path — but
    `IndexFact` has no terminal state to leave a Fact in the way
    `Document.status` does for `ProcessDocument` (`Fact` never carries
    an indexing status), so a `FactNotFoundError` or any indexing
    failure here surfaces only as this task's own Celery-level failure
    log, not as anything visible on the Fact itself. Acceptable for
    this batch's scope (Batch 05's own design discussion) — a real
    retry/dead-letter strategy is future work if silent indexing gaps
    ever become a reported problem.
    """
    from apps.ai_intelligence.composition import build_index_fact
    from apps.ai_intelligence.use_cases import IndexFactRequest

    session = get_session()

    try:
        use_case = build_index_fact(session)
        result = use_case.execute(IndexFactRequest(fact_id=FactId.from_string(fact_id)))
        logger.info("Indexed fact %s", result.fact_id)
    finally:
        session.close()
