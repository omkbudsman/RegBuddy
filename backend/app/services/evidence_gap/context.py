"""Context passed into L4 rules."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.device_match import DeviceMatchResponse
from app.schemas.regulatory_features import FeaturePayload


@dataclass
class EvidenceGapContext:
    """Inputs for rule evaluation."""

    query_payload: FeaturePayload
    l3: DeviceMatchResponse | None = None
    rules_version: str = "1.0.1"
