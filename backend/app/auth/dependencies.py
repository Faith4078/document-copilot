from dataclasses import dataclass
from typing import Annotated

import httpx
import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from jwt import InvalidTokenError, PyJWK
from jwt.exceptions import PyJWKError

from app.config import settings

JWT_CLOCK_SKEW_SECONDS = 60


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str


class JWKSResponseError(ValueError):
    pass


class NeonTokenVerifier:
    def __init__(self, client: httpx.AsyncClient, jwks_url: str, issuer: str) -> None:
        self.client = client
        self.jwks_url = jwks_url
        self.issuer = issuer
        self.keys: dict[str, PyJWK] = {}

    async def _refresh_keys(self) -> None:
        response = await self.client.get(self.jwks_url)
        response.raise_for_status()
        try:
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("keys"), list):
                raise JWKSResponseError("JWKS response must contain a keys array")
            keys = {
                item["kid"]: PyJWK.from_dict(item)
                for item in payload["keys"]
                if isinstance(item, dict) and isinstance(item.get("kid"), str)
            }
        except (TypeError, ValueError, PyJWKError) as exc:
            raise JWKSResponseError("JWKS response is invalid") from exc
        if not keys:
            raise JWKSResponseError("JWKS response contains no usable keys")
        self.keys = keys

    async def verify(self, token: str) -> CurrentUser:
        try:
            key_id = jwt.get_unverified_header(token).get("kid")
            if not isinstance(key_id, str):
                raise InvalidTokenError("Token has no key identifier")
            if key_id not in self.keys:
                await self._refresh_keys()
            key = self.keys.get(key_id)
            if key is None:
                raise InvalidTokenError("Unknown signing key")
            claims = jwt.decode(
                token,
                key.key,
                algorithms=[key.algorithm_name],
                issuer=self.issuer,
                audience=self.issuer,
                leeway=JWT_CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "sub", "email"]},
            )
        except (httpx.HTTPError, JWKSResponseError) as exc:
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, "The authentication service is unavailable"
            ) from exc
        except (InvalidTokenError, ValueError, TypeError) as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token") from exc

        subject, email = claims.get("sub"), claims.get("email")
        if not isinstance(subject, str) or not isinstance(email, str):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
        if (
            settings.allowed_email_domain
            and email.rsplit("@", 1)[-1].lower() != settings.allowed_email_domain.lower()
        ):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This email domain is not allowed")
        return CurrentUser(id=subject, email=email)


async def get_optional_user(
    request: Request,
    authorization: str | None = Header(default=None),
) -> CurrentUser | None:
    if authorization is None:
        return None
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    return await request.app.state.token_verifier.verify(token)


async def get_current_user(
    current_user: Annotated[CurrentUser | None, Depends(get_optional_user)],
) -> CurrentUser:
    if current_user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    return current_user
