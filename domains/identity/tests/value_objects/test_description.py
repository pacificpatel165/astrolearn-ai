"""Tests for Description Value Object."""

import pytest

from domains.identity.src.exceptions import InvalidDescriptionError
from domains.identity.src.value_objects import Description


class TestDescription:
    """Unit tests for Description."""

    def test_create_description(self):
        description = Description.from_string("Read knowledge")

        assert description.value == "Read knowledge"

    def test_trim_whitespace(self):
        description = Description.from_string("  Read knowledge  ")

        assert description.value == "Read knowledge"

    def test_none_returns_empty(self):
        description = Description.from_string(None)

        assert description.value == ""

    @pytest.mark.parametrize("value", ["", "   "])
    def test_empty_allowed(self, value):
        description = Description.from_string(value)

        assert description.value == ""

    def test_equal_values(self):
        assert Description.from_string("abc") == Description.from_string("abc")

    def test_hashable(self):
        descriptions = {
            Description.from_string("A"),
            Description.from_string("B"),
        }

        assert len(descriptions) == 2

    def test_str(self):
        description = Description.from_string("Knowledge")

        assert str(description) == "Knowledge"

    def test_repr(self):
        description = Description.from_string("Knowledge")

        assert repr(description) == ("Description(value='Knowledge')")

    def test_invalid_type(self):
        with pytest.raises(InvalidDescriptionError):
            Description.from_string(123)  # type: ignore[arg-type]

    def test_max_length(self):
        value = "A" * (Description.MAX_DESCRIPTION_LENGTH + 1)

        with pytest.raises(InvalidDescriptionError):
            Description.from_string(value)

    def test_max_length_boundary(self):
        value = "A" * Description.MAX_DESCRIPTION_LENGTH

        description = Description.from_string(value)

        assert description.value == value
