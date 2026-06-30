#!/usr/bin/env python3
"""Sync vetting workbook Data/Rater sheets to latest frozen vetting_batch_prep.csv."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from openpyxl import load_workbook

_REPO = Path(__file__).resolve().parents[2]
_EVAL = _REPO / "docs" / "eval"
_PREP = _EVAL / "artifacts" / "vetting_batch_prep.csv"
_LABEL_COLS = ["sufficient_ynu", "supports_claim", "false_attribution_yn", "notes"]
_DATA_COLS = [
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


def _load_prep() -> list[dict[str, str]]:
    with _PREP.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _read_labels(wb_path: Path, sheet: str) -> dict[str, dict[str, str]]:
    wb = load_workbook(wb_path, read_only=True, data_only=True)
    if sheet not in wb.sheetnames:
        wb.close()
        return {}
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        wb.close()
        return {}
    headers = [str(h).strip() if h else "" for h in rows[0]]
    out: dict[str, dict[str, str]] = {}
    for row in rows[1:]:
        r = dict(zip(headers, row))
        rid = str(r.get("review_id", "")).strip()
        if not rid:
            continue
        labels = {c: r.get(c) for c in _LABEL_COLS if r.get(c) not in (None, "")}
        if labels:
            out[rid] = {k: str(v) for k, v in labels.items()}
    wb.close()
    return out


def sync_workbook(
    wb_path: Path,
    *,
    rater_a_labels_path: Path | None = None,
    rater_sheet: str = "Rater_A",
) -> dict[str, int]:
    prep = _load_prep()
    label_source = rater_a_labels_path or wb_path
    existing = _read_labels(label_source, rater_sheet)

    wb = load_workbook(wb_path)
    for name in ("Data", rater_sheet):
        if name in wb.sheetnames:
            del wb[name]
    ws_data = wb.create_sheet("Data", 3)
    ws_data.append(_DATA_COLS + _LABEL_COLS)
    ws_rater = wb.create_sheet(rater_sheet, 4)
    ws_rater.append(_DATA_COLS + _LABEL_COLS)

    transferred = 0
    pending = 0
    for row in prep:
        rid = row["review_id"]
        labels = existing.get(rid, {})
        if labels:
            transferred += 1
        else:
            pending += 1
        data_row = [row.get(c, "") for c in _DATA_COLS]
        label_row = [labels.get(c, "") for c in _LABEL_COLS]
        ws_data.append(data_row + label_row)
        ws_rater.append(data_row + label_row)

    wb.save(wb_path)
    return {"rows": len(prep), "labels_transferred": transferred, "pending_labels": pending}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--workbook",
        type=Path,
        default=_EVAL / "rater A eval.xlsx",
        help="Workbook to update",
    )
    p.add_argument(
        "--labels-from",
        type=Path,
        default=None,
        help="Optional separate workbook to copy Rater_A labels from",
    )
    args = p.parse_args()
    stats = sync_workbook(args.workbook, rater_a_labels_path=args.labels_from)
    meta_path = _EVAL / "artifacts"
    batches = list(meta_path.glob("batch_meta_*.json"))
    batch_id = None
    if batches:
        batch_id = json.loads(sorted(batches)[-1].read_text()).get("batch_id")
    print(json.dumps({"workbook": str(args.workbook), "batch_id": batch_id, **stats}, indent=2))


if __name__ == "__main__":
    main()
