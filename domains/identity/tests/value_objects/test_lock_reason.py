import pytest

from domains.identity.src.exceptions import InvalidLockReasonError
from domains.identity.src.value_objects import LockReason


class TestLockReasonMembers:
    def test_system_too_many_failed_login_attempts(self):
        assert (
            LockReason.SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS.value
            == "SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS"
        )

    def test_system_suspicious_activity(self):
        assert (
            LockReason.SYSTEM_SUSPICIOUS_ACTIVITY.value == "SYSTEM_SUSPICIOUS_ACTIVITY"
        )

    def test_system_mfa_failure(self):
        assert LockReason.SYSTEM_MFA_FAILURE.value == "SYSTEM_MFA_FAILURE"

    def test_admin_security_action(self):
        assert LockReason.ADMIN_SECURITY_ACTION.value == "ADMIN_SECURITY_ACTION"


class TestProperties:
    def test_is_system_lock(self):
        reason = LockReason.SYSTEM_MFA_FAILURE

        assert reason.is_system_lock
        assert not reason.is_admin_lock

    def test_is_admin_lock(self):
        reason = LockReason.ADMIN_SECURITY_ACTION

        assert reason.is_admin_lock
        assert not reason.is_system_lock


class TestCreation:
    def test_construct_from_string(self):
        reason = LockReason("SYSTEM_MFA_FAILURE")

        assert reason is LockReason.SYSTEM_MFA_FAILURE

    @pytest.mark.parametrize(
        "value",
        [
            "",
            " ",
            "INVALID_REASON",
            "LOCKED",
        ],
    )
    def test_invalid_value(self, value):
        with pytest.raises(ValueError):
            LockReason(value)


class TestFromString:
    def test_constructs_a_valid_reason(self):
        reason = LockReason.from_string("ADMIN_SECURITY_ACTION")

        assert reason is LockReason.ADMIN_SECURITY_ACTION

    def test_raises_domain_exception_for_an_invalid_reason(self):
        with pytest.raises(InvalidLockReasonError):
            LockReason.from_string("NOT_A_REAL_REASON")


class TestEquality:
    def test_equal(self):
        assert LockReason.SYSTEM_MFA_FAILURE == LockReason.SYSTEM_MFA_FAILURE

    def test_not_equal(self):
        assert LockReason.SYSTEM_MFA_FAILURE != LockReason.ADMIN_SECURITY_ACTION


class TestHash:
    def test_hash(self):
        values = {
            LockReason.SYSTEM_MFA_FAILURE,
            LockReason.SYSTEM_MFA_FAILURE,
        }

        assert len(values) == 1


class TestRoundTrip:
    @pytest.mark.parametrize(
        "reason",
        [
            LockReason.SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS,
            LockReason.SYSTEM_SUSPICIOUS_ACTIVITY,
            LockReason.SYSTEM_MFA_FAILURE,
            LockReason.ADMIN_SECURITY_ACTION,
        ],
    )
    def test_round_trip(self, reason):
        reconstructed = LockReason(reason.value)

        assert reconstructed is reason


class TestEnumDefinition:
    def test_member_count(self):
        assert len(LockReason) == 4

    def test_unique_values(self):
        values = [reason.value for reason in LockReason]

        assert len(values) == len(set(values))


class TestRepresentation:
    def test_str(self):
        assert str(LockReason.SYSTEM_MFA_FAILURE) == "SYSTEM_MFA_FAILURE"

    def test_repr(self):
        assert "SYSTEM_MFA_FAILURE" in repr(LockReason.SYSTEM_MFA_FAILURE)
