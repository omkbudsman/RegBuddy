"""Download guidance artifacts (PDF preferred), store in S3, persist ``GuidanceDocument`` + ``SourceDocument``."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.guidance_document import GuidanceDocument
from app.models.source_document import SourceDocument
from app.services.chunking import build_chunks_for_sections, replace_entity_chunks
from app.services.guidance_detail import GuidanceDetailExtract
from app.services.guidance_relevance import compute_software_relevance_score, derive_topic_tags
from app.storage.s3 import S3ObjectStorage
from etl.common import fetch_url, sha256_bytes
from parsers.pdf_text import extract_text_from_pdf

logger = logging.getLogger(__name__)


def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)


def _artifact_key(guidance_id: str, suffix: str) -> str:
    return f"guidance/{guidance_id}/artifact{suffix}"


def _text_key(guidance_id: str) -> str:
    return f"guidance/{guidance_id}/extracted.txt"


def ingest_one_guidance(
    db: Session,
    storage: S3ObjectStorage,
    detail: GuidanceDetailExtract,
    *,
    seed_context: str = "",
) -> str:
    """
    Store PDF or HTML artifact, extracted text, and upsert ``GuidanceDocument``.

    Returns ``guidance_id``.
    """
    gid = detail.guidance_id

    existing = db.query(GuidanceDocument).filter(GuidanceDocument.guidance_id == gid).first()
    existing_sd: SourceDocument | None = None
    if existing and existing.source_document_id:
        existing_sd = db.query(SourceDocument).filter(SourceDocument.id == existing.source_document_id).first()

    pdf_ok = False
    pdf_mime = "application/pdf"
    artifact_bytes: bytes
    mime: str
    source_type: str

    if detail.pdf_href:
        try:
            pdf_bytes, ct = fetch_url(detail.pdf_href)
            artifact_bytes = pdf_bytes
            mime = ct or pdf_mime
            if "pdf" not in mime.lower():
                mime = pdf_mime
            source_type = "fda_guidance_pdf"
            pdf_ok = True
        except Exception as e:
            logger.warning("pdf fetch failed for %s: %s; falling back to HTML", detail.pdf_href, e)

    if not pdf_ok:
        artifact_bytes = detail.html_snapshot.encode("utf-8")
        mime = "text/html; charset=utf-8"
        source_type = "fda_guidance_html"

    h_artifact = sha256_bytes(artifact_bytes)
    suffix = ".pdf" if source_type == "fda_guidance_pdf" else ".html"
    akey = _artifact_key(gid, suffix)
    storage_uri = storage.put_bytes(akey, artifact_bytes, content_type=mime.split(";")[0].strip())

    if source_type == "fda_guidance_pdf":
        full_text = extract_text_from_pdf(artifact_bytes)
    else:
        full_text = _html_to_text(detail.html_snapshot)

    text_bytes = full_text.encode("utf-8")
    tkey = _text_key(gid)
    text_uri = storage.put_bytes(
        tkey,
        text_bytes,
        content_type="text/plain; charset=utf-8",
    )

    relevance = compute_software_relevance_score(
        detail.title,
        full_text,
        seed_context,
    )
    tags = derive_topic_tags(detail.title, full_text)

    sd = existing_sd or SourceDocument(
        source_type=source_type,
        source_url=detail.canonical_url,
        external_id=gid,
        title=(detail.title or "")[:2000],
        published_date=detail.issue_date,
        fetched_at=datetime.now().astimezone(),
    )
    sd.content_hash = h_artifact
    sd.storage_uri = storage_uri
    sd.mime_type = mime.split(";")[0].strip()
    sd.text_uri = text_uri
    sd.parse_status = "ok"
    sd.version = "1"
    if not existing_sd:
        db.add(sd)
    db.flush()

    pdf_uri = storage_uri if source_type == "fda_guidance_pdf" else None

    row: dict[str, Any] = {
        "guidance_id": gid,
        "title": detail.title,
        "issuing_center": detail.issuing_center,
        "guidance_status": detail.guidance_status,
        "issue_date": detail.issue_date,
        "topic_tags": tags,
        "software_relevance_score": relevance,
        "source_url": detail.canonical_url,
        "pdf_uri": pdf_uri,
        "text_uri": text_uri,
        "full_text": full_text,
        "source_document_id": sd.id,
    }

    ins = insert(GuidanceDocument).values(**row)
    ins = ins.on_conflict_do_update(
        index_elements=[GuidanceDocument.guidance_id],
        set_={
            "title": ins.excluded.title,
            "issuing_center": ins.excluded.issuing_center,
            "guidance_status": ins.excluded.guidance_status,
            "issue_date": ins.excluded.issue_date,
            "topic_tags": ins.excluded.topic_tags,
            "software_relevance_score": ins.excluded.software_relevance_score,
            "source_url": ins.excluded.source_url,
            "pdf_uri": ins.excluded.pdf_uri,
            "text_uri": ins.excluded.text_uri,
            "full_text": ins.excluded.full_text,
            "source_document_id": ins.excluded.source_document_id,
        },
    )
    db.execute(ins)

    chunks = build_chunks_for_sections(
        [
            ("title", detail.title or ""),
            ("full_text", full_text),
        ]
    )
    replace_entity_chunks(
        db,
        entity_type="guidance",
        entity_id=gid,
        source_document_id=sd.id,
        chunks=chunks,
    )
    logger.info("ingested guidance %s (score=%s)", gid, relevance)
    return gid
