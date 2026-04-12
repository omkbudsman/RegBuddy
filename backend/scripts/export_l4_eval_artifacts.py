#!/usr/bin/env python3
"""
Export L4 anchor baselines + frozen evidence-gap snapshots for eval / vetting prep.

Requires Postgres + DATABASE_URL (same as l4_marginal_ablation.py).

Usage (from backend/):
  export DATABASE_URL=postgresql://...
  python scripts/export_l4_eval_artifacts.py [--cases ../docs/eval/sample_cases.json]

Writes under docs/eval/artifacts/:
  - anchor_baseline_<corpus>.md
  - evidence_gap_snapshots_<corpus>.json
  - batch_meta_<batch_id_short>.json
  - vetting_batch_prep.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.evidence_gap.engine import analyze_evidence_gaps  # noqa: E402
from app.services.evidence_gap.rules import RULES_VERSION  # noqa: E402
from app.core.config import get_settings  # noqa: E402


def _load_cases(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise SystemExit("cases file must be a JSON array")
    return raw


def main() -> None:
    ap = argparse.ArgumentParser(description="Export L4 snapshots + anchor baseline for eval")
    ap.add_argument(
        "--cases",
        type=Path,
        default=_BACKEND_ROOT.parent / "docs" / "eval" / "sample_cases.json",
    )
    args = ap.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        print("DATABASE_URL is required", file=sys.stderr)
        raise SystemExit(2)

    cases = _load_cases(args.cases)
    corpus_version = "mixed"
    if cases and isinstance(cases[0].get("corpus_version"), str):
        corpus_version = cases[0]["corpus_version"]

    out_dir = _BACKEND_ROOT.parent / "docs" / "eval" / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)

    batch_id = f"batch_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    settings = get_settings()
    extractor_version = settings.extractor_version

    snapshots: list[dict] = []
    md_rows: list[tuple[str, str, str, str, str, str, str]] = []
    csv_rows: list[dict] = []

    vetting_headers = [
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

    with Session(create_engine(url)) as db:
        for row in cases:
            cid = str(row.get("id", "unknown"))
            iu = (row.get("intended_use") or "").strip()
            dd = (row.get("device_description") or "").strip()
            cv = row.get("corpus_version") or corpus_version
            resp = analyze_evidence_gaps(
                db,
                intended_use=iu,
                device_description=dd,
                tenant_id=None,
                intake_id=None,
                match_top_k=5,
                enabled_rule_keys=None,
            )
            af = resp.meta.get("anchor_fidelity") or {}
            md_rows.append(
                (
                    cid,
                    cv,
                    str(af.get("anchor_coverage", "")),
                    str(af.get("non_static_anchor_ratio", "")),
                    str(af.get("gap_non_static_anchor_rate", "")),
                    str(af.get("total_citations", "")),
                    str(af.get("triggered_gaps", "")),
                )
            )
            snap = {
                "case_id": cid,
                "corpus_version": cv,
                "intended_use": iu,
                "device_description": dd,
                "response": resp.model_dump(mode="json"),
            }
            snapshots.append(snap)

            ctx_excerpt = (iu[:200] + " … " + dd[:200]) if (iu or dd) else ""
            review_seq = 0
            for g in resp.gaps:
                cites = g.citations or []
                if not cites:
                    review_seq += 1
                    csv_rows.append(
                        {
                            "review_id": f"{cid}__{g.gap_id}__{review_seq}",
                            "batch_id": batch_id,
                            "case_id": cid,
                            "rules_version": RULES_VERSION,
                            "extractor_version": extractor_version,
                            "gap_id": g.gap_id,
                            "gap_title": g.title,
                            "device_context_excerpt": ctx_excerpt[:500],
                            "citation_index": "",
                            "source_type": "",
                            "source_id": "",
                            "chunk_id": "",
                            "citation_excerpt": "",
                            "anchor_mode": "",
                        }
                    )
                    continue
                for ci, c in enumerate(cites):
                    review_seq += 1
                    csv_rows.append(
                        {
                            "review_id": f"{cid}__{g.gap_id}__{ci}",
                            "batch_id": batch_id,
                            "case_id": cid,
                            "rules_version": RULES_VERSION,
                            "extractor_version": extractor_version,
                            "gap_id": g.gap_id,
                            "gap_title": g.title,
                            "device_context_excerpt": ctx_excerpt[:500],
                            "citation_index": str(ci),
                            "source_type": c.source_type,
                            "source_id": c.source_id or "",
                            "chunk_id": c.chunk_id or "",
                            "citation_excerpt": (c.snippet or "")[:2000],
                            "anchor_mode": c.anchor_mode or "",
                        }
                    )

    meta = {
        "batch_id": batch_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "rules_version": RULES_VERSION,
        "extractor_version": extractor_version,
        "corpus_id": corpus_version,
        "case_file": str(args.cases),
        "case_ids": [c.get("id") for c in cases],
        "case_count": len(cases),
    }

    meta_path = out_dir / f"batch_meta_{batch_id.split('_')[-1]}.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    snap_path = out_dir / f"evidence_gap_snapshots_{corpus_version}.json"
    snap_path.write_text(json.dumps(snapshots, indent=2), encoding="utf-8")

    md_path = out_dir / f"anchor_baseline_{corpus_version}.md"
    lines = [
        f"# Anchor fidelity baseline — `{corpus_version}`",
        "",
        f"- **rules_version:** `{RULES_VERSION}`",
        f"- **extractor_version:** `{extractor_version}`",
        f"- **batch_id:** `{batch_id}`",
        f"- **source cases:** [`sample_cases.json`](../sample_cases.json)",
        "",
        "| case_id | corpus_version | anchor_coverage | non_static_anchor_ratio | gap_non_static_anchor_rate | total_citations | triggered_gaps |",
        "|---------|----------------|-----------------|-------------------------|----------------------------|-----------------|----------------|",
    ]
    for r in md_rows:
        lines.append("| " + " | ".join(r) + " |")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    csv_path = out_dir / "vetting_batch_prep.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=vetting_headers)
        w.writeheader()
        for r in csv_rows:
            w.writerow({k: r.get(k, "") for k in vetting_headers})

    print(f"Wrote {meta_path.name}, {snap_path.name}, {md_path.name}, {csv_path.name}")


if __name__ == "__main__":
    main()
