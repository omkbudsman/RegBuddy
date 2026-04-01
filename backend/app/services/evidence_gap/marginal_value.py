"""Per-rule marginal value helpers (ablation vs full rule pack)."""

from __future__ import annotations

from typing import Any

from app.schemas.evidence_gap import EvidenceGap
from app.services.evidence_gap.rules import RULE_KEYS


def gap_ids_from_response(gaps: list[EvidenceGap]) -> set[str]:
    return {g.gap_id for g in gaps}


def delta_for_omit(
    *,
    baseline_ids: set[str],
    ablated_ids: set[str],
    omitted_rule_key: str,
) -> dict[str, Any]:
    """Single-rule removal: which gap_ids disappear vs appear."""
    return {
        "omitted_rule_key": omitted_rule_key,
        "lost_gap_ids": sorted(baseline_ids - ablated_ids),
        "gained_gap_ids": sorted(ablated_ids - baseline_ids),
    }


def marginal_report_for_case(
    *,
    case_id: str,
    baseline_ids: set[str],
    ablations: dict[str, set[str]],
) -> dict[str, Any]:
    """One eval case: baseline gap set vs each leave-one-out run."""
    per_omit: list[dict[str, Any]] = []
    for key in RULE_KEYS:
        if key not in ablations:
            continue
        per_omit.append(delta_for_omit(baseline_ids=baseline_ids, ablated_ids=ablations[key], omitted_rule_key=key))
    return {"case_id": case_id, "baseline_gap_ids": sorted(baseline_ids), "ablations": per_omit}
