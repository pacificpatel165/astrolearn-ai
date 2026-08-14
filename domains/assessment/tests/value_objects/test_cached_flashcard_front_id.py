"""Tests for CachedFlashcardFrontId."""

from __future__ import annotations

import pytest

from domains.assessment.src.exceptions import InvalidCachedFlashcardFrontIdError
from domains.assessment.src.value_objects import CachedFlashcardFrontId


class TestCachedFlashcardFrontIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert CachedFlashcardFrontId.new() != CachedFlashcardFrontId.new()


class TestCachedFlashcardFrontIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = CachedFlashcardFrontId.new()

        assert CachedFlashcardFrontId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidCachedFlashcardFrontIdError):
            CachedFlashcardFrontId.from_string("not-a-uuid")
