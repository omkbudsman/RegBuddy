# L4 human vetting study — rules and guardrails

This document defines **how** two human raters evaluate Layer 4 (L4) evidence-gap outputs for **trust metrics** (e.g. Evidence Sufficiency Rate, attribution precision, false attribution). It is **not** a clinical trial protocol; it is an **internal quality study** for product and investor-grade honesty.

## Purpose

- Measure whether citations **ground** gap claims (beyond “anchor fields present”).
- Compute **inter-rater agreement** (e.g. Cohen’s kappa) on a pilot batch before scaling labels.
- **Does not** measure FDA approval likelihood, clearance probability, or reviewer behavior.

## What is being labeled

- **Unit of review (default):** one **gap–citation pair** (one row in [`vetting_batch_template.xlsx`](vetting_batch_template.xlsx)).
- **Alternative:** one row per **gap** only if you collapse to ESR-only (document which mode you used in the locked label file).

## Roles

| Role | Duty |
|------|------|
| **Primary** | Owns rubric, exports batches, adjudicates ties, locks `labels_v{N}.json`. |
| **Secondary rater** | Independent blind review on the **same** rows. |
| **LLM (optional)** | May propose draft labels stored in a separate column (`llm_suggestion`); **never** used as ground truth for kappa. |

## Inclusion and exclusion (corpus)

- **Preferred:** Public or synthetic device narratives aligned with [`sample_cases.json`](sample_cases.json) and expanded eval cases; no confidential customer PHI/PII in **shared** spreadsheets.
- **Exclusion:** Unredacted identifiable patient data; proprietary client submissions unless under a separate legal agreement and stored outside the public repo.
- **Excerpts:** Prefer normalized text + chunk excerpts already shown by the API; full PDFs optional for dispute resolution only.

## Blind procedure

1. Export a **batch** with stable `batch_id`, `rules_version`, `extractor_version`.
2. Rater A completes **Rater_A** sheet (or `*_raterA.xlsx` copy).
3. Rater B completes **Rater_B** without viewing A’s labels.
4. Merge on `review_id`; record disagreements.
5. Reconcile: discuss disagreements; Primary assigns `final_*` if still split (log one-line reason).
6. **Lock:** write `labels_v{N}.json` with corpus id, batch id, rater ids, date, and hash.

## Rubric fields (columns)

- **sufficient_ynu (Yes / No / Unclear):** Does this citation (or the gap’s bundle, if you define per-gap mode) meet a **minimum** bar to justify surfacing this gap?
- **supports_claim (Supports / Partial / Does not support):** Does the cited text **support** the gap’s claim?
- **false_attribution_yn (Y / N):** Is the citation **misleading or irrelevant** as written for this gap?

See **Rubric** sheet in the Excel template for a short summary.

## Guardrails

- **Stop and escalate** if unexpected sensitive content appears in an export.
- **LLM assist:** If used, every batch notes `llm_assist=true` and which model/version in the label file metadata.
- **Claims:** Investor-facing “validated” or “proven” language is **not** allowed from this study alone; cite **n**, **blind procedure**, **kappa**, and **locked label file** per [`INVESTOR_RAG_DASHBOARD.md`](../INVESTOR_RAG_DASHBOARD.md).

## Version binding

Human labels apply **only** to the stated:

- `rules_version` (L4 rule pack),
- `extractor_version` (Layer 2 extractors),
- `corpus_id` / `batch_id`.

If any of these change materially, previous labels are **not** automatically portable; re-run or subset-verify.

## References (methods)

- Cohen’s kappa for two raters; Fleiss’ kappa for three or more.
- Landis & Koch (1977) interpretation bands for kappa are common **rule-of-thumb** labels (slight / moderate / substantial); treat as guidance, not regulation.

## Related files

- [`README.md`](README.md) — full metric suite and cutoff methodology.
- [`vetting_batch_template.xlsx`](vetting_batch_template.xlsx) — facilitator workbook.
