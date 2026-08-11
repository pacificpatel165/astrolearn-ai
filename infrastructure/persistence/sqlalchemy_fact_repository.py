"""SQLAlchemy-backed FactRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.knowledge.src.aggregates.fact import Fact
from infrastructure.exceptions.translation import translate_sqlalchemy_exception

from .fact_mapper import to_domain, to_model
from .models.fact_model import FactModel


class SqlAlchemyFactRepository:
    """Postgres-backed implementation of the Knowledge domain's
    FactRepository port, via SQLAlchemy.

    Same shape and reasoning as SqlAlchemyIdentityRepository/
    SqlAlchemyRoleRepository: satisfies
    domains.knowledge.src.repositories.FactRepository structurally
    (Protocol matching), never imports or references that Protocol, and
    takes a `Session` through the constructor rather than opening one
    itself (session lifecycle is the composition root's concern).

    Only `save`/`find_all` — the port has no more than that yet
    (Batch-01's own "add it when something needs it" discipline).
    """

    def __init__(self, session: Session) -> None:
        """Initialize with the SQLAlchemy session to operate against."""
        self._session = session

    def save(self, fact: Fact) -> None:
        """Persist a new Fact.

        Same insert-vs-update decision every other repository here
        makes, even though nothing in `Fact` mutates it after creation
        today (no rename, no edit — Batch-01's aggregate is
        create-and-done) — looking up by primary key first keeps this
        adapter consistent with the others and safe if that ever
        changes, at no real cost.
        """
        try:
            model = self._session.get(FactModel, fact.id.value)

            if model is None:
                self._session.add(to_model(fact))

            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            translate_sqlalchemy_exception(exc)

    def find_all(self) -> list[Fact]:
        """Return every Fact, oldest `created_at` first — same ordering
        convention `InMemoryFactRepository` already used, now carried
        into the real adapter.
        """
        try:
            statement = select(FactModel).order_by(FactModel.created_at.asc())
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]
