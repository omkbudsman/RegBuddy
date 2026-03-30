"""Human-readable L3 *candidate* assessments (not FDA legal determinations)."""

from __future__ import annotations

from app.schemas.device_match import FeatureOverlapDetail, MatchScoreComponents


def k510_predicate_candidate_assessment(
    *,
    k_number: str,
    device_name: str | None,
    tier: str | None,
    components: MatchScoreComponents,
    has_stored_features: bool,
    fo_detail: FeatureOverlapDetail | None,
) -> str:
    """Short paragraph: tier, text scores, optional feature overlap; disclaims legal predicate."""
    name = (device_name or "").strip() or k_number
    trgm = components.trgm if components.trgm is not None else 0.0
    ov = components.keyword_overlap if components.keyword_overlap is not None else 0.0
    w = components.feature_blend_weight if components.feature_blend_weight is not None else 0.0

    t = (tier or "unknown").lower()
    if t == "high":
        tier_phrase = "Strong similarity candidate"
    elif t == "medium":
        tier_phrase = "Moderate similarity candidate"
    elif t == "low":
        tier_phrase = "Weak similarity candidate"
    else:
        tier_phrase = "Similarity candidate"

    parts = [
        f"{tier_phrase} for {name} ({k_number}) based on name trigram and keyword overlap "
        f"(trigram {trgm:.0%}, keyword {ov:.0%})."
    ]
    if has_stored_features and fo_detail and fo_detail.matched_keys:
        parts.append(
            f"Layer 2 overlap: {len(fo_detail.matched_keys)} matching signal(s); "
            f"blend weight {w:.0%} applied to combine text and feature scores."
        )
    elif has_stored_features:
        parts.append(
            "Stored predicate features exist for this row but overlap with your device was limited or none."
        )
    else:
        parts.append(
            "No stored Layer 2 features for this 510(k) in our index; this score is text-only for that row."
        )
    parts.append(
        "This is a retrieval candidate for your review, not FDA's legal predicate unless you establish that in your submission."
    )
    return " ".join(parts)


def product_code_classification_candidate_assessment(
    *,
    product_code: str,
    device_name: str | None,
    tier: str | None,
    components: MatchScoreComponents,
) -> str:
    """Short rationale for product-code similarity (classification triage, not clearance)."""
    name = (device_name or "").strip() or product_code
    trgm = components.trgm if components.trgm is not None else 0.0
    ov = components.keyword_overlap if components.keyword_overlap is not None else 0.0
    boost = components.product_code_boost if components.product_code_boost is not None else 0.0

    t = (tier or "unknown").lower()
    if t == "high":
        tier_phrase = "Strong"
    elif t == "medium":
        tier_phrase = "Moderate"
    elif t == "low":
        tier_phrase = "Weak"
    else:
        tier_phrase = "Possible"

    parts = [
        f"{tier_phrase} classification match for {name} ({product_code}) from device name text "
        f"(trigram {trgm:.0%}, keyword {ov:.0%})."
    ]
    if boost > 0:
        parts.append(f"Small boost applied because this code appeared in extracted product-code candidates ({boost:.0%}).")
    parts.append(
        "Use for triage only; product code assignment is your regulatory responsibility."
    )
    return " ".join(parts)
