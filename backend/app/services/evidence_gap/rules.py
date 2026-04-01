"""Deterministic L4 rules with anchored citations."""

from __future__ import annotations

from typing import Any

from app.schemas.evidence_gap import EvidenceGap, GapCitation
from app.services.evidence_gap.citation_resolver import (
    anchored_citation_for_entity,
    static_citation,
)
from app.services.evidence_gap.context import EvidenceGapContext

RULES_VERSION = "1.1.0"


def _intake_anchor_or_static(
    ctx: EvidenceGapContext,
    *,
    rule_id: str,
    title: str,
    snippet: str,
    phrases: list[str],
) -> GapCitation:
    db = ctx.db
    if db is not None and ctx.intake_id:
        c = anchored_citation_for_entity(
            db,
            rule_id=rule_id,
            source_type="feature_evidence",
            source_id=ctx.intake_id,
            entity_type="device_intake",
            entity_id=ctx.intake_id,
            title=title,
            phrases=phrases,
            fallback_snippet=snippet,
        )
        if c is not None:
            return c
    return static_citation(rule_id, title, snippet)


def _guidance_anchor_if_available(
    ctx: EvidenceGapContext,
    *,
    rule_id: str,
    phrases: list[str],
    fallback_title: str | None,
    fallback_snippet: str,
) -> GapCitation | None:
    if not (ctx.l3 and ctx.l3.relevant_guidance):
        return None
    g0 = ctx.l3.relevant_guidance[0]
    db = ctx.db
    if db is None:
        return GapCitation(
            source_type="guidance",
            source_id=g0.guidance_id,
            title=g0.title or fallback_title,
            snippet=fallback_snippet,
            rule_id=rule_id,
            anchor_mode="rule_static",
            anchor_confidence=0.35,
        )
    return anchored_citation_for_entity(
        db,
        rule_id=rule_id,
        source_type="guidance",
        source_id=g0.guidance_id,
        entity_type="guidance",
        entity_id=g0.guidance_id,
        title=g0.title or fallback_title,
        phrases=phrases,
        fallback_snippet=fallback_snippet,
    )


