"""Tests for MessageId."""

from __future__ import annotations

import pytest

from domains.conversation.src.exceptions import InvalidMessageIdError
from domains.conversation.src.value_objects import MessageId


class TestMessageIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert MessageId.new() != MessageId.new()


class TestMessageIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = MessageId.new()

        assert MessageId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidMessageIdError):
            MessageId.from_string("not-a-uuid")
