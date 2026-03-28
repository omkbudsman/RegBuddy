"""Ingest FDA device product classifications from the openFDA classification API.

Each run fetches paginated JSON, optionally stores the raw page in S3 for audit,
and upserts rows into ``product_classifications`` by ``product_code``.
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import session_scope
from app.models.product_classification import ProductClassification
from app.models.source_document import SourceDocument
from app.storage.s3 import S3ObjectStorage, get_storage
from etl.common import ensure_bucket, fetch_json, sha256_bytes, sha256_text

logger = logging.getLogger(__name__)

OPENFDA_CLASSIFICATION_URL = "https://api.fda.gov/device/classification.json"


def build_request_params(
    settings: Settings,
    *,
    skip: int,
    limit: int,
    search: str | None,
) -> dict[str, Any]:
    """Query parameters for a single openFDA classification page."""
    params: dict[str, Any] = {"limit": limit, "skip": skip}
    if search:
        params["search"] = search
    if settings.openfda_api_key:
        params["api_key"] = settings.openfda_api_key
    return params


def fetch_classification_results(
    *,
    skip: int,
    limit: int,
    search: str | None,
    settings: Settings,
) -> list[dict[str, Any]]:
    """Download one page of classification results; returns the ``results`` array."""
    params = build_request_params(settings, skip=skip, limit=limit, search=search)
    payload = fetch_json(OPENFDA_CLASSIFICATION_URL, params=params)
    return list(payload.get("results") or [])


def map_openfda_classification(record: dict[str, Any]) -> dict[str, Any] | None:
    """Map one openFDA classification object to ``ProductClassification`` columns."""
    code = (record.get("product_code") or "").strip().upper()
    if not code:
        return None

    gmp = record.get("gmp_exempt_flag")
    is_exempt: bool | None = None
    if isinstance(gmp, bool):
        is_exempt = gmp
    elif isinstance(gmp, str):
        is_exempt = gmp.lower() in ("true", "y", "1", "yes")

    return {
        "product_code": code,
        "device_name": record.get("device_name"),
        "generic_name": record.get("definition") or record.get("generic_name"),
        "regulation_number": record.get("regulation_number"),
        "medical_specialty": record.get("medical_specialty"),
        "review_panel": record.get("review_panel"),
        "device_class": str(record["device_class"]) if record.get("device_class") is not None else None,
        "review_office": record.get("review_code"),
        "is_exempt": is_exempt,
        "exemption_limitations_text": record.get("exemption_limitations"),
        "raw_json": record,
    }


def classification_page_storage_key(skip: int, limit: int, search: str | None) -> str:
    """S3 object key for a stored classification API page snapshot."""
    prefix = sha256_text(search or "all")[:12]
    return f"openfda/classification/pages/{prefix}/skip{skip}_limit{limit}.json"


def upsert_product_classification(
    db: Session,
    row: dict[str, Any],
    *,
    source_document_id: int,
) -> None:
    """Insert or update one ``ProductClassification`` by ``product_code``."""
    row = {**row, "source_document_id": source_document_id}
    stmt = insert(ProductClassification).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=[ProductClassification.product_code],
        set_={
            "device_name": stmt.excluded.device_name,
            "generic_name": stmt.excluded.generic_name,
            "regulation_number": stmt.excluded.regulation_number,
            "medical_specialty": stmt.excluded.medical_specialty,
            "review_panel": stmt.excluded.review_panel,
            "device_class": stmt.excluded.device_class,
            "review_office": stmt.excluded.review_office,
            "is_exempt": stmt.excluded.is_exempt,
            "exemption_limitations_text": stmt.excluded.exemption_limitations_text,
            "raw_json": stmt.excluded.raw_json,
            "source_document_id": stmt.excluded.source_document_id,
        },
    )
    db.execute(stmt)


def persist_classification_page(
    db: Session,
    storage: S3ObjectStorage,
    *,
    skip: int,
    limit: int,
    search: str | None,
    results: list[dict[str, Any]],
) -> None:
    """Store raw JSON in S3, insert ``SourceDocument``, upsert all classification rows."""
    body = json.dumps(
        {"meta": {"skip": skip, "limit": limit, "search": search}, "results": results},
    ).encode("utf-8")
    key = classification_page_storage_key(skip, limit, search)
    uri = storage.put_bytes(key, body, content_type="application/json")
    content_hash = sha256_bytes(body)

    sd = SourceDocument(
        source_type="openfda_classification_page",
        source_url=OPENFDA_CLASSIFICATION_URL,
        external_id=f"{skip}:{limit}:{search or ''}",
        title=f"openFDA classification page skip={skip}",
        fetched_at=datetime.now().astimezone(),
        content_hash=content_hash,
        storage_uri=uri,
        mime_type="application/json",
        parse_status="ok",
        version="1",
    )
    db.add(sd)
    db.flush()
    page_id = sd.id

    for raw in results:
        mapped = map_openfda_classification(raw)
        if mapped is None:
            logger.warning("skip classification without product_code: %s", raw)
            continue
        upsert_product_classification(db, mapped, source_document_id=page_id)


def ingest_page(
    *,
    skip: int,
    limit: int,
    search: str | None,
    dry_run: bool,
    settings: Settings,
) -> int:
    """Fetch one page; if not *dry_run*, persist snapshot + upsert rows. Returns result count."""
    results = fetch_classification_results(skip=skip, limit=limit, search=search, settings=settings)

    if dry_run:
        logger.info("dry-run: would upsert %s classifications", len(results))
        return len(results)

    if not results:
        return 0

    storage = get_storage(settings)
    ensure_bucket(storage)

    with session_scope() as db:
        persist_classification_page(db, storage, skip=skip, limit=limit, search=search, results=results)

    return len(results)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Ingest device classifications from openFDA")
    parser.add_argument("--limit", type=int, default=100, help="Page size")
    parser.add_argument("--max-pages", type=int, default=10, help="Maximum pages to fetch")
    parser.add_argument("--search", type=str, default=None, help="openFDA search expression")
    parser.add_argument("--dry-run", action="store_true", help="Fetch only; do not write DB/S3")
    args = parser.parse_args()
    settings = get_settings()

    total = 0
    for page_idx in range(args.max_pages):
        skip = page_idx * args.limit
        n = ingest_page(
            skip=skip,
            limit=args.limit,
            search=args.search,
            dry_run=args.dry_run,
            settings=settings,
        )
        total += n
        logger.info("page %s: %s rows (skip=%s)", page_idx + 1, n, skip)
        if n < args.limit:
            break
    logger.info("done, total: %s", total)


if __name__ == "__main__":
    main()
