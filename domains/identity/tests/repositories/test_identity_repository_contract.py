"""Contract tests for the IdentityRepository port.

These tests exercise InMemoryIdentityRepository, but they're written
against the *port's* contract, not the fake's implementation details. When
a real adapter (e.g. SQLAlchemy-backed) is built later, this same test
file's assertions — not its fixtures — are what that adapter should also
satisfy.
"""

from __future__ import annotations

from datetime import timedelta

from domains.identity.src.aggregates import Identity
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import Email, IdentityId, IdentityStatus

from .in_memory_identity_repository import InMemoryIdentityRepository


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_identity_repository_protocol(
        self,
    ) -> None:
        """InMemoryIdentityRepository structurally satisfies the port.

        No inheritance was declared anywhere — this isinstance check only
        succeeds because Protocol matching is structural, which is the
        whole point of choosing Protocol over an ABC for this port.
        """

        repository = InMemoryIdentityRepository()

        assert isinstance(repository, IdentityRepository)


class TestSaveAndFindById:
    def test_save_then_find_by_id_returns_the_identity(self, identity) -> None:
        repository = InMemoryIdentityRepository()

        repository.save(identity)

        assert repository.find_by_id(identity.id) == identity

    def test_find_by_id_returns_none_when_not_saved(self, identity) -> None:
        repository = InMemoryIdentityRepository()

        assert repository.find_by_id(identity.id) is None

    def test_save_again_overwrites_the_previous_version(self, identity) -> None:
        """save() is an upsert: saving a modified Identity replaces the prior state."""

        repository = InMemoryIdentityRepository()
        repository.save(identity)

        identity.activate()
        repository.save(identity)

        found = repository.find_by_id(identity.id)
        assert found is not None
        assert found.is_active


class TestFindByEmail:
    def test_find_by_email_returns_the_identity(self, identity, email) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)

        assert repository.find_by_email(email) == identity

    def test_find_by_email_returns_none_when_not_saved(self, identity) -> None:
        repository = InMemoryIdentityRepository()

        assert repository.find_by_email(identity.email) is None

    def test_find_by_email_returns_none_for_a_different_email(self, identity) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)

        other_email = Email.from_string("someone-else@example.com")

        assert repository.find_by_email(other_email) is None


class TestFindByStatus:
    def test_find_by_status_returns_only_matching_identities(self, identity) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)  # PENDING_VERIFICATION by default

        pending = repository.find_by_status(IdentityStatus.PENDING_VERIFICATION)
        active = repository.find_by_status(IdentityStatus.ACTIVE)

        assert pending == [identity]
        assert active == []

    def test_find_by_status_returns_empty_list_when_nothing_matches(self) -> None:
        repository = InMemoryIdentityRepository()

        assert repository.find_by_status(IdentityStatus.PENDING_VERIFICATION) == []

    def test_find_by_status_orders_oldest_created_at_first(self, identity) -> None:
        repository = InMemoryIdentityRepository()

        newer = identity
        older = Identity(
            id=IdentityId.new(),
            email=Email.from_string("older@example.com"),
            actor_type=newer.actor_type,
            password_hash=newer.password_hash,
            status=newer.status,
            roles=set(newer.roles),
            lock_metadata=None,
            created_at=newer.created_at - timedelta(days=1),
            updated_at=None,
            last_login_at=None,
            version=1,
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_by_status(IdentityStatus.PENDING_VERIFICATION)

        assert [found.id for found in results] == [older.id, newer.id]


class TestFindAll:
    """Batch-38c."""

    def test_find_all_returns_every_identity_regardless_of_status(
        self, identity
    ) -> None:
        repository = InMemoryIdentityRepository()
        pending = identity  # PENDING_VERIFICATION by default
        active = Identity(
            id=IdentityId.new(),
            email=Email.from_string("active.one@example.com"),
            actor_type=pending.actor_type,
            password_hash=pending.password_hash,
            status=IdentityStatus.ACTIVE,
            roles=set(pending.roles),
            lock_metadata=None,
            created_at=pending.created_at,
            updated_at=None,
            last_login_at=None,
            version=1,
        )
        repository.save(pending)
        repository.save(active)

        found = repository.find_all()

        assert {result.id for result in found} == {pending.id, active.id}

    def test_find_all_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryIdentityRepository()

        assert repository.find_all() == []

    def test_find_all_orders_oldest_created_at_first(self, identity) -> None:
        repository = InMemoryIdentityRepository()

        newer = identity
        older = Identity(
            id=IdentityId.new(),
            email=Email.from_string("older.overall@example.com"),
            actor_type=newer.actor_type,
            password_hash=newer.password_hash,
            status=newer.status,
            roles=set(newer.roles),
            lock_metadata=None,
            created_at=newer.created_at - timedelta(days=1),
            updated_at=None,
            last_login_at=None,
            version=1,
        )

        repository.save(newer)
        repository.save(older)

        results = repository.find_all()

        assert [found.id for found in results] == [older.id, newer.id]


class TestDelete:
    """Batch-37."""

    def test_delete_removes_the_identity(self, identity) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)

        repository.delete(identity.id)

        assert repository.find_by_id(identity.id) is None

    def test_delete_frees_the_email_for_reuse(self, identity, email) -> None:
        """The whole point of Batch-37: a rejected identity's email
        stops being permanently unavailable once its row is gone."""
        repository = InMemoryIdentityRepository()
        repository.save(identity)
        repository.delete(identity.id)

        assert repository.find_by_email(email) is None

    def test_delete_a_never_saved_id_is_a_noop(self) -> None:
        repository = InMemoryIdentityRepository()

        repository.delete(IdentityId.new())  # does not raise
