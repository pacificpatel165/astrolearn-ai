# Run this script to verify that Qdrant is reachable.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_vector_store
# -----------------------------------------------------------------------

from infrastructure.config import get_settings
from infrastructure.logging import initialize_logging
from infrastructure.vector_store import QdrantVectorStoreClient


def verify() -> None:
    initialize_logging()

    settings = get_settings()

    client = QdrantVectorStoreClient(
        host=settings.vector_store.host,
        port=settings.vector_store.port,
        collection_name=settings.vector_store.collection_name,
        vector_size=settings.vector_store.vector_size,
    )

    collections = client.list_collections()

    print(f"Qdrant is reachable. Existing collections: {collections}")


if __name__ == "__main__":
    verify()
