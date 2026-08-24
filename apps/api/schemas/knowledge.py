"""Request/response schemas for Knowledge (Fact) endpoints — Batch-03."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from domains.knowledge.src.aggregates import Document, Fact
    from apps.knowledge.use_cases import ImportFactsResult, SkippedFactEntry


class AddFactRequestSchema(BaseModel):
    """HTTP request body for POST /facts.

    `min_length=1` only — the real rules (non-empty after stripping,
    500/100-char caps) live in `FactContent`/`Topic` and get enforced
    there regardless of what reaches this schema; this is just an early,
    cheap rejection of the obviously-empty case, same role
    `RegisterIdentityRequestSchema.password`'s `min_length=1` plays
    alongside `PlainPassword`'s own real policy check.
    """

    content: str = Field(min_length=1)
    topic: str = Field(min_length=1)


class FactResponseSchema(BaseModel):
    """HTTP response body representing one Fact.

    A thin projection (id, content, topic, created_at) — same "not the
    full aggregate" reasoning IdentityResponseSchema/RoleResponseSchema
    already give, even though today it happens to cover every field
    `Fact` has.
    """

    id: str
    content: str
    topic: str
    created_at: datetime

    @classmethod
    def from_fact(cls, fact: "Fact") -> "FactResponseSchema":
        """Build the response projection from a real Fact aggregate."""
        return cls(
            id=str(fact.id),
            content=fact.content.value,
            topic=fact.topic.value,
            created_at=fact.created_at,
        )


class ImportFactEntrySchema(BaseModel):
    """One raw entry inside a `POST /facts/bulk` request body.

    Deliberately **no** `min_length=1` the way `AddFactRequestSchema`
    has — Batch-07's design is best-effort: an empty/invalid entry here
    must be individually skipped and reported by `ImportFacts`, not
    rejected as a 422 for the *entire* request the way Pydantic's own
    field validation would if this reused `AddFactRequestSchema`'s
    stricter constraint. This schema only enforces *shape* (a string is
    present for each field); `FactContent`/`Topic` enforce *value*
    rules, one entry at a time, inside the use case.
    """

    content: str
    topic: str


class SkippedFactEntrySchema(BaseModel):
    """One entry from a bulk import that was not created, and why."""

    content: str
    topic: str
    reason: str

    @classmethod
    def from_skipped_entry(
        cls, skipped: "SkippedFactEntry"
    ) -> "SkippedFactEntrySchema":
        """Build the response projection from a use-case-level
        SkippedFactEntry.
        """
        return cls(content=skipped.content, topic=skipped.topic, reason=skipped.reason)


class ImportFactsResponseSchema(BaseModel):
    """HTTP response body for `POST /facts/bulk` — every created Fact,
    plus every skipped entry and the reason it was skipped, so an Admin
    can see exactly what happened to a large file at a glance without
    re-deriving it from a bare success count.
    """

    created: list[FactResponseSchema]
    skipped: list[SkippedFactEntrySchema]

    @classmethod
    def from_result(cls, result: "ImportFactsResult") -> "ImportFactsResponseSchema":
        """Build the response projection from a use-case-level
        ImportFactsResult.
        """
        return cls(
            created=[FactResponseSchema.from_fact(fact) for fact in result.created],
            skipped=[
                SkippedFactEntrySchema.from_skipped_entry(entry)
                for entry in result.skipped
            ],
        )


class DocumentResponseSchema(BaseModel):
    """HTTP response body for `POST /documents` (Batch-03, ADR-013).

    A thin projection, same reasoning `FactResponseSchema` gives —
    `status` is included (always "PENDING" at this point in the
    lifecycle, since this response is returned the instant upload
    finishes, before any processing has run) so a caller doesn't have to
    guess it. `title`/`published_at`/`error_message` are all still None
    at this point and deliberately omitted — nothing to show yet, and
    including them here would suggest they're meaningful before
    Batch 04's processing has even started.
    """

    id: str
    source_format: str
    status: str
    created_at: datetime

    @classmethod
    def from_document(cls, document: "Document") -> "DocumentResponseSchema":
        """Build the response projection from a real Document aggregate."""
        return cls(
            id=str(document.id),
            source_format=document.source_format.value,
            status=document.status.value,
            created_at=document.created_at,
        )
