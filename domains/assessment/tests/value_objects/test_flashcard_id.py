"""Tests for FlashcardId."""

from __future__ import annotations

import pytest

from domains.assessment.src.exceptions import InvalidFlashcardIdError
from domains.assessment.src.value_objects import FlashcardId


class TestFlashcardIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert FlashcardId.new() != FlashcardId.new()


class TestFlashcardIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = FlashcardId.new()

        assert FlashcardId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidFlashcardIdError):
            FlashcardId.from_string("not-a-uuid")
