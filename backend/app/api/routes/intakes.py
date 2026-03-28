"""User document intake (uploads) — tenant-scoped; requires S3 for blobs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.intake import IntakeCreateResponse, IntakeDetailResponse
from app.services.intake_service import (
    add_document_from_upload,
    create_intake,
    intake_detail,
    read_upload_stream,
)
from app.core.config import get_settings

router = APIRouter(prefix="/intakes", tags=["intakes"])


@router.post("", response_model=IntakeCreateResponse)
def post_create_intake(
    tenant_id: str = Form(..., min_length=1, max_length=256),
    db: Session = Depends(get_db),
) -> IntakeCreateResponse:
    intake = create_intake(db, tenant_id)
    db.commit()
    return IntakeCreateResponse(intake_id=intake.id, tenant_id=intake.tenant_id)


@router.post("/{intake_id}/documents", status_code=201)
def post_intake_document(
    intake_id: str,
    tenant_id: str = Form(..., min_length=1, max_length=256),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    settings = get_settings()
    try:
        body = read_upload_stream(file.file, max_bytes=settings.intake_max_upload_bytes)
    except ValueError:
        raise HTTPException(status_code=413, detail="File exceeds INTAKE_MAX_UPLOAD_BYTES") from None
    mime = file.content_type or "application/octet-stream"
    try:
        doc = add_document_from_upload(
            db,
            intake_id=intake_id,
            tenant_id=tenant_id,
            filename=file.filename or "upload",
            mime_type=mime,
            file_body=body,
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
    tenant_id: str,
    db: Session = Depends(get_db),
) -> IntakeDetailResponse:
    out = intake_detail(db, intake_id, tenant_id)
    if out is None:
        raise HTTPException(status_code=404, detail="Intake not found for tenant")
    return out
