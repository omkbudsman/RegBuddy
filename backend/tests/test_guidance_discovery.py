"""Unit tests for guidance URL heuristics (no network)."""

from app.services.guidance_discovery import looks_like_guidance_detail_url


def test_accepts_typical_guidance_path() -> None:
    assert looks_like_guidance_detail_url(
        "https://www.fda.gov/regulatory-information/search-fda-guidance-documents/guidance-document-name",
    )


def test_rejects_pdf_url() -> None:
    assert not looks_like_guidance_detail_url("https://www.fda.gov/media/12345/download.pdf")


def test_rejects_non_fda() -> None:
    assert not looks_like_guidance_detail_url("https://example.com/guidance/foo")
