"""Object Storage Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class ObjectStorage(Protocol):
    """Port for storing a Document's raw uploaded file.

    Named `ports/`, not `repositories/` — same reasoning
    `domains/ai_intelligence/src/ports/llm_client.py` gives for its own
    `LLMClient` port: MinIO persists nothing this app models as domain
    state (a Document's *fact of existing* lives in Postgres via
    `DocumentRepository`; this port only stores the accompanying blob),
    so "repository" would be the wrong word for it.

    One method, deliberately minimal for Batch 03 — `put_object` is all
    the upload use case needs. `get_object` (reading the raw file back
    for extraction) belongs to whichever batch's use case actually needs
    it (Batch 04's `ProcessDocument`), same "add it when something asks
    for it" discipline `FactRepository`'s own docstring follows.
    `MinioObjectStorageClient` (infrastructure/object_storage/, Batch 00)
    already implements `get_object` too — it just isn't part of *this*
    port's contract yet.
    """

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        """Store `data` under `key`.

        Raises:
            ObjectStorageException: If the underlying store is
                unreachable or the write fails for any reason.
        """
        ...
