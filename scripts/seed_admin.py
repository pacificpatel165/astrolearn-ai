# Batch-24: seed exactly one Admin identity, directly through the domain
# layer — never through an HTTP endpoint. RegisterIdentity.SELF_SERVE_ROLES
# (Batch-23b) deliberately excludes "Admin", so there is no request body
# anywhere that can produce one; this script is the only place an Admin
# identity is ever created.
#
# Reads credentials from the process environment directly
# (SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD), not from ApplicationSettings —
# adding required settings fields for a one-off bootstrap script would
# repeat the Batch-23 breaking-change pain (every other script/test fails
# to build settings until the new field is set) for something that isn't
# part of the app's regular runtime config at all.
#
# Idempotent: checks find_by_email() first, so re-running this script
# after the Admin already exists is a safe no-op rather than a duplicate-
# email failure.
#
# The seeded identity is activated immediately (`identity.activate()`),
# not left PENDING_VERIFICATION — there is no Admin yet to approve it, so
# the usual admin-approval flow (Batch-24's whole reason for existing)
# can't apply to the very first Admin.
#
# Requires a reachable Postgres with the schema already migrated:
#   uv run alembic upgrade head
#
# Session 3, Batch 16: also reads SEED_ADMIN_NAME. This script is a real
# production entry point, not a test fixture, so it supplies a genuine
# DisplayName via DisplayName.from_string() rather than relying on
# Identity.create()'s DisplayName.empty() default (that default exists
# only so unrelated test fixtures keep working — see DisplayName.empty()'s
# own docstring).
# -----------------------------------------------------------------------
# SEED_ADMIN_EMAIL=admin@example.com SEED_ADMIN_PASSWORD=... \
#   SEED_ADMIN_NAME="Admin" uv run python -m scripts.seed_admin
# -----------------------------------------------------------------------

from __future__ import annotations

import os
import sys

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    DisplayName,
    Email,
    RoleName,
)
from infrastructure.bootstrap import initialize_application, shutdown_application
from infrastructure.persistence import SqlAlchemyIdentityRepository, get_session
from infrastructure.security import BcryptPasswordHasher

_ADMIN_ROLE_NAME = "Admin"


def seed_admin() -> None:
    """Create one Active Admin identity, if one doesn't already exist."""

    admin_email = os.environ.get("SEED_ADMIN_EMAIL")
    admin_password = os.environ.get("SEED_ADMIN_PASSWORD")
    admin_name = os.environ.get("SEED_ADMIN_NAME")

    if not admin_email or not admin_password or not admin_name:
        print(
            "SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD, and SEED_ADMIN_NAME "
            "must all be set in the environment. Nothing was created.",
            file=sys.stderr,
        )
        sys.exit(1)

    initialize_application()

    session = get_session()
    try:
        repository = SqlAlchemyIdentityRepository(session)
        email = Email.from_string(admin_email)

        existing = repository.find_by_email(email)
        if existing is not None:
            print(f"Admin identity already exists for {admin_email}; nothing to do.")
            return

        password_hasher = BcryptPasswordHasher()
        admin_role = Role.create(
            name=RoleName.from_string(_ADMIN_ROLE_NAME),
            description=Description.from_string(
                "Full administrative access — approves self-registered "
                "identities and manages their lifecycle."
            ),
        )

        identity = Identity.create(
            email=email,
            actor_type=ActorType.USER,
            password_hash=password_hasher.hash(admin_password),
            roles={admin_role},
            display_name=DisplayName.from_string(admin_name),
        )
        identity.activate()

        repository.save(identity)

        print(f"Admin identity created and activated for {admin_email}.")
    finally:
        session.close()
        shutdown_application()


if __name__ == "__main__":
    seed_admin()
