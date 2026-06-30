"""Human review controller for V2 packets."""

from __future__ import annotations

import hashlib
import json
import uuid

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.v2_project import PacketSnapshot, Project, ReviewDecision
from app.schemas.v2 import ReviewDecisionRequest, ReviewDecisionResponse


def _hash_packet(packet_json: dict) -> str:
    return hashlib.sha256(json.dumps(packet_json, sort_keys=True).encode()).hexdigest()


def latest_packet(db: Session, project_id: str) -> PacketSnapshot | None:
    return db.execute(
        select(PacketSnapshot)
        .where(PacketSnapshot.project_id == project_id)
        .order_by(desc(PacketSnapshot.created_at))
        .limit(1)
    ).scalar_one_or_none()


def record_review(
    db: Session,
    project: Project,
    body: ReviewDecisionRequest,
) -> ReviewDecisionResponse:
    snap = latest_packet(db, project.id)
    if snap is None:
        raise ValueError("No packet snapshot to review")

    prior_hash = snap.export_hash or _hash_packet(snap.packet_json)
    packet = dict(snap.packet_json)
    if body.action == "edit" and body.edited_content:
        memo = packet.setdefault("memo_sections", {})
        memo[body.section_key] = body.edited_content
    elif body.action == "reject":
        packet["status"] = "blocked"

    new_hash = _hash_packet(packet)
    snap.packet_json = packet
    snap.export_hash = new_hash
    if body.action == "accept":
        reviewed = packet.get("reviewed_sections", [])
        if body.section_key not in reviewed:
            reviewed.append(body.section_key)
        packet["reviewed_sections"] = reviewed
        snap.packet_json = packet
        required = {"executive_summary", "predicate_strategy", "evidence_gaps"}
        if required.issubset(set(reviewed)):
            snap.status = "approved"
            project.status = "approved"
    elif body.action == "reject":
        snap.status = "blocked"
        project.status = "needs_review"

    row = ReviewDecision(
        id=str(uuid.uuid4()),
        project_id=project.id,
        section_key=body.section_key,
        action=body.action,
        editor_user_id=body.editor_user_id,
        prior_hash=prior_hash,
        new_hash=new_hash,
        notes=body.notes,
    )
    db.add(row)
    db.flush()
    return ReviewDecisionResponse(
        id=row.id,
        section_key=row.section_key,
        action=row.action,
        prior_hash=row.prior_hash,
        new_hash=row.new_hash,
        created_at=row.created_at,
    )


def export_allowed(db: Session, project_id: str) -> bool:
    snap = latest_packet(db, project_id)
    return snap is not None and snap.status == "approved"
