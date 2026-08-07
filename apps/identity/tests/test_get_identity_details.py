"""End-to-end test for the GetIdentityDetails use case (UC-011)."""

from __future__ import annotations

import pytest

from apps.identity.use_cases import GetIdentityDetails, GetIdentityDetailsRequest
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    IdentityId,
    RoleName,
)
from domains.identity.tests.repositories.fake_password_hasher import (
    FakePasswordHasher,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)


@pytest.fixture
def repository() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def get_identity_details(
    repository: InMemoryIdentityRepository,
) -> GetIdentityDetails:
    return GetIdentityDetails(repository=repository)


def _make_identity(email: str = "student@example.com") -> Identity:
    role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Default role."),
    )
    return Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=FakePasswordHasher().hash("irrelevant-for-this-test"),
        roles={role},
    )


class TestGetIdentityDetails:
    def test_returns_the_matching_identity(
        self, get_identity_details, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = get_identity_details.execute(
            GetIdentityDetailsRequest(identity_id=str(identity.id))
        )

        assert result.identity.id == identity.id
        assert result.identity.email == identity.email

    def test_does_not_mutate_the_identity(
        self, get_identity_details, repository
    ) -> None:
        identity = _make_identity()
        repository.save(identity)

        result = get_identity_details.execute(
            GetIdentityDetailsRequest(identity_id=str(identity.id))
        )

        assert result.identity.version == identity.version

    def test_raises_when_identity_does_not_exist(self, get_identity_details) -> None:
        with pytest.raises(IdentityNotFoundError):
            get_identity_details.execute(
                GetIdentityDetailsRequest(identity_id=str(IdentityId.new()))
            )
