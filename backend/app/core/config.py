"""Application configuration loaded from environment variables and optional ``.env``."""

from functools import lru_cache

from typing import Literal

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

    #: Weight for Layer 2 feature overlap when blending with text similarity in ``/device-match``.
    device_match_feature_blend: float = Field(default=0.35, alias="DEVICE_MATCH_FEATURE_BLEND", ge=0.0, le=1.0)

    #: Added to product code text score when code appears in query ``likely_product_codes``.
    device_match_pc_boost: float = Field(default=0.08, alias="DEVICE_MATCH_PC_BOOST", ge=0.0, le=1.0)

    #: Max bytes per uploaded intake document (default 15 MiB).
    intake_max_upload_bytes: int = Field(default=15_728_640, alias="INTAKE_MAX_UPLOAD_BYTES", ge=1024)

    #: Comma-separated MIME types allowed for intake uploads.
    intake_allowed_mime_types: str = Field(
        default="application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        alias="INTAKE_ALLOWED_MIME_TYPES",
    )

    #: S3 key prefix segment for user intake objects (under ``S3_KEY_PREFIX``). Keeps FDA ETL keys separate.
    intake_s3_key_prefix: str = Field(default="user-intake", alias="INTAKE_S3_KEY_PREFIX")

    #: ``disabled`` = tenant_id from client (legacy); ``jwt`` = require ``Authorization: Bearer`` with ``tenant_id`` claim.
    auth_mode: Literal["disabled", "jwt"] = Field(default="disabled", alias="AUTH_MODE")

    #: HS256 secret for JWT signing (required when ``AUTH_MODE=jwt``).
    jwt_secret: str = Field(default="", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    deployment_env: Literal["dev", "pilot", "prod"] = Field(default="dev", alias="DEPLOYMENT_ENV")
    cors_allow_origins: str = Field(default="*", alias="CORS_ALLOW_ORIGINS")


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance (singleton per process)."""
    return Settings()
