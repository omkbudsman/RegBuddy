"""L4 evidence-gap API models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class GapCitation(BaseModel):
    source_type: str = Field(
        ...,
        description="guidance | static | feature_evidence",
    )
    source_id: str | None = None
    title: str | None = None
    snippet: str | None = None
    rule_id: str = ""


class EvidenceGap(BaseModel):
    gap_id: str
    category: str
    severity: str = Field(description="required | recommended | informational")
    title: str
    rationale: str
    citations: list[GapCitation] = Field(default_factory=list)


class EvidenceGapsRequest(BaseModel):
    intended_use: str = Field(default="", max_length=50_000)
    device_description: str = Field(default="", max_length=50_000)
    tenant_id: str | None = Field(default=None, max_length=256)
    intake_id: str | None = Field(default=None, max_length=36)
    match_top_k: int = Field(
        default=5,
        ge=1,
        le=15,
        description="Top candidates from internal L3 pass for rule context.",
    )


class EvidenceGapsResponse(BaseModel):
    gaps: list[EvidenceGap]
    rules_version: str
    meta: dict[str, Any]
