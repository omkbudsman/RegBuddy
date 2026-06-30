"""V2 packet workflow orchestrator."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.agents import (
    ClassificationAgent,
    DraftingAgent,
    EvidenceGapAgent,
    GuidanceAgent,
    IntakeAgent,
    PredicateAgent,
    RedTeamAgent,
)
from app.core.config import Settings
from app.models.v2_project import AgentOutput, PacketSnapshot, Project, WorkflowRun
from app.schemas.device_match import DeviceMatchRequest
from app.schemas.v2 import DeviceProfile, PredicateGapPacket
from app.services.device_match import match_device
from app.services.evidence_gap.rules import RULES_VERSION
from app.services.graph.builder import build_graph_from_packet
from app.services.project_service import latest_profile
from app.services.retrieval.hybrid import RETRIEVAL_VERSION


class PacketWorkflowOrchestrator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.intake = IntakeAgent()
        self.classification = ClassificationAgent()
        self.predicate = PredicateAgent()
        self.guidance = GuidanceAgent()
        self.gap = EvidenceGapAgent()
        self.drafting = DraftingAgent()
        self.red_team = RedTeamAgent()

    def run(self, db: Session, project: Project) -> tuple[WorkflowRun, PredicateGapPacket]:
        profile_row = latest_profile(db, project.id)
        if profile_row is None:
            raise ValueError("Project has no device profile; submit intake first.")

        profile = DeviceProfile.model_validate(profile_row.profile_json)
        run = WorkflowRun(
            id=str(uuid.uuid4()),
            project_id=project.id,
            run_type="full_packet",
            status="running",
            rules_version=RULES_VERSION,
            retrieval_version=RETRIEVAL_VERSION,
            started_at=datetime.now(timezone.utc),
            steps_json={"steps": []},
        )
        db.add(run)
        project.status = "running"
        db.flush()

        steps: list[dict[str, Any]] = []

        def _step(name: str, fn):
            started = datetime.now(timezone.utc)
            result = fn()
            steps.append({"agent": name, "started_at": started.isoformat(), "status": "ok"})
            return result

        profile = _step("intake", lambda: self.intake.normalize(profile))
        class_cands = _step("classification", lambda: self.classification.run(db, profile, self.settings))
        pred_cands, comp_table = _step("predicate", lambda: self.predicate.run(db, profile, self.settings))
        guidance_hits = _step("guidance", lambda: self.guidance.run(db, profile))
        gaps = _step("evidence_gap", lambda: self.gap.run(db, profile, self.settings))
        match = match_device(
            db,
            DeviceMatchRequest(
                intended_use=profile.fields.intended_use,
                device_description=profile.fields.device_description,
                top_k=10,
            ),
            settings=self.settings,
        )

        packet = PredicateGapPacket(
            project_id=project.id,
            workflow_run_id=run.id,
            device_profile=profile,
            classification_candidates=class_cands,
            predicate_candidates=pred_cands,
            predicate_comparison_table=comp_table,
            evidence_gaps=gaps,
            device_match=match,
            version_manifest={
                "rules_version": RULES_VERSION,
                "retrieval_version": RETRIEVAL_VERSION,
                "extractor_version": profile.extractor_version or self.settings.extractor_version,
                "guidance_hits": str(len(guidance_hits)),
            },
        )
        packet = _step("drafting", lambda: self.drafting.assemble(packet))
        _step("red_team", lambda: self.red_team.challenge(packet))

        for agent_name, payload, schema in [
            ("classification", [c.model_dump() for c in class_cands], "classification_candidates"),
            ("predicate", [p.model_dump() for p in pred_cands], "predicate_candidates"),
            ("guidance", guidance_hits, "guidance_hits"),
            ("evidence_gap", gaps.model_dump(mode="json"), "evidence_gaps"),
            ("packet", packet.model_dump(mode="json"), "predicate_gap_packet"),
        ]:
            db.add(
                AgentOutput(
                    id=str(uuid.uuid4()),
                    workflow_run_id=run.id,
                    agent_name=agent_name,
                    output_schema=schema,
                    payload_json=payload if isinstance(payload, dict) else {"items": payload},
                )
            )

        build_graph_from_packet(db, project.id, packet)
        snapshot = PacketSnapshot(
            id=str(uuid.uuid4()),
            project_id=project.id,
            workflow_run_id=run.id,
            status=packet.status,
            packet_json=packet.model_dump(mode="json"),
        )
        db.add(snapshot)
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        run.steps_json = {"steps": steps}
        project.status = "needs_review" if packet.status == "needs_review" else packet.status
        db.flush()
        return run, packet
