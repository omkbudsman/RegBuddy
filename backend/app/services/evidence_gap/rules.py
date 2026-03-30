"""Deterministic L4 rules; each returns zero or more EvidenceGap dicts."""

from __future__ import annotations

from typing import Any

from app.schemas.evidence_gap import EvidenceGap, GapCitation
from app.services.evidence_gap.context import EvidenceGapContext

RULES_VERSION = "1.0.1"


def _static_citation(rule_id: str, title: str, snippet: str) -> GapCitation:
    return GapCitation(
        source_type="static",
        source_id=None,
        title=title,
        snippet=snippet,
        rule_id=rule_id,
    )


def rule_network_cyber_testing(ctx: EvidenceGapContext) -> list[EvidenceGap]:
    nc = ctx.query_payload.network_cloud
    vt = ctx.query_payload.validation_testing
    if not (nc.network_connected or nc.cloud_backend or nc.wireless_interface):
        return []
    if vt.cybersecurity_testing:
        return []
    gid = None
    title = None
    if ctx.l3 and ctx.l3.relevant_guidance:
        g0 = ctx.l3.relevant_guidance[0]
        gid = g0.guidance_id
        title = g0.title
    cites = [
        _static_citation(
            "L4-NET-CYBER-001",
            "FDA cybersecurity and software documentation expectations",
            "Network-connected or cloud SaMD typically requires cybersecurity documentation and verification evidence in the submission.",
        )
    ]
    if gid:
        cites.append(
            GapCitation(
                source_type="guidance",
                source_id=gid,
                title=title,
                snippet=None,
                rule_id="L4-NET-CYBER-001",
            )
        )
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
                _static_citation(
                    "L4-AIML-001",
                    "FDA SaMD / AI-ML policy documents",
                    "Review current FDA guidance on machine learning-enabled device software functions and predetermined change control plans where applicable.",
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
                _static_citation(
                    "L4-STD-001",
                    "Consensus standards",
                    "Consider documenting alignment with recognized standards appropriate to software lifecycle and risk management.",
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
                _static_citation(
                    "L4-SWVER-001",
                    "Software verification and validation",
                    "Ensure software verification and validation (including testing) are described consistently "
                    "with IEC 62304 expectations and risk controls.",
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
                _static_citation(
                    "L4-HF-001",
                    "Human factors guidance",
                    "Compare against FDA human factors guidance for the intended use and use environment.",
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
                _static_citation(
                    "L4-CLIN-001",
                    "Clinical performance",
                    "Ensure clinical evidence is consistent with substantial equivalence arguments.",
                )
            ],
        )
    ]


ALL_RULES: list[Any] = [
    rule_network_cyber_testing,
    rule_ai_ml_documentation,
    rule_standards_consideration,
    rule_software_verification_when_software,
    rule_human_factors_if_ui,
    rule_clinical_when_claimed,
]
