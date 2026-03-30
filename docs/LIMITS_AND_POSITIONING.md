# Limits and positioning (trust)

This document states **what RegBuddy claims and what it does not**, so partners and customers can evaluate the product honestly.

## Not predictions

- The product does **not** predict **FDA approval**, **clearance probability**, or **reviewer decisions**.
- Outputs are **readiness and triage aids**: similarity, structured signals, rule-based gap suggestions, and citations to **public** sources and **your** text—not a regulatory determination.

## Layer 3 — similar 510(k) rows (“predicate candidates”)

- Ranked **510(k)** rows are **retrieval candidates** based on **name/title similarity** (and optional **Layer 2 feature overlap** when stored features exist). They are **not** the **legal predicate** named in any submission unless you independently establish that relationship in your filing.
- **Scores and tiers** are **heuristic** (trigram, keyword overlap, feature blend). They support **comparison and triage**, not a legal “predicate strength” verdict.

## Layer 4 — evidence gaps

- Gaps come from a **versioned, deterministic rule pack** over **extracted features** (and optional internal L3 context). They are **recommendations for human review**, not an exhaustive checklist of everything FDA might request.
- **Citations (v1)** may include **guidance id + title** and **static** policy text. **Paragraph-level** anchors are a **planned** improvement when chunked text or section ids exist—see [L4_EVIDENCE_GAP.md](L4_EVIDENCE_GAP.md).

## Versioning and reproduction

- **`EXTRACTOR_VERSION`** and **`rules_version`** (and feature **schema version** in API meta) identify which logic produced a result. For reproducibility, record **inputs** (text or intake id) and these versions together.

## When outputs may be wrong or empty

- **Sparse or noisy text** yields weak extraction and weak match.
- **No stored Layer 2 features** for a 510(k) or guidance row limits overlap-based scoring for that row.
- **OCR / scan-only PDFs** may produce little or no extractable text unless OCR is applied (product policy).

For product language aligned with buyers, see the root [README.md](../README.md) **Core bet** and **Gates** sections.
