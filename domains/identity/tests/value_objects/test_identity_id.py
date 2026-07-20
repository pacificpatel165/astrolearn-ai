from dataclasses import FrozenInstanceError

import pytest

from domains.identity.src.exceptions import InvalidIdentityIdError
from domains.identity.src.value_objects import IdentityId


def test_new_generates_valid_identity_id():
    identity_id = IdentityId.new()

    assert identity_id.value is not None


def test_from_string_creates_identity_id():
    identity_id = IdentityId.new()

    recreated = IdentityId.from_string(str(identity_id))

    assert recreated == identity_id


def test_invalid_uuid_raises_exception():
    with pytest.raises(InvalidIdentityIdError):
        IdentityId.from_string("invalid-uuid")


def test_identity_ids_with_same_uuid_are_equal():
    identity_id = IdentityId.new()

    recreated = IdentityId.from_string(str(identity_id))

    assert recreated == identity_id


def test_identity_ids_with_different_uuid_are_not_equal():
    first = IdentityId.new()
    second = IdentityId.new()

    assert first != second


def test_identity_id_is_immutable():
    identity_id = IdentityId.new()

    with pytest.raises(FrozenInstanceError):
        identity_id.value = None


def test_string_conversion():
    identity_id = IdentityId.new()

    assert str(identity_id) == str(identity_id.value)


def test_repr_contains_class_name():
    identity_id = IdentityId.new()

    assert "IdentityId" in repr(identity_id)


def test_hashable():
    Identity_id = IdentityId.new()
    ids = {Identity_id}
    assert Identity_id in ids
