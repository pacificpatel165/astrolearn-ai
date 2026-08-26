from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import (
    Distance,
    PointIdsList,
    PointStruct,
    VectorParams,
)

from domains.ai_intelligence.src.ports.vector_store import SearchResult, SourceType
from infrastructure.exceptions import VectorStoreException


class QdrantVectorStoreClient:
    """
    Batch 00 (ADR-013): thin wrapper over the `qdrant-client` SDK.

    `list_collections` proved the connection works (Batch 00's whole
    scope). `ensure_collection`/`upsert` (Batch 05) are the real
    indexing operations, once there's a real embedding to store — the
    real `VectorStore` port adapter (`domains/ai_intelligence/src/ports/
    vector_store.py`), satisfied structurally, same as every other
    adapter in this codebase.

    One collection for both Chunks and Facts (ADR-011 point 4) — the
    `source_type` tag on each point's payload is what distinguishes
    them, not separate collections.
    """

    def __init__(
        self, host: str, port: int, collection_name: str, vector_size: int
    ) -> None:
        self._client = QdrantClient(host=host, port=port)
        self._collection_name = collection_name
        self._vector_size = vector_size

    def list_collections(self) -> list[str]:
        try:
            response = self._client.get_collections()
            return [collection.name for collection in response.collections]
        except UnexpectedResponse as exc:
            raise VectorStoreException(
                f"Failed to list Qdrant collections: {exc}"
            ) from exc

    def ensure_collection(self) -> None:
        """Create the configured collection if it doesn't already exist.

        Idempotent, same "check first" shape `initialize_engine()`
        already uses — cheap enough to call before every indexing
        operation rather than requiring a separate bootstrap step.
        Cosine distance, the standard choice for sentence-transformers
        embeddings (its models are trained/evaluated against cosine
        similarity specifically, not Euclidean distance).
        """
        try:
            if self._client.collection_exists(self._collection_name):
                return

            self._client.create_collection(
                collection_name=self._collection_name,
                vectors_config=VectorParams(
                    size=self._vector_size, distance=Distance.COSINE
                ),
            )
        except UnexpectedResponse as exc:
            raise VectorStoreException(
                f"Failed to ensure Qdrant collection '{self._collection_name}' "
                f"exists: {exc}"
            ) from exc

    def upsert(
        self,
        *,
        source_type: SourceType,
        source_id: str,
        topic: str | None,
        vector: list[float],
    ) -> None:
        """Index one embedded Chunk or Fact.

        `source_id` (a UUID string) is used directly as the Qdrant
        point id — Qdrant accepts UUID strings natively, so no separate
        id-mapping is needed.
        """
        try:
            self._client.upsert(
                collection_name=self._collection_name,
                points=[
                    PointStruct(
                        id=source_id,
                        vector=vector,
                        payload={
                            "source_type": source_type,
                            "source_id": source_id,
                            "topic": topic,
                        },
                    )
                ],
            )
        except UnexpectedResponse as exc:
            raise VectorStoreException(
                f"Failed to upsert {source_type} '{source_id}' into Qdrant: {exc}"
            ) from exc

    def search(self, *, vector: list[float], limit: int = 1) -> list[SearchResult]:
        """Return the `limit` closest indexed points to `vector`.

        Uses `query_points`, the non-deprecated replacement for the
        older `search()` method on `qdrant-client>=1.10` (this project's
        pinned floor, pyproject.toml) — same real-not-hypothetical
        discipline every other adapter here follows: build against the
        API this project actually depends on, not a deprecated one that
        happens to still work today. Returns `[]`, not an error, if the
        collection doesn't exist yet (nothing indexed) — Qdrant raises
        `UnexpectedResponse` for a missing collection on search, which
        this treats as "no matches" rather than a real failure, since a
        fresh environment with nothing indexed yet is an expected state,
        not an infrastructure problem.
        """
        try:
            if not self._client.collection_exists(self._collection_name):
                return []

            response = self._client.query_points(
                collection_name=self._collection_name,
                query=vector,
                limit=limit,
            )
        except UnexpectedResponse as exc:
            raise VectorStoreException(f"Failed to search Qdrant: {exc}") from exc

        results = []
        for point in response.points:
            # `payload` is `dict[str, Any] | None` on qdrant-client's own
            # `ScoredPoint` — `None` only for a point indexed with no
            # payload at all, which `upsert()` above never produces (it
            # always sets all three keys). A point missing its payload
            # is data this collection didn't put there itself; skipped
            # rather than crashing the whole search on one bad row.
            if point.payload is None:
                continue

            results.append(
                SearchResult(
                    source_type=point.payload["source_type"],
                    source_id=point.payload["source_id"],
                    topic=point.payload["topic"],
                    score=point.score,
                )
            )

        return results

    def delete(self, *, source_ids: list[str]) -> None:
        """Remove the indexed points for the given `source_id`s —
        `upsert()` used the `source_id` directly as the Qdrant point id
        (see its own docstring), so this deletes by id, no filter query
        needed. Returns early, not an error, if `source_ids` is empty
        or the collection doesn't exist yet — same "nothing to do isn't
        a failure" stance `search()` already takes for a missing
        collection.
        """
        if not source_ids:
            return

        try:
            if not self._client.collection_exists(self._collection_name):
                return

            # `PointIdsList.points` is typed `list[int | str | UUID]`, and
            # `list` is invariant (mypy), so `source_ids: list[str]` isn't
            # assignable as-is even though every element fits. A fresh,
            # explicitly-annotated list (not a `cast`) is what actually
            # satisfies the checker here.
            point_ids: list[int | str | UUID] = list(source_ids)
            self._client.delete(
                collection_name=self._collection_name,
                points_selector=PointIdsList(points=point_ids),
            )
        except UnexpectedResponse as exc:
            raise VectorStoreException(
                f"Failed to delete {len(source_ids)} point(s) from Qdrant: {exc}"
            ) from exc
