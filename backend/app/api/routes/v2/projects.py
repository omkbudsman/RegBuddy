"""V2 project API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_db, get_settings_dep, get_tenant_principal, resolve_intake_tenant_id
from app.core.config import Settings
from app.models.v2_project import GraphEdge, GraphEntity, WorkflowRun
from app.schemas.v2 import (
    GraphEdgeResponse,
    GraphEntityResponse,
    GraphResponse,
    HybridRetrieveRequest,
    ProfileResponse,
    ProjectCreateRequest,
    ProjectIntakeRequest,
    ProjectResponse,
    ProjectUpdateRequest,
    RetrievalHit,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    WorkflowRunResponse,
)
from app.schemas.v2 import PredicateGapPacket
from app.services.audit_log import record_audit
from app.services.auth_jwt import TenantPrincipal
from app.services.export.packet_export import build_packet_export_zip
from app.services.intake_service import create_intake
from app.services.project_service import (
    create_project,
    get_project_for_tenant,
    list_projects_for_tenant,
    profile_response,
    project_response,
    save_device_profile,
    latest_profile,
)
from app.services.review.controller import latest_packet, record_review
from app.services.retrieval.hybrid import hybrid_retrieve
from app.workflows.orchestrator import PacketWorkflowOrchestrator
from sqlalchemy import desc, select

router = APIRouter(prefix="/v2", tags=["v2"])


def _tid(settings: Settings, principal: TenantPrincipal | None, tenant_id: str | None) -> str:
    return resolve_intake_tenant_id(settings, principal, tenant_id)


@router.post("/projects", response_model=ProjectResponse)
def post_project(
    body: ProjectCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ProjectResponse:
    tid = _tid(settings, principal, body.tenant_id)
    project = create_project(db, tenant_id=tid, name=body.name)
    record_audit(
        db,
        tenant_id=tid,
        action="v2.project.create",
        resource_type="project",
        resource_id=project.id,
        actor_sub=principal.subject if principal else None,
        path=str(request.url.path),
        client_ip=client_ip(request),
        detail={"name": body.name},
    )
    db.commit()
    return project_response(db, project)


@router.get("/projects", response_model=list[ProjectResponse])
def list_projects(
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> list[ProjectResponse]:
    tid = _tid(settings, principal, tenant_id)
    return [project_response(db, p) for p in list_projects_for_tenant(db, tid)]


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ProjectResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project_response(db, project)


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
def patch_project(
    project_id: str,
    body: ProjectUpdateRequest,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ProjectResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if body.name is not None:
        project.name = body.name
    if body.status is not None:
        project.status = body.status
    db.commit()
    return project_response(db, project)


@router.post("/projects/{project_id}/intake", response_model=ProfileResponse)
def post_project_intake(
    project_id: str,
    body: ProjectIntakeRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ProfileResponse:
    tid = _tid(settings, principal, body.tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    intake = create_intake(db, tid)
    row = save_device_profile(
        db,
        project=project,
        fields=body.fields,
        paste_text=body.paste_text,
        asserted=body.fields is not None,
        source_intake_id=intake.id,
    )
    db.commit()
    return profile_response(row)


@router.get("/projects/{project_id}/profile", response_model=ProfileResponse)
def get_profile(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ProfileResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    row = latest_profile(db, project_id)
    if row is None:
        raise HTTPException(status_code=404, detail="No profile")
    return profile_response(row)


@router.post("/projects/{project_id}/run", response_model=PredicateGapPacket)
def post_run(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> PredicateGapPacket:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    orchestrator = PacketWorkflowOrchestrator(settings)
    try:
        _run, packet = orchestrator.run(db, project)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    db.commit()
    return packet


@router.get("/projects/{project_id}/runs/{run_id}", response_model=WorkflowRunResponse)
def get_run(
    project_id: str,
    run_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> WorkflowRunResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    run = db.execute(
        select(WorkflowRun).where(WorkflowRun.id == run_id, WorkflowRun.project_id == project_id)
    ).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    _ = tid
    return WorkflowRunResponse(
        id=run.id,
        project_id=run.project_id,
        run_type=run.run_type,
        status=run.status,
        steps_json=run.steps_json,
        rules_version=run.rules_version,
        retrieval_version=run.retrieval_version,
        started_at=run.started_at,
        completed_at=run.completed_at,
    )


@router.get("/projects/{project_id}/graph", response_model=GraphResponse)
def get_graph(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> GraphResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    entities = db.execute(select(GraphEntity).where(GraphEntity.project_id == project_id)).scalars().all()
    edges = db.execute(select(GraphEdge).where(GraphEdge.project_id == project_id)).scalars().all()
    return GraphResponse(
        entities=[
            GraphEntityResponse(
                id=e.id,
                entity_type=e.entity_type,
                external_ref=e.external_ref,
                label=e.label,
                properties_json=e.properties_json,
                source_agent=e.source_agent,
            )
            for e in entities
        ],
        edges=[
            GraphEdgeResponse(
                id=e.id,
                from_entity_id=e.from_entity_id,
                to_entity_id=e.to_entity_id,
                edge_type=e.edge_type,
                weight=e.weight,
                citation_refs=e.citation_refs,
            )
            for e in edges
        ],
    )


@router.get("/projects/{project_id}/packet", response_model=PredicateGapPacket)
def get_packet(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> PredicateGapPacket:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    snap = latest_packet(db, project_id)
    if snap is None:
        raise HTTPException(status_code=404, detail="No packet")
    return PredicateGapPacket.model_validate(snap.packet_json)


@router.post("/projects/{project_id}/review", response_model=ReviewDecisionResponse)
def post_review(
    project_id: str,
    body: ReviewDecisionRequest,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> ReviewDecisionResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        resp = record_review(db, project, body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    db.commit()
    return resp


@router.get("/projects/{project_id}/export")
def get_export(
    project_id: str,
    tenant_id: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> StreamingResponse:
    tid = _tid(settings, principal, tenant_id)
    project = get_project_for_tenant(db, project_id, tid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        content, filename = build_packet_export_zip(db, project_id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from None
    return StreamingResponse(
        iter([content]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/retrieve", response_model=list[RetrievalHit])
def post_retrieve(
    body: HybridRetrieveRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> list[RetrievalHit]:
    return hybrid_retrieve(db, body, settings=settings)
