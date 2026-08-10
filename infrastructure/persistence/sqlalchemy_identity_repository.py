"""SQLAlchemy-backed IdentityRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.identity.src.aggregates.identity import Identity
from domains.identity.src.value_objects.email import Email
from domains.identity.src.value_objects.identity_id import IdentityId
from domains.identity.src.value_objects.identity_status import IdentityStatus
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .identity_mapper import apply_to_model, to_domain, to_model
from .models.identity_model import IdentityModel


class SqlAlchemyIdentityRepository:
    """Postgres-backed implementation of the Identity domain's
    IdentityRepository port, via SQLAlchemy.

    Lives in infrastructure/persistence/, not domains/identity/ or
    apps/identity/ — same reasoning already established for
    BcryptPasswordHasher: persistence is a technology-oriented capability,
    not identity-specific business logic. It satisfies
    domains.identity.src.repositories.IdentityRepository structurally
    (Protocol matching): this class never imports or references that
    Protocol anywhere in its code. The dependency arrow still only ever
    points from infrastructure toward the domain, never the reverse.

    Takes a `Session` through the constructor rather than opening one
    itself — session lifecycle (creation, commit boundaries across
    multiple repositories in one request) is the composition root's
    concern, not this adapter's.
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, identity: Identity) -> None:
        """Persist a new or modified Identity.

        Looks up the row by primary key first to decide insert vs. update:
        there is no "is this a new aggregate" flag on Identity itself, so
        the repository — not the domain — is where that persistence-only
        question gets answered.
        """
        try:
            model = self._session.get(IdentityModel, identity.id.value)

            if model is None:
                self._session.add(to_model(identity))
            else:
                apply_to_model(identity, model)

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_id(self, identity_id: IdentityId) -> Identity | None:
        """Return the Identity with the given id, or None if not found."""
        try:
            model = self._session.get(IdentityModel, identity_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def find_by_email(self, email: Email) -> Identity | None:
        """Return the Identity with the given email, or None if not found."""
        try:
            statement = select(IdentityModel).where(IdentityModel.email == email.value)
            model = self._session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def find_by_status(self, status: IdentityStatus) -> list[Identity]:
        """Return every Identity currently in the given status.

        Ordered by `created_at` ascending — oldest-first, so an Admin
        working through Batch-25's pending queue naturally sees whoever
        has been waiting longest at the top, rather than an
        unspecified/insertion-order-dependent ordering.
        """
        try:
            statement = (
                select(IdentityModel)
                .where(IdentityModel.status == status.value)
                .order_by(IdentityModel.created_at.asc())
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def find_all(self) -> list[Identity]:
        """Return every Identity, regardless of status.

        Batch-38c: same `ORDER BY created_at ASC` convention as
        `find_by_status`, just without a `WHERE status = ...` clause.
        """
        try:
            statement = select(IdentityModel).order_by(IdentityModel.created_at.asc())
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def delete(self, identity_id: IdentityId) -> None:
        """Permanently remove the Identity row with the given id, if
        present. A no-op (not an error) if the row doesn't exist —
        matches InMemoryIdentityRepository's stance and the port's own
        docstring.
        """
        try:
            model = self._session.get(IdentityModel, identity_id.value)

            if model is not None:
                self._session.delete(model)
                self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)
