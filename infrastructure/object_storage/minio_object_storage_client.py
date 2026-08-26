import io

from minio import Minio
from minio.error import S3Error

from infrastructure.exceptions import ObjectStorageException


class MinioObjectStorageClient:
    """
    Batch 00 (ADR-013): thin wrapper over the `minio` SDK.

    Scope grew as real callers asked for it — `ensure_bucket_exists`,
    `put_object`, `get_object` from Batch 00/03/04, `delete_object` from
    Batch 10b (the Admin document-delete action's cascade cleanup). No
    `list` yet — same "add it when something asks for it" discipline
    docker-compose.yml's own comments already apply to healthchecks/worker.

    `secure=False` is the constructor default, not hardcoded past it —
    local dev's MinIO container is plain HTTP (see docker-compose.yml's
    `minio` service, no TLS termination in front of it). A future hosted
    deployment would pass `secure=True` explicitly, not rely on a flipped
    default here.
    """

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False,
    ) -> None:
        self._bucket = bucket
        self._client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

    def ensure_bucket_exists(self) -> None:
        try:
            if not self._client.bucket_exists(self._bucket):
                self._client.make_bucket(self._bucket)
        except S3Error as exc:
            raise ObjectStorageException(
                f"Failed to ensure bucket '{self._bucket}' exists: {exc}"
            ) from exc

    def put_object(self, key: str, data: bytes, content_type: str) -> None:
        try:
            self._client.put_object(
                self._bucket,
                key,
                io.BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
        except S3Error as exc:
            raise ObjectStorageException(
                f"Failed to put object '{key}' in bucket '{self._bucket}': {exc}"
            ) from exc

    def get_object(self, key: str) -> bytes:
        response = None
        try:
            response = self._client.get_object(self._bucket, key)
            return response.read()
        except S3Error as exc:
            raise ObjectStorageException(
                f"Failed to get object '{key}' from bucket '{self._bucket}': {exc}"
            ) from exc
        finally:
            if response is not None:
                response.close()
                response.release_conn()

    def delete_object(self, key: str) -> None:
        try:
            self._client.remove_object(self._bucket, key)
        except S3Error as exc:
            raise ObjectStorageException(
                f"Failed to delete object '{key}' from bucket '{self._bucket}': {exc}"
            ) from exc
