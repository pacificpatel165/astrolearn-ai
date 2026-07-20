"""
Tests for ActorType Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.value_objects.actor_type import ActorType


class TestActorType:
    """Unit tests for ActorType."""

    def test_enum_values(self) -> None:
        """Should expose the correct enum values."""
        assert ActorType.USER.value == "USER"
        assert ActorType.SERVICE.value == "SERVICE"
        assert ActorType.SYSTEM.value == "SYSTEM"

    def test_string_representation(self) -> None:
        """Should return the actor type value."""
        assert str(ActorType.USER) == "USER"

    def test_enum_equality(self) -> None:
        """Should compare equal enum members."""
        assert ActorType.USER == ActorType.USER

    def test_enum_inequality(self) -> None:
        """Should compare different enum members."""
        assert ActorType.USER != ActorType.SYSTEM

    def test_from_string(self) -> None:
        """Should create enum from string."""
        actor_type = ActorType("SERVICE")

        assert actor_type is ActorType.SERVICE

    def test_invalid_actor_type(self) -> None:
        """Should reject invalid actor types."""
        with pytest.raises(ValueError):
            ActorType("ADMIN")

    def test_all_actor_types(self) -> None:
        """Should expose all supported actor types."""
        assert list(ActorType) == [ActorType.USER, ActorType.SERVICE, ActorType.SYSTEM]
