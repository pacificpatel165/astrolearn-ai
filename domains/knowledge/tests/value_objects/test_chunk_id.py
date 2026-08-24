"""Tests for ChunkId."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidChunkIdError
from domains.knowledge.src.value_objects import ChunkId


class TestChunkIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert ChunkId.new() != ChunkId.new()


class TestChunkIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = ChunkId.new()

        assert ChunkId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidChunkIdError):
            ChunkId.from_string("not-a-uuid")
