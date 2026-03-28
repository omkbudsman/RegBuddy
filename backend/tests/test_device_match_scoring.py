"""Unit tests for L3 device-match scoring helpers (no database)."""

from app.services.device_match import blend_text_similarity, confidence_tier


def test_blend_text_similarity_weights() -> None:
    assert blend_text_similarity(1.0, 1.0) == 1.0
    assert blend_text_similarity(0.0, 0.0) == 0.0
    # 0.55 * 1 + 0.45 * 0
    assert blend_text_similarity(1.0, 0.0) == 0.55
    assert blend_text_similarity(0.0, 1.0) == 0.45


def test_confidence_tier_thresholds() -> None:
    assert confidence_tier(0.0, 0.5, None) is None
    assert confidence_tier(0.56, 0.3, None) == "high"
    assert confidence_tier(0.55, 0.2, None) == "medium"  # support min(final, trgm) < 0.22
    assert confidence_tier(0.4, 0.15, None) == "medium"
    assert confidence_tier(0.2, 0.1, None) == "low"
    assert confidence_tier(0.56, 0.3, 0.05) == "medium"  # weak feature leg pulls support down
