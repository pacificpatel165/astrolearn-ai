"""Unit tests for JwtTokenService — hermetic, no database, no network.

Batch-23's counterpart to test_bcrypt_password_hasher.py: a plain unit
test suite for a self-contained infrastructure adapter.
"""

from __future__ import annotations

import time

import pytest

from infrastructure.security import InvalidSessionTokenError, JwtTokenService


@pytest.fixture
def token_service() -> JwtTokenService:
    return JwtTokenService(
        secret_key="test-secret-key-at-least-32-bytes-long",
        algorithm="HS256",
        expire_minutes=60,
    )


class TestIssueAndDecode:
    def test_decode_returns_the_identity_id_that_was_issued(
        self, token_service: JwtTokenService
    ) -> None:
        identity_id = "b6f1c6f2-1c1a-4a1a-9a1a-1a1a1a1a1a1a"

        token = token_service.issue_token(identity_id)

        assert token_service.decode_token(token) == identity_id

    def test_issuing_twice_produces_different_tokens(
        self, token_service: JwtTokenService
    ) -> None:
        # iat (issued-at) differs by at least a second, so the encoded
        # payload — and therefore the token string — differs too.
        first = token_service.issue_token("identity-a")
        time.sleep(1)
        second = token_service.issue_token("identity-a")

        assert first != second


class TestDecodeRejectsInvalidTokens:
    def test_rejects_a_malformed_token(self, token_service: JwtTokenService) -> None:
        with pytest.raises(InvalidSessionTokenError):
            token_service.decode_token("this-is-not-a-jwt")

    def test_rejects_a_token_signed_with_a_different_key(
        self, token_service: JwtTokenService
    ) -> None:
        other_service = JwtTokenService(
            secret_key="a-different-secret-also-at-least-32-bytes",
            algorithm="HS256",
            expire_minutes=60,
        )
        token = other_service.issue_token("identity-a")

        with pytest.raises(InvalidSessionTokenError):
            token_service.decode_token(token)

    def test_rejects_an_expired_token(self, token_service: JwtTokenService) -> None:
        already_expired = JwtTokenService(
            secret_key="test-secret-key-at-least-32-bytes-long",
            algorithm="HS256",
            expire_minutes=-1,
        )
        token = already_expired.issue_token("identity-a")

        with pytest.raises(InvalidSessionTokenError):
            token_service.decode_token(token)
