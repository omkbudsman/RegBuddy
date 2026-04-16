#!/usr/bin/env bash
# Freeze an eval batch: export L4 snapshots + CSV + batch_meta, then L4 ablation JSON.
# Same corpus file for both so rules_version / engine path stay aligned.
#
# Usage (from repo root or anywhere):
#   cd backend && source .venv/bin/activate
#   export DATABASE_URL=postgresql://...
#   ./scripts/freeze_eval_batch.sh
#
# Optional:
#   CASES=/path/to/cases.json ./scripts/freeze_eval_batch.sh
#
set -euo pipefail

BACKEND_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO_ROOT="$(cd "$BACKEND_ROOT/.." && pwd)"
CASES="${CASES:-$REPO_ROOT/docs/eval/sample_cases.json}"
OUT_DIR="$REPO_ROOT/docs/eval/artifacts"
ABLATION_OUT="$OUT_DIR/l4_ablation_latest.json"

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is required" >&2
  exit 2
fi
if [[ ! -f "$CASES" ]]; then
  echo "Cases file not found: $CASES" >&2
  exit 2
fi

cd "$BACKEND_ROOT"
echo "=== 1) Export snapshots, batch_meta_*.json, vetting_batch_prep.csv, anchor_baseline ==="
python scripts/export_l4_eval_artifacts.py --cases "$CASES"

echo ""
echo "=== 2) Ablation → $ABLATION_OUT ==="
python scripts/l4_marginal_ablation.py --cases "$CASES" --out "$ABLATION_OUT"

echo ""
echo "=== 3) rules_version check (export batch vs ablation) ==="
LATEST_META="$(ls -t "$OUT_DIR"/batch_meta_*.json 2>/dev/null | head -1 || true)"
if [[ -n "$LATEST_META" && -f "$ABLATION_OUT" ]]; then
  RV_META=""
  RV_AB=""
  if command -v jq >/dev/null 2>&1; then
    RV_META="$(jq -r '.rules_version' "$LATEST_META")"
    RV_AB="$(jq -r '.rules_version' "$ABLATION_OUT")"
  else
    RV_META="$(python3 -c "import json; print(json.load(open('$LATEST_META'))['rules_version'])")"
    RV_AB="$(python3 -c "import json; print(json.load(open('$ABLATION_OUT'))['rules_version'])")"
  fi
  echo "  batch_meta:  $RV_META  ($LATEST_META)"
  echo "  ablation:    $RV_AB  ($ABLATION_OUT)"
  if [[ "$RV_META" != "$RV_AB" ]]; then
    echo "  WARNING: rules_version mismatch — investigate before freezing." >&2
    exit 1
  fi
  echo "  OK: rules_version matches."
else
  echo "  (Could not compare; ensure $OUT_DIR has batch_meta_*.json and ablation output.)"
fi

echo ""
echo "Done. Next: follow docs/eval/EVAL_BATCH_WORKFLOW.md (human labels + gates)."
