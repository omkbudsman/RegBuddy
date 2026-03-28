"""API models for Layer 2 regulatory feature endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.regulatory_features import DEFAULT_EXTRACTOR_VERSION


class K510FeaturesResponse(BaseModel):
    """510(k) record extracted features (see ``FeaturePayload``)."""

    k_number: str
    extractor_version: str
    features: dict[str, Any]
    evidence: list[dict[str, Any]]


class GuidanceFeaturesResponse(BaseModel):
    """Guidance document extracted features."""

    guidance_id: str
    extractor_version: str
    features: dict[str, Any]
    evidence: list[dict[str, Any]]


class DeviceFeaturesRequest(BaseModel):
    """User-submitted device text for on-the-fly extraction."""

    intended_use: str = Field(default="", max_length=50_000)
    device_description: str = Field(default="", max_length=50_000)
    extractor_version: str = Field(default=DEFAULT_EXTRACTOR_VERSION, max_length=32)
    persist: bool = Field(
        default=False,
        description="If true, store under submission_entity_id or a generated id.",
    )
    submission_entity_id: str | None = Field(
        default=None,
        max_length=512,
        description="When persist=true, use as regulatory_features.entity_id (e.g. intake UUID). "
        "If omitted, a generated device_* id is used.",
    )


class DeviceFeaturesResponse(BaseModel):
    """Extracted features for a device submission (not persisted unless requested)."""

    entity_id: str | None = None
    extractor_version: str
    features: dict[str, Any]
    evidence: list[dict[str, Any]]
