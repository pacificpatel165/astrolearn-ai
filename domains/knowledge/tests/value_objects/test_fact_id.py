"""Tests for FactId."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidFactIdError
from domains.knowledge.src.value_objects import FactId


class TestFactIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert FactId.new() != FactId.new()


class TestFactIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = FactId.new()

        assert FactId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidFactIdError):
            FactId.from_string("not-a-uuid")
