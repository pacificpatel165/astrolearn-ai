"""Tests for the EmailUniquenessChecker Domain Service."""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import EmailAlreadyRegisteredError
from domains.identity.src.services import EmailUniquenessChecker
from domains.identity.src.value_objects import Email

from ..repositories.in_memory_identity_repository import InMemoryIdentityRepository


class TestEmailUniquenessChecker:
    def test_passes_when_email_not_registered(self, email) -> None:
        repository = InMemoryIdentityRepository()
        checker = EmailUniquenessChecker(repository)

        # Should not raise.
        checker.ensure_is_unique(email)

    def test_raises_when_email_already_registered(self, identity, email) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)
        checker = EmailUniquenessChecker(repository)

        with pytest.raises(EmailAlreadyRegisteredError, match=str(email)):
            checker.ensure_is_unique(email)

    def test_passes_for_a_different_email(self, identity) -> None:
        repository = InMemoryIdentityRepository()
        repository.save(identity)
        checker = EmailUniquenessChecker(repository)

        other_email = Email.from_string("someone-else@example.com")

        # Should not raise.
        checker.ensure_is_unique(other_email)
