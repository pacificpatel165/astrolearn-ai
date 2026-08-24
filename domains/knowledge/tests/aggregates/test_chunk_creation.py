"""Tests for Chunk.create()."""

from __future__ import annotations

from domains.knowledge.src.aggregates import Chunk
from domains.knowledge.src.value_objects import ChunkContent, DocumentId


def _make_chunk(
    document_id: DocumentId | None = None,
    sequence_number: int = 0,
    content: str = "Mars has two moons: Phobos and Deimos.",
) -> Chunk:
    return Chunk.create(
        document_id=document_id or DocumentId.new(),
        sequence_number=sequence_number,
        content=ChunkContent.from_string(content),
    )


class TestChunkCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_chunk()
        second = _make_chunk()

        assert first.id != second.id

    def test_stores_document_id_sequence_number_and_content(self) -> None:
        document_id = DocumentId.new()

        chunk = _make_chunk(document_id, sequence_number=3, content="chunk text")

        assert chunk.document_id == document_id
        assert chunk.sequence_number == 3
        assert chunk.content.value == "chunk text"

    def test_sets_created_at(self) -> None:
        chunk = _make_chunk()

        assert chunk.created_at is not None

    def test_two_chunks_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value — same convention Fact and
        Document already follow."""
        document_id = DocumentId.new()

        first = _make_chunk(document_id)
        second = _make_chunk(document_id)

        assert first != second
