"""Unit tests for deterministic software relevance scoring."""

from app.services.guidance_relevance import compute_software_relevance_score, derive_topic_tags


def test_relevance_software_title() -> None:
    score = compute_software_relevance_score(
        "Policy for Device Software Functions and Mobile Medical Applications",
        "",
    )
    assert score > 0.1


def test_relevance_empty() -> None:
    assert compute_software_relevance_score("", "") == 0.0


def test_topic_tags() -> None:
    tags = derive_topic_tags("Software as a Medical Device", "cybersecurity considerations")
    assert "software" in tags
    assert "cybersecurity" in tags
