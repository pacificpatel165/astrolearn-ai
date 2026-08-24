"""Tests for DocumentStatus."""

from __future__ import annotations

import pytest

from domains.knowledge.src.value_objects import DocumentStatus


class TestDocumentStatus:
    def test_enum_values(self) -> None:
        assert DocumentStatus.PENDING.value == "PENDING"
        assert DocumentStatus.PROCESSING.value == "PROCESSING"
        assert DocumentStatus.READY.value == "READY"
        assert DocumentStatus.FAILED.value == "FAILED"

    def test_string_representation(self) -> None:
        assert str(DocumentStatus.READY) == "READY"

    def test_from_string(self) -> None:
        assert DocumentStatus("PROCESSING") is DocumentStatus.PROCESSING

    def test_invalid_status(self) -> None:
        with pytest.raises(ValueError):
            DocumentStatus("UNKNOWN")

    def test_all_statuses(self) -> None:
        assert list(DocumentStatus) == [
            DocumentStatus.PENDING,
            DocumentStatus.PROCESSING,
            DocumentStatus.READY,
            DocumentStatus.FAILED,
        ]
