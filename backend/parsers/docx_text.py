"""Extract plain text from DOCX bytes."""

from __future__ import annotations

from io import BytesIO

from docx import Document


def extract_text_from_docx(docx_bytes: bytes) -> str:
    """Return paragraph text joined with newlines."""
    doc = Document(BytesIO(docx_bytes))
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    return "\n".join(lines)
