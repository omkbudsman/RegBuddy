"""Detail page parsing with fixed HTML (no network)."""

from app.services.guidance_detail import extract_guidance_detail


def test_extract_from_fixture_html() -> None:
    html = """
    <html><head><title>Test Guidance</title></head><body>
    <h1>Software as a Medical Device</h1>
    <p>Final guidance. Issued 01/15/2024.</p>
    <a href="/media/12345/device-software.pdf">PDF</a>
    </body></html>
    """
    d = extract_guidance_detail(
        "https://www.fda.gov/regulatory-information/test-guidance",
        html=html,
    )
    assert d.guidance_id
    assert d.title and "Medical Device" in d.title
    assert d.pdf_href and "fda.gov" in d.pdf_href
