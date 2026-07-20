"""Tests for Role Entity."""

from __future__ import annotations

from domains.identity.src.entities import Permission, Role
from domains.identity.src.value_objects import Description, RoleId, RoleName


class TestRoleCreation:
    """Tests for Role creation."""

    def test_create_generates_new_id(self, role: Role) -> None:
        assert isinstance(role.id, RoleId)

    def test_create_sets_name(self, role: Role, role_name: RoleName) -> None:
        assert role.name == role_name

    def test_create_sets_description(
        self, role: Role, description: Description
    ) -> None:
        assert role.description == description

    def test_create_initially_has_no_permissions(self, role: Role) -> None:
        assert len(role.permissions) == 0

    def test_constructor_reconstructs_role(self) -> None:
        role_id = RoleId.new()

        role = Role(
            id=role_id,
            name=RoleName.from_string("Administrator"),
            description=Description.from_string("System administrator."),
        )

        assert role.id == role_id


class TestRoleProperties:
    """Tests for Role properties."""

    def test_id_property(self, role: Role) -> None:
        assert isinstance(role.id, RoleId)

    def test_name_property(self, role: Role, role_name: RoleName) -> None:
        assert role.name == role_name

    def test_description_property(self, role: Role, description: Description) -> None:
        assert role.description == description

    def test_permissions_returns_frozenset(self, role: Role) -> None:
        assert isinstance(
            role.permissions,
            frozenset,
        )


class TestRoleBehavior:
    """Tests for business behavior."""

    def test_rename(self, role: Role) -> None:
        new_name = RoleName.from_string("Super Administrator")

        role.rename(new_name)

        assert role.name == new_name

    def test_rename_same_name(self, role: Role, role_name: RoleName) -> None:
        role.rename(role_name)

        assert role.name == role_name

    def test_change_description(self, role: Role) -> None:
        new_description = Description.from_string("Updated description.")

        role.change_description(new_description)

        assert role.description == new_description

    def test_change_same_description(
        self, role: Role, description: Description
    ) -> None:
        role.change_description(description)

        assert role.description == description

    def test_add_permission(self, role: Role, read_permission: Permission) -> None:
        role.add_permission(read_permission)

        assert role.has_permission(read_permission)

    def test_add_same_permission_twice(
        self, role: Role, read_permission: Permission
    ) -> None:
        role.add_permission(read_permission)

        role.add_permission(read_permission)

        assert len(role.permissions) == 1

    def test_remove_permission(self, role: Role, read_permission: Permission) -> None:
        role.add_permission(read_permission)

        role.remove_permission(read_permission)

        assert not role.has_permission(read_permission)

    def test_remove_missing_permission(
        self, role: Role, read_permission: Permission
    ) -> None:
        role.remove_permission(read_permission)

        assert len(role.permissions) == 0

    def test_has_permission(self, role: Role, read_permission: Permission) -> None:
        role.add_permission(read_permission)

        assert role.has_permission(read_permission)

    def test_clear_permissions(
        self, role: Role, read_permission: Permission, update_permission: Permission
    ) -> None:
        role.add_permission(read_permission)

        role.add_permission(update_permission)

        role.clear_permissions()

        assert len(role.permissions) == 0


class TestRoleEquality:
    """Tests for equality."""

    def test_same_id_are_equal(self) -> None:
        role_id = RoleId.new()

        role1 = Role(
            id=role_id,
            name=RoleName.from_string("Admin"),
            description=Description.from_string("First"),
        )

        role2 = Role(
            id=role_id,
            name=RoleName.from_string("Administrator"),
            description=Description.from_string("Second"),
        )

        assert role1 == role2

    def test_different_id_not_equal(self) -> None:
        role1 = Role.create(
            name=RoleName.from_string("Admin"),
            description=Description.from_string("First"),
        )

        role2 = Role.create(
            name=RoleName.from_string("Admin"),
            description=Description.from_string("First"),
        )

        assert role1 != role2

    def test_compare_with_other_object(self, role: Role) -> None:
        assert role != object()


class TestRoleHash:
    """Tests for hashing."""

    def test_hash_same_id(self) -> None:
        role_id = RoleId.new()

        role1 = Role(
            id=role_id,
            name=RoleName.from_string("Admin"),
            description=Description.from_string("One"),
        )

        role2 = Role(
            id=role_id,
            name=RoleName.from_string("Administrator"),
            description=Description.from_string("Two"),
        )

        assert hash(role1) == hash(role2)

    def test_hashable(self, role: Role) -> None:
        roles = {role}

        assert role in roles


class TestRoleRepresentation:
    """Tests for repr()."""

    def test_repr(self, role: Role) -> None:
        representation = repr(role)

        assert "Role" in representation
        assert "Administrator" in representation
