#!/usr/bin/env python3
"""
Generate docs/eval/vetting_batch_template.xlsx (Instructions, Rubric, Data, Rater_A, Rater_B, Reconcile).

Requires: pip install -e ".[dev]" (openpyxl)

Usage (from repo root or backend/):
  python backend/scripts/generate_vetting_template.py
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError as e:
    raise SystemExit("Install dev deps: pip install -e '.[dev]'") from e

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_OUT = _REPO_ROOT / "docs" / "eval" / "vetting_batch_template.xlsx"

_HEADERS = [
    "review_id",
    "batch_id",
    "case_id",
    "rules_version",
    "extractor_version",
    "gap_id",
    "gap_title",
    "device_context_excerpt",
    "citation_index",
    "source_type",
    "source_id",
    "chunk_id",
    "citation_excerpt",
    "anchor_mode",
]

_RATER_COLS = [
    "sufficient_ynu",
    "supports_claim",
    "false_attribution_yn",
    "notes",
]

_SUFF_LIST = '"Yes,No,Unclear"'
_SUPPORT_LIST = '"Supports,Partial,Does_not_support"'
_FAR_LIST = '"Y,N"'


def _add_instructions(ws) -> None:
    ws["A1"] = "Vetting batch template (RegBuddy L4)"
    ws["A1"].font = Font(bold=True, size=14)
    rows = [
        ("Link to study rules:", str(_REPO_ROOT / "docs" / "eval" / "VETTING_STUDY_RULES.md")),
        ("Batch id:", "(fill — e.g. batch_pilot_2026-03-31)"),
        ("Blind workflow:", "Copy this file to raterA / raterB; do not share label columns until reconcile."),
        ("", ""),
        ("Column help:", "One row per gap–citation pair. Paste export from API or trust export script."),
    ]
    for i, row in enumerate(rows, start=2):
        ws.cell(row=i, column=1, value=row[0])
        if len(row) > 1:
            ws.cell(row=i, column=2, value=row[1])


def _add_rubric(ws) -> None:
    ws["A1"] = "Rubric (summary)"
    ws["A1"].font = Font(bold=True)
    ws["A3"] = "sufficient_ynu"
    ws["B3"] = "Does at least one citation in this row sufficiently justify raising this gap?"
    ws["A4"] = "supports_claim"
    ws["B4"] = "Does this citation text support the gap claim? (Partial = weak or narrow)"
    ws["A5"] = "false_attribution_yn"
    ws["B5"] = "Y if citation is irrelevant or misleading as support for this gap"
    ws["A7"] = "Gold example (synthetic)"
    ws["A8"] = "If gap says 'cyber evidence' and excerpt mentions network but not security testing → Partial or No as appropriate"


def _data_headers(ws, include_rater: bool) -> None:
    hdr = list(_HEADERS)
    if include_rater:
        hdr.extend(_RATER_COLS)
    for col, name in enumerate(hdr, start=1):
        c = ws.cell(row=1, column=col, value=name)
        c.font = Font(bold=True)


def _apply_dv(ws, *, rater_start_col: int) -> None:
    dv_s = DataValidation(type="list", formula1=_SUFF_LIST, allow_blank=True)
    dv_sup = DataValidation(type="list", formula1=_SUPPORT_LIST, allow_blank=True)
    dv_far = DataValidation(type="list", formula1=_FAR_LIST, allow_blank=True)
    ws.add_data_validation(dv_s)
    ws.add_data_validation(dv_sup)
    ws.add_data_validation(dv_far)
    ls = get_column_letter(rater_start_col)
    lsup = get_column_letter(rater_start_col + 1)
    lfar = get_column_letter(rater_start_col + 2)
    dv_s.add(f"{ls}2:{ls}500")
    dv_sup.add(f"{lsup}2:{lsup}500")
    dv_far.add(f"{lfar}2:{lfar}500")


def main() -> None:
    wb = Workbook()
    # remove default
    default = wb.active
    wb.remove(default)

    ws_i = wb.create_sheet("Instructions")
    _add_instructions(ws_i)

    ws_ru = wb.create_sheet("Rubric")
    _add_rubric(ws_ru)

    ws_d = wb.create_sheet("Data")
    _data_headers(ws_d, include_rater=False)

    ws_a = wb.create_sheet("Rater_A")
    _data_headers(ws_a, include_rater=True)
    _apply_dv(ws_a, rater_start_col=len(_HEADERS) + 1)

    ws_b = wb.create_sheet("Rater_B")
    _data_headers(ws_b, include_rater=True)
    _apply_dv(ws_b, rater_start_col=len(_HEADERS) + 1)

    ws_rec = wb.create_sheet("Reconcile")
    hdr = _HEADERS + ["rater_A_sufficient", "rater_B_sufficient", "final_sufficient", "disagreement_reason", "adjudicator"]
    for col, name in enumerate(hdr, start=1):
        ws_rec.cell(row=1, column=col, value=name).font = Font(bold=True)

    _OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(_OUT)
    print(f"Wrote {_OUT}")


if __name__ == "__main__":
    main()
