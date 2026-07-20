"""Tests for Permission Entity."""

from __future__ import annotations

from domains.identity.src.entities import Permission
from domains.identity.src.value_objects import Description, PermissionId, PermissionName


class TestPermissionCreation:
    """Tests for Permission creation."""

    def test_create_generates_new_id(self, permission: Permission) -> None:
        """Should generate a new PermissionId."""
        assert isinstance(permission.id, PermissionId)

    def test_create_sets_name(
        self, permission: Permission, permission_name: PermissionName
    ) -> None:
        """Should assign the provided PermissionName."""
        assert permission.name == permission_name

    def test_create_sets_description(
        self, permission: Permission, description: Description
    ) -> None:
        """Should assign the provided Description."""
        assert permission.description == description

    def test_constructor_reconstructs_entity(self) -> None:
        """Should reconstruct an existing Permission."""
        permission_id = PermissionId.new()

        permission = Permission(
            id=permission_id,
            name=PermissionName.from_string("knowledge:read"),
            description=Description.from_string("Read knowledge articles."),
        )

        assert permission.id == permission_id


class TestPermissionProperties:
    """Tests for Permission properties."""

    def test_id_property(self, permission: Permission) -> None:
        """Should expose PermissionId."""
        assert isinstance(permission.id, PermissionId)

    def test_name_property(
        self, permission: Permission, permission_name: PermissionName
    ) -> None:
        """Should expose PermissionName."""
        assert permission.name == permission_name

    def test_description_property(
        self, permission: Permission, description: Description
    ) -> None:
        """Should expose Description."""
        assert permission.description == description


class TestPermissionBehavior:
    """Tests for Permission business behavior."""

    def test_rename(self, permission: Permission) -> None:
        """Should rename the Permission."""
        new_name = PermissionName.from_string("knowledge:update")

        permission.rename(new_name)

        assert permission.name == new_name

    def test_rename_same_name(
        self, permission: Permission, permission_name: PermissionName
    ) -> None:
        """Renaming with the same name should be a no-op."""
        permission.rename(permission_name)

        assert permission.name == permission_name

    def test_change_description(self, permission: Permission) -> None:
        """Should update the description."""
        new_description = Description.from_string("Update knowledge articles.")

        permission.change_description(new_description)

        assert permission.description == new_description

    def test_change_same_description(
        self, permission: Permission, description: Description
    ) -> None:
        """Changing to the same description should be a no-op."""
        permission.change_description(description)

        assert permission.description == description


class TestPermissionEquality:
    """Tests for entity equality."""

    def test_same_id_are_equal(self) -> None:
        """Permissions with the same ID are equal."""
        permission_id = PermissionId.new()

        permission1 = Permission(
            id=permission_id,
            name=PermissionName.from_string("knowledge:read"),
            description=Description.from_string("Read"),
        )

        permission2 = Permission(
            id=permission_id,
            name=PermissionName.from_string("knowledge:update"),
            description=Description.from_string("Update"),
        )

        assert permission1 == permission2

    def test_different_id_not_equal(self) -> None:
        """Permissions with different IDs are not equal."""
        permission1 = Permission.create(
            name=PermissionName.from_string("knowledge:read"),
            description=Description.from_string("Read"),
        )

        permission2 = Permission.create(
            name=PermissionName.from_string("knowledge:read"),
            description=Description.from_string("Read"),
        )

        assert permission1 != permission2

    def test_compare_with_other_object(self, permission: Permission) -> None:
        """Comparison with another type should return False."""
        assert permission != object()


class TestPermissionHash:
    """Tests for hashing."""

    def test_hash_same_id(self) -> None:
        """Permissions with same ID should have same hash."""
        permission_id = PermissionId.new()

        permission1 = Permission(
            id=permission_id,
            name=PermissionName.from_string("knowledge:read"),
            description=Description.from_string("Read"),
        )

        permission2 = Permission(
            id=permission_id,
            name=PermissionName.from_string("knowledge:update"),
            description=Description.from_string("Update"),
        )

        assert hash(permission1) == hash(permission2)

    def test_hashable(self, permission: Permission) -> None:
        """Permission should be hashable."""
        permissions = {permission}

        assert permission in permissions


class TestPermissionRepresentation:
    """Tests for Permission representation."""

    def test_repr(self, permission: Permission) -> None:
        """Should return a useful repr."""
        representation = repr(permission)

        assert "Permission" in representation
        assert "knowledge:read" in representation
