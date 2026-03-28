"""Detect mentions of common medical device / SaMD standards."""

from __future__ import annotations

import re

from app.schemas.regulatory_features import EvidenceItem, StandardMention

# (regex pattern, canonical label)
_STANDARD_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bIEC\s*62304\b", re.I), "IEC 62304"),
    (re.compile(r"\bISO\s*14971\b", re.I), "ISO 14971"),
    (re.compile(r"\bIEC\s*62366\b", re.I), "IEC 62366"),
    (re.compile(r"\bISO\s*13485\b", re.I), "ISO 13485"),
    (re.compile(r"\bIEC\s*81001-5-1\b", re.I), "IEC 81001-5-1"),
    (re.compile(r"\bIEC\s*60601\b", re.I), "IEC 60601"),
    (re.compile(r"\bFDA\s*Software\s*Guidance\b", re.I), "FDA Software Guidance (general)"),
]


def extract_standards(text: str, source: str | None = None) -> tuple[list[StandardMention], list[EvidenceItem]]:
    """Return deduplicated standard mentions and evidence rows."""
    if not text or not text.strip():
        return [], []

    seen: set[str] = set()
    mentions: list[StandardMention] = []
    evidence: list[EvidenceItem] = []

    for pat, canonical in _STANDARD_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        if canonical in seen:
            continue
        seen.add(canonical)
        raw = m.group(0)
        mentions.append(StandardMention(canonical=canonical, raw_match=raw))
        evidence.append(
            EvidenceItem(
                rule_id=f"std:{canonical}",
                field="standards",
                snippet=raw[:500],
                confidence=1.0,
                source=source,
            )
        )

    return mentions, evidence
