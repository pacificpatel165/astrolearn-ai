"""Tests for Description Value Object."""

import pytest

from domains.identity.src.exceptions import InvalidDescriptionError
from domains.identity.src.value_objects import Description


def test_create_description():
    description = Description.from_string("Read knowledge")

    assert description.value == "Read knowledge"


def test_trim_whitespace():
    description = Description.from_string("  Read knowledge  ")

    assert description.value == "Read knowledge"


def test_none_returns_empty():
    description = Description.from_string(None)

    assert description.value == ""


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_allowed(value):
    description = Description.from_string(value)

    assert description.value == ""


def test_equal_values():
    assert Description.from_string("abc") == Description.from_string("abc")


def test_hashable():
    descriptions = {
        Description.from_string("A"),
        Description.from_string("B"),
    }

    assert len(descriptions) == 2


def test_str():
    description = Description.from_string("Knowledge")

    assert str(description) == "Knowledge"


def test_repr():
    description = Description.from_string("Knowledge")

    assert repr(description) == ("Description(value='Knowledge')")


def test_invalid_type():
    with pytest.raises(InvalidDescriptionError):
        Description.from_string(123)  # type: ignore[arg-type]


def test_max_length():
    value = "A" * (Description.MAX_DESCRIPTION_LENGTH + 1)

    with pytest.raises(InvalidDescriptionError):
        Description.from_string(value)


def test_max_length_boundary():
    value = "A" * Description.MAX_DESCRIPTION_LENGTH

    description = Description.from_string(value)

    assert description.value == value
