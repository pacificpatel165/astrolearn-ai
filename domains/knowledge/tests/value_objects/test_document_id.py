"""Tests for DocumentId."""

from __future__ import annotations

import pytest

from domains.knowledge.src.exceptions import InvalidDocumentIdError
from domains.knowledge.src.value_objects import DocumentId


class TestDocumentIdNew:
    def test_creates_a_unique_id_each_time(self) -> None:
        assert DocumentId.new() != DocumentId.new()


class TestDocumentIdFromString:
    def test_round_trips_through_str(self) -> None:
        original = DocumentId.new()

        assert DocumentId.from_string(str(original)) == original

    def test_raises_on_invalid_uuid_string(self) -> None:
        with pytest.raises(InvalidDocumentIdError):
            DocumentId.from_string("not-a-uuid")
