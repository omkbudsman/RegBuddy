"""Parse metadata from FDA guidance detail HTML pages."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.services.guidance_discovery import fetch_html


@dataclass(frozen=True)
class GuidanceDetailExtract:
    """Structured fields extracted from one guidance detail page."""

    guidance_id: str
    canonical_url: str
    title: str | None
    issue_date: date | None
    guidance_status: str | None
    issuing_center: str | None
    pdf_href: str | None
    html_snapshot: str
    content_hash: str


def _stable_guidance_id(url: str) -> str:
    """Deterministic primary key: SHA-256 of canonical URL, truncated."""
    normalized = url.split("#")[0].strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:40]


def _parse_date(text: str | None) -> date | None:
    if not text:
        return None
    text = text.strip()
    m = re.search(r"(\d{1,2}/\d{1,2}/\d{4})", text)
    if m:
        try:
            parts = m.group(1).split("/")
            month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
            return date(year, month, day)
        except ValueError:
            pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if m:
        try:
            return date.fromisoformat(m.group(1))
        except ValueError:
            return None
    return None


def _find_pdf_href(soup: BeautifulSoup, page_url: str) -> str | None:
    """Prefer direct .pdf links on the page."""
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if ".pdf" in href.lower():
            return urljoin(page_url, href)
    return None


def extract_guidance_detail(page_url: str, html: str | None = None) -> GuidanceDetailExtract:
    """
    Fetch *page_url* unless *html* is provided (for tests).

    Returns title, dates, PDF link, full HTML snapshot, and SHA-256 hash of HTML bytes.
    """
    body = html if html is not None else fetch_html(page_url)
    raw_bytes = body.encode("utf-8")
    content_hash = hashlib.sha256(raw_bytes).hexdigest()

    soup = BeautifulSoup(body, "html.parser")

    title = None
    h1 = soup.find("h1")
    if h1:
        title = h1.get_text(strip=True) or None
    if not title and soup.title:
        title = soup.title.get_text(strip=True) or None

    issue_date: date | None = None
    status: str | None = None
    center: str | None = None

    # Common Drupal meta / field patterns
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        content = meta.get("content")
        if not content:
            continue
        if "date" in name and issue_date is None:
            issue_date = issue_date or _parse_date(content)
        if "article:modified_time" in name or "dc.date" in name:
            issue_date = issue_date or _parse_date(content)

    text_blob = soup.get_text("\n", strip=True)[:50_000]
    if issue_date is None:
        m = re.search(
            r"(?:issued|published|updated)\s*[:\s]+(\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})",
            text_blob,
            re.I,
        )
        if m:
            issue_date = _parse_date(m.group(1))

    tl = text_blob.lower()
    if "draft guidance" in tl:
        status = "draft"
    elif "final guidance" in tl or "guidance for industry" in tl:
        status = "final"

    pdf_href = _find_pdf_href(soup, page_url)

    # Issuing office heuristic: look for FDA center names
    for line in text_blob.split("\n")[:80]:
        if "center for devices" in line.lower() or "cder" in line.lower() or "cdrh" in line.lower():
            center = line.strip()[:256]
            break

    gid = _stable_guidance_id(page_url)
    return GuidanceDetailExtract(
        guidance_id=gid,
        canonical_url=page_url.split("#")[0],
        title=title,
        issue_date=issue_date,
        guidance_status=status,
        issuing_center=center,
        pdf_href=pdf_href,
        html_snapshot=body,
        content_hash=content_hash,
    )


def guidance_id_for_url(url: str) -> str:
    """Public stable id for persistence (same as extract hash input)."""
    return _stable_guidance_id(url)
