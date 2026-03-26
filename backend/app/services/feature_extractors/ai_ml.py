"""AI / ML phrase detection (deterministic)."""

from __future__ import annotations

import re

from app.schemas.regulatory_features import AiMlSignals, EvidenceItem

_PHRASES: list[tuple[str, re.Pattern[str]]] = [
    ("machine_learning", re.compile(r"\bmachine\s+learning\b|\bML\b", re.I)),
    ("artificial_intelligence", re.compile(r"\bartificial\s+intelligence\b|\bAI\b", re.I)),
    ("deep_learning", re.compile(r"\bdeep\s+learning\b", re.I)),
    ("neural_network", re.compile(r"\bneural\s+network\b", re.I)),
    ("algorithm", re.compile(r"\btrained\s+algorithm\b|\blearning\s+algorithm\b", re.I)),
]


def extract_ai_ml(text: str, source: str | None = None) -> tuple[AiMlSignals, list[EvidenceItem]]:
    if not text or not text.strip():
        return AiMlSignals(), []

    matched: list[str] = []
    evidence: list[EvidenceItem] = []
    for label, pat in _PHRASES:
        m = pat.search(text)
        if not m:
            continue
        matched.append(label)
        evidence.append(
            EvidenceItem(
                rule_id=f"ai_ml:{label}",
                field="ai_ml",
                snippet=m.group(0)[:500],
                confidence=0.85,
                source=source,
            )
        )

    return AiMlSignals(present=len(matched) > 0, phrases_matched=matched), evidence
