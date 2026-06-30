"""RegBuddy V2 named agents (typed service classes)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.schemas.device_match import DeviceMatchRequest
from app.schemas.v2 import (
    ClassificationCandidate,
    DeviceProfile,
    PredicateCandidate,
    PredicateComparisonRow,
    PredicateGapPacket,
    RedTeamFinding,
)
from app.services.device_match import match_device
from app.services.evidence_gap.engine import analyze_evidence_gaps
from app.services.evidence_gap.rules import RULES_VERSION
from app.services.retrieval.hybrid import RETRIEVAL_VERSION, hybrid_retrieve
from app.schemas.v2 import HybridRetrieveRequest


class IntakeAgent:
  def normalize(self, profile: DeviceProfile) -> DeviceProfile:
      return profile


class ClassificationAgent:
    def run(self, db: Session, profile: DeviceProfile, settings: Settings) -> list[ClassificationCandidate]:
        text = profile.combined_text or profile.fields.intended_use
        match = match_device(
            db,
            DeviceMatchRequest(intended_use=text, device_description=profile.fields.device_description, top_k=5),
            settings=settings,
        )
        candidates: list[ClassificationCandidate] = []
        for i, pc in enumerate(match.relevant_product_codes[:5]):
            candidates.append(
                ClassificationCandidate(
                    product_code=pc.product_code,
                    device_name=pc.device_name,
                    final_score=pc.score,
                    confidence_tier=pc.confidence_tier,
                    dissent=i >= 2,
                    citations=[{"source_type": "product_code", "source_id": pc.product_code, "snippet": pc.rationale}],
                )
            )
        return candidates


class PredicateAgent:
    def run(self, db: Session, profile: DeviceProfile, settings: Settings) -> tuple[list[PredicateCandidate], list[PredicateComparisonRow]]:
        text = profile.combined_text or profile.fields.intended_use
        match = match_device(
            db,
            DeviceMatchRequest(intended_use=text, device_description=profile.fields.device_description, top_k=10),
            settings=settings,
        )
        preds = [
            PredicateCandidate(
                k_number=k.k_number,
                device_name=k.device_name,
                final_score=k.score,
                confidence_tier=k.confidence_tier,
                assessment=k.predicate_candidate_assessment,
                citations=[{"source_type": "k510", "source_id": k.k_number, "snippet": k.rationale}],
            )
            for k in match.relevant_k510s[:10]
        ]
        table: list[PredicateComparisonRow] = []
        if preds:
            top = preds[0]
            table = [
                PredicateComparisonRow(
                    dimension="Intended use",
                    subject_device=profile.fields.intended_use[:500],
                    predicate_device=top.device_name or top.k_number,
                    similarity_note="Lexical and feature overlap per L3 match (not a legal predicate determination).",
                    citations=top.citations,
                ),
                PredicateComparisonRow(
                    dimension="Technological characteristics",
                    subject_device=profile.fields.software_function[:500] or profile.fields.device_description[:500],
                    predicate_device=top.assessment or "See 510(k) summary sections in source corpus.",
                    similarity_note="Compare software functions, inputs/outputs, and risk controls explicitly in final memo.",
                    citations=top.citations,
                ),
            ]
        return preds, table


class GuidanceAgent:
    def run(self, db: Session, profile: DeviceProfile) -> list[dict]:
        text = profile.combined_text or profile.fields.intended_use
        hits = hybrid_retrieve(db, HybridRetrieveRequest(query_text=text, corpus="guidance", top_k=5))
        return [h.model_dump() for h in hits]


class EvidenceGapAgent:
    def run(self, db: Session, profile: DeviceProfile, settings: Settings):
        _ = settings
        return analyze_evidence_gaps(
            db,
            intended_use=profile.fields.intended_use,
            device_description=profile.fields.device_description,
            tenant_id=None,
            intake_id=None,
            match_top_k=5,
        )


class DraftingAgent:
    def assemble(self, packet: PredicateGapPacket) -> PredicateGapPacket:
        gaps = packet.evidence_gaps.gaps if packet.evidence_gaps else []
        packet.memo_sections = {
            "executive_summary": (
                "This draft predicate and evidence-gap packet is generated from source-grounded retrieval "
                "and deterministic L4 rules. Human review is required before treating any conclusion as final."
            ),
            "predicate_strategy": "\n".join(
                f"- {p.k_number}: {p.assessment or p.device_name} (score={p.final_score})"
                for p in packet.predicate_candidates[:5]
            )
            or "Insufficient evidence: no predicate candidates ranked.",
            "evidence_gaps": "\n".join(f"- [{g.gap_id}] {g.title}" for g in gaps) or "No gaps triggered.",
        }
        packet.reviewer_checklist = [
            "Confirm intended use and indications match uploaded artifacts.",
            "Verify predicate comparison table against selected predicate 510(k) summary.",
            "Validate each evidence gap citation supports the surfaced gap.",
            "Record accept/edit/reject per section before export.",
        ]
        return packet


class RedTeamAgent:
    def challenge(self, packet: PredicateGapPacket) -> list[RedTeamFinding]:
        findings: list[RedTeamFinding] = []
        if not packet.predicate_candidates:
            findings.append(
                RedTeamFinding(
                    severity="warning",
                    section_key="predicate_strategy",
                    message="No predicate candidates returned; packet should state insufficient evidence.",
                )
            )
        if packet.evidence_gaps:
            for gap in packet.evidence_gaps.gaps:
                static_only = all(c.anchor_mode == "rule_static" for c in gap.citations)
                if static_only:
                    findings.append(
                        RedTeamFinding(
                            severity="warning",
                            section_key="evidence_gaps",
                            message=f"Gap {gap.gap_id} has only static citations.",
                            rule_id=gap.gap_id,
                        )
                    )
        for pc in packet.classification_candidates:
            if pc.confidence_tier == "high" and pc.dissent is False and len(packet.classification_candidates) < 2:
                findings.append(
                    RedTeamFinding(
                        severity="info",
                        section_key="classification",
                        message="Single high-confidence product code without dissenting alternative documented.",
                    )
                )
        packet.red_team_findings = findings
        if any(f.severity == "critical" for f in findings):
            packet.status = "blocked"
        else:
            packet.status = "needs_review"
        return findings
