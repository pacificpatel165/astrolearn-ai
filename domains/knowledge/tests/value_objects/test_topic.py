"""Tests for Topic."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidTopicError
from domains.knowledge.src.value_objects import Topic


class TestTopicFromString:
    def test_accepts_a_valid_topic(self) -> None:
        topic = Topic.from_string("Mars")

        assert topic.value == "Mars"

    def test_strips_surrounding_whitespace(self) -> None:
        topic = Topic.from_string("  Mars  ")

        assert topic.value == "Mars"

    def test_raises_on_empty_string(self) -> None:
        with pytest.raises(InvalidTopicError):
            Topic.from_string("")

    def test_raises_on_whitespace_only_string(self) -> None:
        with pytest.raises(InvalidTopicError):
            Topic.from_string("   ")

    def test_raises_when_over_max_length(self) -> None:
        with pytest.raises(InvalidTopicError):
            Topic.from_string("x" * (Topic.MAX_LENGTH + 1))

    def test_raises_on_non_string_input(self) -> None:
        with pytest.raises(InvalidTopicError):
            Topic.from_string(123)  # type: ignore[arg-type]
