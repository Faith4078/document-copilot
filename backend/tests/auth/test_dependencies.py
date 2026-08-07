import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.auth.dependencies import CurrentUser, NeonTokenVerifier, get_current_user, get_optional_user

ISSUER = "https://auth.test"
KEY_ID = "test-key"
PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_JWK = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(PRIVATE_KEY.public_key())) | {
    "kid": KEY_ID,
    "alg": "RS256",
}


def _token(**claims: object) -> str:
    payload = {
        "sub": "neon-user-123",
        "email": "person@example.com",
        "iss": ISSUER,
        "aud": ISSUER,
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        **claims,
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256", headers={"kid": KEY_ID})


def _verifier() -> NeonTokenVerifier:
    response = MagicMock()
    response.json.return_value = {"keys": [PUBLIC_JWK]}
    response.raise_for_status.return_value = None
    client = MagicMock()
    client.get = AsyncMock(return_value=response)
    return NeonTokenVerifier(client, "https://auth.test/.well-known/jwks.json", ISSUER)


def test_verify_valid_neon_token_returns_current_user() -> None:
    verifier = _verifier()

    user = asyncio.run(verifier.verify(_token()))

    assert user == CurrentUser(id="neon-user-123", email="person@example.com")
    verifier.client.get.assert_awaited_once()


def test_verify_reuses_cached_signing_key() -> None:
    verifier = _verifier()

    asyncio.run(verifier.verify(_token()))
    asyncio.run(verifier.verify(_token(sub="another-user")))

    verifier.client.get.assert_awaited_once()


def test_verify_rejects_expired_token() -> None:
    verifier = _verifier()
    expired = _token(exp=datetime.now(UTC) - timedelta(minutes=2))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verifier.verify(expired))

    assert exc_info.value.status_code == 401


def test_verify_allows_small_neon_clock_skew() -> None:
    verifier = _verifier()
    issued_slightly_ahead = _token(iat=datetime.now(UTC) + timedelta(seconds=45))

    user = asyncio.run(verifier.verify(issued_slightly_ahead))

    assert user == CurrentUser(id="neon-user-123", email="person@example.com")


def test_verify_rejects_wrong_audience() -> None:
    verifier = _verifier()

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verifier.verify(_token(aud="another-service")))

    assert exc_info.value.status_code == 401


def test_verify_reports_jwks_outage() -> None:
    request = httpx.Request("GET", "https://auth.test/.well-known/jwks.json")
    verifier = _verifier()
    verifier.client.get = AsyncMock(side_effect=httpx.ConnectError("offline", request=request))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verifier.verify(_token()))

    assert exc_info.value.status_code == 502


def test_verify_reports_malformed_jwks_as_upstream_failure() -> None:
    verifier = _verifier()
    response = MagicMock()
    response.json.return_value = []
    response.raise_for_status.return_value = None
    verifier.client.get = AsyncMock(return_value=response)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(verifier.verify(_token()))

    assert exc_info.value.status_code == 502


def test_optional_user_allows_guest_request() -> None:
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))

    assert asyncio.run(get_optional_user(request, authorization=None)) is None


def test_optional_user_verifies_bearer_token() -> None:
    verifier = MagicMock()
    verifier.verify = AsyncMock(return_value=CurrentUser("user", "person@example.com"))
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(token_verifier=verifier)))

    user = asyncio.run(get_optional_user(request, authorization="Bearer valid-token"))

    assert user == CurrentUser("user", "person@example.com")
    verifier.verify.assert_awaited_once_with("valid-token")


def test_optional_user_rejects_malformed_header() -> None:
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_optional_user(request, authorization="Token invalid"))

    assert exc_info.value.status_code == 401


def test_current_user_requires_authentication() -> None:
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(get_current_user(None))

    assert exc_info.value.status_code == 401
