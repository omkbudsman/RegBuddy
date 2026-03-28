"""Seed-driven FDA guidance ingestion (discovery → detail → S3 → Postgres)."""

from __future__ import annotations

import argparse
import logging

from app.core.config import get_settings
from app.db.session import session_scope
from app.services.guidance_detail import extract_guidance_detail
from app.services.guidance_discovery import DEFAULT_GUIDANCE_SEED_URLS, discover_candidate_urls
from app.services.guidance_relevance import compute_software_relevance_score
from app.services.guidance_storage import ingest_one_guidance
from app.storage.s3 import get_storage
from etl.common import ensure_bucket

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def resolve_seed_urls() -> list[str]:
    """Use ``GUIDANCE_SEED_URLS`` (comma-separated) or built-in defaults."""
    settings = get_settings()
    raw = (settings.guidance_seed_urls or "").strip()
    if raw:
        return [u.strip() for u in raw.split(",") if u.strip()]
    return list(DEFAULT_GUIDANCE_SEED_URLS)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest FDA guidance from seed pages")
    parser.add_argument(
        "--max-documents",
        type=int,
        default=30,
        help="Max guidance detail pages to process after discovery",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=0.0,
        help="Minimum preliminary software-relevance score (0-1) to ingest",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Discover and parse only; do not write S3 or Postgres",
    )
    args = parser.parse_args()

    seeds = resolve_seed_urls()
    logger.info("seeds: %s", seeds)

    try:
        candidates = discover_candidate_urls(seeds)
    except Exception as e:
        logger.exception("discovery failed: %s", e)
        raise

    logger.info("discovered %s candidate URLs", len(candidates))
    settings = get_settings()
    storage = get_storage(settings)
    if not args.dry_run:
        ensure_bucket(storage)

    processed = 0
    for url in candidates:
        if processed >= args.max_documents:
            break
        try:
            detail = extract_guidance_detail(url)
            rough_text = (detail.title or "") + "\n" + detail.html_snapshot[:200_000]
            pre = compute_software_relevance_score(detail.title, rough_text, "")
            if pre < args.min_score:
                logger.info("skip low score %s (score=%s)", url, pre)
                continue
            if args.dry_run:
                logger.info(
                    "dry-run: would ingest %s id=%s title=%s pre_score=%s",
                    url,
                    detail.guidance_id,
                    (detail.title or "")[:80],
                    pre,
                )
                processed += 1
                continue
            with session_scope() as db:
                ingest_one_guidance(
                    db,
                    storage,
                    detail,
                    seed_context="",
                )
            processed += 1
        except Exception as e:
            logger.exception("failed guidance URL %s: %s", url, e)

    logger.info("done, processed %s documents", processed)


if __name__ == "__main__":
    main()
