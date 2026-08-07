from typing import Annotated
from urllib.parse import urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url_pooled: str
    database_url_unpooled: str
    neon_auth_jwks_url: str
    neon_auth_issuer: str

    gemini_api_key: str
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_embedding_dimensions: int = 1536
    gemini_chat_model: str = "gemini-3.6-flash"
    retrieval_max_cosine_distance: float = 0.55
    guest_requests_per_minute: int = 10
    allowed_email_domain: str | None = None

    allowed_origins: Annotated[list[str], NoDecode]

    @field_validator("neon_auth_issuer")
    @classmethod
    def _validate_neon_auth_issuer(cls, value: str) -> str:
        issuer = value.rstrip("/")
        parsed = urlsplit(issuer)
        if parsed.hostname and ".neonauth." in parsed.hostname and parsed.path:
            raise ValueError(
                "Managed Neon Auth issuer must be the origin only, without /neondb/auth"
            )
        return issuer

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


settings = Settings()
