"""Deterministic software/SaMD relevance scoring for FDA guidance (no LLM)."""

from __future__ import annotations

import re

# Weighted keywords: (term, weight)
KEYWORD_WEIGHTS: list[tuple[str, float]] = [
    ("software as a medical device", 0.25),
    ("sam", 0.08),
    ("device software", 0.12),
    ("software medical device", 0.2),
    ("cybersecurity", 0.1),
    ("clinical decision support", 0.1),
    ("mobile medical", 0.1),
    ("digital health", 0.1),
    ("machine learning", 0.12),
    ("artificial intelligence", 0.12),
    ("510(k)", 0.08),
    ("510k", 0.06),
    ("predetermined change control", 0.06),
    ("software", 0.06),
    ("medical device data systems", 0.08),
]

_MAX_SCORE = 1.0


def compute_software_relevance_score(*texts: str | None) -> float:
    """
    Return a score in ``[0, 1]`` from keyword hits across *texts* (title, body, seed context).
    Case-insensitive; multi-word phrases counted once each.
    """
    combined = " ".join(t for t in texts if t).lower()
    if not combined.strip():
        return 0.0
    score = 0.0
    for phrase, w in KEYWORD_WEIGHTS:
        if phrase in combined:
            score += w
    return round(min(_MAX_SCORE, score), 4)


def derive_topic_tags(*texts: str | None) -> list[str]:
    """Return simple string tags when keywords match."""
    combined = " ".join(t for t in texts if t).lower()
    tags: list[str] = []
    if re.search(r"\bsoftware\b|sam\b|device software", combined):
        tags.append("software")
    if "cybersecurity" in combined:
        tags.append("cybersecurity")
    if "510(k)" in combined or "510k" in combined:
        tags.append("510k")
    if "digital health" in combined or "mobile medical" in combined:
        tags.append("digital_health")
    return tags
