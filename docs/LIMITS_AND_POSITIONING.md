# Limits and positioning (trust)

This document states **what RegBuddy claims and what it does not**, so partners and customers can evaluate the product honestly.

## Two product versions (claims discipline)

- **Version A — Readiness Demo (barebones):** Position as **triage + export**: predicate **candidates**, rule-based **gap suggestions**, citations where available, plus (when shipped) a **structured evidence-study ledger** scaffolding RA/QA V&V/testing expectations—not an exhaustive FDA checklist, pathway verdict, or unattended filing assist.
- **Version B — Agentic Platform MVP:** Adds structured intake, pathway **hypotheses**, persisted **trace UX** (narrative ↔ requirements ↔ risk ↔ V&V ↔ eSTAR sections), coached workflow, persisted selections, readiness workflow, **human-gated filing assist**—still **never** unattended FDA submission; all judgments **human-reviewed** where they resemble regulatory determinations.

Regardless of version, the rest of this document applies—especially **Not predictions** and the Layer sections (no approval prediction; predicates are candidates unless you establish them independently).

## Long-term vision vs current claims

- Long-term, RegBuddy aims to become a **human-supervised, agentic FDA 510(k) evidence and submission-readiness platform** for med-device teams (SaMD-first): specialized workflow agents (intake, pathway hypotheses, predicate strategy, evidence planning—including **structured RA/QA V&V / study-expectation artifacts**—gaps/traceability, eSTAR-oriented readiness, exports, **coached packaging**, and **human-gated filing assistance**) backed by citation-grounded logic—not a generic chatbot.
- **Agent outputs** (especially pathway classification, predicate suitability, and filing preparedness) are **decision support** until an authorized human records review/sign-off; the product must never imply FDA or the software has made a final regulatory determination.
- **Filing stance:** RegBuddy targets an **explicitly supervised** path: humans trigger, review, and own **every** FDA-facing action—**never** unattended or software-initiated submission. **Assistant-style** completeness checks, bundle prep, checklist-driven handoffs, and “ready to paste/upload” payloads are **in scope** as the product matures (**Version B**)—still not “the software filed for you.”
- **Near-term honesty:** Ship claims match what exists in repo (engines + memo/checklist exports today; **study ledger** and coached filing assist are **planned** per [`PRODUCT_ROADMAP.md`](PRODUCT_ROADMAP.md)). Expansion is gated by demonstrated trust (eval thresholds, citation quality, reviewer agreement), not marketing language alone.

## Not predictions

- The product does **not** predict **FDA approval**, **clearance probability**, or **reviewer decisions**.
- Outputs are **readiness and triage aids**: similarity, structured signals, rule-based gap suggestions, and citations to **public** sources and **your** text—not a regulatory determination.

## Layer 3 — similar 510(k) rows (“predicate candidates”)

- Ranked **510(k)** rows are **retrieval candidates** based on **name/title similarity** (and optional **Layer 2 feature overlap** when stored features exist). They are **not** the **legal predicate** named in any submission unless you independently establish that relationship in your filing.
- **Scores and tiers** are **heuristic** (trigram, keyword overlap, feature blend). They support **comparison and triage**, not a legal “predicate strength” verdict.

## Layer 4 — evidence gaps

- Gaps come from a **versioned, deterministic rule pack** over **extracted features** (and optional internal L3 context). They are **recommendations for human review**, not an exhaustive checklist of everything FDA might request.
- **Citations** may include **guidance id + title**, **static** policy text, and—when chunked text exists—**chunk-level anchors** (`chunk_id`, offsets, `anchor_mode` such as `exact_phrase`, `section_match`, or explicit `rule_static` fallback). Semantic “does this citation support the gap?” requires **human rubric** evaluation; see [docs/eval/README.md](eval/README.md) and [docs/eval/VETTING_STUDY_RULES.md](eval/VETTING_STUDY_RULES.md).

## Versioning and reproduction

- **`EXTRACTOR_VERSION`** and **`rules_version`** (and feature **schema version** in API meta) identify which logic produced a result. For reproducibility, record **inputs** (text or intake id) and these versions together.

## When outputs may be wrong or empty

- **Sparse or noisy text** yields weak extraction and weak match.
- **No stored Layer 2 features** for a 510(k) or guidance row limits overlap-based scoring for that row.
- **OCR / scan-only PDFs** may produce little or no extractable text unless OCR is applied (product policy).

For product language aligned with buyers, see the root [README.md](../README.md) **Core bet** and **Gates** sections.
