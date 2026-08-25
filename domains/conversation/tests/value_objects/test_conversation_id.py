"""Tests for ConversationId."""

from __future__ import annotations

import pytest

from domains.conversation.src.exceptions import InvalidConversationIdError
from domains.conversation.src.value_objects import ConversationId


class TestConversationIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert ConversationId.new() != ConversationId.new()


class TestConversationIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = ConversationId.new()

        assert ConversationId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidConversationIdError):
            ConversationId.from_string("not-a-uuid")
