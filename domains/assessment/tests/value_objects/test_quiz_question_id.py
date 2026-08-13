"""Tests for QuizQuestionId."""

from __future__ import annotations

import pytest

from domains.assessment.src.exceptions import InvalidQuizQuestionIdError
from domains.assessment.src.value_objects import QuizQuestionId


class TestQuizQuestionIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert QuizQuestionId.new() != QuizQuestionId.new()


class TestQuizQuestionIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = QuizQuestionId.new()

        assert QuizQuestionId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidQuizQuestionIdError):
            QuizQuestionId.from_string("not-a-uuid")
