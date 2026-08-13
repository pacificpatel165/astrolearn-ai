"""Tests for QuizAttemptId."""

from __future__ import annotations

import pytest

from domains.analytics.src.exceptions import InvalidQuizAttemptIdError
from domains.analytics.src.value_objects import QuizAttemptId


class TestQuizAttemptIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert QuizAttemptId.new() != QuizAttemptId.new()


class TestQuizAttemptIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = QuizAttemptId.new()

        assert QuizAttemptId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidQuizAttemptIdError):
            QuizAttemptId.from_string("not-a-uuid")
