"""Tests for ChunkContent."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidChunkContentError
from domains.knowledge.src.value_objects import ChunkContent


class TestChunkContentFromString:
    def test_accepts_valid_content(self) -> None:
        content = ChunkContent.from_string("Mars has two moons: Phobos and Deimos.")

        assert content.value == "Mars has two moons: Phobos and Deimos."

    def test_strips_surrounding_whitespace(self) -> None:
        content = ChunkContent.from_string("  some chunk text  ")

        assert content.value == "some chunk text"

    def test_raises_on_empty_string(self) -> None:
        with pytest.raises(InvalidChunkContentError):
            ChunkContent.from_string("")

    def test_raises_on_whitespace_only_string(self) -> None:
        with pytest.raises(InvalidChunkContentError):
            ChunkContent.from_string("   ")

    def test_raises_when_over_max_length(self) -> None:
        with pytest.raises(InvalidChunkContentError):
            ChunkContent.from_string("x" * (ChunkContent.MAX_LENGTH + 1))

    def test_accepts_exactly_max_length(self) -> None:
        content = ChunkContent.from_string("x" * ChunkContent.MAX_LENGTH)

        assert len(content.value) == ChunkContent.MAX_LENGTH

    def test_raises_on_non_string_input(self) -> None:
        with pytest.raises(InvalidChunkContentError):
            ChunkContent.from_string(123)  # type: ignore[arg-type]
