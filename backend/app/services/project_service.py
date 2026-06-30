"""V2 project and profile persistence."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.device_intake import DeviceIntake
from app.models.v2_project import DeviceProfile as DeviceProfileORM
from app.models.v2_project import PacketSnapshot, Project, WorkflowRun
from app.schemas.v2 import DeviceProfile, DeviceProfileFields, FieldProvenance, ProfileResponse, ProjectResponse
from app.services.feature_extractors.pipeline import extract_from_text
from app.core.config import get_settings


def create_project(db: Session, *, tenant_id: str, name: str) -> Project:
    project = Project(id=str(uuid.uuid4()), tenant_id=tenant_id.strip(), name=name.strip() or "Untitled project")
    db.add(project)
    db.flush()
    return project


def get_project_for_tenant(db: Session, project_id: str, tenant_id: str) -> Project | None:
    return db.execute(
        select(Project).where(Project.id == project_id, Project.tenant_id == tenant_id.strip())
    ).scalar_one_or_none()


def list_projects_for_tenant(db: Session, tenant_id: str) -> list[Project]:
    return list(
        db.execute(
            select(Project).where(Project.tenant_id == tenant_id.strip()).order_by(desc(Project.updated_at))
        ).scalars()
    )


def project_response(db: Session, project: Project) -> ProjectResponse:
    latest_profile = db.execute(
        select(DeviceProfileORM)
        .where(DeviceProfileORM.project_id == project.id)
        .order_by(desc(DeviceProfileORM.version))
        .limit(1)
    ).scalar_one_or_none()
    latest_run = db.execute(
        select(WorkflowRun).where(WorkflowRun.project_id == project.id).order_by(desc(WorkflowRun.started_at)).limit(1)
    ).scalar_one_or_none()
    latest_packet = db.execute(
        select(PacketSnapshot)
        .where(PacketSnapshot.project_id == project.id)
        .order_by(desc(PacketSnapshot.created_at))
        .limit(1)
    ).scalar_one_or_none()
    return ProjectResponse(
        id=project.id,
        tenant_id=project.tenant_id,
        name=project.name,
        status=project.status,
        created_at=project.created_at,
        updated_at=project.updated_at,
        latest_profile_version=latest_profile.version if latest_profile else None,
        latest_run_status=latest_run.status if latest_run else None,
        latest_packet_status=latest_packet.status if latest_packet else None,
    )


def _fields_from_text(text: str) -> tuple[DeviceProfileFields, dict[str, FieldProvenance]]:
    settings = get_settings()
    features = extract_from_text(text)
    fields = DeviceProfileFields(
        device_description=text[:4000],
        intended_use=(features.intended_use_summary or text[:2000]),
        software_function=", ".join(features.software_function_types or [])[:1000],
    )
    provenance = {
        k: FieldProvenance(source="extracted", confidence=0.5)
        for k in fields.model_dump()
        if getattr(fields, k)
    }
    _ = settings
    return fields, provenance


def save_device_profile(
    db: Session,
    *,
    project: Project,
    fields: DeviceProfileFields | None = None,
    paste_text: str | None = None,
    asserted: bool = False,
    source_intake_id: str | None = None,
) -> DeviceProfileORM:
    latest = db.execute(
        select(DeviceProfileORM)
        .where(DeviceProfileORM.project_id == project.id)
        .order_by(desc(DeviceProfileORM.version))
        .limit(1)
    ).scalar_one_or_none()
    version = (latest.version + 1) if latest else 1

    provenance: dict[str, FieldProvenance] = {}
    if fields is None:
        fields, provenance = _fields_from_text(paste_text or "")
    elif asserted:
        provenance = {k: FieldProvenance(source="asserted") for k, v in fields.model_dump().items() if v}

    combined_parts = [paste_text or ""]
    for v in fields.model_dump().values():
        if v:
            combined_parts.append(str(v))
    combined_text = "\n\n".join(p for p in combined_parts if p.strip())

    profile = DeviceProfile(
        fields=fields,
        provenance=provenance,
        combined_text=combined_text,
        extractor_version=get_settings().extractor_version,
    )
    row = DeviceProfileORM(
        id=str(uuid.uuid4()),
        project_id=project.id,
        version=version,
        profile_json=profile.model_dump(mode="json"),
        extractor_version=profile.extractor_version,
        source_intake_id=source_intake_id,
    )
    db.add(row)
    project.updated_at = datetime.now(timezone.utc)
    db.flush()
    return row


def latest_profile(db: Session, project_id: str) -> DeviceProfileORM | None:
    return db.execute(
        select(DeviceProfileORM)
        .where(DeviceProfileORM.project_id == project_id)
        .order_by(desc(DeviceProfileORM.version))
        .limit(1)
    ).scalar_one_or_none()


def profile_response(row: DeviceProfileORM) -> ProfileResponse:
    profile = DeviceProfile.model_validate(row.profile_json)
    return ProfileResponse(
        id=row.id,
        project_id=row.project_id,
        version=row.version,
        profile=profile,
        source_intake_id=row.source_intake_id,
        created_at=row.created_at,
    )


def link_intake_to_project(db: Session, intake: DeviceIntake, project: Project) -> DeviceProfileORM:
    text = intake.combined_text or ""
    fields = DeviceProfileFields(device_description=text, intended_use=text)
    return save_device_profile(
        db,
        project=project,
        fields=fields,
        paste_text=text,
        source_intake_id=intake.id,
    )
