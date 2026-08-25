"""End-to-end test for the IndexFact use case."""

from __future__ import annotations

import pytest

from apps.ai_intelligence.use_cases import IndexFact, IndexFactRequest
from domains.ai_intelligence.tests.fakes.fake_embedding_client import (
    FakeEmbeddingClient,
)
from domains.ai_intelligence.tests.fakes.fake_vector_store import FakeVectorStore
from domains.knowledge.src.aggregates import Fact
from domains.knowledge.src.exceptions import FactNotFoundError
from domains.knowledge.src.value_objects import FactContent, FactId, Topic
from domains.knowledge.tests.repositories.in_memory_fact_repository import (
    InMemoryFactRepository,
)
from infrastructure.exceptions import EmbeddingException, VectorStoreException


def _make_fact(content: str = "Mars has two moons.", topic: str = "Mars") -> Fact:
    return Fact.create(
        content=FactContent.from_string(content), topic=Topic.from_string(topic)
    )


@pytest.fixture
def fact_repository() -> InMemoryFactRepository:
    return InMemoryFactRepository()


@pytest.fixture
def embedding_client() -> FakeEmbeddingClient:
    return FakeEmbeddingClient()


@pytest.fixture
def vector_store() -> FakeVectorStore:
    return FakeVectorStore()


@pytest.fixture
def index_fact(fact_repository, embedding_client, vector_store) -> IndexFact:
    return IndexFact(
        fact_repository=fact_repository,
        embedding_client=embedding_client,
        vector_store=vector_store,
    )


class TestIndexFactSuccess:
    def test_ensures_the_collection_before_indexing(
        self, fact_repository, index_fact, vector_store
    ) -> None:
        fact = _make_fact()
        fact_repository.save(fact)

        index_fact.execute(IndexFactRequest(fact_id=fact.id))

        assert vector_store.ensure_collection_called is True

    def test_indexes_the_fact_as_source_type_fact_with_its_topic(
        self, fact_repository, index_fact, vector_store
    ) -> None:
        fact = _make_fact(content="Mars has two moons.", topic="Mars")
        fact_repository.save(fact)

        index_fact.execute(IndexFactRequest(fact_id=fact.id))

        assert len(vector_store.upserted) == 1
        upserted = vector_store.upserted[0]
        assert upserted.source_type == "fact"
        assert upserted.source_id == str(fact.id)
        assert upserted.topic == "Mars"

    def test_embeds_the_facts_content(
        self, fact_repository, index_fact, embedding_client
    ) -> None:
        fact = _make_fact(content="Mars has two moons.")
        fact_repository.save(fact)

        index_fact.execute(IndexFactRequest(fact_id=fact.id))

        assert embedding_client.texts_received == ["Mars has two moons."]

    def test_returns_the_fact_id(self, fact_repository, index_fact) -> None:
        fact = _make_fact()
        fact_repository.save(fact)

        result = index_fact.execute(IndexFactRequest(fact_id=fact.id))

        assert result.fact_id == fact.id


class TestIndexFactFailure:
    def test_raises_when_fact_does_not_exist(self, index_fact) -> None:
        with pytest.raises(FactNotFoundError):
            index_fact.execute(IndexFactRequest(fact_id=FactId.new()))

    def test_propagates_embedding_exception(
        self, fact_repository, vector_store
    ) -> None:
        fact = _make_fact()
        fact_repository.save(fact)
        embedding_client = FakeEmbeddingClient(raises=EmbeddingException("boom"))
        use_case = IndexFact(
            fact_repository=fact_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
        )

        with pytest.raises(EmbeddingException):
            use_case.execute(IndexFactRequest(fact_id=fact.id))

    def test_propagates_vector_store_exception(
        self, fact_repository, embedding_client
    ) -> None:
        fact = _make_fact()
        fact_repository.save(fact)
        vector_store = FakeVectorStore(raises=VectorStoreException("Qdrant down"))
        use_case = IndexFact(
            fact_repository=fact_repository,
            embedding_client=embedding_client,
            vector_store=vector_store,
        )

        with pytest.raises(VectorStoreException):
            use_case.execute(IndexFactRequest(fact_id=fact.id))
