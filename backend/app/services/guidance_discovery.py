"""Seed-driven discovery of FDA guidance-related page URLs (narrow, not a generic crawler)."""

from __future__ import annotations

import logging
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

USER_AGENT = "RegBuddy-Guidance-ETL/0.1 (+https://github.com/)"

# Default FDA entry points (HTML listing / hub pages).
DEFAULT_GUIDANCE_SEED_URLS: tuple[str, ...] = (
    "https://www.fda.gov/regulatory-information/search-fda-guidance-documents",
    "https://www.fda.gov/medical-devices/software-medical-device-samds",
    "https://www.fda.gov/medical-devices/medical-device-innovation-initiatives/resource-innovators",
)


def fetch_html(url: str, *, timeout: int = 60) -> str:
    """Fetch *url* and return decoded HTML text."""
    r = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
    )
    r.raise_for_status()
    return r.text


def _normalize_fda_url(href: str, base_url: str) -> str | None:
    if not href or href.startswith("#") or href.startswith("javascript:"):
        return None
    absolute = urljoin(base_url, href)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.netloc or "").lower()
    if "fda.gov" not in host:
        return None
    # Strip fragment
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" + (
        f"?{parsed.query}" if parsed.query else ""
    )


_GUIDANCE_PATH_HINT = re.compile(
    r"guidance|regulatory-information|medical-devices|combination-products",
    re.I,
)


def looks_like_guidance_detail_url(url: str) -> bool:
    """
    Heuristic: keep FDA pages that plausibly describe a single guidance or policy document
    (not static assets, not mailto).
    """
    p = urlparse(url)
    host = (p.netloc or "").lower()
    if "fda.gov" not in host:
        return False
    path = (p.path or "").lower()
    if path.endswith((".pdf", ".zip", ".jpg", ".png", ".gif")):
        return False
    if _GUIDANCE_PATH_HINT.search(path) is None:
        return False
    # Exclude obvious search-only query pages without document slug
    if "/search" in path and "guidance" not in path:
        return False
    return True


def extract_links_from_html(html: str, page_url: str) -> set[str]:
    """Parse *html* and return absolute same-site FDA URLs found in ``href`` attributes."""
    soup = BeautifulSoup(html, "html.parser")
    out: set[str] = set()
    for tag in soup.find_all("a", href=True):
        n = _normalize_fda_url(tag["href"].strip(), page_url)
        if n:
            out.add(n)
    return out


def discover_candidate_urls(seed_urls: list[str]) -> list[str]:
    """
    Fetch each seed page, collect links, dedupe, filter to guidance-like FDA detail URLs.

    This is intentionally shallow: one hop from each seed (no recursive crawling).
    """
    seen: set[str] = set()
    candidates: list[str] = []
    for seed in seed_urls:
        seed = seed.strip()
        if not seed:
            continue
        try:
            html = fetch_html(seed)
        except Exception as e:
            logger.exception("failed to fetch seed %s: %s", seed, e)
            continue
        links = extract_links_from_html(html, seed)
        for link in links:
            if link in seen:
                continue
            if not looks_like_guidance_detail_url(link):
                continue
            seen.add(link)
            candidates.append(link)
    return candidates
