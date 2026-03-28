"""Cybersecurity relevance, validation/testing, and human factors (keyword heuristics)."""

from __future__ import annotations

import re

from app.schemas.regulatory_features import (
    CybersecuritySignals,
    EvidenceItem,
    HumanFactorsSignals,
    ValidationTestingSignals,
)

_CYBER_KEYWORDS: list[tuple[str, float]] = [
    (r"\bcybersecurity\b", 0.35),
    (r"\bcyber\s+security\b", 0.35),
    (r"\bvulnerability\b", 0.2),
    (r"\bpenetration\s+test\b", 0.25),
    (r"\bSBOM\b|\bsoftware\s+bill\s+of\s+materials\b", 0.2),
]

_TESTING_RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("bench_or_analytical", "bench", re.compile(r"\banalytical\b|\bbench\b|\bverification\b", re.I)),
    ("clinical", "clinical", re.compile(r"\bclinical\b|\bclinical\s+study\b", re.I)),
    ("software_verification", "sw_ver", re.compile(r"\bsoftware\s+verification\b|\bunit\s+test\b", re.I)),
    ("cybersecurity_testing", "cyber_test", re.compile(r"\bcybersecurity\s+testing\b|\bsecurity\s+testing\b", re.I)),
]

_HF_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bhuman\s+factors\b", re.I),
    re.compile(r"\busability\b", re.I),
    re.compile(r"\bIEC\s*62366\b", re.I),
]


def extract_cybersecurity(text: str, source: str | None = None) -> tuple[CybersecuritySignals, list[EvidenceItem]]:
    if not text or not text.strip():
        return CybersecuritySignals(), []

    score = 0.0
    hits: list[str] = []
    evidence: list[EvidenceItem] = []

    for pat, w in _CYBER_KEYWORDS:
        r = re.compile(pat, re.I)
        m = r.search(text)
        if not m:
            continue
        hits.append(m.group(0)[:80])
        score = min(1.0, score + w)
        evidence.append(
            EvidenceItem(
                rule_id=f"cyber:{pat[:24]}",
                field="cybersecurity",
                snippet=m.group(0)[:500],
                confidence=min(1.0, w + 0.2),
                source=source,
            )
        )

    return CybersecuritySignals(relevance_score=round(score, 4), keyword_hits=hits), evidence


def extract_testing(text: str, source: str | None = None) -> tuple[ValidationTestingSignals, list[EvidenceItem]]:
    if not text or not text.strip():
        return ValidationTestingSignals(), []

    ts = ValidationTestingSignals()
    evidence: list[EvidenceItem] = []

    for attr, rule_id, pat in _TESTING_RULES:
        m = pat.search(text)
        if not m:
            continue
        setattr(ts, attr, True)
        evidence.append(
            EvidenceItem(
                rule_id=f"test:{rule_id}",
                field="validation_testing",
                snippet=m.group(0)[:500],
                confidence=0.7,
                source=source,
            )
        )

    return ts, evidence


def extract_human_factors(text: str, source: str | None = None) -> tuple[HumanFactorsSignals, list[EvidenceItem]]:
    if not text or not text.strip():
        return HumanFactorsSignals(), []

    hits: list[str] = []
    evidence: list[EvidenceItem] = []
    present = False

    for pat in _HF_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        present = True
        hits.append(m.group(0)[:80])
        evidence.append(
            EvidenceItem(
                rule_id="hf:mention",
                field="human_factors",
                snippet=m.group(0)[:500],
                confidence=0.75,
                source=source,
            )
        )

    return HumanFactorsSignals(present=present, keyword_hits=hits), evidence
