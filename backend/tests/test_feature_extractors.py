"""Unit tests for deterministic feature extractors."""

from app.services.feature_extractors.pipeline import extract_from_text


def test_extract_standards_and_ai_ml() -> None:
    text = """
    Intended use: monitoring software.
    This device complies with IEC 62304 and ISO 14971.
    Machine learning is used for risk classification.
    """
    payload, evidence = extract_from_text(text, db=None, include_product_codes=False)
    canon = {s.canonical for s in payload.standards}
    assert "IEC 62304" in canon
    assert "ISO 14971" in canon
    assert payload.ai_ml.present is True
    assert any(e.rule_id.startswith("std:") for e in evidence)
    assert any(e.field == "ai_ml" for e in evidence)


def test_network_cloud_keywords() -> None:
    text = "The system uses cloud hosting on AWS and wireless Bluetooth connectivity."
    payload, _ = extract_from_text(text, db=None, include_product_codes=False)
    assert payload.network_cloud.cloud_backend is True
    assert payload.network_cloud.wireless_interface is True


def test_human_factors_cyber() -> None:
    text = "Human factors usability and cybersecurity testing were performed."
    payload, _ = extract_from_text(text, db=None, include_product_codes=False)
    assert payload.human_factors.present is True
    assert payload.validation_testing.cybersecurity_testing is True
    assert payload.cybersecurity.relevance_score > 0
