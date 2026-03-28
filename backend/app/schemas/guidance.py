"""Guidance document API schema."""

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict


class GuidanceDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    guidance_id: str
    title: str | None = None
    issuing_center: str | None = None
    guidance_status: str | None = None
    issue_date: date | None = None
    topic_tags: list[Any] | None = None
    software_relevance_score: float | None = None
    source_url: str | None = None
    pdf_uri: str | None = None
    text_uri: str | None = None
