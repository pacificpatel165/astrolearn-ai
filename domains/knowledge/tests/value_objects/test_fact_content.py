"""Tests for FactContent."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidFactContentError
from domains.knowledge.src.value_objects import FactContent


class TestFactContentFromString:
    def test_accepts_a_valid_fact(self) -> None:
        content = FactContent.from_string("Mars has two moons.")

        assert content.value == "Mars has two moons."

    def test_strips_surrounding_whitespace(self) -> None:
        content = FactContent.from_string("  Mars has two moons.  ")

        assert content.value == "Mars has two moons."

    def test_raises_on_empty_string(self) -> None:
        with pytest.raises(InvalidFactContentError):
            FactContent.from_string("")

    def test_raises_on_whitespace_only_string(self) -> None:
        with pytest.raises(InvalidFactContentError):
            FactContent.from_string("   ")

    def test_raises_when_over_max_length(self) -> None:
        with pytest.raises(InvalidFactContentError):
            FactContent.from_string("x" * (FactContent.MAX_LENGTH + 1))

    def test_accepts_exactly_max_length(self) -> None:
        content = FactContent.from_string("x" * FactContent.MAX_LENGTH)

        assert len(content.value) == FactContent.MAX_LENGTH

    def test_raises_on_non_string_input(self) -> None:
        with pytest.raises(InvalidFactContentError):
            FactContent.from_string(123)  # type: ignore[arg-type]
