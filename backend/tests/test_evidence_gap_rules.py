"""Unit tests for L4 rules (no DB)."""

from app.schemas.device_match import DeviceMatchResponse, MatchMeta, ScoredGuidance
from app.schemas.regulatory_features import (
    AiMlSignals,
    FeaturePayload,
    NetworkCloudSignals,
    ValidationTestingSignals,
)
from app.services.evidence_gap.context import EvidenceGapContext
from app.services.evidence_gap.rules import (
    rule_ai_ml_documentation,
    rule_network_cyber_testing,
    rule_software_verification_when_software,
    rule_standards_consideration,
)


def test_rule_cyber_when_network_and_no_cyber_testing() -> None:
    p = FeaturePayload(
        network_cloud=NetworkCloudSignals(network_connected=True),
        validation_testing=ValidationTestingSignals(cybersecurity_testing=False),
    )
    l3 = DeviceMatchResponse(
        product_code_candidates=[],
        similar_k510_records=[],
        relevant_guidance=[
            ScoredGuidance(
                guidance_id="g1",
                score=0.9,
                title="Cyber guidance",
                rationale="",
            )
        ],
        meta=MatchMeta(extractor_version="1.0.0"),
    )
    ctx = EvidenceGapContext(query_payload=p, l3=l3)
    gaps = rule_network_cyber_testing(ctx)
    assert gaps
    assert gaps[0].gap_id == "L4-NET-CYBER-001"
    assert any(c.source_type == "guidance" for c in gaps[0].citations)


def test_rule_no_cyber_gap_when_testing_flag() -> None:
    p = FeaturePayload(
        network_cloud=NetworkCloudSignals(cloud_backend=True),
        validation_testing=ValidationTestingSignals(cybersecurity_testing=True),
    )
    ctx = EvidenceGapContext(query_payload=p, l3=None)
    assert rule_network_cyber_testing(ctx) == []


def test_rule_ai_ml() -> None:
    p = FeaturePayload(ai_ml=AiMlSignals(present=True))
    ctx = EvidenceGapContext(query_payload=p)
    gaps = rule_ai_ml_documentation(ctx)
    assert gaps and gaps[0].gap_id == "L4-AIML-001"


def test_rule_standards_when_empty() -> None:
    p = FeaturePayload()
    ctx = EvidenceGapContext(query_payload=p)
    gaps = rule_standards_consideration(ctx)
    assert gaps and gaps[0].gap_id == "L4-STD-001"


def test_rule_software_verification_when_no_signal() -> None:
    p = FeaturePayload(
        software_function_types=["software_mentioned"],
        validation_testing=ValidationTestingSignals(software_verification=False),
    )
    ctx = EvidenceGapContext(query_payload=p)
    gaps = rule_software_verification_when_software(ctx)
    assert gaps and gaps[0].gap_id == "L4-SWVER-001"


def test_rule_no_software_verification_gap_when_flag() -> None:
    p = FeaturePayload(
        software_function_types=["software_mentioned"],
        validation_testing=ValidationTestingSignals(software_verification=True),
    )
    ctx = EvidenceGapContext(query_payload=p)
    assert rule_software_verification_when_software(ctx) == []


def test_rule_no_software_verification_without_software_types() -> None:
    p = FeaturePayload(validation_testing=ValidationTestingSignals(software_verification=False))
    ctx = EvidenceGapContext(query_payload=p)
    assert rule_software_verification_when_software(ctx) == []
