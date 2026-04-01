#!/usr/bin/env python3
"""
Run leave-one-out L4 ablation over text-only eval cases (no intake).

Requires Postgres + migrated DB + RUN_INTEGRATION-style data for L3 (optional empty still runs).

Usage (from backend/):
  export DATABASE_URL=postgresql://...
  python scripts/l4_marginal_ablation.py [--cases path/to/sample_cases.json] [--out report.json]

Emits JSON with per-case marginal deltas (which gap_ids disappear when a rule is omitted).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Run from backend/ so `app` resolves after pip install -e .
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.evidence_gap.engine import analyze_evidence_gaps  # noqa: E402
from app.services.evidence_gap.marginal_value import marginal_report_for_case  # noqa: E402
from app.services.evidence_gap.rules import RULE_KEYS, RULES_VERSION  # noqa: E402


def _load_cases(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise SystemExit("cases file must be a JSON array")
    return raw


def main() -> None:
    ap = argparse.ArgumentParser(description="L4 leave-one-out marginal ablation report")
    ap.add_argument(
        "--cases",
        type=Path,
        default=_BACKEND_ROOT.parent / "docs" / "eval" / "sample_cases.json",
        help="Eval cases JSON (default: docs/eval/sample_cases.json)",
    )
    ap.add_argument("--out", type=Path, default=None, help="Write JSON report to this path")
    args = ap.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        print("DATABASE_URL is required", file=sys.stderr)
        raise SystemExit(2)

    cases = _load_cases(args.cases)
    engine = create_engine(url)
    reports: list[dict] = []

    with Session(engine) as db:
        for row in cases:
            cid = row.get("id", "unknown")
            iu = (row.get("intended_use") or "").strip()
            dd = (row.get("device_description") or "").strip()
            base = analyze_evidence_gaps(
                db,
                intended_use=iu,
                device_description=dd,
                tenant_id=None,
                intake_id=None,
                match_top_k=5,
                enabled_rule_keys=None,
            )
            baseline_ids = {g.gap_id for g in base.gaps}
            ablations: dict[str, set[str]] = {}
            for key in RULE_KEYS:
                omit = frozenset(RULE_KEYS) - {key}
                out = analyze_evidence_gaps(
                    db,
                    intended_use=iu,
                    device_description=dd,
                    tenant_id=None,
                    intake_id=None,
                    match_top_k=5,
                    enabled_rule_keys=omit,
                )
                ablations[key] = {g.gap_id for g in out.gaps}
            reports.append(
                marginal_report_for_case(case_id=str(cid), baseline_ids=baseline_ids, ablations=ablations)
            )

    payload = {
        "rules_version": RULES_VERSION,
        "case_count": len(reports),
        "cases": reports,
    }
    text = json.dumps(payload, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
