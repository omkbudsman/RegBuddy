"""Create intakes, store uploads in S3, extract text, maintain combined_text."""

from __future__ import annotations

import hashlib
import uuid
from typing import BinaryIO

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.device_intake import DeviceIntake
from app.models.intake_document import IntakeDocument
from app.models.regulatory_feature import RegulatoryFeature
from app.models.text_chunk import TextChunk
from app.services.chunking import build_chunks_for_sections, replace_entity_chunks
from app.schemas.regulatory_features import EntityType
from app.schemas.intake import IntakeDetailResponse, IntakeDocumentInfo
from app.storage.s3 import get_storage
from parsers.docx_text import extract_text_from_docx
from parsers.pdf_text import extract_text_from_pdf


def _allowed_mimes(settings: Settings) -> set[str]:
    return {m.strip().lower() for m in settings.intake_allowed_mime_types.split(",") if m.strip()}


def _intake_object_key(tenant_id: str, intake_id: str, doc_uuid: str, suffix: str) -> str:
    settings = get_settings()
    base = settings.intake_s3_key_prefix.strip().strip("/")
    return f"{base}/{tenant_id}/{intake_id}/docs/{doc_uuid}/{suffix}"


def create_intake(db: Session, tenant_id: str) -> DeviceIntake:
    tid = tenant_id.strip()
    intake = DeviceIntake(id=str(uuid.uuid4()), tenant_id=tid, status="active")
    db.add(intake)
    db.flush()
    return intake


def get_intake_for_tenant(db: Session, intake_id: str, tenant_id: str) -> DeviceIntake | None:
    tid = tenant_id.strip()
    return db.execute(
        select(DeviceIntake).where(
            DeviceIntake.id == intake_id.strip(),
            DeviceIntake.tenant_id == tid,
        )
    ).scalar_one_or_none()


def _extract_bytes(data: bytes, mime: str) -> tuple[str, str | None]:
    m = mime.lower().split(";")[0].strip()
    if m == "application/pdf":
        try:
            text = extract_text_from_pdf(data)
            if not text.strip():
                return "", "empty_extract"
            return text, None
        except Exception as e:  # noqa: BLE001
            return "", f"pdf_error:{e!s}"[:500]
    if m == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        try:
            text = extract_text_from_docx(data)
            if not text.strip():
                return "", "empty_extract"
            return text, None
        except Exception as e:  # noqa: BLE001
            return "", f"docx_error:{e!s}"[:500]
    return "", "unsupported_mime"


def add_document_from_upload(
    db: Session,
    *,
    intake_id: str,
    tenant_id: str,
    filename: str,
    mime_type: str,
    file_body: bytes,
) -> IntakeDocument:
    settings = get_settings()
    intake = get_intake_for_tenant(db, intake_id, tenant_id)
    if intake is None:
        raise ValueError("intake_not_found")

    if len(file_body) > settings.intake_max_upload_bytes:
        raise ValueError("file_too_large")

    mime_norm = mime_type.lower().split(";")[0].strip()
    if mime_norm not in _allowed_mimes(settings):
        raise ValueError("mime_not_allowed")

    if not settings.s3_access_key and not settings.s3_endpoint_url:
        raise ValueError("s3_not_configured")

    doc_uuid = str(uuid.uuid4())
    sha = hashlib.sha256(file_body).hexdigest()
    key = _intake_object_key(intake.tenant_id, intake.id, doc_uuid, "original")
    storage = get_storage(settings)
    storage.put_bytes(key, file_body, content_type=mime_type)

    order = (
        db.execute(
            select(func.coalesce(func.max(IntakeDocument.upload_order), -1)).where(
                IntakeDocument.intake_id == intake.id
            )
        ).scalar_one()
        + 1
    )

    text, err = _extract_bytes(file_body, mime_norm)
    if text.strip():
        parse_status = "ok"
        parse_error = None
        block = f"--- {filename[:200]} ---\n{text}"
        if intake.combined_text:
            intake.combined_text = f"{intake.combined_text}\n\n{block}"
        else:
            intake.combined_text = block
    else:
        parse_status = "empty" if err == "empty_extract" else "error"
        parse_error = err or "empty_extract"

    row = IntakeDocument(
        intake_id=intake.id,
        upload_order=order,
        original_filename=filename[:512],
        mime_type=mime_norm,
        byte_size=len(file_body),
        sha256=sha,
        storage_key=key,
        parse_status=parse_status,
        parse_error=parse_error,
    )
    db.add(row)
    db.flush()

    combined = intake.combined_text or ""
    chunks = build_chunks_for_sections([("combined_text", combined)])
    replace_entity_chunks(
        db,
        entity_type="device_intake",
        entity_id=intake.id,
        source_document_id=None,
        chunks=chunks,
    )
    return row


def get_combined_text(db: Session, intake_id: str, tenant_id: str) -> str | None:
    intake = get_intake_for_tenant(db, intake_id, tenant_id)
    if intake is None:
        return None
    return intake.combined_text


def intake_detail(db: Session, intake_id: str, tenant_id: str) -> IntakeDetailResponse | None:
    intake = get_intake_for_tenant(db, intake_id, tenant_id)
    if intake is None:
        return None
    docs = (
        db.execute(
            select(IntakeDocument)
            .where(IntakeDocument.intake_id == intake.id)
            .order_by(IntakeDocument.upload_order, IntakeDocument.id)
        )
        .scalars()
        .all()
    )
    return IntakeDetailResponse(
        intake_id=intake.id,
        tenant_id=intake.tenant_id,
        status=intake.status,
        combined_text_length=len(intake.combined_text or ""),
        documents=[
            IntakeDocumentInfo(
                id=d.id,
                original_filename=d.original_filename,
                mime_type=d.mime_type,
                byte_size=d.byte_size,
                sha256=d.sha256,
                parse_status=d.parse_status,
                parse_error=d.parse_error,
            )
            for d in docs
        ],
    )


def purge_intake(db: Session, tenant_id: str, intake_id: str) -> bool:
    """Delete S3 objects, regulatory_features for submission, and intake row (cascades documents)."""
    intake = get_intake_for_tenant(db, intake_id, tenant_id)
    if intake is None:
        return False

    settings = get_settings()
    docs = (
        db.execute(select(IntakeDocument).where(IntakeDocument.intake_id == intake.id))
        .scalars()
        .all()
    )
    keys = [d.storage_key for d in docs]
    if settings.s3_access_key or settings.s3_endpoint_url:
        storage = get_storage(settings)
        base = settings.intake_s3_key_prefix.strip().strip("/")
        extra = storage.list_logical_keys_under_prefix(f"{base}/{tenant_id}/{intake_id}/")
        storage.delete_keys(sorted(set(keys + extra)))

    db.execute(
        delete(RegulatoryFeature).where(
            RegulatoryFeature.entity_type == EntityType.device_submission.value,
            RegulatoryFeature.entity_id == intake.id,
        )
    )
    db.execute(
        delete(TextChunk).where(
            TextChunk.entity_type == "device_intake",
            TextChunk.entity_id == intake.id,
        )
    )
    db.delete(intake)
    return True


def read_upload_stream(stream: BinaryIO, *, max_bytes: int) -> bytes:
    """Read stream capped at max_bytes (raise if exceeded)."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError("file_too_large")
        chunks.append(chunk)
    return b"".join(chunks)
