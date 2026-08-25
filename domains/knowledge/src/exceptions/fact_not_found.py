"""FactNotFoundError."""

from __future__ import annotations

from .knowledge_exceptions import KnowledgeDomainError


class FactNotFoundError(KnowledgeDomainError):
    """Raised when IndexFact (Batch 05) is given a fact_id that doesn't
    resolve to a real Fact row.

    Same reasoning `DocumentNotFoundError` gives for its own existence:
    not reachable through today's HTTP surface, but a real failure mode
    for the async indexing task if it's ever handed a stale id (e.g. a
    message left over from a Fact deleted between enqueue and
    processing — no delete operation exists yet, but the check costs
    nothing to have ready).
    """
