"""Tests for AnswerSource."""

from __future__ import annotations

import pytest

from domains.conversation.src.value_objects import AnswerSource


class TestAnswerSource:
    def test_enum_values(self) -> None:
        assert AnswerSource.FACT.value == "FACT"
        assert AnswerSource.CHUNK.value == "CHUNK"
        assert AnswerSource.GENERAL_KNOWLEDGE.value == "GENERAL_KNOWLEDGE"

    def test_string_representation(self) -> None:
        assert str(AnswerSource.FACT) == "FACT"

    def test_from_string(self) -> None:
        assert AnswerSource("CHUNK") is AnswerSource.CHUNK

    def test_invalid_answer_source(self) -> None:
        with pytest.raises(ValueError):
            AnswerSource("UNKNOWN")

    def test_all_answer_sources(self) -> None:
        assert list(AnswerSource) == [
            AnswerSource.FACT,
            AnswerSource.CHUNK,
            AnswerSource.GENERAL_KNOWLEDGE,
        ]
