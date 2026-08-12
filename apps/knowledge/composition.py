"""Composition Root for apps/knowledge — wires real adapters together.

Deliberately not built in Batch-01, for the exact reason
`apps/identity/composition.py`'s own docstring gives: a composition
root's entire job is binding *real* adapters to the domain's ports, and
there was nothing real to bind yet — only `InMemoryFactRepository`, a
test fake. Now that `SqlAlchemyFactRepository` (Batch-02) exists, this
is the one file allowed to import concrete infrastructure classes on
behalf of Knowledge's application layer. `AddFact`/`ListFacts`
themselves only ever depend on `FactRepository`, never on
`infrastructure/` directly.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from infrastructure.persistence import SqlAlchemyFactRepository

from .use_cases import AddFact, ImportFacts, ListFacts, ListFactsByTopic, ListTopics


def build_add_fact(session: Session) -> AddFact:
    """Wire a fully real AddFact use case for one unit of work.

    A `Session` is passed in rather than created here — same
    one-Session-per-call contract every `build_*` function in
    `apps/identity/composition.py` follows.
    """
    repository = SqlAlchemyFactRepository(session)

    return AddFact(repository=repository)


def build_import_facts(session: Session) -> ImportFacts:
    """Wire a fully real ImportFacts use case for one unit of work.

    Batch-07.
    """
    repository = SqlAlchemyFactRepository(session)

    return ImportFacts(repository=repository)


def build_list_facts(session: Session) -> ListFacts:
    """Wire a fully real ListFacts use case for one unit of work."""
    repository = SqlAlchemyFactRepository(session)

    return ListFacts(repository=repository)


def build_list_facts_by_topic(session: Session) -> ListFactsByTopic:
    """Wire a fully real ListFactsByTopic use case for one unit of work.

    Batch-04.
    """
    repository = SqlAlchemyFactRepository(session)

    return ListFactsByTopic(repository=repository)


def build_list_topics(session: Session) -> ListTopics:
    """Wire a fully real ListTopics use case for one unit of work.

    Batch-04.
    """
    repository = SqlAlchemyFactRepository(session)

    return ListTopics(repository=repository)
