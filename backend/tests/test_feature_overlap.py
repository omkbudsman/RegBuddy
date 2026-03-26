"""Feature overlap scoring."""

from app.schemas.regulatory_features import (
    AiMlSignals,
    FeaturePayload,
    NetworkCloudSignals,
    StandardMention,
)
from app.services.feature_overlap import overlap_score


def test_overlap_standards_and_bools() -> None:
    q = FeaturePayload(
        standards=[StandardMention(canonical="IEC 62304")],
        ai_ml=AiMlSignals(present=True),
        network_cloud=NetworkCloudSignals(cloud_backend=True),
    )
    c = FeaturePayload(
        standards=[StandardMention(canonical="IEC 62304"), StandardMention(canonical="ISO 14971")],
        ai_ml=AiMlSignals(present=True),
        network_cloud=NetworkCloudSignals(cloud_backend=True),
    )
    score, matched, _ = overlap_score(q, c)
    assert score > 0
    assert "IEC 62304" in matched or "ai_ml" in matched


def test_overlap_empty() -> None:
    q = FeaturePayload()
    c = FeaturePayload()
    score, _, _ = overlap_score(q, c)
    assert score == 0.0
