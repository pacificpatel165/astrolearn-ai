"""SQLAlchemy-backed FactRepository adapter."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domains.knowledge.src.aggregates.fact import Fact
from domains.knowledge.src.value_objects.fact_id import FactId
from domains.knowledge.src.value_objects.topic import Topic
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

    `save`/`find_all` from Batch-01; `find_by_topic`/`find_all_topics`
    added in Batch-04 for topic-aware querying, now that
    `facts.topic` is indexed (see `fact_model.py`'s own docstring).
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

    def find_by_id(self, fact_id: FactId) -> Fact | None:
        """Return the Fact with the given id, or None if it doesn't
        exist."""
        try:
            model = self._session.get(FactModel, fact_id.value)
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return to_domain(model) if model is not None else None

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

    def find_by_topic(self, topic: Topic) -> list[Fact]:
        """Return every Fact tagged with the given Topic, oldest first —
        same ordering as `find_all`.
        """
        try:
            statement = (
                select(FactModel)
                .where(FactModel.topic == topic.value)
                .order_by(FactModel.created_at.asc())
            )
            models = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [to_domain(model) for model in models]

    def find_all_topics(self) -> list[Topic]:
        """Return every distinct Topic in use, alphabetically — same
        ordering `SqlAlchemyRoleRepository.find_all` uses for its own
        catalog listing.
        """
        try:
            statement = (
                select(FactModel.topic).distinct().order_by(FactModel.topic.asc())
            )
            values = self._session.execute(statement).scalars().all()
        except SQLAlchemyError as exc:
            translate_sqlalchemy_exception(exc)

        return [Topic.from_string(value) for value in values]
