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

    `put_object` (Batch 03, the upload use case) and `get_object`
    (Batch 04, `ProcessDocument` reading the raw file back for
    extraction) — the two operations that were actually needed, in the
    batch that needed them, same "add it when something asks for it"
    discipline `FactRepository`'s own docstring follows.
    `MinioObjectStorageClient` (infrastructure/object_storage/, Batch 00)
    already implemented both from the start; this port just didn't
    expose `get_object` until a real caller existed.
    """

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        """Store `data` under `key`.

        Raises:
            ObjectStorageException: If the underlying store is
                unreachable or the write fails for any reason.
        """
        ...

    def get_object(self, key: str) -> bytes:
        """Return the bytes stored under `key`.

        Raises:
            ObjectStorageException: If the underlying store is
                unreachable, the key doesn't exist, or the read fails
                for any reason.
        """
        ...

    def delete_object(self, key: str) -> None:
        """Delete the object stored under `key`.

        Batch 10b: the Admin document-delete action's cascade cleanup —
        added now that a real caller (`DeleteDocument`) exists, same
        "add it when something asks for it" discipline this port's own
        docstring already follows for `get_object`.

        Raises:
            ObjectStorageException: If the underlying store is
                unreachable or the delete fails for any reason. Not
                raised if `key` simply doesn't exist — S3-compatible
                deletes are idempotent by nature (MinIO returns success
                either way), so this port doesn't need special no-op
                handling of its own for that case.
        """
        ...
