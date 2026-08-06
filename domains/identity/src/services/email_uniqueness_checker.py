"""EmailUniquenessChecker Domain Service."""

from __future__ import annotations

from domains.identity.src.exceptions import EmailAlreadyRegisteredError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.value_objects import Email


class EmailUniquenessChecker:
    """Enforces UC-001's business rule: an email may only register once.

    This cannot live on the Identity aggregate — an aggregate only has
    visibility into its own state, but "is this email already taken" is
    a question about every Identity that exists, which makes it exactly
    the kind of cross-aggregate business logic ARCHITECTURE.md assigns to
    a Domain Service rather than the aggregate itself.

    Depends on the IdentityRepository *port*, injected through the
    constructor — never a concrete adapter. This class still obeys
    ADR-001 even though, unlike the aggregate, it genuinely needs data
    access to do its job.
    """

    def __init__(self, repository: IdentityRepository) -> None:
        """Initialize with the repository port to query against."""
        self._repository = repository

    def ensure_is_unique(self, email: Email) -> None:
        """Raise EmailAlreadyRegisteredError if the email is already taken."""

        existing = self._repository.find_by_email(email)

        if existing is not None:
            raise EmailAlreadyRegisteredError(
                f"An identity with email '{email}' is already registered."
            )
