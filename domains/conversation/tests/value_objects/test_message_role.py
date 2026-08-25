"""Tests for MessageRole."""

from __future__ import annotations

import pytest

from domains.conversation.src.value_objects import MessageRole


class TestMessageRole:
    def test_enum_values(self) -> None:
        assert MessageRole.LEARNER.value == "LEARNER"
        assert MessageRole.ASSISTANT.value == "ASSISTANT"

    def test_string_representation(self) -> None:
        assert str(MessageRole.LEARNER) == "LEARNER"

    def test_from_string(self) -> None:
        assert MessageRole("ASSISTANT") is MessageRole.ASSISTANT

    def test_invalid_role(self) -> None:
        with pytest.raises(ValueError):
            MessageRole("UNKNOWN")

    def test_all_roles(self) -> None:
        assert list(MessageRole) == [MessageRole.LEARNER, MessageRole.ASSISTANT]
