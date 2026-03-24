"""Download 510(k) summary PDFs into object storage and link ``source_documents``."""

from __future__ import annotations

import argparse
import logging
from datetime import datetime
from mimetypes import guess_type
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.k510_record import K510Record
from app.models.source_document import SourceDocument
from app.storage.s3 import get_storage
from etl.common import ensure_bucket, fetch_url, sha256_bytes

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _guess_mime(url: str, content_type: str | None) -> str:
    if content_type and content_type != "application/octet-stream":
        return content_type
    path = urlparse(url).path
    g, _ = guess_type(path)
    return g or "application/octet-stream"


def _storage_key(k_number: str, suffix: str) -> str:
    safe = k_number.replace("/", "_")
    return f"k510/{safe}/summary{suffix}"


def fetch_one(db: Session, row: K510Record, storage: object) -> None:
    """Download summary PDF for *row* if URL present; skip if already stored with same hash."""
    url = (row.summary_url or "").strip()
    if not url:
        logger.info("skip %s: no summary_url", row.k_number)
        return

    existing = (
        db.query(SourceDocument)
        .filter(
            SourceDocument.source_type == "k510_summary_pdf",
            SourceDocument.external_id == row.k_number,
        )
        .first()
    )
    if existing and existing.storage_uri and existing.content_hash:
        logger.info("skip %s: already stored", row.k_number)
        row.source_document_id = existing.id
        return

    data, ct = fetch_url(url)
    mime = _guess_mime(url, ct)
    if "pdf" not in mime.lower() and not url.lower().endswith(".pdf"):
        logger.warning("skip %s: not a PDF (%s)", row.k_number, mime)
        sd = existing or SourceDocument(
            source_type="k510_summary_pdf",
            source_url=url,
            external_id=row.k_number,
            title=f"510(k) summary {row.k_number}",
            fetched_at=datetime.now().astimezone(),
            parse_status="skipped",
        )
        if not existing:
            db.add(sd)
        else:
            sd.parse_status = "skipped"
        return

    h = sha256_bytes(data)
    if existing and existing.content_hash == h:
        row.source_document_id = existing.id
        return

    key = _storage_key(row.k_number, ".pdf")
    uri = storage.put_bytes(key, data, content_type=mime)
    sd = existing or SourceDocument(
        source_type="k510_summary_pdf",
        source_url=url,
        external_id=row.k_number,
        title=f"510(k) summary {row.k_number}",
        fetched_at=datetime.now().astimezone(),
    )
    sd.content_hash = h
    sd.storage_uri = uri
    sd.mime_type = mime
    sd.parse_status = "pending"
    if not existing:
        db.add(sd)
    db.flush()
    row.source_document_id = sd.id
    logger.info("stored summary for %s -> %s", row.k_number, uri)


def main() -> None:
    p = argparse.ArgumentParser(description="Fetch 510(k) summary PDFs into S3")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    settings = get_settings()
    storage = get_storage(settings)
    ensure_bucket(storage)

    db = SessionLocal()
    try:
        q = (
            db.query(K510Record)
            .filter(K510Record.summary_url.isnot(None))
            .filter(K510Record.summary_url != "")
            .order_by(K510Record.k_number)
        )
        rows = q.limit(args.limit).all()
        for row in rows:
            try:
                if args.dry_run:
                    logger.info("dry-run: would fetch %s", row.k_number)
                    continue
                fetch_one(db, row, storage)
                db.commit()
            except Exception as e:
                logger.exception("failed %s: %s", row.k_number, e)
                db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()
