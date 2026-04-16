# Investor Readiness RAG Dashboard

One-page operating dashboard for fundraising readiness across **Trust (A)**, **Data (B)**, and **Money (C)** gates.

**Product end-state context:** RegBuddy’s long-term target is a **trustworthy FDA regulatory agent** for device teams. This dashboard tracks whether the trust/data/commercial prerequisites are strong enough to expand from today’s 510(k) readiness wedge toward that broader scope.

Legend:

- **Green**: done and verified (or automated checks in place with documented methodology)
- **Amber**: partially done; credible but not robust yet
- **Red**: not yet adequate for investor-grade claims

Last updated: **2026-03-31** — aligned with repo (trust eval harness, L4 `meta.anchor_fidelity`, vetting artifacts, CI).

**Evidence links (do not claim “validated” without these):**

- Methodology: [`docs/eval/README.md`](eval/README.md)
- Human vetting: [`docs/eval/VETTING_STUDY_RULES.md`](eval/VETTING_STUDY_RULES.md), [`docs/eval/vetting_batch_template.xlsx`](eval/vetting_batch_template.xlsx)
- Placeholder thresholds: [`docs/eval/trust_thresholds.json`](eval/trust_thresholds.json) (tune after baseline profiling)
- CI: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (repo root)

### Why Phase A (Trust) is not “complete” yet

**What is already in place:** Automated L4 anchor metrics (`meta.anchor_fidelity`), citation/chunk plumbing, unit and integration tests, vetting study rules + Excel template, leave-one-out rule ablation script, CI on the backend, and eval methodology in [`eval/README.md`](eval/README.md). L3 structured explainability and limits/positioning docs are in good shape.

**What is still missing (and why it is not just “more code”):**

| Gap | Why it remains open |
|-----|---------------------|
| **Locked / expanded eval corpus** | Stratified cases (including messy text) are needed to measure anchors and rules under realistic variance; a tiny JSON set is not enough to defend investor claims. |
| **Numeric thresholds** (`trust_thresholds.json`) | Cutoffs must follow **baseline profiling** on a fixed corpus; setting numbers without data would be arbitrary. |
| **Human rubric labels + kappa** | ESR / P@k / FAR require **blind duplicate review** and reconciliation—**calendar time** and a second rater, not a feature flag. |
| **Rule marginal-value policy** | Ablation is **runnable**; a **policy** (acceptable regression, when to drop or merge rules) requires agreement on metrics over a **frozen** batch. |
| **Messy-doc anchor coverage** | More edge-case fixtures or corpus rows are needed so “anchors work on hard PDFs/OCR” is evidence-backed. |
| **External L3 explanation examples** | Documentation polish for buyers; independent of corpus size. |

Until the rows above move, Trust stays **Amber** in the table below—even though engineering work on trust is substantial.

---

## A) Trust Gate

| Item | Status | Evidence | Next action |
|---|---|---|---|
| Anchored L4 citations | Amber | `text_chunks` + anchor fields in L4 responses; [`meta.anchor_fidelity`](../backend/app/services/evidence_gap/anchor_metrics.py) in API; unit tests [`test_anchor_metrics.py`](../backend/tests/test_anchor_metrics.py); integration [`test_evidence_gap_citation_anchors.py`](../backend/tests/test_evidence_gap_citation_anchors.py) | Fill `trust_thresholds.json` after baseline; expand messy-doc corpus; human ESR/P@k/FAR labels per vetting study |
| Deterministic L3 explainability | Green | Structured fields: `score_components`, `matched_terms`, `penalty_reasons`, `candidate_basis` | Add external-facing explanation examples in docs |
| Rule efficiency (no rule bloat) | Amber | [`RULE_KEYS`](../backend/app/services/evidence_gap/rules.py) + leave-one-out script [`l4_marginal_ablation.py`](../backend/scripts/l4_marginal_ablation.py); engine `enabled_rule_keys` | Run ablation on locked corpus; add policy gate on marginal deltas |
| Eval harness quality | Amber | Unit + integration tests; [`sample_cases.json`](eval/sample_cases.json) with `corpus_version` / `stratification` / `split`; eval README | Expand corpus; define numeric cutoffs in `trust_thresholds.json`; double-blind pilot (30–50 items) for kappa |
| Limits and positioning honesty | Green | [`docs/LIMITS_AND_POSITIONING.md`](LIMITS_AND_POSITIONING.md), roadmap alignment | Keep synced with API behavior each release |

---

## B) Data Gate

**Why this gate is still mostly Amber:** JWT and audit plumbing exist, but **investor-grade** Data means documented **secret rotation**, full **audit matrix** on sensitive routes, **verified** purge/lifecycle jobs, **deployment** validation beyond defaults, and **negative** cross-tenant tests—**process + test coverage**, not a single missing API.

| Item | Status | Evidence | Next action |
|---|---|---|---|
| Tenant auth mode (JWT) | Amber | `AUTH_MODE`, JWT deps, tenant principal flow in deps/routes | Add secret rotation runbook and stricter token policy |
| Audit trail coverage | Amber | `api_audit_events` + intake/evidence audit writes | Extend matrix to all sensitive analysis flows |
| Purge/lifecycle behavior | Amber | Intake purge removes DB + S3-derived data paths | Add staged lifecycle verification checklist/job |
| CORS/deployment hardening | Amber | `DEPLOYMENT_ENV` + `CORS_ALLOW_ORIGINS` controls added | Enforce non-dev startup validation in deployment scripts |
| Tenant isolation tests | Amber | Route-level checks present | Add explicit cross-tenant negative integration tests |

---

## C) Money Gate

**Why some rows stay Amber while the demo is Green:** The **product path** (pilot UI, intake → L3/L4 → export) is demonstrable; what is missing for **Money** credibility is **measured pilot value** (KPIs in the product) and **external proof** (case studies, pricing tied to outcomes)—**go-to-market evidence**, not more backend routes alone.

| Item | Status | Evidence | Next action |
|---|---|---|---|
| End-to-end demo flow | Green | `/pilot` + intake upload + L3/L4 + export path | Script a repeatable investor demo runbook |
| Exported trust artifact | Green | ZIP export includes versions and anchor coverage metadata | Add polished narrative summary file in export |
| KPI instrumentation | Amber | Initial meta fields present in export | Add pilot KPI collector (time saved / actionable gaps accepted) |
| Pricing/value narrative | Amber | Strategy docs define wedge and value proposition | Build 3 pilot case studies with baseline comparisons |

---

## Go/No-Go Summary

- **Current posture:** **Amber overall** (technically credible; trust **instrumentation and methodology** are in the repo; **evidence** for Green—corpus, thresholds, human labels, policy—is still in progress; see **Why Phase A (Trust) is not “complete” yet** above).
- **Fastest path to Green:**
  1. Expand eval corpus + lock gate set; publish thresholds in `trust_thresholds.json` and eval README.
  2. Complete vetting pilot (two raters, blind) + optional kappa; store `labels_v{N}.json` with version binding.
  3. Complete **Data** gate: audit matrix + tenant isolation + ops hardening.
  4. Produce 2–3 KPI-backed pilot case studies (**Money**).

---

## References

- [`docs/PRODUCT_ROADMAP.md`](PRODUCT_ROADMAP.md)
- [`docs/L4_EVIDENCE_GAP.md`](L4_EVIDENCE_GAP.md)
- [`docs/eval/README.md`](eval/README.md)
- [`backend/README.md`](../backend/README.md)
