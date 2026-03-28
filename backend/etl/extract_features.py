"""Layer 2: populate ``regulatory_features`` from 510(k) summary sections and guidance text."""

from __future__ import annotations

import argparse
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.db.session import session_scope
from app.models.guidance_document import GuidanceDocument
from app.models.k510_record import K510Record
from app.schemas.regulatory_features import DEFAULT_EXTRACTOR_VERSION, EntityType
from app.services.feature_extractors.pipeline import extract_for_guidance, extract_for_k510_record
from app.services.regulatory_feature_service import upsert_regulatory_features

logger = logging.getLogger(__name__)


def _parse_since(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def run(
    *,
    entity_type: str,
    limit: int | None,
    since: datetime | None,
    extractor_version: str,
    dry_run: bool,
) -> tuple[int, int]:
    """Return (k510_count, guidance_count)."""
    k_count = 0
    g_count = 0
    with session_scope() as db:
        if entity_type in ("k510", "all"):
            rows = db.execute(select(K510Record).order_by(K510Record.k_number)).scalars().all()
            for row in rows:
                if limit is not None and k_count >= limit:
                    break
                sec = row.summary_sections
                if sec is None:
                    continue
                payload, evidence = extract_for_k510_record(
                    k_number=row.k_number,
                    sec=sec,
                    device_name=row.device_name,
                    db=db,
                    include_product_codes=True,
                )
                if dry_run:
                    logger.info(
                        "dry-run k510 %s standards=%s",
                        row.k_number,
                        [s.canonical for s in payload.standards],
                    )
                else:
                    upsert_regulatory_features(
                        db,
                        entity_type=EntityType.k510,
                        entity_id=row.k_number,
                        payload=payload,
                        evidence=evidence,
                        extractor_version=extractor_version,
                    )
                k_count += 1

        if entity_type in ("guidance", "all"):
            grows = db.execute(select(GuidanceDocument).order_by(GuidanceDocument.guidance_id)).scalars().all()
            for g in grows:
                if limit is not None and g_count >= limit:
                    break
                if since and g.issue_date:
                    dt = datetime(
                        g.issue_date.year,
                        g.issue_date.month,
                        g.issue_date.day,
                        tzinfo=timezone.utc,
                    )
                    if dt < since:
                        continue
                if not (g.full_text or "").strip() and not (g.title or "").strip():
                    continue
                payload, evidence = extract_for_guidance(
                    title=g.title,
                    full_text=g.full_text,
                    db=db,
                    include_product_codes=True,
                )
                if dry_run:
                    logger.info(
                        "dry-run guidance %s standards=%s",
                        g.guidance_id,
                        [s.canonical for s in payload.standards],
                    )
                else:
                    upsert_regulatory_features(
                        db,
                        entity_type=EntityType.guidance,
                        entity_id=g.guidance_id,
                        payload=payload,
                        evidence=evidence,
                        extractor_version=extractor_version,
                    )
                g_count += 1

    logger.info(
        "extract_features k510=%s guidance=%s dry_run=%s",
        k_count,
        g_count,
        dry_run,
    )
    return k_count, g_count


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Extract Layer 2 regulatory features into Postgres")
    parser.add_argument(
        "--entity-type",
        choices=["k510", "guidance", "all"],
        default="all",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Max rows per entity group (k510 and guidance each when entity-type=all)",
    )
    parser.add_argument(
        "--since",
        type=str,
        default=None,
        help="ISO date: only guidance on/after this issue_date",
    )
    parser.add_argument("--extractor-version", type=str, default=DEFAULT_EXTRACTOR_VERSION)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run(
        entity_type=args.entity_type,
        limit=args.limit,
        since=_parse_since(args.since),
        extractor_version=args.extractor_version,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
