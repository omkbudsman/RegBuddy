"""Run L4 rule pack over Layer 2 (+ optional internal L3)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.device_match import DeviceMatchRequest
from app.schemas.evidence_gap import EvidenceGapsResponse
from app.services.device_match import match_device
from app.services.evidence_gap.anchor_metrics import compute_anchor_fidelity
from app.services.evidence_gap.context import EvidenceGapContext
from app.services.evidence_gap.rules import RULE_REGISTRY, RULES_VERSION, RULE_KEYS
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.intake_service import get_combined_text


def analyze_evidence_gaps(
    db: Session,
    *,
    intended_use: str,
    device_description: str,
    tenant_id: str | None,
    intake_id: str | None,
    match_top_k: int,
    enabled_rule_keys: frozenset[str] | None = None,
) -> EvidenceGapsResponse:
    text_parts = [intended_use.strip(), device_description.strip()]
    if intake_id and tenant_id:
        blob = get_combined_text(db, intake_id, tenant_id)
        if blob is None:
            raise ValueError("intake_not_found")
        text_parts.append(blob)
    combined = "\n".join(p for p in text_parts if p).strip()
    if not combined:
        raise ValueError("no_text")

    query_payload, _ = extract_from_text(combined, db=db, include_product_codes=True)
    settings = get_settings()
    l3 = match_device(
        db,
        DeviceMatchRequest(
            intended_use="",
            device_description=combined,
            top_k=match_top_k,
            include_query_features=False,
        ),
    )
    ctx = EvidenceGapContext(
        query_payload=query_payload,
        db=db,
        l3=l3,
        rules_version=RULES_VERSION,
        intake_id=intake_id,
        tenant_id=tenant_id,
    )
    if enabled_rule_keys is not None:
        unknown = enabled_rule_keys - frozenset(RULE_KEYS)
        if unknown:
            raise ValueError(f"unknown_rule_keys:{sorted(unknown)}")
        rules_to_run = [fn for k, fn in RULE_REGISTRY if k in enabled_rule_keys]
    else:
        rules_to_run = [fn for _, fn in RULE_REGISTRY]

    gaps = []
    for rule_fn in rules_to_run:
        gaps.extend(rule_fn(ctx))
    af = compute_anchor_fidelity(gaps)
    return EvidenceGapsResponse(
        gaps=gaps,
        rules_version=RULES_VERSION,
        meta={
            "extractor_version": settings.extractor_version,
            "intake_id": intake_id,
            "l3_internal": True,
            "anchor_fidelity": af.as_dict(),
            "enabled_rule_keys": sorted(enabled_rule_keys) if enabled_rule_keys is not None else None,
        },
    )
