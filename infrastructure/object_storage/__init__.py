"""
Object storage infrastructure capability.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .minio_object_storage_client import MinioObjectStorageClient

__all__ = [
    "MinioObjectStorageClient",
]
