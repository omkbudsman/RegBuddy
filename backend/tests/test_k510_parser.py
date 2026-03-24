"""510(k) summary section parser tests."""

from parsers.k510_summary_sections import parse_k510_summary_sections


def test_parse_sections_basic() -> None:
    text = """
INTENDED USE

Monitor blood glucose.

DEVICE DESCRIPTION

A mobile application.

SOFTWARE

Version 1.0 in Python.

SUBSTANTIAL EQUIVALENCE

Compared to predicate K000000.
""".strip()
    out = parse_k510_summary_sections(text)
    assert out.full_text == text
    assert out.intended_use_text and "glucose" in out.intended_use_text
    assert out.device_description_text and "mobile" in out.device_description_text
    assert out.software_text and "Python" in out.software_text
    assert out.substantial_equivalence_text and "predicate" in out.substantial_equivalence_text


def test_parse_empty() -> None:
    out = parse_k510_summary_sections("")
    assert out.full_text == ""
