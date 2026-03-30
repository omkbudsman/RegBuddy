"""Unit tests for L3 candidate assessment strings."""

from app.schemas.device_match import FeatureOverlapDetail, MatchScoreComponents
from app.services.predicate_assessment import (
    k510_predicate_candidate_assessment,
    product_code_classification_candidate_assessment,
)


def test_k510_assessment_mentions_disclaimer() -> None:
    c = MatchScoreComponents(
        trgm=0.5,
        keyword_overlap=0.4,
        text_composite=0.45,
        feature_overlap=None,
        feature_blend_weight=None,
        product_code_boost=None,
        final=0.45,
    )
    s = k510_predicate_candidate_assessment(
        k_number="K123",
        device_name="Example Monitor",
        tier="medium",
        components=c,
        has_stored_features=False,
        fo_detail=None,
    )
    assert "K123" in s
    assert "legal predicate" in s.lower()


def test_product_code_assessment_includes_boost_note() -> None:
    c = MatchScoreComponents(
        trgm=0.6,
        keyword_overlap=0.5,
        text_composite=0.55,
        feature_overlap=None,
        feature_blend_weight=None,
        product_code_boost=0.05,
        final=0.6,
    )
    s = product_code_classification_candidate_assessment(
        product_code="ABC",
        device_name="Widget",
        tier="high",
        components=c,
    )
    assert "ABC" in s
    assert "boost" in s.lower()


def test_k510_assessment_with_overlap() -> None:
    c = MatchScoreComponents(
        trgm=0.7,
        keyword_overlap=0.6,
        text_composite=0.65,
        feature_overlap=0.5,
        feature_blend_weight=0.25,
        product_code_boost=None,
        final=0.72,
    )
    fo = FeatureOverlapDetail(matched_keys=["iec_62304", "network_cloud"], missing_keys=[], standards_intersection=[])
    s = k510_predicate_candidate_assessment(
        k_number="K999",
        device_name="X",
        tier="high",
        components=c,
        has_stored_features=True,
        fo_detail=fo,
    )
    assert "2 matching" in s or "matching signal" in s
