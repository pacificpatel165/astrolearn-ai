"""Contract tests for the ChunkRepository port.

Same convention test_fact_repository_contract.py established: written
against the port's contract, exercising InMemoryChunkRepository — a
future real adapter's assertions should hold against these same tests.
"""

from __future__ import annotations

from domains.knowledge.src.aggregates import Chunk
from domains.knowledge.src.repositories import ChunkRepository
from domains.knowledge.src.value_objects import ChunkContent, ChunkId, DocumentId

from .in_memory_chunk_repository import InMemoryChunkRepository


def _make_chunk(
    document_id: DocumentId, sequence_number: int = 0, content: str = "chunk text"
) -> Chunk:
    return Chunk.create(
        document_id=document_id,
        sequence_number=sequence_number,
        content=ChunkContent.from_string(content),
    )


class TestRepositorySatisfiesPort:
    def test_in_memory_repository_satisfies_chunk_repository_protocol(self) -> None:
        repository = InMemoryChunkRepository()

        assert isinstance(repository, ChunkRepository)


class TestSaveManyAndFindByDocumentId:
    def test_save_many_then_find_by_document_id_returns_them_in_order(self) -> None:
        repository = InMemoryChunkRepository()
        document_id = DocumentId.new()
        second = _make_chunk(document_id, sequence_number=1, content="second chunk")
        first = _make_chunk(document_id, sequence_number=0, content="first chunk")

        repository.save_many([second, first])

        results = repository.find_by_document_id(document_id)

        assert [chunk.id for chunk in results] == [first.id, second.id]

    def test_returns_only_chunks_matching_the_document(self) -> None:
        repository = InMemoryChunkRepository()
        document_id = DocumentId.new()
        other_document_id = DocumentId.new()
        matching = _make_chunk(document_id)
        other = _make_chunk(other_document_id)

        repository.save_many([matching, other])

        results = repository.find_by_document_id(document_id)

        assert results == [matching]

    def test_returns_empty_list_when_nothing_saved(self) -> None:
        repository = InMemoryChunkRepository()

        assert repository.find_by_document_id(DocumentId.new()) == []


class TestFindById:
    def test_returns_the_matching_chunk(self) -> None:
        repository = InMemoryChunkRepository()
        document_id = DocumentId.new()
        chunk = _make_chunk(document_id)

        repository.save_many([chunk])

        assert repository.find_by_id(chunk.id) == chunk

    def test_returns_none_when_not_found(self) -> None:
        repository = InMemoryChunkRepository()

        assert repository.find_by_id(ChunkId.new()) is None


class TestDeleteByDocumentId:
    def test_deletes_only_chunks_matching_the_document(self) -> None:
        repository = InMemoryChunkRepository()
        document_id = DocumentId.new()
        other_document_id = DocumentId.new()
        matching = _make_chunk(document_id)
        other = _make_chunk(other_document_id)
        repository.save_many([matching, other])

        repository.delete_by_document_id(document_id)

        assert repository.find_by_document_id(document_id) == []
        assert repository.find_by_id(other.id) == other

    def test_is_a_no_op_when_nothing_matches(self) -> None:
        repository = InMemoryChunkRepository()

        repository.delete_by_document_id(DocumentId.new())  # must not raise
