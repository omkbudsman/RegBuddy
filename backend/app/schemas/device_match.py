"""Device match request/response (L3): structured scores + Layer 2 integration."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.regulatory_features import FEATURE_SCHEMA_VERSION, ProductCodeCandidate


class DeviceMatchRequest(BaseModel):
    """Match request: free-text device description plus optional result shaping."""

    intended_use: str = Field(default="", max_length=50_000)
    device_description: str = Field(default="", max_length=50_000)
    top_k: int = Field(
        default=10,
        ge=1,
        le=25,
        description="Max results per list (product codes, 510(k)s, guidance).",
    )
    include_query_features: bool = Field(
        default=False,
        description="If true, echo a bounded summary of Layer 2 extraction on the query text.",
    )


class MatchScoreComponents(BaseModel):
    """Decomposed scores for eval and UI; all optional where not applicable."""

    trgm: float | None = Field(default=None, description="pg_trgm similarity on matched text field.")
    keyword_overlap: float | None = Field(
        default=None,
        description="Token overlap fraction (query tokens found in candidate text).",
    )
    text_composite: float | None = Field(
        default=None,
        description="Blend of trgm and keyword_overlap before feature overlap.",
    )
    feature_overlap: float | None = Field(
        default=None,
        description="Layer 2 FeaturePayload overlap when stored features exist for the candidate.",
    )
    feature_blend_weight: float | None = Field(
        default=None,
        description="Weight w used in (1-w)*text_composite + w*feature_overlap when features exist.",
    )
    product_code_boost: float | None = Field(
        default=None,
        description="Additive boost when product code is in query likely_product_codes (PC rows only).",
    )
    final: float | None = Field(default=None, description="Score after all steps (what ranking uses).")


class FeatureOverlapDetail(BaseModel):
    """Explainable Layer 2 overlap (query vs candidate record)."""

    matched_keys: list[str] = Field(default_factory=list)
    missing_keys: list[str] = Field(
        default_factory=list,
        description="Query signals (standards + boolean flags) not present on candidate.",
    )
    standards_intersection: list[str] = Field(
        default_factory=list,
        description="Canonical standard identifiers present on both query and candidate.",
    )


ConfidenceTier = Literal["high", "medium", "low"]


class ScoredProductCode(BaseModel):
    """Classification match strength (not a regulatory clearance decision)."""

    product_code: str
    score: float
    device_name: str | None = None
    generic_name: str | None = None
    rationale: str | None = None
    score_components: MatchScoreComponents | None = None
    feature_overlap: FeatureOverlapDetail | None = None
    has_stored_features: bool = False
    confidence_tier: ConfidenceTier | None = None
    matched_terms: list[str] = Field(default_factory=list)
    penalty_reasons: list[str] = Field(default_factory=list)
    candidate_basis: str | None = Field(default=None, description="Deterministic basis label for ranking path.")
    classification_candidate_assessment: str | None = Field(
        default=None,
        description="Human-readable L3 candidate rationale for product code (not a regulatory determination).",
    )


class ScoredK510(BaseModel):
    """Similar 510(k) / predicate *candidate* strength vs your text—not FDA's legal predicate."""

    k_number: str
    score: float
    device_name: str | None = None
    product_code: str | None = None
    rationale: str | None = None
    score_components: MatchScoreComponents | None = None
    feature_overlap: FeatureOverlapDetail | None = None
    has_stored_features: bool = False
    confidence_tier: ConfidenceTier | None = None
    matched_terms: list[str] = Field(default_factory=list)
    penalty_reasons: list[str] = Field(default_factory=list)
    candidate_basis: str | None = Field(default=None, description="Deterministic basis label for ranking path.")
    predicate_candidate_assessment: str | None = Field(
        default=None,
        description="Human-readable L3 candidate rationale (not FDA legal predicate).",
    )


class ScoredGuidance(BaseModel):
    """Guidance title similarity + optional Layer 2 overlap."""

    guidance_id: str
    score: float
    title: str | None = None
    rationale: str | None = None
    score_components: MatchScoreComponents | None = None
    feature_overlap: FeatureOverlapDetail | None = None
    has_stored_features: bool = False
    confidence_tier: ConfidenceTier | None = None
    matched_terms: list[str] = Field(default_factory=list)
    penalty_reasons: list[str] = Field(default_factory=list)
    candidate_basis: str | None = Field(default=None, description="Deterministic basis label for ranking path.")


class QueryFeaturesSummary(BaseModel):
    """Bounded echo of query-side Layer 2 extraction (for debugging / UI)."""

    likely_product_codes: list[ProductCodeCandidate] = Field(default_factory=list)
    standards: list[str] = Field(default_factory=list, description="Canonical standard mentions (capped).")
    boolean_signals: list[str] = Field(default_factory=list, description="Active boolean feature keys.")
    software_function_types: list[str] = Field(default_factory=list)


class MatchMeta(BaseModel):
    """Provenance for match scores (extractor alignment)."""

    extractor_version: str
    feature_schema_version: str = FEATURE_SCHEMA_VERSION
    query_feature_fingerprint: str | None = Field(
        default=None,
        description="Short hash of bounded query feature summary for regression / eval logs.",
    )


class DeviceMatchResponse(BaseModel):
    product_code_candidates: list[ScoredProductCode]
    similar_k510_records: list[ScoredK510]
    relevant_guidance: list[ScoredGuidance]
    meta: MatchMeta
    query_features: QueryFeaturesSummary | None = None
