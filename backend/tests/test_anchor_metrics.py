"""Unit tests for L4 anchor fidelity metrics (no DB)."""

from app.schemas.evidence_gap import EvidenceGap, GapCitation
from app.services.evidence_gap.anchor_metrics import compute_anchor_fidelity


def test_empty_gaps_zero_metrics() -> None:
    m = compute_anchor_fidelity([])
    assert m.total_citations == 0
    assert m.anchor_coverage == 0.0
    assert m.gap_non_static_anchor_rate == 0.0


def test_non_static_ratio() -> None:
    gaps = [
        EvidenceGap(
            gap_id="G1",
            category="x",
            severity="recommended",
            title="t",
            rationale="r",
            citations=[
                GapCitation(
                    source_type="guidance",
                    source_id="g1",
                    title="T",
                    snippet="s",
                    rule_id="R",
                    chunk_id="c1",
                    anchor_mode="exact_phrase",
                ),
                GapCitation(
                    source_type="static",
                    source_id=None,
                    title="S",
                    snippet="s2",
                    rule_id="R",
                    chunk_id=None,
                    anchor_mode="rule_static",
                ),
            ],
        )
    ]
    m = compute_anchor_fidelity(gaps)
    assert m.total_citations == 2
    assert m.anchored_citations == 1
    assert m.non_static_anchored_citations == 1
    assert m.anchor_coverage == 0.5
    assert m.non_static_anchor_ratio == 0.5
    assert m.gap_non_static_anchor_rate == 1.0


def test_static_chunk_counts_as_anchored_but_not_non_static() -> None:
    gaps = [
        EvidenceGap(
            gap_id="G1",
            category="x",
            severity="recommended",
            title="t",
            rationale="r",
            citations=[
                GapCitation(
                    source_type="guidance",
                    source_id="g1",
                    title="T",
                    snippet="s",
                    rule_id="R",
                    chunk_id="c1",
                    anchor_mode="rule_static",
                ),
            ],
        )
    ]
    m = compute_anchor_fidelity(gaps)
    assert m.anchored_citations == 1
    assert m.non_static_anchored_citations == 0
    assert m.gaps_with_non_static_anchor == 0
