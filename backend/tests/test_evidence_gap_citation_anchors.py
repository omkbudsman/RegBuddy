"""Integration: L4 returns anchored citations when intake chunks exist."""

import os
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.device_intake import DeviceIntake
from app.services.chunking import build_chunks_for_sections, replace_entity_chunks
from app.services.evidence_gap.engine import analyze_evidence_gaps

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_INTEGRATION_TESTS"),
    reason="Set RUN_INTEGRATION_TESTS=1 (requires Postgres + migrations).",
)


def test_l4_anchor_from_intake_chunks() -> None:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy",
    )
    engine = create_engine(url)
    intake_id = str(uuid.uuid4())
    tenant_id = f"tenant-{uuid.uuid4().hex[:8]}"
    text = (
        "This software medical device uses cloud connectivity and wireless interface for clinicians. "
        "No explicit threat model, vulnerability workflow, or security verification evidence is included."
    )
    with Session(engine) as db:
        db.add(DeviceIntake(id=intake_id, tenant_id=tenant_id, status="active", combined_text=text))
        chunks = build_chunks_for_sections([("combined_text", text)])
        replace_entity_chunks(
            db,
            entity_type="device_intake",
            entity_id=intake_id,
            source_document_id=None,
            chunks=chunks,
        )
        db.commit()

        out = analyze_evidence_gaps(
            db,
            intended_use="",
            device_description="",
            tenant_id=tenant_id,
            intake_id=intake_id,
            match_top_k=3,
        )
        assert out.gaps
        target = next((g for g in out.gaps if g.gap_id == "L4-NET-CYBER-001"), None)
        assert target is not None
        anchored = [c for c in target.citations if c.chunk_id]
        assert anchored, "expected at least one anchored citation"
        assert anchored[0].anchor_mode in {"exact_phrase", "section_match"}