def rule_network_cyber_testing(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    nc = ctx.query_payload.network_cloud
    vt = ctx.query_payload.validation_testing
    if not (nc.network_connected or nc.cloud_backend or nc.wireless_interface):
        return []
    if vt.cybersecurity_testing:
        return []
    cites = [
        _intake_anchor_or_static(
            ctx,
            rule_id="L4-NET-CYBER-001",
            title="FDA cybersecurity and software documentation expectations",
            snippet="Network-connected or cloud SaMD typically requires cybersecurity documentation and verification evidence in the submission.",
            phrases=["network", "cloud", "wireless", "cybersecurity", "security testing"],
        )
    ]
    g_cite = _guidance_anchor_if_available(
        ctx,
        rule_id="L4-NET-CYBER-001",
        phrases=["cybersecurity", "security", "vulnerability"],
        fallback_title="FDA cybersecurity guidance",
        fallback_snippet="Cybersecurity expectations for connected medical device software.",
    )
    if g_cite is not None:
        cites.append(g_cite)
    return [
        EvidenceGap(
            gap_id="L4-NET-CYBER-001",
            category="cybersecurity",
            severity="recommended",
            title="Cybersecurity evidence may be expected",
            rationale=(
                "The device narrative indicates network, cloud, or wireless exposure, but "
                "no cybersecurity testing signal was detected in the extracted features."
            ),
            citations=cites,
        )
    ]


def rule_ai_ml_documentation(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    if not ctx.query_payload.ai_ml.present:
        return []
    return [
        EvidenceGap(
            gap_id="L4-AIML-001",
            category="ai_ml",
            severity="informational",
            title="AI/ML-related documentation",
            rationale=(
                "AI/ML-related phrasing was detected; SaMD submissions often require "
                "clear description of algorithm change policy, performance, and monitoring—per applicable guidance."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-AIML-001",
                    title="FDA SaMD / AI-ML policy documents",
                    snippet="Review current FDA guidance on machine learning-enabled device software functions and predetermined change control plans where applicable.",
                    phrases=["machine learning", "artificial intelligence", "neural network", "ai"],
                )
            ],
        )
    ]


def rule_standards_consideration(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    if ctx.query_payload.standards:
        return []
    return [
        EvidenceGap(
            gap_id="L4-STD-001",
            category="software_lifecycle",
            severity="informational",
            title="Recognized standards not detected in text",
            rationale=(
                "No consensus standards (e.g. IEC 62304, ISO 14971) were extracted from the provided text. "
                "Many SaMD 510(k)s reference recognized standards in software risk and lifecycle documentation."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-STD-001",
                    title="Consensus standards",
                    snippet="Consider documenting alignment with recognized standards appropriate to software lifecycle and risk management.",
                    phrases=["software", "risk", "verification", "validation"],
                )
            ],
        )
    ]


def rule_software_verification_when_software(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    """SaMD-style text without an explicit software verification testing signal."""
    sw = ctx.query_payload.software_function_types
    vt = ctx.query_payload.validation_testing
    if "software_mentioned" not in sw and "ai_ml_related" not in sw:
        return []
    if vt.software_verification:
        return []
    return [
        EvidenceGap(
            gap_id="L4-SWVER-001",
            category="software_lifecycle",
            severity="informational",
            title="Software verification evidence",
            rationale=(
                "Software-related wording was detected, but no explicit software verification or unit-test "
                "signal was extracted from the text. Submissions typically describe verification activities "
                "appropriate to risk class."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-SWVER-001",
                    title="Software verification and validation",
                    snippet=(
                        "Ensure software verification and validation (including testing) are described consistently "
                        "with IEC 62304 expectations and risk controls."
                    ),
                    phrases=["software", "verification", "validation", "unit test"],
                )
            ],
        )
    ]


def rule_human_factors_if_ui(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    sw = ctx.query_payload.software_function_types
    hf = ctx.query_payload.human_factors
    if not any("software" in x.lower() for x in sw) and not ctx.query_payload.ai_ml.present:
        return []
    if hf.present:
        return []
    return [
        EvidenceGap(
            gap_id="L4-HF-001",
            category="human_factors",
            severity="informational",
            title="Human factors / usability evidence",
            rationale=(
                "Software or AI/ML-related function types were noted; if the device has a user interface, "
                "human factors validation may be expected in the submission."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-HF-001",
                    title="Human factors guidance",
                    snippet="Compare against FDA human factors guidance for the intended use and use environment.",
                    phrases=["human factors", "usability", "user interface", "operator"],
                )
            ],
        )
    ]


def rule_clinical_when_claimed(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    if not ctx.query_payload.validation_testing.clinical:
        return []
    return [
        EvidenceGap(
            gap_id="L4-CLIN-001",
            category="clinical",
            severity="informational",
            title="Clinical performance evidence",
            rationale=(
                "Clinical testing or clinical performance language was detected; ensure clinical study design "
                "and results are aligned with intended use and predicate comparison."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-CLIN-001",
                    title="Clinical performance",
                    snippet="Ensure clinical evidence is consistent with substantial equivalence arguments.",
                    phrases=["clinical", "study", "performance", "predicate"],
                )
            ],
        )
    ]


def rule_predicate_comparison_signal(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    """If there are predicate-like candidates but no predicate-comparison cue, flag comparison narrative gap."""
    if not (ctx.l3 and ctx.l3.similar_k510_records):
        return []
    qp = ctx.query_payload
    if (qp.intended_use_summary or "").lower().find("predicate") >= 0:
        return []
    return [
        EvidenceGap(
            gap_id="L4-PRED-001",
            category="predicate",
            severity="recommended",
            title="Predicate comparison narrative may need strengthening",
            rationale=(
                "Similar 510(k) candidates were retrieved, but the provided text did not clearly signal "
                "a predicate comparison rationale. Consider explicitly documenting substantial equivalence framing."
            ),
            citations=[
                _intake_anchor_or_static(
                    ctx,
                    rule_id="L4-PRED-001",
                    title="Predicate comparison framing",
                    snippet="Explicitly describe key similarities and controlled differences to candidate predicates.",
                    phrases=["predicate", "equivalence", "similar", "comparison"],
                )
            ],
        )
    ]


# Stable keys for selective execution (ablation / marginal value reports).
RULE_REGISTRY: list[tuple[str, Any]] = [
    ("rule_network_cyber_testing", rule_network_cyber_testing),
    ("rule_ai_ml_documentation", rule_ai_ml_documentation),
    ("rule_standards_consideration", rule_standards_consideration),
    ("rule_software_verification_when_software", rule_software_verification_when_software),
    ("rule_human_factors_if_ui", rule_human_factors_if_ui),
    ("rule_clinical_when_claimed", rule_clinical_when_claimed),
    ("rule_predicate_comparison_signal", rule_predicate_comparison_signal),
]

ALL_RULES: list[Any] = [fn for _, fn in RULE_REGISTRY]

RULE_KEYS: tuple[str, ...] = tuple(k for k, _ in RULE_REGISTRY)
