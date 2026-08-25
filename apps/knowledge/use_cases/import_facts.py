"""ImportFacts Use Case — apps/knowledge's Application layer.

Batch-07: bulk-loading Facts from an admin-supplied list, instead of one
at a time through AddFact. A separate use case, not a loop calling
AddFact per entry — bulk-specific behavior (per-entry error reporting,
duplicate detection) belongs here, not bolted onto the use case built
for a single Fact. See docs/development/MASTER_PROGRESS.md's Batch-07
design entry for the full discussion (best-effort vs. all-or-nothing,
exact vs. semantic dedupe) that led to this shape.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.exceptions import InvalidFactContentError, InvalidTopicError
from domains.knowledge.src.ports import FactIndexingQueue
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import FactContent, Topic

SkipReason = Literal["invalid_content", "invalid_topic", "duplicate"]


@dataclass(frozen=True, slots=True)
class FactImportEntry:
    """One raw {content, topic} pair from the uploaded file — not yet
    validated, same "raw strings in, value objects only once validated"
    shape `AddFactRequest` already uses.
    """

    content: str
    topic: str


@dataclass(frozen=True, slots=True)
class SkippedFactEntry:
    """One entry that was not imported, and why.

    Carries the raw strings as submitted, not `FactContent`/`Topic` —
    an invalid entry never becomes a valid value object, so there's
    nothing else to report it with; the Admin needs to see exactly what
    was skipped and why.
    """

    content: str
    topic: str
    reason: SkipReason


@dataclass(frozen=True, slots=True)
class ImportFactsRequest:
    """Input for the Import Facts use case."""

    entries: list[FactImportEntry]


@dataclass(frozen=True, slots=True)
class ImportFactsResult:
    """Output for the Import Facts use case.

    No `events` field carrying each created Fact's `FactAdded` event the
    way `AddFactResult` does for a single Fact — nothing downstream
    consumes per-Fact events for a bulk import today, and threading a
    list of event-lists through would be speculative until something
    actually needs it.
    """

    created: list[Fact]
    skipped: list[SkippedFactEntry]


class ImportFacts:
    """Orchestrates a best-effort bulk Fact import.

    Best-effort (Prashant, 2026-08-12): one invalid or duplicate entry
    in a large file skips just that entry, not the whole import — chosen
    over all-or-nothing so one typo in a 50-Fact file doesn't block the
    other 49.

    Batch-05: enqueues indexing per created Fact, same as `AddFact` —
    one `enqueue` call per Fact, not a single bulk call, since
    `FactIndexingQueue`'s contract is one-Fact-at-a-time (same reasoning
    `EmbeddingClient.embed` stayed singular rather than gaining an
    `embed_many`).
    """

    def __init__(
        self, *, repository: FactRepository, indexing_queue: FactIndexingQueue
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._repository = repository
        self._indexing_queue = indexing_queue

    def execute(self, request: ImportFactsRequest) -> ImportFactsResult:
        """Import every valid, non-duplicate entry; skip and report the
        rest.

        Existing Facts are loaded once, up front, into an in-memory set
        of normalized content strings — one query for the whole import,
        not one per entry — and grown as each new entry is accepted, so
        duplicates *within* the same uploaded file are also caught, not
        just duplicates of Facts that already existed beforehand.
        """
        seen_content = {
            self._normalize(fact.content.value) for fact in self._repository.find_all()
        }

        created: list[Fact] = []
        skipped: list[SkippedFactEntry] = []

        for entry in request.entries:
            try:
                content = FactContent.from_string(entry.content)
            except InvalidFactContentError:
                skipped.append(
                    SkippedFactEntry(
                        content=entry.content,
                        topic=entry.topic,
                        reason="invalid_content",
                    )
                )
                continue

            try:
                topic = Topic.from_string(entry.topic)
            except InvalidTopicError:
                skipped.append(
                    SkippedFactEntry(
                        content=entry.content,
                        topic=entry.topic,
                        reason="invalid_topic",
                    )
                )
                continue

            normalized = self._normalize(content.value)

            if normalized in seen_content:
                skipped.append(
                    SkippedFactEntry(
                        content=entry.content,
                        topic=entry.topic,
                        reason="duplicate",
                    )
                )
                continue

            fact = Fact.create(content=content, topic=topic)
            self._repository.save(fact)
            self._indexing_queue.enqueue(fact.id)

            created.append(fact)
            seen_content.add(normalized)

        return ImportFactsResult(created=created, skipped=skipped)

    @staticmethod
    def _normalize(value: str) -> str:
        """Case-insensitive + trimmed comparison key (Prashant,
        2026-08-12) — enough to catch copy-paste noise (a trailing
        space, a capitalized first letter) without doing real
        fuzzy/semantic matching. `FactContent.from_string` already
        strips during validation, so `.lower()` is the only extra step
        needed here.
        """
        return value.strip().lower()
