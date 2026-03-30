"""Intake API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class IntakeCreateResponse(BaseModel):
    intake_id: str
    tenant_id: str


class IntakeDocumentInfo(BaseModel):
    id: int
    original_filename: str
    mime_type: str
    byte_size: int
    sha256: str
    parse_status: str
    parse_error: str | None = None


class IntakeDetailResponse(BaseModel):
    intake_id: str
    tenant_id: str
    status: str
    combined_text_length: int | None = None
    documents: list[IntakeDocumentInfo]


class DeviceMatchFromIntakeRequest(BaseModel):
    tenant_id: str | None = Field(
        default=None,
        max_length=256,
        description="Required when AUTH_MODE=disabled; omitted or must match token when AUTH_MODE=jwt.",
    )
    intake_id: str = Field(..., min_length=1, max_length=36)
    top_k: int = Field(default=10, ge=1, le=25)
    include_query_features: bool = False
    persist_query_features: bool = Field(
        default=False,
        description="If true, upsert regulatory_features for entity_type device_submission with entity_id=intake_id.",
    )
