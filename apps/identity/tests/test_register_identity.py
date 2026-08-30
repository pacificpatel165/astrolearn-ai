"""End-to-end test for the RegisterIdentity use case (UC-001).

This is the first test in the project that exercises every layer of the
Identity vertical together: the use case (apps/), the domain service, the
aggregate, the repository port, and the password hasher port (domains/) —
wired with fakes standing in for infrastructure that doesn't exist yet.
"""

from __future__ import annotations

import pytest

from apps.identity.use_cases import RegisterIdentity, RegisterIdentityRequest
from domains.identity.src.events import IdentityRegistered
from domains.identity.src.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidPasswordPolicyError,
    RoleNotEligibleForSelfRegistrationError,
)
from domains.identity.src.services import EmailUniquenessChecker
from domains.identity.src.value_objects import ActorType, IdentityStatus, RoleName
from domains.identity.tests.repositories.fake_password_hasher import (
    FakePasswordHasher,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)
from domains.identity.tests.repositories.in_memory_role_repository import (
    InMemoryRoleRepository,
)


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def password_hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def role_repository() -> InMemoryRoleRepository:
    return InMemoryRoleRepository()


@pytest.fixture
def register_identity(
    repository: InMemoryIdentityRepository,
    password_hasher: FakePasswordHasher,
    role_repository: InMemoryRoleRepository,
) -> RegisterIdentity:
    return RegisterIdentity(
        repository=repository,
        password_hasher=password_hasher,
        uniqueness_checker=EmailUniquenessChecker(repository),
        role_repository=role_repository,
    )


class TestRegisterIdentity:
    def test_creates_a_pending_identity(self, register_identity) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        assert result.identity.email.value == "student@example.com"
        assert result.identity.status == IdentityStatus.PENDING_VERIFICATION
        assert result.identity.actor_type == ActorType.USER

    def test_persists_the_identity(self, register_identity, repository) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        found = repository.find_by_id(result.identity.id)
        assert found == result.identity

    def test_hashes_the_password_rather_than_storing_it_verbatim(
        self, register_identity
    ) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        assert result.identity.password_hash.value != "correct horse battery staple"

    def test_assigns_a_default_role(self, register_identity) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        assert len(result.identity.roles) == 1

    def test_defaults_to_student_when_no_role_is_requested(
        self, register_identity
    ) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        (role,) = result.identity.roles
        assert role.name.value == "Student"

    @pytest.mark.parametrize("requested_role", ["Student", "Parent", "Teacher"])
    def test_accepts_every_self_serve_role(
        self, register_identity, requested_role: str
    ) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email=f"{requested_role.lower()}@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
                requested_role=requested_role,
            )
        )

        (role,) = result.identity.roles
        assert role.name.value == requested_role

    def test_raises_when_admin_is_requested_at_self_registration(
        self, register_identity
    ) -> None:
        with pytest.raises(RoleNotEligibleForSelfRegistrationError):
            register_identity.execute(
                RegisterIdentityRequest(
                    email="aspiring.admin@example.com",
                    password="correct horse battery staple",
                    actor_type=ActorType.USER,
                    display_name="Test Student",
                    requested_role="Admin",
                )
            )

    def test_raises_when_an_unrecognized_role_is_requested(
        self, register_identity
    ) -> None:
        with pytest.raises(RoleNotEligibleForSelfRegistrationError):
            register_identity.execute(
                RegisterIdentityRequest(
                    email="nonsense.role@example.com",
                    password="correct horse battery staple",
                    actor_type=ActorType.USER,
                    display_name="Test Student",
                    requested_role="Astronaut",
                )
            )

    def test_returns_identity_registered_event(self, register_identity) -> None:
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        assert len(result.events) == 1
        assert isinstance(result.events[0], IdentityRegistered)
        assert result.events[0].identity_id == result.identity.id
        assert result.events[0].email == result.identity.email

    def test_raises_when_email_already_registered(self, register_identity) -> None:
        register_identity.execute(
            RegisterIdentityRequest(
                email="student@example.com",
                password="first-password",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        with pytest.raises(EmailAlreadyRegisteredError):
            register_identity.execute(
                RegisterIdentityRequest(
                    email="student@example.com",
                    password="second-password",
                    actor_type=ActorType.USER,
                    display_name="Test Student",
                )
            )

    def test_raises_when_password_fails_policy(self, register_identity) -> None:
        with pytest.raises(InvalidPasswordPolicyError):
            register_identity.execute(
                RegisterIdentityRequest(
                    email="student@example.com",
                    password="short",
                    actor_type=ActorType.USER,
                    display_name="Test Student",
                )
            )

    def test_two_registrations_with_the_same_role_share_one_catalog_row(
        self, register_identity, role_repository
    ) -> None:
        """Batch-39c's whole point: two Students share one "Student"
        Role/RoleId, instead of each registration minting its own — this
        is also what makes AssignRole/RevokeRole (Batch-39b) actually
        recognize a self-registered identity's own role by name going
        forward."""
        first = register_identity.execute(
            RegisterIdentityRequest(
                email="first.student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
                requested_role="Student",
            )
        )
        second = register_identity.execute(
            RegisterIdentityRequest(
                email="second.student@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
                requested_role="Student",
            )
        )

        (first_role,) = first.identity.roles
        (second_role,) = second.identity.roles
        assert first_role.id == second_role.id
        assert len(role_repository.find_all()) == 1

    def test_first_registration_seeds_the_catalog(
        self, register_identity, role_repository
    ) -> None:
        assert role_repository.find_all() == []

        register_identity.execute(
            RegisterIdentityRequest(
                email="seeds.the.catalog@example.com",
                password="correct horse battery staple",
                actor_type=ActorType.USER,
                display_name="Test Student",
                requested_role="Teacher",
            )
        )

        assert role_repository.find_by_name(RoleName.from_string("Teacher")) is not None

    def test_second_registration_with_different_email_succeeds(
        self, register_identity
    ) -> None:
        register_identity.execute(
            RegisterIdentityRequest(
                email="student-one@example.com",
                password="first-password",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        # Should not raise.
        result = register_identity.execute(
            RegisterIdentityRequest(
                email="student-two@example.com",
                password="second-password",
                actor_type=ActorType.USER,
                display_name="Test Student",
            )
        )

        assert result.identity.email.value == "student-two@example.com"
