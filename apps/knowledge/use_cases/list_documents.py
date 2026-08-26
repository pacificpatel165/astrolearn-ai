"""ListDocuments Use Case — apps/knowledge's Application layer.

Batch 10: the Admin document-upload GUI's own list — mirrors
`ListFacts` exactly (a plain pass-through to
`DocumentRepository.find_all()`, no request object, no domain service).
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.knowledge.src.aggregates import Document
from domains.knowledge.src.repositories import DocumentRepository


@dataclass(frozen=True, slots=True)
class ListDocumentsResult:
    """Output for the List Documents use case.

    No `events` field — a query, nothing happened, nothing worth
    recording, same reasoning `ListFactsResult` gives.
    """

    documents: list[Document]


class ListDocuments:
    """Orchestrates List Documents — start to finish.

    No request object, no domain service, no `save()` — a plain
    pass-through to the repository, same minimal shape as `ListFacts`.
    """

    def __init__(self, *, repository: DocumentRepository) -> None:
        """Initialize with the port this use case depends on."""
        self._repository = repository

    def execute(self) -> ListDocumentsResult:
        """Return every Document, oldest first."""

        documents = self._repository.find_all()

        return ListDocumentsResult(documents=documents)
