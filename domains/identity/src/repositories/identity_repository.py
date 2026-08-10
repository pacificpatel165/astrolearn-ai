"""Identity Repository Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.identity.src.aggregates.identity import Identity
from domains.identity.src.value_objects.email import Email
from domains.identity.src.value_objects.identity_id import IdentityId
from domains.identity.src.value_objects.identity_status import IdentityStatus


@runtime_checkable
class IdentityRepository(Protocol):
    """Port for persisting and retrieving Identity aggregates.

    This is the domain's declared persistence contract, not an
    implementation — it belongs in the domain layer (see
    ARCHITECTURE.md's package diagram) because its shape is expressed in
    business language (`find_by_email`), not storage language (SQL,
    tables, sessions). Concrete adapters — an in-memory fake for tests
    today, a SQLAlchemy-backed adapter later — satisfy this Protocol
    structurally, without inheriting from it. The domain depends on this
    interface; infrastructure code will depend on the domain to know what
    shape to implement (ADR-001).

    Five operations exist, deliberately: they're what the aggregate and
    today's use cases actually require (UC-001's email uniqueness check,
    UC-003's authentication lookup, basic persistence, Batch-25's "List
    Pending Identities," and — as of Batch-37 — DeleteIdentity, the first
    use case that needs to remove an aggregate outright rather than just
    change its state). This docstring used to say "still no `delete()`...
    added when a real use case needs it, not speculatively" — that day
    arrived once Batch-35's reject action made rejected signups
    permanently occupy their email address with no way back for the
    person who owned it. Still no free-text search — that's still
    speculative.
    """

    def save(self, identity: Identity) -> None:
        """Persist a new or modified Identity."""
        ...

    def find_by_id(self, identity_id: IdentityId) -> Identity | None:
        """Return the Identity with the given id, or None if not found."""
        ...

    def find_by_email(self, email: Email) -> Identity | None:
        """Return the Identity with the given email, or None if not found."""
        ...

    def find_by_status(self, status: IdentityStatus) -> list[Identity]:
        """Return every Identity currently in the given status.

        Batch-25: named around the general concept ("identities in a
        status"), not narrowly as `find_pending()`, since the same query
        shape will keep being useful (e.g. a future "list locked
        identities" admin view) — but still only added now because a
        real use case (ListPendingIdentities) needs it today, not
        speculatively ahead of one.
        """
        ...

    def delete(self, identity_id: IdentityId) -> None:
        """Permanently remove the Identity with the given id.

        Batch-37: deliberately takes an `IdentityId`, not an `Identity` —
        deletion doesn't need the aggregate's state, only its identity.
        The *decision* of whether deletion is currently allowed (only
        from PENDING_VERIFICATION or DEACTIVATED — see DeleteIdentity's
        own docstring for the full state-machine reasoning) is a business
        rule enforced by that use case, before this method is ever
        called; this port's job is only "remove the row," not "decide
        whether removing it is safe." A no-op if no Identity with this id
        exists — same idempotency stance `deactivate()`/`unlock()` take
        on the aggregate itself, rather than requiring the caller to
        check existence first.
        """
        ...
