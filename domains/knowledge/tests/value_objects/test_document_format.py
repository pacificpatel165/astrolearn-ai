"""Tests for DocumentFormat."""

from __future__ import annotations

import pytest

from domains.knowledge.src.value_objects import DocumentFormat


class TestDocumentFormat:
    def test_enum_values(self) -> None:
        assert DocumentFormat.TEXT.value == "TEXT"
        assert DocumentFormat.PDF.value == "PDF"
        assert DocumentFormat.HTML.value == "HTML"

    def test_string_representation(self) -> None:
        assert str(DocumentFormat.PDF) == "PDF"

    def test_from_string(self) -> None:
        assert DocumentFormat("HTML") is DocumentFormat.HTML

    def test_invalid_format(self) -> None:
        with pytest.raises(ValueError):
            DocumentFormat("DOCX")

    def test_all_formats(self) -> None:
        assert list(DocumentFormat) == [
            DocumentFormat.TEXT,
            DocumentFormat.PDF,
            DocumentFormat.HTML,
        ]
