"""SQLAlchemy-backed RoleRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects.role_id import RoleId
from domains.identity.src.value_objects.role_name import RoleName
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .models.role_model import RoleModel
from .role_mapper import apply_to_model, to_domain, to_model


class SqlAlchemyRoleRepository:
    """Postgres-backed implementation of the Identity domain's
    RoleRepository port, via SQLAlchemy.

    Same shape and reasoning as SqlAlchemyIdentityRepository: satisfies
    domains.identity.src.repositories.RoleRepository structurally
    (Protocol matching), never imports or references that Protocol, and
    takes a `Session` through the constructor rather than opening one
    itself (session lifecycle is the composition root's concern).
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, role: Role) -> None:
        """Persist a new or modified Role.

        Same insert-vs-update decision `SqlAlchemyIdentityRepository
        .save()` makes: look up the row by primary key first, since
        there's no "is this new" flag on `Role` itself.
        """
        try:
            model = self._session.get(RoleModel, role.id.value)

            if model is None:
                self._session.add(to_model(role))
            else:
                apply_to_model(role, model)

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_by_id(self, role_id: RoleId) -> Role | None:
        """Return the Role with the given id, or None if not found."""
        try:
            model = self._session.get(RoleModel, role_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def find_by_name(self, name: RoleName) -> Role | None:
        """Return the Role with the given name, or None if not found."""
        try:
            statement = select(RoleModel).where(RoleModel.name == name.value)
            model = self._session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

    def find_all(self) -> list[Role]:
        """Return every Role in the catalog, ordered by name.

        Alphabetical, not `created_at` — this is a catalog an Admin picks
        from (Batch-39d), where a predictable, scannable order matters
        more than insertion history.
        """
        try:
            statement = select(RoleModel).order_by(RoleModel.name.asc())
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]
