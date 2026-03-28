"""Versioned JSON contract for Layer 2 deterministic regulatory feature extraction.

External product language uses **510(k)**; internal entity type uses ``k510`` (see plan).
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# Bump when changing the shape of ``FeaturePayload`` (semantic versioning).
DEFAULT_EXTRACTOR_VERSION = "1.0.0"
FEATURE_SCHEMA_VERSION = "1.0.0"


class EntityType(str, Enum):
    """Stored entity discriminator for ``regulatory_features``."""

    k510 = "k510"
    guidance = "guidance"
    device_submission = "device_submission"


class EvidenceItem(BaseModel):
    """Single piece of explainable evidence for a rule hit."""

    rule_id: str = Field(..., description="Stable id of the deterministic rule")
    field: str = Field(..., description="Logical field in FeaturePayload, e.g. standards")
    snippet: str = Field(default="", max_length=2000)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source: str | None = Field(
        default=None,
        description="Origin of text, e.g. section:intended_use_text or guidance:full_text",
    )


class StandardMention(BaseModel):
    """Canonical standard identifier with optional raw match."""

    canonical: str = Field(..., description="Normalized label, e.g. IEC 62304")
    raw_match: str | None = None


class AiMlSignals(BaseModel):
    """AI / ML usage signals from deterministic phrase detection."""

    present: bool = False
    phrases_matched: list[str] = Field(default_factory=list)


class NetworkCloudSignals(BaseModel):
    """Network and cloud exposure heuristics."""

    network_connected: bool = False
    cloud_backend: bool = False
    remote_update: bool = False
    wireless_interface: bool = False


class CybersecuritySignals(BaseModel):
    """Cybersecurity relevance (keyword-based MVP)."""

    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    keyword_hits: list[str] = Field(default_factory=list)


class ValidationTestingSignals(BaseModel):
    """Validation / performance / software verification mentions."""

    bench_or_analytical: bool = False
    clinical: bool = False
    software_verification: bool = False
    cybersecurity_testing: bool = False


class HumanFactorsSignals(BaseModel):
    """Human factors / usability mentions."""

    present: bool = False
    keyword_hits: list[str] = Field(default_factory=list)


class ProductCodeCandidate(BaseModel):
    """Ranked product code guess (rule-based; no ML)."""

    product_code: str
    score: float = Field(ge=0.0, le=1.0)
    rationale: str = ""


class FeaturePayload(BaseModel):
    """Structured features stored in ``regulatory_features.features_json``."""

    schema_version: str = FEATURE_SCHEMA_VERSION
    intended_use_summary: str | None = None
    software_function_types: list[str] = Field(default_factory=list)
    ai_ml: AiMlSignals = Field(default_factory=AiMlSignals)
    network_cloud: NetworkCloudSignals = Field(default_factory=NetworkCloudSignals)
    cybersecurity: CybersecuritySignals = Field(default_factory=CybersecuritySignals)
    validation_testing: ValidationTestingSignals = Field(default_factory=ValidationTestingSignals)
    human_factors: HumanFactorsSignals = Field(default_factory=HumanFactorsSignals)
    standards: list[StandardMention] = Field(default_factory=list)
    likely_product_codes: list[ProductCodeCandidate] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")  # Option B: allow forward-compatible keys


def empty_evidence() -> list[dict[str, Any]]:
    """Typed empty evidence list for JSONB."""
    return []


def evidence_to_json(items: list[EvidenceItem]) -> list[dict[str, Any]]:
    return [e.model_dump() for e in items]
