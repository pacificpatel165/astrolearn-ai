"""In-memory fake implementing ObjectStorage, for tests only.

Not a production adapter — same purpose `FakeLLMClient`
(domains/ai_intelligence/tests/fakes/) serves: proves the port's
contract is usable, and lets apps/knowledge's use-case tests run
without a real MinIO (no network, deterministic).
"""

from __future__ import annotations

from infrastructure.exceptions import ObjectStorageException


class FakeObjectStorage:
    """Dictionary-backed stand-in for the ObjectStorage port.

    Records every `put_object` call (`objects`, keyed by the object
    key) so a test can assert on what was actually stored, not just
    that the call didn't raise.

    `get_object` (Batch 04) reads back from that same `objects` dict —
    a test can pre-seed it directly (see `test_process_document.py`'s
    `object_storage` fixture) to simulate a file that was already
    uploaded, or leave a key absent to exercise the "not found" path.

    `delete_object` (Batch 10b) removes from that same dict and records
    every key it was asked to delete (`deleted_keys`), same "record
    what was actually sent" pattern `FakeVectorStore.deleted_source_ids`
    uses — idempotent, matching the real MinIO adapter's own docstring
    (deleting an absent key is not an error).
    """

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.content_types: dict[str, str] = {}
        self.deleted_keys: list[str] = []

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data
        self.content_types[key] = content_type

    def get_object(self, key: str) -> bytes:
        if key not in self.objects:
            raise ObjectStorageException(f"No object found for key '{key}'.")

        return self.objects[key]

    def delete_object(self, key: str) -> None:
        self.objects.pop(key, None)
        self.content_types.pop(key, None)
        self.deleted_keys.append(key)
