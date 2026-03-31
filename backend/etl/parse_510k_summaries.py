"""Extract text from stored 510(k) summary PDFs and populate ``k510_summary_sections``."""

from __future__ import annotations

import argparse
import logging
from datetime import datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.k510_record import K510Record
from app.models.k510_summary_section import K510SummarySection
from app.models.source_document import SourceDocument
from app.services.chunking import build_chunks_for_sections, replace_entity_chunks
from app.storage.s3 import get_storage
from etl.common import ensure_bucket, s3_key_from_uri
from parsers.k510_summary_sections import parse_k510_summary_sections
from parsers.pdf_text import extract_text_from_pdf

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _storage_key_txt(k_number: str) -> str:
    safe = k_number.replace("/", "_")
    return f"k510/{safe}/summary.txt"


def parse_one(db: Session, row: K510Record, storage: object, bucket: str) -> None:
    if not row.source_document_id:
        return
    sd = db.query(SourceDocument).filter(SourceDocument.id == row.source_document_id).first()
    if not sd or not sd.storage_uri:
        return
    mime = (sd.mime_type or "").lower()
    if "pdf" not in mime and not (sd.source_url or "").lower().endswith(".pdf"):
        logger.info("skip parse %s: not pdf", row.k_number)
        return

    key = s3_key_from_uri(sd.storage_uri, bucket)
    if not key:
        logger.warning("bad uri for %s: %s", row.k_number, sd.storage_uri)
        return

    pdf_bytes = storage.get_bytes(key)
    text = extract_text_from_pdf(pdf_bytes)
    txt_key = _storage_key_txt(row.k_number)
    text_uri = storage.put_bytes(
        txt_key,
        text.encode("utf-8"),
        content_type="text/plain; charset=utf-8",
    )
    sd.text_uri = text_uri
    sections = parse_k510_summary_sections(text)

    ins = insert(K510SummarySection).values(
        k_number=row.k_number,
        intended_use_text=sections.intended_use_text,
        device_description_text=sections.device_description_text,
        predicate_comparison_text=sections.predicate_comparison_text,
        software_text=sections.software_text,
        performance_testing_text=sections.performance_testing_text,
        risk_text=sections.risk_text,
        cybersecurity_text=sections.cybersecurity_text,
        human_factors_text=sections.human_factors_text,
        substantial_equivalence_text=sections.substantial_equivalence_text,
        full_text=text,
    )
    ins = ins.on_conflict_do_update(
        index_elements=[K510SummarySection.k_number],
        set_={
            "intended_use_text": ins.excluded.intended_use_text,
            "device_description_text": ins.excluded.device_description_text,
            "predicate_comparison_text": ins.excluded.predicate_comparison_text,
            "software_text": ins.excluded.software_text,
            "performance_testing_text": ins.excluded.performance_testing_text,
            "risk_text": ins.excluded.risk_text,
            "cybersecurity_text": ins.excluded.cybersecurity_text,
            "human_factors_text": ins.excluded.human_factors_text,
            "substantial_equivalence_text": ins.excluded.substantial_equivalence_text,
            "full_text": ins.excluded.full_text,
        },
    )
    db.execute(ins)

    chunks = build_chunks_for_sections(
        [
            ("intended_use_text", sections.intended_use_text or ""),
            ("device_description_text", sections.device_description_text or ""),
            ("predicate_comparison_text", sections.predicate_comparison_text or ""),
            ("software_text", sections.software_text or ""),
            ("performance_testing_text", sections.performance_testing_text or ""),
            ("risk_text", sections.risk_text or ""),
            ("cybersecurity_text", sections.cybersecurity_text or ""),
            ("human_factors_text", sections.human_factors_text or ""),
            ("substantial_equivalence_text", sections.substantial_equivalence_text or ""),
            ("full_text", text),
        ]
    )
    replace_entity_chunks(
        db,
        entity_type="k510_summary",
        entity_id=row.k_number,
        source_document_id=sd.id,
        chunks=chunks,
    )
    sd.parse_status = "ok"
    sd.fetched_at = datetime.now().astimezone()
    logger.info("parsed summary for %s", row.k_number)


def main() -> None:
    p = argparse.ArgumentParser(description="Parse stored 510(k) summary PDFs")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    settings = get_settings()
    storage = get_storage(settings)
    ensure_bucket(storage)
    bucket = settings.s3_bucket

    db = SessionLocal()
    try:
        q = (
            db.query(K510Record)
            .filter(K510Record.source_document_id.isnot(None))
            .order_by(K510Record.k_number)
        )
        rows = q.limit(args.limit).all()
        for row in rows:
            try:
                if args.dry_run:
                    logger.info("dry-run: would parse %s", row.k_number)
                    continue
                parse_one(db, row, storage, bucket)
                db.commit()
            except Exception as e:
                logger.exception("parse failed %s: %s", row.k_number, e)
                db.rollback()
                sd_id = row.source_document_id
                if sd_id:
                    sd = db.get(SourceDocument, sd_id)
                    if sd:
                        sd.parse_status = "failed"
                        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
