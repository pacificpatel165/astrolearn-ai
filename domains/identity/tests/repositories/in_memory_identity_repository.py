"""In-memory fake implementing IdentityRepository, for tests only.

Not a production adapter — this exists to prove the IdentityRepository
port's contract is coherent and usable, and to let future application-layer
tests run without needing a real database. A SQLAlchemy-backed adapter,
when it's built, will live under infrastructure/ instead and satisfy the
same Protocol.
"""

from __future__ import annotations

from domains.identity.src.aggregates.identity import Identity
from domains.identity.src.value_objects.email import Email
from domains.identity.src.value_objects.identity_id import IdentityId
from domains.identity.src.value_objects.identity_status import IdentityStatus


class InMemoryIdentityRepository:
    """Dictionary-backed stand-in for the IdentityRepository port."""

    def __init__(self) -> None:
        self._identities: dict[IdentityId, Identity] = {}

    def save(self, identity: Identity) -> None:
        """Persist a new or modified Identity."""
        self._identities[identity.id] = identity

    def find_by_id(self, identity_id: IdentityId) -> Identity | None:
        """Return the Identity with the given id, or None if not found."""
        return self._identities.get(identity_id)

    def find_by_email(self, email: Email) -> Identity | None:
        """Return the Identity with the given email, or None if not found."""
        for identity in self._identities.values():
            if identity.email == email:
                return identity

        return None

    def find_by_status(self, status: IdentityStatus) -> list[Identity]:
        """Return every Identity currently in the given status, oldest
        `created_at` first — matching the real ordering
        SqlAlchemyIdentityRepository applies via `ORDER BY created_at ASC`.
        """
        matches = [
            identity
            for identity in self._identities.values()
            if identity.status == status
        ]
        return sorted(matches, key=lambda identity: identity.created_at)

    def find_all(self) -> list[Identity]:
        """Return every Identity, oldest `created_at` first — same
        ordering convention `find_by_status` uses, matching the real
        `ORDER BY created_at ASC` SqlAlchemyIdentityRepository applies.
        """
        return sorted(
            self._identities.values(), key=lambda identity: identity.created_at
        )

    def delete(self, identity_id: IdentityId) -> None:
        """Permanently remove the Identity with the given id, if present."""
        self._identities.pop(identity_id, None)
