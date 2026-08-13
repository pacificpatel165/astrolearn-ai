"""Tests for QuizId."""

from __future__ import annotations

import pytest

from domains.assessment.src.exceptions import InvalidQuizIdError
from domains.assessment.src.value_objects import QuizId


class TestQuizIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert QuizId.new() != QuizId.new()


class TestQuizIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = QuizId.new()

        assert QuizId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidQuizIdError):
            QuizId.from_string("not-a-uuid")
