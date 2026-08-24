"""ProcessDocument Celery task — thin wrapper, per ADR-003.

Contains no business logic — every real decision (extraction,
chunking, status transitions) lives in
`apps.knowledge.use_cases.ProcessDocument`, which this task only calls.
Swapping the execution mechanism (a different queue, a cron job, a
direct function call in a script) would mean rewriting this file, not
`ProcessDocument` itself — exactly the property ADR-002/003 name as the
reason background workers execute jobs, not business logic.
"""

from __future__ import annotations

import logging

from domains.knowledge.src.value_objects.document_id import DocumentId
from infrastructure.persistence import get_session

from .celery_app import PROCESS_DOCUMENT_TASK_NAME, celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name=PROCESS_DOCUMENT_TASK_NAME)
def process_document_task(document_id: str) -> None:
    """Process one Document: extract, chunk, transition its status.

    Opens and closes its own Session — a Celery task has no per-request
    lifecycle the way `apps/api/dependencies.get_db_session` rides on,
    so this task owns that boundary itself, same reasoning
    `get_db_session`'s own docstring gives for why persistence's
    transaction boundary lives inside the repository, not here; this
    function's only job is the Session's lifetime.

    Deliberately does not re-raise past logging — `ProcessDocument`
    itself already leaves the Document in a terminal state (READY or
    FAILED) for every failure mode it anticipates (see that use case's
    own docstring for the one exception: a genuinely unexpected bug,
    which *does* propagate and *should* surface as a visible Celery
    task failure, not be swallowed here).
    """
    from apps.knowledge.composition import build_process_document
    from apps.knowledge.use_cases import ProcessDocumentRequest

    session = get_session()

    try:
        use_case = build_process_document(session)
        result = use_case.execute(
            ProcessDocumentRequest(document_id=DocumentId.from_string(document_id))
        )
        logger.info(
            "Processed document %s: status=%s chunks=%d",
            document_id,
            result.document.status,
            len(result.chunks),
        )
    finally:
        session.close()
