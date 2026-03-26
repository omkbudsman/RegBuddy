"""Application configuration loaded from environment variables and optional ``.env``."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.schemas.regulatory_features import DEFAULT_EXTRACTOR_VERSION


class Settings(BaseSettings):
    """Runtime settings: database, logging, S3-compatible storage, openFDA API key."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql://regbuddy:regbuddy@localhost:5432/regbuddy",
        alias="DATABASE_URL",
    )
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    s3_endpoint_url: str | None = Field(default=None, alias="S3_ENDPOINT_URL")
    s3_access_key: str = Field(default="", alias="S3_ACCESS_KEY")
    s3_secret_key: str = Field(default="", alias="S3_SECRET_KEY")
    s3_bucket: str = Field(default="regbuddy-artifacts", alias="S3_BUCKET")
    s3_region: str = Field(default="us-east-1", alias="S3_REGION")
    s3_key_prefix: str = Field(default="", alias="S3_KEY_PREFIX")

    openfda_api_key: str | None = Field(default=None, alias="OPENFDA_API_KEY")

    #: Comma-separated seed URLs for guidance discovery (optional; defaults used in ETL).
    guidance_seed_urls: str | None = Field(default=None, alias="GUIDANCE_SEED_URLS")

    #: Must match rows written by ``etl.extract_features`` so ``/device-match`` can load them.
    extractor_version: str = Field(default=DEFAULT_EXTRACTOR_VERSION, alias="EXTRACTOR_VERSION")


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance (singleton per process)."""
    return Settings()
