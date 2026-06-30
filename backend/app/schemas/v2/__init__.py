"""RegBuddy V2 Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.device_match import DeviceMatchResponse
from app.schemas.evidence_gap import EvidenceGapsResponse


class FieldProvenance(BaseModel):
    source: Literal["asserted", "extracted", "upload"]
    confidence: float | None = None
    source_document_id: str | None = None


class DeviceProfileFields(BaseModel):
    device_description: str = ""
    intended_use: str = ""
    indications_for_use: str = ""
    software_function: str = ""
    user_population: str = ""
    data_inputs: str = ""
    data_outputs: str = ""
    claims: str = ""
    risk_controls: str = ""


class DeviceProfile(BaseModel):
    fields: DeviceProfileFields
    provenance: dict[str, FieldProvenance] = Field(default_factory=dict)
    combined_text: str = ""
    extractor_version: str | None = None


class ProjectCreateRequest(BaseModel):
    name: str = Field(default="Untitled project", max_length=512)
    tenant_id: str | None = Field(default=None, max_length=256)


class ProjectUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=512)
    status: Literal["draft", "running", "needs_review", "approved", "archived"] | None = None


class ProjectIntakeRequest(BaseModel):
    tenant_id: str | None = None
    fields: DeviceProfileFields | None = None
    paste_text: str | None = None


class ProjectResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    status: str
    created_at: datetime
    updated_at: datetime
    latest_profile_version: int | None = None
    latest_run_status: str | None = None
    latest_packet_status: str | None = None


class ProfileResponse(BaseModel):
    id: str
    project_id: str
    version: int
    profile: DeviceProfile
    source_intake_id: str | None = None
    created_at: datetime


class WorkflowRunResponse(BaseModel):
    id: str
    project_id: str
    run_type: str
    status: str
    steps_json: dict[str, Any] | None = None
    rules_version: str | None = None
    retrieval_version: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class GraphEntityResponse(BaseModel):
    id: str
    entity_type: str
    external_ref: str | None = None
    label: str | None = None
    properties_json: dict[str, Any] | None = None
    source_agent: str | None = None


class GraphEdgeResponse(BaseModel):
    id: str
    from_entity_id: str
    to_entity_id: str
    edge_type: str
    weight: float | None = None
    citation_refs: dict[str, Any] | None = None


class GraphResponse(BaseModel):
    entities: list[GraphEntityResponse]
    edges: list[GraphEdgeResponse]


class ClassificationCandidate(BaseModel):
    product_code: str
    device_name: str | None = None
    final_score: float
    confidence_tier: str | None = None
    dissent: bool = False
    citations: list[dict[str, Any]] = Field(default_factory=list)


class PredicateComparisonRow(BaseModel):
    dimension: str
    subject_device: str
    predicate_device: str
    similarity_note: str
    citations: list[dict[str, Any]] = Field(default_factory=list)


class PredicateCandidate(BaseModel):
    k_number: str
    device_name: str | None = None
    final_score: float
    confidence_tier: str | None = None
    assessment: str | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)


class RedTeamFinding(BaseModel):
    severity: Literal["critical", "warning", "info"]
    section_key: str
    message: str
    rule_id: str | None = None


class PredicateGapPacket(BaseModel):
    packet_version: str = "2.0.0"
    project_id: str
    workflow_run_id: str
    status: Literal["draft", "needs_review", "approved", "blocked"] = "needs_review"
    device_profile: DeviceProfile
    classification_candidates: list[ClassificationCandidate] = Field(default_factory=list)
    predicate_candidates: list[PredicateCandidate] = Field(default_factory=list)
    predicate_comparison_table: list[PredicateComparisonRow] = Field(default_factory=list)
    evidence_gaps: EvidenceGapsResponse | None = None
    device_match: DeviceMatchResponse | None = None
    memo_sections: dict[str, str] = Field(default_factory=dict)
    reviewer_checklist: list[str] = Field(default_factory=list)
    red_team_findings: list[RedTeamFinding] = Field(default_factory=list)
    version_manifest: dict[str, str] = Field(default_factory=dict)


class ReviewDecisionRequest(BaseModel):
    section_key: str
    action: Literal["accept", "edit", "reject"]
    notes: str | None = None
    edited_content: str | None = None
    editor_user_id: str | None = None


class ReviewDecisionResponse(BaseModel):
    id: str
    section_key: str
    action: str
    prior_hash: str | None = None
    new_hash: str | None = None
    created_at: datetime


class HybridRetrieveRequest(BaseModel):
    query_text: str
    corpus: Literal["guidance", "k510", "product_code", "all"] = "all"
    top_k: int = Field(default=10, ge=1, le=25)


class RetrievalHit(BaseModel):
    source_type: str
    source_id: str
    chunk_id: str | None = None
    snippet: str | None = None
    lexical_score: float = 0.0
    semantic_score: float = 0.0
    final_score: float = 0.0
    anchor_mode: str | None = None
