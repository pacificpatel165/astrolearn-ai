from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import Distance, PointStruct, VectorParams

from domains.ai_intelligence.src.ports.vector_store import SourceType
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
