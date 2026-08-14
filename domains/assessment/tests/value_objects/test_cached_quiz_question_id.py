"""Tests for CachedQuizQuestionId."""

from __future__ import annotations

import pytest

from domains.assessment.src.exceptions import InvalidCachedQuizQuestionIdError
from domains.assessment.src.value_objects import CachedQuizQuestionId


class TestCachedQuizQuestionIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert CachedQuizQuestionId.new() != CachedQuizQuestionId.new()


class TestCachedQuizQuestionIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = CachedQuizQuestionId.new()

        assert CachedQuizQuestionId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidCachedQuizQuestionIdError):
            CachedQuizQuestionId.from_string("not-a-uuid")
