# Run this script to verify that MinIO object storage is reachable and
# the configured bucket exists (creating it if not).
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_object_storage
# -----------------------------------------------------------------------

from infrastructure.config import get_settings
from infrastructure.logging import initialize_logging
from infrastructure.object_storage import MinioObjectStorageClient


def verify() -> None:
    initialize_logging()

    settings = get_settings()

    client = MinioObjectStorageClient(
        endpoint=settings.object_storage.endpoint,
        access_key=settings.object_storage.access_key,
        secret_key=settings.object_storage.secret_key,
        bucket=settings.object_storage.bucket,
    )

    client.ensure_bucket_exists()

    print(f"Bucket '{settings.object_storage.bucket}' is ready.")


if __name__ == "__main__":
    verify()
