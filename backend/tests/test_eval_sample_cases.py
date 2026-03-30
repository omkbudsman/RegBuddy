"""Curated eval cases from docs/eval/sample_cases.json (extractor regression, no DB)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services.feature_extractors.pipeline import extract_from_text

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PATH = REPO_ROOT / "docs" / "eval" / "sample_cases.json"


def _load_cases() -> list[dict]:
    if not SAMPLE_PATH.is_file():
        pytest.skip(f"Missing sample cases file: {SAMPLE_PATH}")
    data = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    return data


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c.get("id", "?"))
def test_sample_case_expectations(case: dict) -> None:
    iu = case.get("intended_use") or ""
    dd = case.get("device_description") or ""
    combined = f"{iu}\n\n{dd}".strip()
    expect = case.get("expect") or {}

    payload, _ = extract_from_text(combined, db=None, include_product_codes=False)
    nc = payload.network_cloud

    if expect.get("expect_network_signals"):
        assert nc.network_connected or nc.cloud_backend or nc.wireless_interface

    if expect.get("expect_software_mentioned"):
        assert "software_mentioned" in payload.software_function_types

    if expect.get("expect_standards_extracted"):
        assert payload.standards, "expected at least one standard mention"

    if expect.get("expect_ai_ml"):
        assert payload.ai_ml.present
