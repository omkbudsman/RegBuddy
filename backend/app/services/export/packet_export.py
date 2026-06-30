"""V2 predicate-gap packet ZIP export."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.v2_project import PacketSnapshot
from app.schemas.v2 import PredicateGapPacket
from app.services.review.controller import export_allowed, latest_packet


def _render_markdown(packet: PredicateGapPacket) -> str:
    lines = [
        "# RegBuddy V2 — Predicate + Evidence-Gap Packet",
        "",
        f"**Project:** {packet.project_id}",
        f"**Status:** {packet.status}",
        "",
        "## Version manifest",
        "",
    ]
    for k, v in packet.version_manifest.items():
        lines.append(f"- **{k}:** {v}")
    lines.extend(["", "## Executive summary", "", packet.memo_sections.get("executive_summary", "")])
    lines.extend(["", "## Predicate strategy", "", packet.memo_sections.get("predicate_strategy", "")])
    lines.extend(["", "## Evidence gaps", "", packet.memo_sections.get("evidence_gaps", "")])
    lines.extend(["", "## Reviewer checklist", ""])
    for item in packet.reviewer_checklist:
        lines.append(f"- {item}")
    if packet.red_team_findings:
        lines.extend(["", "## Red-team findings", ""])
        for f in packet.red_team_findings:
            lines.append(f"- [{f.severity}] {f.section_key}: {f.message}")
    lines.extend(
        [
            "",
            "---",
            "*This packet is decision-support only; not legal or regulatory advice. Human review required.*",
        ]
    )
    return "\n".join(lines)


def build_packet_export_zip(db: Session, project_id: str) -> tuple[bytes, str]:
    snap = latest_packet(db, project_id)
    if snap is None:
        raise ValueError("No packet to export")
    if not export_allowed(db, project_id):
        raise PermissionError("Export blocked until all required sections are accepted")

    packet = PredicateGapPacket.model_validate(snap.packet_json)
    memo = _render_markdown(packet)
    manifest = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "project_id": project_id,
        "packet_status": snap.status,
        "version_manifest": packet.version_manifest,
        "export_hash": snap.export_hash,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("packet.json", json.dumps(packet.model_dump(mode="json"), indent=2))
        zf.writestr("predicate_gap_memo.md", memo)
        zf.writestr("manifest.json", json.dumps(manifest, indent=2))
    content = buf.getvalue()
    filename = f"regbuddy-v2-packet-{project_id[:8]}.zip"
    return content, filename
