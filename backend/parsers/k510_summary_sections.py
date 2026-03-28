"""Best-effort section splitting from 510(k) summary full text (heading/regex)."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class K510SectionTexts:
    intended_use_text: str | None = None
    device_description_text: str | None = None
    predicate_comparison_text: str | None = None
    software_text: str | None = None
    performance_testing_text: str | None = None
    risk_text: str | None = None
    cybersecurity_text: str | None = None
    human_factors_text: str | None = None
    substantial_equivalence_text: str | None = None
    full_text: str | None = None


_HEADING_MAP: list[tuple[str, str]] = [
    (r"(?im)^\s*intended\s+use\s*$", "intended_use_text"),
    (r"(?im)^\s*device\s+description\s*$", "device_description_text"),
    (r"(?im)^\s*predicate\s*(device)?\s*comparison\s*$", "predicate_comparison_text"),
    (r"(?im)^\s*software(\s|$)", "software_text"),
    (r"(?im)^\s*performance\s+testing\s*$", "performance_testing_text"),
    (r"(?im)^\s*risk(\s+analysis|\s+management)?\s*$", "risk_text"),
    (r"(?im)^\s*cybersecurity\s*$", "cybersecurity_text"),
    (r"(?im)^\s*human\s+factors(\s+engineering)?\s*$", "human_factors_text"),
    (r"(?im)^\s*substantial\s+equivalence\s*$", "substantial_equivalence_text"),
]


def parse_k510_summary_sections(full_text: str) -> K510SectionTexts:
    """Split *full_text* by recognized headings; unknown regions stay unassigned."""
    text = full_text.strip()
    if not text:
        return K510SectionTexts(full_text="")

    lines = text.split("\n")
    boundaries: list[tuple[int, str]] = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        for pattern, field in _HEADING_MAP:
            if re.match(pattern, stripped):
                boundaries.append((i, field))
                break

    if not boundaries:
        return K510SectionTexts(full_text=text)

    boundaries.sort(key=lambda x: x[0])
    out = K510SectionTexts(full_text=text)
    field_to_lines: dict[str, list[str]] = {f: [] for _, f in boundaries}

    for bi, (start_line, field) in enumerate(boundaries):
        end_line = boundaries[bi + 1][0] if bi + 1 < len(boundaries) else len(lines)
        chunk_lines = lines[start_line + 1 : end_line]
        field_to_lines.setdefault(field, []).extend(chunk_lines)

    def _join(field: str) -> str | None:
        chunk = field_to_lines.get(field)
        if not chunk:
            return None
        s = "\n".join(chunk).strip()
        return s or None

    out.intended_use_text = _join("intended_use_text")
    out.device_description_text = _join("device_description_text")
    out.predicate_comparison_text = _join("predicate_comparison_text")
    out.software_text = _join("software_text")
    out.performance_testing_text = _join("performance_testing_text")
    out.risk_text = _join("risk_text")
    out.cybersecurity_text = _join("cybersecurity_text")
    out.human_factors_text = _join("human_factors_text")
    out.substantial_equivalence_text = _join("substantial_equivalence_text")
    return out
