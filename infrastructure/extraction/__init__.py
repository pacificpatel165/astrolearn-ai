"""
Extraction infrastructure capability.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .multi_format_document_extractor import MultiFormatDocumentExtractor

__all__ = [
    "MultiFormatDocumentExtractor",
]
