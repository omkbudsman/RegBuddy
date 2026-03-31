"""Context passed into L4 rules."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.schemas.device_match import DeviceMatchResponse
from app.schemas.regulatory_features import FeaturePayload


@dataclass
class EvidenceGapContext:
    """Inputs for rule evaluation."""

    query_payload: FeaturePayload
    db: Session | None = None
    l3: DeviceMatchResponse | None = None
    rules_version: str = "1.0.1"
    intake_id: str | None = None
    tenant_id: str | None = None
