import pytest
from pydantic import ValidationError

from app.config import Settings


def test_managed_neon_issuer_must_be_origin_only() -> None:
    with pytest.raises(ValidationError, match="origin only"):
        Settings(
            database_url_pooled="postgresql://test:test@localhost/test",
            database_url_unpooled="postgresql://test:test@localhost/test",
            neon_auth_jwks_url=(
                "https://ep-example.neonauth.c-2.eu-central-1.aws.neon.tech/"
                "neondb/auth/.well-known/jwks.json"
            ),
            neon_auth_issuer=(
                "https://ep-example.neonauth.c-2.eu-central-1.aws.neon.tech/neondb/auth"
            ),
            gemini_api_key="test-key",
            allowed_origins=["http://localhost:5173"],
            _env_file=None,
        )
