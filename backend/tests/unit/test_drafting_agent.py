"""Unit tests for drafting and red-team agents."""

from app.agents import DraftingAgent, RedTeamAgent
from app.schemas.v2 import ClassificationCandidate, DeviceProfile, DeviceProfileFields, PredicateGapPacket


def test_drafting_agent_populates_memo():
    packet = PredicateGapPacket(
        project_id="p1",
        workflow_run_id="r1",
        device_profile=DeviceProfile(fields=DeviceProfileFields(intended_use="test")),
        classification_candidates=[
            ClassificationCandidate(product_code="DQY", final_score=0.5, confidence_tier="medium")
        ],
    )
    out = DraftingAgent().assemble(packet)
    assert "executive_summary" in out.memo_sections
    assert out.reviewer_checklist


def test_red_team_flags_no_predicates():
    packet = PredicateGapPacket(
        project_id="p1",
        workflow_run_id="r1",
        device_profile=DeviceProfile(fields=DeviceProfileFields()),
        predicate_candidates=[],
    )
    findings = RedTeamAgent().challenge(packet)
    assert any("predicate" in f.message.lower() for f in findings)
