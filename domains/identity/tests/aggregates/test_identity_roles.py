"""Tests for Identity aggregate role management."""

from __future__ import annotations

import pytest

from domains.identity.src.entities import Role
from domains.identity.src.exceptions import IdentityMustHaveAtLeastOneRoleError
from domains.identity.src.value_objects import Description, RoleName


class TestIdentityRoles:
    """Tests covering role management."""

    def test_has_role(self, identity, role: Role) -> None:
        """Identity reports assigned role."""

        assert identity.has_role(role)

    def test_assign_new_role(self, identity) -> None:
        """Assigning a new role succeeds."""

        new_role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student role."),
        )

        version = identity.version

        identity.assign_role(new_role)

        assert identity.has_role(new_role)
        assert len(identity.roles) == 2
        assert identity.version == version + 1
        assert identity.updated_at is not None

    def test_assign_duplicate_role_is_noop(self, identity, role: Role) -> None:
        """Assigning the same role twice is a no-op."""

        version = identity.version
        updated_at = identity.updated_at

        identity.assign_role(role)

        assert len(identity.roles) == 1
        assert identity.version == version
        assert identity.updated_at == updated_at

    def test_revoke_role(self, identity) -> None:
        """Revoking an assigned role succeeds."""

        student_role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student role."),
        )

        identity.assign_role(student_role)

        version = identity.version

        identity.revoke_role(student_role)

        assert not identity.has_role(student_role)
        assert len(identity.roles) == 1
        assert identity.version == version + 1

    def test_revoke_unknown_role_is_noop(self, identity) -> None:
        """Removing an unknown role changes nothing."""

        unknown_role = Role.create(
            name=RoleName.from_string("Teacher"),
            description=Description.from_string("Teacher role."),
        )

        version = identity.version
        updated_at = identity.updated_at

        identity.revoke_role(unknown_role)

        assert identity.version == version
        assert identity.updated_at == updated_at
        assert len(identity.roles) == 1

    def test_revoke_last_role_raises(self, identity, role: Role) -> None:
        """Identity must always keep at least one role."""

        with pytest.raises(
            IdentityMustHaveAtLeastOneRoleError,
            match="Identity must have at least one role.",
        ):
            identity.revoke_role(role)

    def test_assign_multiple_roles(self, identity) -> None:
        """Identity can hold multiple unique roles."""

        student_role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string("Student role."),
        )

        teacher_role = Role.create(
            name=RoleName.from_string("Teacher"),
            description=Description.from_string("Teacher role."),
        )

        identity.assign_role(student_role)
        identity.assign_role(teacher_role)

        assert len(identity.roles) == 3
        assert identity.has_role(student_role)
        assert identity.has_role(teacher_role)

    def test_roles_property_returns_frozenset(self, identity) -> None:
        """Roles property must be immutable."""

        roles = identity.roles

        assert isinstance(roles, frozenset)

        with pytest.raises(AttributeError):
            roles.add(  # type: ignore[attr-defined]
                Role.create(
                    name=RoleName.from_string("Guest"),
                    description=Description.from_string("Guest role."),
                )
            )
