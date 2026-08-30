# Run this script to see the Identity vertical run end-to-end against real
# infrastructure — real bcrypt hashing, a real Postgres-backed repository —
# not the fakes the automated test suite uses. Requires a reachable
# Postgres at the PERSISTENCE__* settings configured in .env, with the
# schema already migrated: `uv run alembic upgrade head`. Unlike the
# pytest integration tests (which skip gracefully if that's not the case),
# this script fails loudly, since demonstrating it actually works is the
# entire point of running it.
#
# Batch-18: this script used to create its own schema via
# `Base.metadata.create_all()` on every run. That's gone now — Alembic
# migrations (alembic/versions/) are the one source of truth for schema,
# same database every use case's composition root already talks to. If
# the table doesn't exist yet, this script now fails with a clear
# SQLAlchemy error telling you so, rather than silently creating it.
#
# Deliberately NOT wired into scripts/verify.py's "all" suite: every
# existing verify_*.py step is safe to run without a live database (even
# verify_persistence.py never issues a query), and this script would be
# the first to break that property. Run it on demand instead.
# -----------------------------------------------------------------------
# uv run alembic upgrade head
# uv run python -m scripts.verify_identity_vertical
# -----------------------------------------------------------------------

from uuid import uuid4

from apps.identity.composition import (
    build_activate_identity,
    build_authenticate_identity,
    build_change_password,
    build_deactivate_identity,
    build_get_identity_details,
    build_lock_identity,
    build_register_identity,
    build_unlock_identity,
)
from apps.identity.use_cases import (
    ActivateIdentityRequest,
    AuthenticateIdentityRequest,
    ChangePasswordRequest,
    DeactivateIdentityRequest,
    GetIdentityDetailsRequest,
    LockIdentityRequest,
    RegisterIdentityRequest,
    UnlockIdentityRequest,
)
from domains.identity.src.exceptions import (
    InvalidCredentialsError,
    InvalidIdentityStateError,
)
from domains.identity.src.value_objects import ActorType
from infrastructure.bootstrap import initialize_application, shutdown_application
from infrastructure.persistence import IdentityModel, get_session

_PASSWORD = "correct horse battery staple"


def verify() -> None:
    """Walk the Identity vertical through Register -> Activate -> Authenticate
    -> Change Password -> Authenticate again -> Lock -> Authenticate fails
    -> Unlock -> Authenticate again -> Get Identity Details -> Deactivate
    -> Authenticate fails.

    Uses only the composition-root functions the real application would
    use (`apps.identity.composition`), so this is exercising exactly the
    code path a future API layer will call — not a shortcut around it.
    """

    initialize_application()

    session = get_session()
    email = f"vertical-check+{uuid4().hex[:8]}@example.com"
    registered = None

    try:
        register = build_register_identity(session)
        registered = register.execute(
            RegisterIdentityRequest(
                email=email,
                password=_PASSWORD,
                actor_type=ActorType.USER,
                display_name="Verify Script",
            )
        )
        print(f"1. Registered:   {registered.identity!r}")
        print(f"   events: {[type(event).__name__ for event in registered.events]}")

        activate = build_activate_identity(session)
        activated = activate.execute(
            ActivateIdentityRequest(identity_id=str(registered.identity.id))
        )
        print(f"2. Activated:    status={activated.identity.status}")

        authenticate = build_authenticate_identity(session)
        authenticated = authenticate.execute(
            AuthenticateIdentityRequest(email=email, password=_PASSWORD)
        )
        print(f"3. Authenticated: last_login_at={authenticated.identity.last_login_at}")

        try:
            authenticate.execute(
                AuthenticateIdentityRequest(email=email, password="wrong-password")
            )
        except InvalidCredentialsError:
            print("4. Wrong password correctly rejected.")
        else:
            raise AssertionError(
                "Expected InvalidCredentialsError for an incorrect password."
            )

        new_password = "a-brand-new-password"
        change_password = build_change_password(session)
        change_password.execute(
            ChangePasswordRequest(
                identity_id=str(registered.identity.id),
                current_password=_PASSWORD,
                new_password=new_password,
            )
        )
        print("5. Password changed.")

        reauthenticated = authenticate.execute(
            AuthenticateIdentityRequest(email=email, password=new_password)
        )
        print(
            "6. Re-authenticated with new password: "
            f"last_login_at={reauthenticated.identity.last_login_at}"
        )

        try:
            authenticate.execute(
                AuthenticateIdentityRequest(email=email, password=_PASSWORD)
            )
        except InvalidCredentialsError:
            print("7. Old password correctly rejected after the change.")
        else:
            raise AssertionError(
                "Expected InvalidCredentialsError for the now-stale password."
            )

        lock = build_lock_identity(session)
        lock.execute(
            LockIdentityRequest(
                identity_id=str(registered.identity.id),
                reason="ADMIN_SECURITY_ACTION",
                locked_by="admin@example.com",
            )
        )
        print("8. Locked.")

        try:
            authenticate.execute(
                AuthenticateIdentityRequest(email=email, password=new_password)
            )
        except InvalidIdentityStateError:
            print("9. Login correctly rejected while locked.")
        else:
            raise AssertionError(
                "Expected InvalidIdentityStateError while the identity is locked."
            )

        unlock = build_unlock_identity(session)
        unlock.execute(UnlockIdentityRequest(identity_id=str(registered.identity.id)))
        print("10. Unlocked.")

        authenticate.execute(
            AuthenticateIdentityRequest(email=email, password=new_password)
        )
        print("11. Authenticated again after unlocking.")

        get_details = build_get_identity_details(session)
        details = get_details.execute(
            GetIdentityDetailsRequest(identity_id=str(registered.identity.id))
        )
        print(f"12. Details fetched: {details.identity!r}")

        deactivate = build_deactivate_identity(session)
        deactivate.execute(
            DeactivateIdentityRequest(identity_id=str(registered.identity.id))
        )
        print("13. Deactivated.")

        try:
            authenticate.execute(
                AuthenticateIdentityRequest(email=email, password=new_password)
            )
        except InvalidIdentityStateError:
            print("14. Login correctly rejected after deactivation.")
        else:
            raise AssertionError(
                "Expected InvalidIdentityStateError after deactivation."
            )

        print("\nIdentity vertical verified successfully end-to-end.")
    finally:
        # Delete the row this run created so repeated runs stay tidy —
        # there's no delete() on IdentityRepository (deliberately, per
        # ADR's "no speculative methods" rule), so this talks to the ORM
        # model directly, same as the integration tests' fixture teardown.
        # Guarded by `registered is not None` since registration itself
        # may be what failed, in which case there's nothing to clean up.
        if registered is not None:
            model = session.get(IdentityModel, registered.identity.id.value)
            if model is not None:
                session.delete(model)
                session.commit()

        session.close()
        shutdown_application()


if __name__ == "__main__":
    verify()
