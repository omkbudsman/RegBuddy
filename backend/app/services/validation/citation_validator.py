"""Citation validation helpers for red-team agent."""

from __future__ import annotations

from app.schemas.v2 import PredicateGapPacket, RedTeamFinding


def validate_packet_citations(packet: PredicateGapPacket) -> list[RedTeamFinding]:
    findings: list[RedTeamFinding] = []
    if packet.evidence_gaps:
        for gap in packet.evidence_gaps.gaps:
            if not gap.citations:
                findings.append(
                    RedTeamFinding(
                        severity="critical",
                        section_key="evidence_gaps",
                        message=f"Gap {gap.gap_id} has no citations.",
                        rule_id=gap.gap_id,
                    )
                )
    return findings
