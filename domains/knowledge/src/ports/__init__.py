"""
Knowledge Domain Ports.

Outbound dependencies the domain declares but does not implement
(ADR-001), that aren't persistence — see `object_storage.py`'s own
docstring for why these live here, not in `repositories/`.
"""

from .document_extractor import DocumentExtractor, ExtractedDocument
from .document_processing_queue import DocumentProcessingQueue
from .fact_indexing_queue import FactIndexingQueue
from .object_storage import ObjectStorage

__all__ = [
    "DocumentExtractor",
    "DocumentProcessingQueue",
    "ExtractedDocument",
    "FactIndexingQueue",
    "ObjectStorage",
]
