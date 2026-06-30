#!/usr/bin/env python3
"""Merge rater workbooks into labels_v1.json and compute rubric metrics."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook

_REPO = Path(__file__).resolve().parents[2]
_EVAL = _REPO / "docs" / "eval"
_LABEL_COLS = ["sufficient_ynu", "supports_claim", "false_attribution_yn", "notes"]


def _read_rater_sheet(path: Path, sheet: str) -> dict[str, dict]:
    wb = load_workbook(path, read_only=True, data_only=True)
    if sheet not in wb.sheetnames:
        wb.close()
        return {}
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    headers = [str(h).strip() if h else "" for h in rows[0]]
    out: dict[str, dict] = {}
    for row in rows[1:]:
        r = dict(zip(headers, row))
        rid = str(r.get("review_id", "")).strip()
        if not rid:
            continue
        if any(r.get(c) not in (None, "") for c in _LABEL_COLS[:3]):
            out[rid] = {k: r.get(k) for k in _LABEL_COLS if r.get(k) not in (None, "")}
            out[rid]["case_id"] = r.get("case_id")
            out[rid]["gap_id"] = r.get("gap_id")
            out[rid]["batch_id"] = r.get("batch_id")
    wb.close()
    return out


def _cohen_kappa(a: list[str], b: list[str]) -> float | None:
    if len(a) != len(b) or not a:
        return None
    cats = sorted(set(a) | set(b))
    n = len(a)
    agree = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = {c: a.count(c) / n for c in cats}
    pb = {c: b.count(c) / n for c in cats}
    pe = sum(pa[c] * pb[c] for c in cats)
    if pe >= 1.0:
        return 1.0
    return round((agree - pe) / (1 - pe), 4)


def _esr(labels: list[dict]) -> float | None:
    vals = [str(l.get("sufficient_ynu", "")).lower() for l in labels if l.get("sufficient_ynu")]
    if not vals:
        return None
    yes = sum(1 for v in vals if v in ("yes", "y"))
    return round(yes / len(vals), 4)


def _far(labels: list[dict]) -> float | None:
    vals = [str(l.get("false_attribution_yn", "")).lower() for l in labels if l.get("false_attribution_yn")]
    if not vals:
        return None
    yes = sum(1 for v in vals if v in ("y", "yes"))
    return round(yes / len(vals), 4)


def lock_labels(
    *,
    rater_a: Path,
    rater_b: Path | None,
    batch_meta: Path,
    out_path: Path,
    rater_a_id: str = "rater_a",
    rater_b_id: str = "rater_b",
) -> dict:
    meta = json.loads(batch_meta.read_text())
    ra = _read_rater_sheet(rater_a, "Rater_A")
    rb = _read_rater_sheet(rater_b, "Rater_B") if rater_b and rater_b.exists() else {}

    merged: list[dict] = []
    overlap_ids = sorted(set(ra) & set(rb))
    for rid in sorted(set(ra) | set(rb)):
        entry: dict = {"review_id": rid, "rater_a": ra.get(rid), "rater_b": rb.get(rid)}
        if rid in ra and rid in rb:
            a_suff = str(ra[rid].get("sufficient_ynu", "")).lower()
            b_suff = str(rb[rid].get("sufficient_ynu", "")).lower()
            if a_suff == b_suff:
                entry["final_sufficient_ynu"] = a_suff
            else:
                entry["final_sufficient_ynu"] = None
                entry["needs_reconciliation"] = True
        elif rid in ra:
            entry["final_sufficient_ynu"] = str(ra[rid].get("sufficient_ynu", "")).lower() or None
        merged.append(entry)

    doubly = [m for m in merged if m.get("rater_a") and m.get("rater_b")]
    kappa = None
    if len(doubly) >= 2:
        kappa = _cohen_kappa(
            [str(m["rater_a"].get("sufficient_ynu", "")).lower() for m in doubly],
            [str(m["rater_b"].get("sufficient_ynu", "")).lower() for m in doubly],
        )

    final_labels = [m for m in merged if m.get("final_sufficient_ynu")]
    payload = {
        "version": 1,
        "locked_at": datetime.now(timezone.utc).isoformat(),
        "batch_id": meta["batch_id"],
        "corpus_id": meta.get("corpus_id", "eval-1"),
        "rules_version": meta["rules_version"],
        "extractor_version": meta["extractor_version"],
        "rater_a_id": rater_a_id,
        "rater_b_id": rater_b_id if rb else None,
        "status": "locked" if rb and len(rb) >= len(ra) else "rater_a_partial",
        "counts": {
            "total_rows": len(merged),
            "rater_a_labeled": len(ra),
            "rater_b_labeled": len(rb),
            "doubly_labeled": len(doubly),
            "needs_reconciliation": sum(1 for m in merged if m.get("needs_reconciliation")),
            "pending_rater_a": meta.get("case_count", 0),
        },
        "metrics": {
            "cohen_kappa_sufficient": kappa,
            "esr_rater_a": _esr(list(ra.values())),
            "far_rater_a": _far(list(ra.values())),
            "esr_final": _esr(final_labels) if final_labels else None,
        },
        "labels": merged,
    }
    raw = json.dumps(payload, indent=2, sort_keys=True)
    payload["content_sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    out_path.write_text(json.dumps(payload, indent=2))
    return payload


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rater-a", type=Path, default=_EVAL / "rater A eval.xlsx")
    p.add_argument("--rater-b", type=Path, default=_EVAL / "rater B eval.xlsx")
    p.add_argument(
        "--batch-meta",
        type=Path,
        default=_EVAL / "artifacts/batch_meta_2c019a5f.json",
    )
    p.add_argument("--out", type=Path, default=_EVAL / "labels_v1.json")
    args = p.parse_args()
    result = lock_labels(
        rater_a=args.rater_a,
        rater_b=args.rater_b,
        batch_meta=args.batch_meta,
        out_path=args.out,
    )
    print(json.dumps({"out": str(args.out), "status": result["status"], "metrics": result["metrics"]}, indent=2))


if __name__ == "__main__":
    main()
