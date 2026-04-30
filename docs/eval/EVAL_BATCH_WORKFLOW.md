# Eval batch workflow (freeze → ablation → human → gates)

End-to-end checklist for a **reproducible** eval batch aligned with [`artifacts/README.md`](artifacts/README.md) and [`VETTING_STUDY_RULES.md`](VETTING_STUDY_RULES.md).

## 1) Freeze this batch (snapshots + CSV + meta)

**Corpus drift:** If [`sample_cases.json`](sample_cases.json) changes (new case ids), **regenerate** artifacts so `vetting_batch_prep.csv` / snapshots / ablation stay aligned—commit the updated `docs/eval/artifacts/` set together.

**Goal:** Same engine run produces `vetting_batch_prep.csv`, `evidence_gap_snapshots_<corpus>.json`, `anchor_baseline_<corpus>.md`, and `batch_meta_<suffix>.json` — together they reproduce “what fired.”

From `backend/` with Postgres available:

```bash
source .venv/bin/activate
export DATABASE_URL='postgresql://...'
./scripts/freeze_eval_batch.sh
```

Optional custom corpus:

```bash
CASES=/path/to/cases.json ./scripts/freeze_eval_batch.sh
```

**Keep together in `docs/eval/artifacts/`:**

| Artifact | Role |
|----------|------|
| `batch_meta_*.json` | `batch_id`, `rules_version`, `extractor_version`, `corpus_id`, case list |
| `evidence_gap_snapshots_<corpus>.json` | Full L4 JSON per case (audit / diff) |
| `vetting_batch_prep.csv` | Gap–citation rows for the workbook **Data** sheet |
| `anchor_baseline_<corpus>.md` | `meta.anchor_fidelity` table for automated anchor metrics |

Commit these as a set when you lock a pilot or gate run (or store outside the repo if policy forbids committing exports).

## 2) Archive ablation for the same corpus

`freeze_eval_batch.sh` already runs `l4_marginal_ablation.py` and writes `l4_ablation_latest.json`. The script checks that **`rules_version`** matches between the newest `batch_meta_*.json` and the ablation file.

**Manual equivalent** (must use the **same** `--cases` file as export):

```bash
python scripts/l4_marginal_ablation.py \
  --cases ../docs/eval/sample_cases.json \
  --out ../docs/eval/artifacts/l4_ablation_latest.json
```

Interpretation: see [`marginal_value` deltas](MARGINAL_VALUE_POLICY.md) (`lost_gap_ids` / `gained_gap_ids` per omitted rule).

## 3) Human pass (study rules + template)

1. Read [`VETTING_STUDY_RULES.md`](VETTING_STUDY_RULES.md) (blind procedure, rubric columns).
2. Import or paste **`vetting_batch_prep.csv`** into [`vetting_batch_template.xlsx`](vetting_batch_template.xlsx) **Data** (column names align with the export script).
3. **Pilot size:** duplicate blind review on at least **`min_doubly_labeled_pilot_n`** rows (see [`trust_thresholds.json`](trust_thresholds.json); default target **30** for kappa).
4. Merge raters, reconcile, then lock **`labels_v{N}.json`** with `batch_id`, `rules_version`, `extractor_version`, and corpus reference.

Do not claim investor-grade “validated” metrics without **n**, **blind procedure**, **kappa**, and the **locked label file** (per [`INVESTOR_RAG_DASHBOARD.md`](../INVESTOR_RAG_DASHBOARD.md)).

## 4) Turn signals into gates

1. **Anchor fidelity** — After profiling the locked corpus, set numeric mins in [`trust_thresholds.json`](trust_thresholds.json) under `internal_anchor_fidelity` (from `anchor_baseline_*.md` distributions).
2. **Human rubric** — Set `esr_min_for_green_claim` (and related) once ESR is computed from locked labels.
3. **Marginal ablation** — Ratify [`MARGINAL_VALUE_POLICY.md`](MARGINAL_VALUE_POLICY.md), then fill `marginal_ablation` in `trust_thresholds.json` with agreed cutoffs (or keep `null` until ratified).

CI does **not** run ablation automatically; gates are policy + optional future workflow jobs.
