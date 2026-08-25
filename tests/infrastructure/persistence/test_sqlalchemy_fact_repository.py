"""Integration tests for SqlAlchemyFactRepository (Knowledge Batch-02;
find_by_topic/find_all_topics added Batch-04).

Same non-hermetic, skip-if-Postgres-unreachable pattern as
test_sqlalchemy_identity_repository.py/test_sqlalchemy_role_repository.py;
see those files' own docstrings for the full rationale. Separate
`engine`/`session` fixtures here rather than sharing theirs, since
`facts` is independent of `identities`/`roles` and each test file should
be runnable on its own.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.repositories import FactRepository
from domains.knowledge.src.value_objects import FactContent, FactId, Topic
from infrastructure.config import get_settings
from infrastructure.persistence import Base, FactModel, SqlAlchemyFactRepository


def _make_fact(
    content: str = "Mars has two moons: Phobos and Deimos.",
    topic: str = "Mars",
) -> Fact:
    return Fact.create(
        content=FactContent.from_string(content),
        topic=Topic.from_string(topic),
    )


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    settings = get_settings()
    database_url = settings.persistence.database_url

    try:
        probe = create_engine(database_url, future=True)
        with probe.connect():
            pass
        probe.dispose()
    except OperationalError:
        pytest.skip(
            "Postgres is not reachable at the PERSISTENCE__* settings "
            "configured in .env — skipping SqlAlchemyFactRepository "
            "integration tests."
        )

    db_engine = create_engine(database_url, future=True)
    Base.metadata.create_all(db_engine)

    yield db_engine

    db_engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    db_session = session_factory()

    yield db_session

    db_session.rollback()
    db_session.query(FactModel).delete()
    db_session.commit()
    db_session.close()


class TestSatisfiesPort:
    def test_sqlalchemy_fact_repository_satisfies_fact_repository_protocol(
        self, session: Session
    ) -> None:
        assert isinstance(SqlAlchemyFactRepository(session), FactRepository)


class TestSaveAndFindAll:
    def test_save_then_find_all_round_trips_the_fact(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)
        fact = _make_fact()

        repository.save(fact)
        found = repository.find_all()

        assert len(found) == 1
        assert found[0].id == fact.id
        assert found[0].content == fact.content
        assert found[0].topic == fact.topic
        assert found[0].created_at == fact.created_at

    def test_find_all_returns_empty_list_when_nothing_saved(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyFactRepository(session)

        assert repository.find_all() == []

    def test_find_all_returns_every_fact_oldest_first(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)
        first = _make_fact(
            content="Earth has one natural satellite: the Moon.", topic="Earth"
        )
        second = _make_fact(
            content="Jupiter is the largest planet in the Solar System.",
            topic="Jupiter",
        )

        repository.save(first)
        repository.save(second)

        found = repository.find_all()

        assert [fact.id for fact in found] == [first.id, second.id]


class TestSaveDoesNotDuplicate:
    def test_saving_the_same_fact_twice_does_not_duplicate_the_row(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyFactRepository(session)
        fact = _make_fact()

        repository.save(fact)
        repository.save(fact)

        row_count = session.query(FactModel).count()

        assert row_count == 1


class TestFindById:
    def test_returns_the_matching_fact(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)
        fact = _make_fact()
        repository.save(fact)

        found = repository.find_by_id(fact.id)

        assert found is not None
        assert found.id == fact.id

    def test_returns_none_when_not_found(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)

        assert repository.find_by_id(FactId.new()) is None


class TestFindByTopic:
    def test_returns_only_facts_matching_the_topic(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)
        mars_fact = _make_fact(content="Mars has two moons.", topic="Mars")
        jupiter_fact = _make_fact(
            content="Jupiter is the largest planet.", topic="Jupiter"
        )
        repository.save(mars_fact)
        repository.save(jupiter_fact)

        found = repository.find_by_topic(Topic.from_string("Mars"))

        assert [fact.id for fact in found] == [mars_fact.id]

    def test_returns_empty_list_when_no_fact_matches(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)
        repository.save(_make_fact())

        assert repository.find_by_topic(Topic.from_string("Saturn")) == []


class TestFindAllTopics:
    def test_returns_every_distinct_topic_alphabetically(
        self, session: Session
    ) -> None:
        repository = SqlAlchemyFactRepository(session)
        repository.save(
            _make_fact(content="Jupiter is the largest planet.", topic="Jupiter")
        )
        repository.save(_make_fact(content="Mars has two moons.", topic="Mars"))
        repository.save(_make_fact(content="Mars has a thin atmosphere.", topic="Mars"))

        topics = repository.find_all_topics()

        assert [topic.value for topic in topics] == ["Jupiter", "Mars"]

    def test_returns_empty_list_when_nothing_saved(self, session: Session) -> None:
        repository = SqlAlchemyFactRepository(session)

        assert repository.find_all_topics() == []
