"""Ingest 510(k) metadata from the openFDA device 510(k) API.

Paginated JSON is upserted into ``k510_records`` by ``k_number``. Each non-dry-run
page stores a JSON snapshot in S3 and a ``SourceDocument`` row for traceability.
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import date, datetime
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import session_scope
from app.models.k510_record import K510Record
from app.models.source_document import SourceDocument
from app.storage.s3 import S3ObjectStorage, get_storage
from etl.common import ensure_bucket, fetch_json, sha256_bytes, sha256_text

logger = logging.getLogger(__name__)

OPENFDA_510K_URL = "https://api.fda.gov/device/510k.json"


def parse_iso_date(value: Any) -> date | None:
    """Parse openFDA date strings (YYYY-MM-DD or datetime-like) to ``date``."""
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None
    return None


def map_openfda_510k(record: dict[str, Any]) -> dict[str, Any] | None:
    """Map one openFDA 510(k) object to ``K510Record`` columns (no DB I/O)."""
    k_number = (record.get("k_number") or "").strip().upper()
    if not k_number:
        return None

    summary_url = record.get("summary") or record.get("summary_url") or record.get("summary_statement_url")
    statement_url = record.get("statement_or_summary") or record.get("statement_url")
    if isinstance(summary_url, str) and summary_url.strip() == "":
        summary_url = None
    if isinstance(statement_url, str) and statement_url.strip() == "":
        statement_url = None

    return {
        "k_number": k_number,
        "device_name": record.get("device_name"),
        "applicant": record.get("applicant"),
        "product_code": (record.get("product_code") or "").strip() or None,
        "advisory_committee": record.get("advisory_committee")
        or record.get("advisory_committee_description"),
        "date_received": parse_iso_date(record.get("date_received")),
        "decision_date": parse_iso_date(record.get("decision_date")),
        "decision": record.get("decision"),
        "summary_url": summary_url,
        "statement_url": statement_url,
        "raw_json": record,
    }


def build_request_params(
    settings: Settings,
    *,
    skip: int,
    limit: int,
    search: str | None,
) -> dict[str, Any]:
    """Query parameters for one openFDA 510(k) page."""
    params: dict[str, Any] = {"limit": limit, "skip": skip}
    if search:
        params["search"] = search
    if settings.openfda_api_key:
        params["api_key"] = settings.openfda_api_key
    return params


def fetch_510k_results(
    *,
    skip: int,
    limit: int,
    search: str | None,
    settings: Settings,
) -> list[dict[str, Any]]:
    """Download one page of 510(k) results."""
    params = build_request_params(settings, skip=skip, limit=limit, search=search)
    payload = fetch_json(OPENFDA_510K_URL, params=params)
    return list(payload.get("results") or [])


def k510_page_storage_key(skip: int, limit: int, search: str | None) -> str:
    """S3 key for a stored 510(k) API page snapshot."""
    if search:
        return f"openfda/510k/pages/{sha256_text(search)[:16]}/skip{skip}_limit{limit}.json"
    return f"openfda/510k/pages/skip{skip}_limit{limit}.json"


def upsert_k510_record(db: Session, row: dict[str, Any]) -> None:
    """Insert or update one ``K510Record`` by ``k_number``."""
    stmt = insert(K510Record).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=[K510Record.k_number],
        set_={
            "device_name": stmt.excluded.device_name,
            "applicant": stmt.excluded.applicant,
            "product_code": stmt.excluded.product_code,
            "advisory_committee": stmt.excluded.advisory_committee,
            "date_received": stmt.excluded.date_received,
            "decision_date": stmt.excluded.decision_date,
            "decision": stmt.excluded.decision,
            "summary_url": stmt.excluded.summary_url,
            "statement_url": stmt.excluded.statement_url,
            "raw_json": stmt.excluded.raw_json,
        },
    )
    db.execute(stmt)


def persist_510k_page(
    db: Session,
    storage: S3ObjectStorage,
    *,
    skip: int,
    limit: int,
    search: str | None,
    results: list[dict[str, Any]],
) -> None:
    """Store page JSON in S3, record ``SourceDocument``, upsert all clearance rows."""
    body = json.dumps(
        {"meta": {"skip": skip, "limit": limit, "search": search}, "results": results},
    ).encode("utf-8")
    key = k510_page_storage_key(skip, limit, search)
    uri = storage.put_bytes(key, body, content_type="application/json")
    content_hash = sha256_bytes(body)

    sd = SourceDocument(
        source_type="openfda_510k_page",
        source_url=OPENFDA_510K_URL,
        external_id=f"{skip}:{limit}:{search or ''}",
        title=f"openFDA 510(k) page skip={skip}",
        fetched_at=datetime.now().astimezone(),
        content_hash=content_hash,
        storage_uri=uri,
        mime_type="application/json",
        parse_status="ok",
        version="1",
    )
    db.add(sd)
    db.flush()

    for raw in results:
        mapped = map_openfda_510k(raw)
        if mapped is None:
            logger.warning("skip record without k_number: %s", raw)
            continue
        upsert_k510_record(db, mapped)


def ingest_page(
    *,
    skip: int,
    limit: int,
    search: str | None,
    dry_run: bool,
    settings: Settings,
) -> int:
    """Ingest one API page. Returns number of rows in the response."""
    results = fetch_510k_results(skip=skip, limit=limit, search=search, settings=settings)

    if dry_run:
        logger.info("dry-run: would upsert %s rows", len(results))
        return len(results)

    if not results:
        return 0

    storage = get_storage(settings)
    ensure_bucket(storage)

    with session_scope() as db:
        persist_510k_page(db, storage, skip=skip, limit=limit, search=search, results=results)

    return len(results)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Ingest 510(k) metadata from openFDA")
    parser.add_argument("--limit", type=int, default=100, help="Page size (openFDA often caps at 100)")
    parser.add_argument("--max-pages", type=int, default=5, help="Maximum pages to fetch")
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
        logger.info("page %s: got %s results (skip=%s)", page_idx + 1, n, skip)
        if n < args.limit:
            break
    logger.info("done, total results processed: %s", total)


if __name__ == "__main__":
    main()
