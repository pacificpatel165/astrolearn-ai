"""Knowledge (Fact) HTTP endpoints — Batch-03.

Access decided explicitly at batch start (Prashant): POST is Admin-only
(adding a Fact is curation, same authorization story as Role
management), GET is open to any authenticated identity (Facts are
learning content — Student/Parent/Teacher/Admin should all be able to
read them). Neither endpoint is fully public — no endpoint in this
project is unauthenticated except register/authenticate/health.

Batch-04 adds topic-aware querying: `GET /facts?topic=` (optional query
param on the existing endpoint, not a separate route — same resource,
same access rule, just filtered) and `GET /topics` (the distinct list a
topic picker/filter UI needs, same access rule as `GET /facts`).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from apps.knowledge.composition import (
    build_add_fact,
    build_delete_document,
    build_import_facts,
    build_list_documents,
    build_list_facts,
    build_list_facts_by_topic,
    build_list_topics,
    build_upload_document,
)
from apps.knowledge.use_cases import (
    AddFactRequest,
    DeleteDocumentRequest,
    FactImportEntry,
    ImportFactsRequest,
    ListFactsByTopicRequest,
    UploadDocumentRequest,
)

from ..dependencies import get_current_identity, get_db_session, require_admin
from ..schemas.knowledge import (
    AddFactRequestSchema,
    DocumentResponseSchema,
    FactResponseSchema,
    ImportFactEntrySchema,
    ImportFactsResponseSchema,
)

router = APIRouter(tags=["facts"])

# Batch-03: a generous but bounded cap, same "domain-level safety net,
# not a precise business rule" reasoning ChunkContent.MAX_LENGTH gives —
# this exists to reject an obviously-wrong request (someone uploading a
# multi-gigabyte file) before it reaches MinIO, not to model a real
# constraint from ADR-013 itself.
_MAX_UPLOAD_SIZE_BYTES = 20 * 1024 * 1024


@router.post(
    "/facts",
    response_model=FactResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def add_fact(
    request: AddFactRequestSchema,
    session: Session = Depends(get_db_session),
) -> FactResponseSchema:
    """Add a new Fact to the knowledge base. Admin-only."""
    use_case = build_add_fact(session)

    result = use_case.execute(
        AddFactRequest(content=request.content, topic=request.topic)
    )

    return FactResponseSchema.from_fact(result.fact)


@router.post(
    "/facts/bulk",
    response_model=ImportFactsResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def import_facts(
    request: list[ImportFactEntrySchema],
    session: Session = Depends(get_db_session),
) -> ImportFactsResponseSchema:
    """Bulk-import Facts from a JSON array of `{content, topic}` entries.
    Admin-only, same access rule as `POST /facts`.

    Batch-07: best-effort, not all-or-nothing — an invalid or duplicate
    entry is skipped and reported individually; the rest of the file
    still gets imported. 200, not 201: this isn't creating *the*
    resource at this URI the way `POST /facts` does, it's a processing
    operation that returns a summary report, so there's no single
    `Location` header that would make sense.
    """
    use_case = build_import_facts(session)

    entries = [
        FactImportEntry(content=item.content, topic=item.topic) for item in request
    ]

    result = use_case.execute(ImportFactsRequest(entries=entries))

    return ImportFactsResponseSchema.from_result(result)


@router.post(
    "/documents",
    response_model=DocumentResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_admin)],
)
async def upload_document(
    file: UploadFile = File(...),
    session: Session = Depends(get_db_session),
) -> DocumentResponseSchema:
    """Upload a Document (text/PDF/HTML). Admin-only, same access rule
    as `POST /facts`.

    202, not 201 (ADR-013 Decision point 4) — the resource this response
    names isn't ready yet; `status` in the response body is always
    "PENDING" at this point. Processing (extraction, chunking) happens
    asynchronously via Celery, starting Batch 04.
    """
    if file.filename is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded file must have a filename.",
        )

    content = await file.read()

    if len(content) > _MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds the {_MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)}MB upload limit.",
        )

    use_case = build_upload_document(session)

    result = use_case.execute(
        UploadDocumentRequest(filename=file.filename, content=content)
    )

    return DocumentResponseSchema.from_document(result.document)


@router.get(
    "/documents",
    response_model=list[DocumentResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def list_documents(
    session: Session = Depends(get_db_session),
) -> list[DocumentResponseSchema]:
    """List every uploaded Document. Admin-only — confirmed via
    AskUserQuestion (Batch 10): unlike `GET /facts`, this is pipeline
    monitoring/curation data (raw uploads and their processing status),
    not learner-facing content, so it doesn't get `GET /facts`'s
    any-authenticated access rule.
    """
    use_case = build_list_documents(session)

    result = use_case.execute()

    return [DocumentResponseSchema.from_document(doc) for doc in result.documents]


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_document(
    document_id: UUID,
    session: Session = Depends(get_db_session),
) -> None:
    """Permanently delete a Document — its Chunks, their Qdrant
    vectors, and its raw MinIO file, then the Document row itself
    (Batch 10b). Admin-only, same access rule as `POST`/`GET
    /documents`.

    No response body on success — 204, matching the use case's own
    `None` return; there's no aggregate left to project once this
    succeeds. Allowed from any Document status, including PROCESSING —
    confirmed via AskUserQuestion: the PENDING documents that prompted
    this batch suggest processing sometimes never starts at all, so a
    status guard would only complicate the common case for a rare one.

    `DocumentNotFoundError` (404) is translated to an HTTP response by
    the app-wide handler in errors.py.
    """
    use_case = build_delete_document(session)

    use_case.execute(DeleteDocumentRequest(document_id=str(document_id)))


@router.get(
    "/facts",
    response_model=list[FactResponseSchema],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_identity)],
)
def list_facts(
    topic: str | None = Query(
        default=None,
        description="Filter to Facts tagged with this Topic. Omit for every Fact.",
    ),
    session: Session = Depends(get_db_session),
) -> list[FactResponseSchema]:
    """List Facts. Any authenticated identity.

    Batch-04: `?topic=` filters via `ListFactsByTopic`; omitted, this
    falls back to `ListFacts`' unfiltered "everything" — one route, two
    use cases underneath, chosen by whether the query param is present,
    not one use case with a query string smuggled through it.
    """
    if topic is not None:
        by_topic_use_case = build_list_facts_by_topic(session)
        by_topic_result = by_topic_use_case.execute(
            ListFactsByTopicRequest(topic=topic)
        )
        return [FactResponseSchema.from_fact(fact) for fact in by_topic_result.facts]

    use_case = build_list_facts(session)
    result = use_case.execute()

    return [FactResponseSchema.from_fact(fact) for fact in result.facts]


@router.get(
    "/topics",
    response_model=list[str],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_identity)],
)
def list_topics(
    session: Session = Depends(get_db_session),
) -> list[str]:
    """List every distinct Topic currently in use. Any authenticated
    identity — same access rule as `GET /facts`, since this exists to
    feed a topic picker/filter UI for that same endpoint.
    """
    use_case = build_list_topics(session)

    result = use_case.execute()

    return [topic.value for topic in result.topics]
