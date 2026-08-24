from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse

from infrastructure.exceptions import VectorStoreException


class QdrantVectorStoreClient:
    """
    Batch 00 (ADR-013): thin wrapper over the `qdrant-client` SDK.

    `list_collections` is the only method this batch needs — it's what
    proves the connection actually works (this batch's whole scope),
    nothing more. Collection creation, upsert, and search belong to
    Batch 05 (AI Intelligence integration), once there's a real
    embedding to store and a real query to run against it — adding them
    now would be unused surface area with no test coverage behind it.
    """

    def __init__(self, host: str, port: int) -> None:
        self._client = QdrantClient(host=host, port=port)

    def list_collections(self) -> list[str]:
        try:
            response = self._client.get_collections()
            return [collection.name for collection in response.collections]
        except UnexpectedResponse as exc:
            raise VectorStoreException(
                f"Failed to list Qdrant collections: {exc}"
            ) from exc
