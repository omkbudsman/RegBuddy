"""510(k) API schemas."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class K510SummarySectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    k_number: str
    intended_use_text: str | None = None
    device_description_text: str | None = None
    predicate_comparison_text: str | None = None
    software_text: str | None = None
    performance_testing_text: str | None = None
    risk_text: str | None = None
    cybersecurity_text: str | None = None
    human_factors_text: str | None = None
    substantial_equivalence_text: str | None = None
    full_text: str | None = None


class K510RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    k_number: str
    device_name: str | None = None
    applicant: str | None = None
    product_code: str | None = None
    advisory_committee: str | None = None
    date_received: date | None = None
    decision_date: date | None = None
    decision: str | None = None
    summary_url: str | None = None
    statement_url: str | None = None
    source_document_id: int | None = None
    summary_sections: K510SummarySectionOut | None = None
