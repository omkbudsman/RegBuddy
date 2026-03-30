"""User document intake (uploads) — tenant-scoped; requires S3 for blobs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_db, get_settings_dep, get_tenant_principal, resolve_intake_tenant_id
from app.core.config import Settings
from app.schemas.intake import IntakeCreateResponse, IntakeDetailResponse
from app.services.audit_log import record_audit
from app.services.auth_jwt import TenantPrincipal
from app.services.intake_export import build_intake_export_zip
from app.services.intake_service import (
    add_document_from_upload,
    create_intake,
    intake_detail,
    purge_intake,
    read_upload_stream,
)
router = APIRouter(prefix="/intakes", tags=["intakes"])


@router.post("", response_model=IntakeCreateResponse)
def post_create_intake(
    request: Request,
    tenant_id: str | None = Form(None, max_length=256),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> IntakeCreateResponse:
    tid = resolve_intake_tenant_id(settings, principal, tenant_id)
    intake = create_intake(db, tid)
    record_audit(
        db,
        tenant_id=tid,
        action="intake.create",
        resource_type="intake",
        resource_id=intake.id,
        actor_sub=principal.subject if principal else None,
        path=str(request.url.path),
        client_ip=client_ip(request),
        detail={},
    )
    db.commit()
    return IntakeCreateResponse(intake_id=intake.id, tenant_id=intake.tenant_id)


@router.post("/{intake_id}/documents", status_code=201)
def post_intake_document(
    request: Request,
    intake_id: str,
    tenant_id: str | None = Form(None, max_length=256),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> dict[str, str | int]:
    tid = resolve_intake_tenant_id(settings, principal, tenant_id)
    try:
        body = read_upload_stream(file.file, max_bytes=settings.intake_max_upload_bytes)
    except ValueError:
        raise HTTPException(status_code=413, detail="File exceeds INTAKE_MAX_UPLOAD_BYTES") from None
    mime = file.content_type or "application/octet-stream"
    try:
        doc = add_document_from_upload(
            db,
            intake_id=intake_id,
            tenant_id=tid,
            filename=file.filename or "upload",
            mime_type=mime,
            file_body=body,
        )
        record_audit(
            db,
            tenant_id=tid,
            action="intake.document.upload",
            resource_type="intake",
            resource_id=intake_id,
            actor_sub=principal.subject if principal else None,
            path=str(request.url.path),
            client_ip=client_ip(request),
            detail={"document_id": doc.id, "filename": doc.original_filename},
        )
        db.commit()
    except ValueError as e:
        code = str(e)
        if code == "intake_not_found":
            raise HTTPException(status_code=404, detail="Intake not found for tenant") from None
        if code == "file_too_large":
            raise HTTPException(status_code=413, detail="File exceeds INTAKE_MAX_UPLOAD_BYTES") from None
        if code == "mime_not_allowed":
            raise HTTPException(status_code=415, detail="MIME type not allowed for intake") from None
        if code == "s3_not_configured":
            raise HTTPException(
                status_code=503,
                detail="Object storage not configured; set S3_* for intake uploads.",
            ) from None
        raise HTTPException(status_code=400, detail=code) from None
    return {"document_id": doc.id, "parse_status": doc.parse_status}


@router.get("/{intake_id}", response_model=IntakeDetailResponse)
def get_intake(
    intake_id: str,
    tenant_id: str | None = Query(None, max_length=256),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> IntakeDetailResponse:
    tid = resolve_intake_tenant_id(settings, principal, tenant_id)
    out = intake_detail(db, intake_id, tid)
    if out is None:
        raise HTTPException(status_code=404, detail="Intake not found for tenant")
    return out


@router.get("/{intake_id}/export")
def get_intake_export(
    request: Request,
    intake_id: str,
    tenant_id: str | None = Query(None, max_length=256),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> StreamingResponse:
    tid = resolve_intake_tenant_id(settings, principal, tenant_id)
    try:
        data = build_intake_export_zip(db, tenant_id=tid, intake_id=intake_id)
    except ValueError as e:
        msg = str(e)
        if msg == "intake_not_found":
            raise HTTPException(status_code=404, detail="Intake not found for tenant") from None
        if msg == "no_text":
            raise HTTPException(
                status_code=400,
                detail="Intake has no extracted text yet; upload at least one parseable document.",
            ) from None
        raise HTTPException(status_code=400, detail=msg) from None
    record_audit(
        db,
        tenant_id=tid,
        action="intake.export",
        resource_type="intake",
        resource_id=intake_id,
        actor_sub=principal.subject if principal else None,
        path=str(request.url.path),
        client_ip=client_ip(request),
        detail={"bytes": len(data)},
    )
    db.commit()
    fname = f"regbuddy-intake-{intake_id}.zip"
    return StreamingResponse(
        iter([data]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.delete("/{intake_id}", status_code=204)
def delete_intake(
    request: Request,
    intake_id: str,
    tenant_id: str | None = Query(None, max_length=256),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    principal: TenantPrincipal | None = Depends(get_tenant_principal),
) -> None:
    tid = resolve_intake_tenant_id(settings, principal, tenant_id)
    ok = purge_intake(db, tid, intake_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Intake not found for tenant")
    record_audit(
        db,
        tenant_id=tid,
        action="intake.delete",
        resource_type="intake",
        resource_id=intake_id,
        actor_sub=principal.subject if principal else None,
        path=str(request.url.path),
        client_ip=client_ip(request),
        detail={},
    )
    db.commit()
