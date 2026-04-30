"""Unit tests for Version A Markdown export helpers (no DB)."""

from __future__ import annotations

from app.services.readiness_export_memo import (
    render_estar_checklist_static_md,
    render_readiness_memo_md,
)


def test_render_readiness_memo_includes_disclaimer_and_gaps() -> None:
    meta = {
        "exported_at": "2026-01-01T00:00:00+00:00",
        "intake_id": "abc",
        "tenant_id": "t1",
        "extractor_version": "1.0.0",
        "rules_version": "1.1.0",
        "feature_schema_version": "1.0.0",
        "gaps_count": 1,
        "anchor_coverage": 0.5,
        "total_citations": 2,
        "anchored_citations": 1,
    }
    match_dump = {
        "meta": {"extractor_version": "1.0.0", "feature_schema_version": "1.0.0"},
        "product_code_candidates": [
            {
                "product_code": "ABC",
                "device_name": "Test Device",
                "confidence_tier": "medium",
                "score_components": {"final": 0.4},
            }
        ],
        "similar_k510_records": [
            {
                "k_number": "K123456",
                "device_name": "Predicate-ish",
                "confidence_tier": "low",
                "score": 0.2,
            }
        ],
        "relevant_guidance": [{"guidance_id": "g1", "title": "Draft Guidance"}],
    }
    gaps_dump = {
        "rules_version": "1.1.0",
        "meta": {"anchor_fidelity": {"anchor_coverage": 0.5}},
        "gaps": [
            {
                "gap_id": "L4-TEST-001",
                "category": "software",
                "severity": "recommended",
                "title": "Example gap",
                "rationale": "Because testing.",
                "citations": [
                    {
                        "source_type": "static",
                        "source_id": None,
                        "title": "Policy ref",
                        "anchor_mode": "rule_static",
                    }
                ],
            }
        ],
    }
    md = render_readiness_memo_md(meta=meta, match_dump=match_dump, gaps_dump=gaps_dump)
    assert "Important limits" in md
    assert "predicate candidates" in md.lower()
    assert "L4-TEST-001" in md
    assert "`ABC`" in md
    assert "K123456" in md


def test_render_estar_checklist_contains_prompts() -> None:
    md = render_estar_checklist_static_md()
    assert "eSTAR" in md
    assert "[ ]" in md
    assert "does not" in md.lower() or "does **not**" in md
