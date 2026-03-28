"""Compare two FeaturePayload instances for explainable overlap scoring."""

from __future__ import annotations

from app.schemas.regulatory_features import FeaturePayload


def _std_set(p: FeaturePayload) -> set[str]:
    return {s.canonical for s in p.standards}


def _bool_bits(p: FeaturePayload) -> set[str]:
    bits: set[str] = set()
    if p.ai_ml.present:
        bits.add("ai_ml")
    if p.network_cloud.network_connected:
        bits.add("network")
    if p.network_cloud.cloud_backend:
        bits.add("cloud")
    if p.network_cloud.remote_update:
        bits.add("remote_update")
    if p.network_cloud.wireless_interface:
        bits.add("wireless")
    if p.human_factors.present:
        bits.add("human_factors")
    if p.validation_testing.cybersecurity_testing:
        bits.add("cyber_testing")
    if p.validation_testing.software_verification:
        bits.add("sw_verification")
    if p.validation_testing.clinical:
        bits.add("clinical_testing")
    if p.cybersecurity.relevance_score >= 0.2:
        bits.add("cyber_relevance")
    return bits


def standard_canonicals(p: FeaturePayload) -> list[str]:
    """Sorted canonical standard identifiers on the payload."""
    return sorted(_std_set(p))


def boolean_signal_keys(p: FeaturePayload) -> list[str]:
    """Sorted boolean regulatory signal keys (for summaries / fingerprints)."""
    return sorted(_bool_bits(p))


def _overlap_parts(
    query: FeaturePayload,
    candidate: FeaturePayload,
) -> tuple[float, list[str], list[str], list[str]]:
    qs = _std_set(query)
    cs = _std_set(candidate)
    std_inter = qs & cs
    std_union = qs | cs
    std_part = (len(std_inter) / len(std_union)) if std_union else 0.0

    qb = _bool_bits(query)
    cb = _bool_bits(candidate)
    bool_inter = qb & cb
    bool_union = qb | cb
    bool_part = (len(bool_inter) / len(bool_union)) if bool_union else 0.0

    w_std = 0.55
    w_bool = 0.45
    if not std_union and not bool_union:
        return 0.0, [], [], []

    if not std_union:
        score = bool_part
    elif not bool_union:
        score = std_part
    else:
        score = w_std * std_part + w_bool * bool_part

    matched = sorted(list(std_inter) + [b for b in bool_inter])
    missing = sorted(list((qs - cs) | (qb - cb)))
    standards_intersection = sorted(std_inter)

    return round(min(1.0, score), 4), matched, missing, standards_intersection


def overlap_score(query: FeaturePayload, candidate: FeaturePayload) -> tuple[float, list[str], list[str]]:
    """
    Return a score in [0,1], matched feature keys, and missing (from query perspective).

    Uses standards intersection + boolean feature Jaccard.
    """
    score, matched, missing, _ = _overlap_parts(query, candidate)
    return score, matched, missing


def overlap_score_detail(
    query: FeaturePayload, candidate: FeaturePayload
) -> tuple[float, list[str], list[str], list[str]]:
    """Like overlap_score but includes standards_intersection for structured API responses."""
    return _overlap_parts(query, candidate)
