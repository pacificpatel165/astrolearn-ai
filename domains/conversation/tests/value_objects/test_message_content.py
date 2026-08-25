"""Tests for MessageContent."""

from __future__ import annotations

import pytest

from domains.conversation.src.exceptions import InvalidMessageContentError
from domains.conversation.src.value_objects import MessageContent


class TestMessageContentFromString:
    def test_accepts_valid_content(self) -> None:
        content = MessageContent.from_string("What is a black hole?")

        assert content.value == "What is a black hole?"

    def test_strips_surrounding_whitespace(self) -> None:
        content = MessageContent.from_string("  What is a black hole?  ")

        assert content.value == "What is a black hole?"

    def test_raises_on_empty_string(self) -> None:
        with pytest.raises(InvalidMessageContentError):
            MessageContent.from_string("")

    def test_raises_on_whitespace_only_string(self) -> None:
        with pytest.raises(InvalidMessageContentError):
            MessageContent.from_string("   ")

    def test_raises_when_over_max_length(self) -> None:
        with pytest.raises(InvalidMessageContentError):
            MessageContent.from_string("x" * (MessageContent.MAX_LENGTH + 1))

    def test_accepts_exactly_max_length(self) -> None:
        content = MessageContent.from_string("x" * MessageContent.MAX_LENGTH)

        assert len(content.value) == MessageContent.MAX_LENGTH

    def test_raises_on_non_string_input(self) -> None:
        with pytest.raises(InvalidMessageContentError):
            MessageContent.from_string(123)  # type: ignore[arg-type]
