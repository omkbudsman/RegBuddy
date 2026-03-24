"""Device match request/response."""

from pydantic import BaseModel, Field


class DeviceMatchRequest(BaseModel):
    intended_use: str = Field(default="", max_length=50_000)
    device_description: str = Field(default="", max_length=50_000)


class ScoredProductCode(BaseModel):
    product_code: str
    score: float
    device_name: str | None = None
    generic_name: str | None = None
    rationale: str | None = None


class ScoredK510(BaseModel):
    k_number: str
    score: float
    device_name: str | None = None
    product_code: str | None = None
    rationale: str | None = None


class ScoredGuidance(BaseModel):
    guidance_id: str
    score: float
    title: str | None = None
    rationale: str | None = None


class DeviceMatchResponse(BaseModel):
    product_code_candidates: list[ScoredProductCode]
    similar_k510_records: list[ScoredK510]
    relevant_guidance: list[ScoredGuidance]
