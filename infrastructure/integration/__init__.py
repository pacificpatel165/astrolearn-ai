"""
Integration infrastructure capability.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .nasa_apod_client import NasaApodClient
from .stub_apod_client import StubApodClient

__all__ = [
    "NasaApodClient",
    "StubApodClient",
]
