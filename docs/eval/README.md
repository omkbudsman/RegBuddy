# Evaluation and trust gate (RegBuddy)

This folder holds the **curated eval corpus**, **human vetting** artifacts, and methodology for moving the **Trust gate** toward investor-grade, falsifiable claims.

## Files

| File | Role |
|------|------|
| [`sample_cases.json`](sample_cases.json) | Device text cases with `expect` flags for Layer 2 extractor regression tests (`pytest tests/test_eval_sample_cases.py`). Includes `corpus_version`, `stratification`, optional `split`. |
| [`trust_thresholds.json`](trust_thresholds.json) | Placeholder numeric cutoffs for automated and human metrics (tune after baseline profiling; do not treat as final). |
| [`VETTING_STUDY_RULES.md`](VETTING_STUDY_RULES.md) | Study protocol: blind review, guardrails, version binding, what we do **not** claim. |
| [`vetting_batch_template.xlsx`](vetting_batch_template.xlsx) | Excel workbook for two raters (Instructions, Rubric, Data, Rater_A, Rater_B, Reconcile). Regenerate with `python scripts/generate_vetting_template.py` from the `backend/` directory after `pip install -e ".[dev]"`. |

## Metric suite

### A) Automated (CI-friendly) — internal anchor fidelity

Computed in API responses from `POST /device/evidence-gaps` under `meta.anchor_fidelity` (see [`anchor_metrics.py`](../../backend/app/services/evidence_gap/anchor_metrics.py)):

| Field | Meaning |
|-------|---------|
| `anchor_coverage` | `anchored_citations / total_citations` (`chunk_id` present) |
| `non_static_anchor_ratio` | Citations with `anchor_mode != rule_static` / total |
| `gap_non_static_anchor_rate` | Share of triggered gaps with ≥1 non-static anchor |

These prove **schema-level grounding**, not semantic correctness.

### B) Human rubric (pilot → scaled)

| Metric | Meaning |
|--------|---------|
| **ESR** | % of triggered gaps with ≥1 citation judged **sufficient** per rubric |
| **Attribution P@k** | Among top-*k* citations, fraction that **support** the gap |
| **FAR** | % of citations that are **irrelevant or misleading** as support |
| **Coverage–precision frontier** | Track tradeoffs when changing rule sensitivity or thresholds |
| **Inter-rater agreement** | Cohen’s / Fleiss’ kappa after blind duplicate labels |

### C) Rule efficiency — marginal value (leave-one-out)

Run from `backend/` with Postgres:

```bash
export DATABASE_URL=postgresql://...
python scripts/l4_marginal_ablation.py --out /tmp/l4_ablation.json
```

Uses stable [`RULE_KEYS`](../../backend/app/services/evidence_gap/rules.py) to omit one rule at a time and report which `gap_id`s disappear. Same logic as `enabled_rule_keys` on [`analyze_evidence_gaps`](../../backend/app/services/evidence_gap/engine.py) (internal / scripts; not exposed on HTTP by default).

## Corpus splits

| Split | Use |
|-------|-----|
| **dev** | Rubric tuning, exploratory thresholds |
| **locked_gate** | Final pass/fail only; do not tune cutoffs on this set after lock |
| **challenge** | Messy/OCR-like text; optional advisory until promoted |

Set `split` on each case in `sample_cases.json` as you grow the corpus.

## Cutoff methodology (not arbitrary)

1. **Baseline profiling** — Measure metric distributions on the dev corpus.
2. **Error-cost framing** — Weight false confidence vs missed gaps for your product posture.
3. **Statistical confidence** — Use Wilson or bootstrap CIs; gate on conservative bounds where applicable.
4. **Ratcheting** — Start with achievable thresholds; tighten after stable releases + changelog.
5. **Baseline comparison** — Beat a documented simple baseline (e.g. static-only citations) by a margin.

Document chosen numbers in `trust_thresholds.json` and the [investor dashboard](../INVESTOR_RAG_DASHBOARD.md).

## How to run tests

From **`backend/`**:

```bash
pytest tests/test_eval_sample_cases.py tests/test_anchor_metrics.py -q
```

Integration (Postgres + migrations):

```bash
export RUN_INTEGRATION_TESTS=1
export DATABASE_URL=postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy
pytest tests/test_evidence_gap_citation_anchors.py tests/test_device_match.py -q
```

## Relationship to versions

- **Layer 2:** `EXTRACTOR_VERSION` / feature schema in API meta.
- **Layer 4:** `rules_version` in `POST /device/evidence-gaps`.
- **Vetting:** bind labels to `rules_version`, `extractor_version`, `corpus_id`, `batch_id`.

See also [../LIMITS_AND_POSITIONING.md](../LIMITS_AND_POSITIONING.md) and [../L4_EVIDENCE_GAP.md](../L4_EVIDENCE_GAP.md).
