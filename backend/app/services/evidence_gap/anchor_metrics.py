"""Deterministic anchor fidelity metrics for L4 evidence-gap responses."""

from __future__ import annotations

from dataclasses import dataclass

from app.schemas.evidence_gap import EvidenceGap, GapCitation


@dataclass(frozen=True)
class AnchorFidelityMetrics:
    """Aggregates over gaps and citations (no human labels)."""

    total_citations: int
    anchored_citations: int
    non_static_anchored_citations: int
    triggered_gaps: int
    gaps_with_non_static_anchor: int
    anchor_coverage: float
    non_static_anchor_ratio: float
    gap_non_static_anchor_rate: float

    def as_dict(self) -> dict[str, float | int]:
        return {
            "total_citations": self.total_citations,
            "anchored_citations": self.anchored_citations,
            "non_static_anchored_citations": self.non_static_anchored_citations,
            "triggered_gaps": self.triggered_gaps,
            "gaps_with_non_static_anchor": self.gaps_with_non_static_anchor,
            "anchor_coverage": self.anchor_coverage,
            "non_static_anchor_ratio": self.non_static_anchor_ratio,
            "gap_non_static_anchor_rate": self.gap_non_static_anchor_rate,
        }


def _is_anchored(c: GapCitation) -> bool:
    return bool(c.chunk_id)


def _is_non_static_anchor(c: GapCitation) -> bool:
    if not _is_anchored(c):
        return False
    mode = (c.anchor_mode or "").strip()
    return mode != "" and mode != "rule_static"


def compute_anchor_fidelity(gaps: list[EvidenceGap]) -> AnchorFidelityMetrics:
    """
    Compute internal anchor fidelity from L4 gaps.

    - anchor_coverage: anchored_citations / total_citations (0 if no citations)
    - non_static_anchor_ratio: non_static_anchored / total_citations
    - gap_non_static_anchor_rate: fraction of triggered gaps with >=1 non-static anchor
    """
    total_citations = 0
    anchored = 0
    non_static = 0
    gaps_with_ns = 0
    triggered = len(gaps)

    for g in gaps:
        cites = g.citations or []
        gap_has_ns = False
        for c in cites:
            total_citations += 1
            if _is_anchored(c):
                anchored += 1
            if _is_non_static_anchor(c):
                non_static += 1
                gap_has_ns = True
        if gap_has_ns:
            gaps_with_ns += 1

    if total_citations == 0:
        cov = 0.0
        nsr = 0.0
    else:
        cov = round(anchored / total_citations, 6)
        nsr = round(non_static / total_citations, 6)

    g_rate = round(gaps_with_ns / triggered, 6) if triggered else 0.0

    return AnchorFidelityMetrics(
        total_citations=total_citations,
        anchored_citations=anchored,
        non_static_anchored_citations=non_static,
        triggered_gaps=triggered,
        gaps_with_non_static_anchor=gaps_with_ns,
        anchor_coverage=cov,
        non_static_anchor_ratio=nsr,
        gap_non_static_anchor_rate=g_rate,
    )
