# Investor Readiness RAG Dashboard

One-page operating dashboard for fundraising readiness across **Trust (A)**, **Data (B)**, and **Money (C)** gates.

Legend:
- **Green**: done and verified
- **Amber**: partially done; credible but not robust yet
- **Red**: not yet adequate for investor-grade claims

Last updated: manual snapshot after Phase A/B/C implementation pass.

---

## A) Trust Gate

| Item | Status | Evidence | Next action |
|---|---|---|---|
| Anchored L4 citations | Amber | `text_chunks` + anchor fields in L4 responses; tests added | Increase anchor coverage on messy docs; add anchor fidelity threshold in CI |
| Deterministic L3 explainability | Green | Structured fields: `score_components`, `matched_terms`, `penalty_reasons`, `candidate_basis` | Add external-facing explanation examples in docs |
| Rule efficiency (no rule bloat) | Amber | Rule-pack refactor started, efficiency policy documented | Add per-rule marginal value report to eval harness |
| Eval harness quality | Amber | Unit + integration tests pass; curated sample cases exist | Expand sample corpus; define target precision/coverage cutoffs |
| Limits and positioning honesty | Green | `docs/LIMITS_AND_POSITIONING.md` and roadmap alignment | Keep synced with API behavior each release |

---

## B) Data Gate

| Item | Status | Evidence | Next action |
|---|---|---|---|
| Tenant auth mode (JWT) | Amber | `AUTH_MODE`, JWT deps, tenant principal flow in deps/routes | Add secret rotation runbook and stricter token policy |
| Audit trail coverage | Amber | `api_audit_events` + intake/evidence audit writes | Extend matrix to all sensitive analysis flows |
| Purge/lifecycle behavior | Amber | Intake purge removes DB + S3-derived data paths | Add staged lifecycle verification checklist/job |
| CORS/deployment hardening | Amber | `DEPLOYMENT_ENV` + `CORS_ALLOW_ORIGINS` controls added | Enforce non-dev startup validation in deployment scripts |
| Tenant isolation tests | Amber | Route-level checks present | Add explicit cross-tenant negative integration tests |

---

## C) Money Gate

| Item | Status | Evidence | Next action |
|---|---|---|---|
| End-to-end demo flow | Green | `/pilot` + intake upload + L3/L4 + export path | Script a repeatable investor demo runbook |
| Exported trust artifact | Green | ZIP export includes versions and anchor coverage metadata | Add polished narrative summary file in export |
| KPI instrumentation | Amber | Initial meta fields present in export | Add pilot KPI collector (time saved / actionable gaps accepted) |
| Pricing/value narrative | Amber | Strategy docs define wedge and value proposition | Build 3 pilot case studies with baseline comparisons |

---

## Go/No-Go Summary

- **Current posture:** **Amber overall** (technically credible, needs stronger evidence depth and operational policy hardening for investor confidence).
- **Fastest path to Green:**
  1. Expand eval corpus and publish thresholds
  2. Complete audit + tenant isolation matrix
  3. Produce 2–3 KPI-backed pilot case studies

---

## References

- [`docs/PRODUCT_ROADMAP.md`](PRODUCT_ROADMAP.md)
- [`docs/L4_EVIDENCE_GAP.md`](L4_EVIDENCE_GAP.md)
- [`docs/eval/README.md`](eval/README.md)
- [`backend/README.md`](../backend/README.md)
