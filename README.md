# RegBuddy

Backend and tooling for **human-supervised, agentic FDA 510(k) evidence and submission-readiness**—starting **SaMD-first**, with room to broaden across software-heavy 510(k)s as the wedge proves out.

**What we ingest and reason over:** public FDA-related data (510(k) metadata and summaries, classifications, guidance), plus **customer intake** (text and uploads). **What we ship toward:** not a chatbot—a **structured workflow** where specialized agents support intake normalization, pathway hypotheses, predicate strategy, evidence planning—including **structured RA/QA-aligned V&V / study-expectation outputs**—gap analysis, **traceability** checks, eSTAR-oriented readiness mapping, coached packaging, exports, and (on the **human-gated** path) **supervised filing assistance** (prep, validation prompts, bundle handoff). **Final regulatory conclusions and every FDA-facing action stay human-owned**; we do **not** promise clearance or **unsupervised/automated** FDA submission (**no unattended “software files for you”**). See **`docs/LIMITS_AND_POSITIONING.md`** and **`docs/PRODUCT_ROADMAP.md`** for Version A vs B sequencing.

The **core differentiator over time** is a **living evidence graph**: traceable links among device narrative, claims, software functions, hazards/controls, requirements, verification/validation evidence, predicate devices, product codes, guidance citations, and submission sections—so the system maintains **structured traceability**, not only prose.

RegBuddy remains **trust-first**: deterministic rules and citation-backed retrieval stay the spine; optional LLM steps are **narrow, schema-bound, and reviewed**, never a substitute for RA judgment.

## Product roadmap (canonical)

**Vision, sequencing, technology choices (Neo4j, Airflow, AI approaches), and funding timeline notes** live in:

**[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)**

Investor-facing readiness snapshot:

**[docs/INVESTOR_RAG_DASHBOARD.md](docs/INVESTOR_RAG_DASHBOARD.md)**

**Trust evaluation** (metrics, vetting protocol, corpus splits, Excel template) lives in **[docs/eval/README.md](docs/eval/README.md)**. CI runs `pytest` on the backend on each push/PR (see `.github/workflows/ci.yml`).

**Trust gate (Phase A) — what is *not* complete yet, and why:** The repo has the **instrumentation** (L4 `meta.anchor_fidelity`, tests, vetting workbook + study rules, leave-one-out ablation script, CI) and **methodology** docs, but **investor-grade “Green”** on the [Trust dashboard](docs/INVESTOR_RAG_DASHBOARD.md) still depends on work that is **not** finished in code alone: (1) a **sized or locked eval corpus** (including messy/edge text) to measure anchor behavior and rules at scale; (2) **numeric thresholds** in [`docs/eval/trust_thresholds.json`](docs/eval/trust_thresholds.json), which require **baseline profiling** on that corpus (values cannot be invented credibly); (3) **human labels** for sufficiency / attribution (ESR, P@k, FAR) and **inter-rater agreement** (kappa)—this is **rater time**, not a missing endpoint; (4) a **policy** on per-rule marginal value (what counts as regression) applied to a **frozen** batch; (5) small **doc polish** (e.g. external-facing L3 explanation examples). See **[docs/INVESTOR_RAG_DASHBOARD.md](docs/INVESTOR_RAG_DASHBOARD.md)** for the live status table.

That document is the long-lived reference for what we are building and why.

## Two product versions

RegBuddy is intentionally described as **two shippable products** under one vision—see **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md) § Two product versions** for the full table.

- **Version A — Readiness Demo (barebones):** intake → match → evidence gaps → export + templated **memo / static eSTAR checklist** + **planned: structured RA/QA evidence-study ledger** (V&V/testing expectations scaffold); fastest path to a **real demo** (engines exist; ledger is roadmap—see roadmap).
- **Version B — Agentic Platform MVP:** saved **projects**, structured **device profile**, persisted **trace UX** (narrative ↔ requirements ↔ risk ↔ V&V ↔ sections), **pathway** hypotheses, **predicate selection**, evidence plan, **eSTAR map** UX, **human-review/sign-off**, **submission coach**, and **human-gated filing assist**—still **never** unattended submit.

Pitch **Version A** as the **proof** of engine + trust; **Version B** as the **repeatable workflow + moat**.

## Agentic product map (vision; phased)

These capabilities are **targets**, sequenced in **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)**—the codebase today implements **pieces** (especially L1–L4 engines + intake); orchestration, rich profiles, and graph persistence align with **Version B**.

1. **Device Intake Agent** — Collect structured fields (intended use, indications, description, claims, software functions, populations, setting, risk/cyber context) and uploads; output a **canonical device profile** object with provenance (asserted vs extracted).
2. **Regulatory Pathway Agent** — Hypotheses for regulation, SaMD/device software likelihood, and pathway suggestions (510(k), De Novo, PMA, exempt, enforcement discretion, non-device/CDS-style exclusions) with rationale, confidence, and open questions—**human review required** before treating any conclusion as final.
3. **Predicate Discovery Agent** — Search 510(k) records and classifications; rank **predicate candidates** using explicit dimensions (e.g. intended use, indications, technology, claims/workflow, product code, precedent signals)—outputs a **predicate strategy table**, not a legal predicate determination.
4. **Evidence Planning Agent** — From profile + predicate strategy, produce evidence categories (software documentation, risk management, V&V, cybersecurity, HF/usability, labeling, clinical/performance, predicate comparison) with **required / partial / missing** status and links to guidance or rationale. Surfaces **Version A** outputs as a structured **study-ledger artifact** line-oriented toward RA/QA (IQ/OQ/PQ-equivalents where applicable, SOUP, CSA, usability validation, labeling V&V, clinical vs non-clinical verification)—templated/deterministic-first.
5. **Document Generation Agents (later)** — Draft **structured** artifacts (SRS/SDS/trace matrices, cyber summaries, labeling drafts, etc.) tied to IDs in the graph—not unconstrained generic prose.
6. **Traceability & Consistency Agent** — Check claim, predicate, requirement, risk-control-V&V, cyber, and evidence sufficiency consistency; severity-tiered gaps; **eSTAR readiness** checks as structured outputs.
7. **eSTAR Packaging / Submission Coach Agent** — Map evidence and drafts to **eSTAR-style** section expectations; attachment checklist; readiness report; stepwise coach through packaging; **human sign-off on exports**.
8. **Human-gated Filing Assist** — Optional completeness and bundle-validation tooling and handoffs for authorized users interacting with FDA systems—**explicit human triggers only** (see **`LIMITS_AND_POSITIONING.md`**).
9. **Evidence / regulatory knowledge graph** — Persisted relationships backing traceability above (implementation may stay Postgres + JSONB for a long time before any dedicated graph DB). Primary focus of **Version B** trace UX.

**Version mapping:** **A** = engines today (`/device-match`, `/device/evidence-gaps`, intake, export) plus memo/checklist glue plus **planned study ledger**. **B** = full coached workflow + persisted trace/submit-assist posture summarized **above**.

## Core bet: one expensive moment (not “AI for FDA”)

**Condensed message:** Broad “AI for FDA” positioning produces **demos, not revenue.** RegBuddy wins only by owning **one specific, expensive moment**: the **final internal check before a SaMD team locks a 510(k)**—when pressure, spend, and time are real and people are asking whether the **predicate strategy** is strong enough, **software evidence** is complete, and **avoidable deficiencies** are lurking. FDA’s 510(k) path is built around **substantial equivalence** and **review that routinely includes deficiencies**; that is the workflow choke point we serve—not vague early ideation, and not “predict approval.”

**Product sentence:** *We help SaMD teams catch weak predicates and missing software evidence before 510(k) submission.*

**Goals for the product (to hit the core of that bet)**

- **Anchor on pre-submission readiness** — Optimize for the **lock-the-file** window (predicate + software + gap panic), not generic exploration; defer full submission authoring as a later surface area.
- **Ship three jobs, citation-backed** — (1) **likely product codes / predicate candidates**, (2) **software- and risk-relevant evidence gaps**, (3) **likely reviewer concern areas** before submit—each tied to **sources** (510(k), guidance, structured signals), not opaque scores.
- **Sell outcomes buyers pay for** — Fewer **avoidable** blind spots, **faster** readiness triage, **less** wasted first-pass consultant time—backed by evals pilots can feel, not slideware.
- **Meet the indispensable bar** — Generic scores, vague guidance blurbs, or obvious tips **without** source-backed rationale keep us a **nice tool**, not a must-use. Target: *answer faster and more consistently than junior first-pass triage, with citations.*
- **Explicit non-positioning** — Do **not** sell **approval likelihood** or a black-box regulatory system that promises outcomes we cannot prove. Readiness, gaps, and predicate **strength of argument** only.

**Goals for the company (same story, execution)**

- **Segment ruthlessly** — SaMD / software-heavy 510(k)s first; say no to “every device” until the wedge is undeniable.
- **Revenue over cleverness** — Prioritize **paid pilots and repeatable ACV** over feature breadth; one sharp workflow beats ten shallow endpoints.
- **Trust as the moat** — Versioned extractors, rule packs, and eval sets are **company assets**, not only engineering detail.
- **Partner with the expensive moment** — Target RA leads, regulatory consultants, and submission managers **at submission crunch**, not only innovation teams shopping for free trials.

## Gates: trust, then data, then money (sequencing)

Work is intentionally **gated** so the company does not optimize for revenue before the product is **defensible** or before **customer data** is handled responsibly.

| Gate | Priority | What “good” looks like |
|------|----------|------------------------|
| **1 — Trust** | First | Citation-backed outputs, versioned extractors/rules, honest limits, small **eval** set—partners can argue the product in a room. **Limits (what we do not claim):** [docs/LIMITS_AND_POSITIONING.md](docs/LIMITS_AND_POSITIONING.md). **Status:** methodology + tooling are in the repo; **thresholds, corpus scale, and human labels** are still required before claiming Trust is fully “Green” (see [INVESTOR_RAG_DASHBOARD](docs/INVESTOR_RAG_DASHBOARD.md)). |
| **2 — Customer data** | Second | Auth (`AUTH_MODE` / JWT), tenancy, audit (`api_audit_events`), retention/deletion—see **[docs/S3_DATA_LIFECYCLE.md](docs/S3_DATA_LIFECYCLE.md)** and **[backend/README.md](backend/README.md)**. |
| **3 — Money** | Third | Paid pilots and packaging **after** the above—**pilot UI** at `/pilot` (bundled static app), **ZIP export** on intakes, pricing tied to **measured** value. |

**Data (B) and Money (C) — why they are not “done”:** **Data** remains **Amber** because production-grade tenancy, audit coverage, lifecycle checks, CORS policy, and cross-tenant tests need **operational runbooks and more integration tests**, not because auth is missing. **Money** stays **Amber** on KPIs and pricing narrative until **pilot-derived evidence** (case studies, measured outcomes) exists—the demo path and export are already **Green**. Details: [INVESTOR_RAG_DASHBOARD.md](docs/INVESTOR_RAG_DASHBOARD.md).

**How this relates to “layers” (L1–L6):** Layer work is **not** the same as these gates. For example, **Layer 4** (evidence-gap rules) can ship in v1 and still need **Phase A trust** work (richer citations, more rules with tests, **reviewer-concern** proxies that stay citation-backed). **Trust** is **cross-cutting**; **L4** is one of the main places **defensibility** is proven or lost. See **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)** for the updated layer map and sequencing notes.

**Phased execution of the trust → data → money gates** is spelled out in the **Trust-first roadmap** plan (e.g. `.cursor/plans/trust-first_roadmap_5d292a8a.plan.md` in Cursor project plans).

### Layers L5, L6, and subsequent work (what comes after L3–L4)

**L5 — Readiness scoring** aggregates signals from **L2–L4** into a **small set of interpretable readiness dimensions** (e.g. software documentation vs predicate story vs cyber evidence), still **traceable** to underlying gaps and matches—not a single opaque “score.” It belongs **after** the **trust** gate has real substance: otherwise “readiness” sounds like FDA judgment. **Risk:** shipping L5 too early produces a headline number without defensible decomposition.

**L6 — Reviewer-question / deficiency patterns** frames **themes** (“what kinds of questions show up in this class of device?”) from **guidance + priors**, **not** “we predict your deficiency letter.” It is **data-hungry** (e.g. structured **AI request letters** or deficiency corpora if prioritized). It typically **lags** L5 unless you fund ingestion/labeling in parallel.

**After L6 (horizons, not a strict stack):** **workflow / collaboration** (review, sign-off—needs the **data** gate for real customer docs); **export and packaging** (bridges to the **money** gate—can start thin early); **integrations** (eQMS, PLM, DMS) **after** you know who pays and what to sync; **semantic / hybrid retrieval** **after** lexical + rules are **measured** (augments L3/L4); **LLM “last mile”** only with retrieval, schema, and human review—**not** before the trust baseline.

| Gate | Typical layer emphasis |
|------|-------------------------|
| **Trust** | Deepen **L3/L4**, eval, limits doc; **design L5** so it never outruns evidence. |
| **Data** | Platform for intakes/orgs; prerequisite for serious workflow and pilots. |
| **Money** | UI + export + pilots; **L5** can be a paid differentiator **if** decomposable and eval’d. |

**L6** often **lags** unless the **corpus** investment is explicit. **Gates** and **layers** stay orthogonal: you deepen **L4** under the trust gate while **L5** waits for trustworthy inputs.

The capabilities in **Product goals** below are how we **grow** after the core bet lands—they should not dilute the moment above.

## Product goals (what the wedge becomes)

These are **sequenced ambitions**—from today’s engines to the **human-supervised agentic platform** and **living evidence graph** described above—not a promise to ship everything at once. Order follows **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)** and **[backend/README.md](backend/README.md)**.

- **Predicate strategy** — Similar devices, product codes, and guidance grounded in public FDA data and structured signals; evolve toward an explicit **predicate strategy table** with human-selected candidates.
- **Evidence-gap analysis** — Deterministic, citation-backed gap suggestions (Layer 4), feeding the **Evidence Planning / Gap** agents—not opaque scores.
- **Submission readiness acceleration** — Memos, gap lists, **eSTAR-oriented readiness maps**, and exports; human sign-off on anything filing-facing.
- **Workflow depth (not QMS replacement)** — Orchestrated pre-submission tasks (intake → match → gaps → **study ledger** → readiness → coached packaging → **human-gated filing prep**) inside the product; **not** full QMS or **unattended** filing.
- **Predicate intelligence** — Deeper comparators, provenance, and explainability around predicate choice over time.
- **Living evidence graph** — Structured links among narrative, claims, standards, guidance, predicates, requirements/tests (phased); reuse across projects.
- **Structured document support (later)** — Assisted drafting **with** citations, schema-bound outputs, and human review—not unconstrained generative filings.
- **Internal collaboration / review workflow** — Comments, approvals, audit-friendly handoffs; mandatory review gates for pathway and readiness conclusions.
- **Eventually integrations** — e.g. eQMS, PLM, document stores, consultant tooling—**after** the core wedge is proven.
- **Long-term end-state** — The full **agent map** (see above): intake through coached packaging and **human-gated filing assist**, **traceability-first**, citations explicit—**never** unattended submit or autonomous clearance promises.

## Retrieval: pg_trgm now, semantic search later (recorded decision)

**Current approach:** Device and document matching use **PostgreSQL `pg_trgm`** (lexical fuzzy similarity on names and titles), combined with **deterministic Layer 2 feature overlap** where stored features exist. This keeps one datastore, strong explainability, and lower operational surface while the core product is built.

**Deliberate deferral:** We are **not** adopting **FAISS**, **pgvector**, or other **embedding / ANN** retrieval in the near-term path. Those remain **optional future enhancements** when the backbone is complete and the team can justify the extra pipeline (embeddings, versioning, re-indexing, evaluation).

**When and where to add semantic search:** Introduce it **after** the foundational wedge is credible—stable **L1–L2** data and features, and a solid **L3 + L4** story (match, evidence gaps, report with citations)—not as a prerequisite for the twin. When added, it primarily strengthens **Layer 3 retrieval** (similar 510(k)s, guidance, and related corpus search) and fits the **Horizon C** direction in the roadmap (hybrid retrieval, expanded corpora). It **augments** retrieval; it does **not** replace structured signals, rule-based gaps, or citation-backed outputs.

## North-star product: execution and differentiation (reference)

This section records what a **mature, defensible** human-supervised **agentic readiness platform** should look like—not a commitment to build everything at once, but a checklist for **execution** and **differentiation** as the product hardens. Implementation still follows **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)** and **[backend/README.md](backend/README.md)**.

**Wedge and proof**

- **One workflow, end-to-end** for the initial buyer (for example: SaMD 510(k) predicate and evidence-gap narrative with **citations**), rather than many shallow features.
- **Named, measurable outcomes** with design partners and pilots: time saved, fewer revision loops, or clearer readiness—backed by a **small, curated eval set** and transparent scoring.

**Trust as the product**

- Strong outputs are **grounded in sources** (guidance, 510(k) text, structured features) with **versioning** (extractor and schema) so results are auditable.
- **Human-in-the-loop** by default: review, override, and export for regulatory leads—not a black-box “approval predictor.”
- **Red-teaming**: ambiguous devices, misleading phrasing, and plausible-but-wrong answers are treated as **product risks** to test and mitigate.

**Distribution and credibility**

- **Channels that repeat**: regulatory consultants, freelancers, and RA leads who run many similar submissions.
- **Credibility content** grounded in **public** FDA artifacts (how predicates are read, what guidance implies), not generic AI hype.
- **Design partners and pilot customers** who co-own **metrics and feedback** so the product tightens around real submission pain.

**Moat over time (earned, not claimed)**

- **High-signal proprietary labels** where possible (e.g. structured notes on deficiencies, checklists, curated examples)—quality over volume.
- **Workflow data** with consent: what users change, dismiss, or accept improves rules, ranking, and UX without pretending the model is infallible.
- **Depth in one vertical** (e.g. a SaMD subclass) until the product is clearly best-in-class there before spreading wide.

**Engineering fit for regulated buyers**

- Production-grade **security, tenancy, observability, and CI** (including database-backed tests) as the surface area grows.
- **Reliability and latency** where demos and daily use matter; operational maturity before exotic ML stacks.
- **Semantic / vector retrieval** only when **measured** need justifies it (see retrieval decision above).

**How this ships**

- Build the **full product** iteratively: ship the wedge, prove it with **test partners and pilots**, expand layers and corpora as trust and evidence accumulate. The code and roadmap evolve together; this list is the **bar** for what “done enough to scale” should mean when you look back from a serious commercial product.

**Wedge packaging: app + API (reference)**

- **API as the spine** — Keep match, features, and future gap/report logic behind **stable JSON endpoints** (see **[backend/README.md](backend/README.md)**). That supports scripting, tests, partners who embed, and long-term composition. **API-only** is usually too thin for regulatory buyers who will not self-serve through OpenAPI alone.
- **Thin product surface for pilots** — A **narrow UI or wizard** (**paste and/or upload** → see ranked codes / similar 510(k)s / guidance, later gaps + citations) is what closes “is this real?” in minutes. The same backend powers the UI; avoid a large app before the wedge is proven. Upload intake is specified below as **MVP**.
- **Export** — A **PDF or structured document** the RA lead can attach to a review or filing package is often what makes the product feel “real”; plan it as part of the wedge, not an afterthought.
- **Who touches what** — **Pilot users:** mostly **app + export**. **Engineering and integrations:** **API**. **Consultant channel:** often starts like pilots; some later want **API or bulk** workflows.

## Document upload intake (implemented; deepen over time)

**Today:** `POST /intakes` and document upload (`PDF`/`DOCX`) feed **`combined_text`** and the same **L2 → L3 → L4** pipelines as paste/API text (see **[backend/README.md](backend/README.md)** and **`/pilot`**).

**Which “layer” is this?**

- **Not L1.** L1 is **FDA-side reference data** (510(k) metadata, guidance, public corpora you ingest operationally).
- **Intake (user submission capture)** — how the **customer’s** device narrative enters the system; uploads are normalized to text for **feature extraction**, **match**, and **evidence gaps**.
- **Next for agentic MVP:** structured **device profile** fields (not only one blob), per-document typing, clearer **provenance**, and optional **OCR** policy for scan-only PDFs.

**Hardening still matters:** file limits, MIME allowlists, malware scanning in production, tenant isolation, retention/deletion—see **[docs/S3_DATA_LIFECYCLE.md](docs/S3_DATA_LIFECYCLE.md)**.

- **Defer** rich auto-mapping (DHF vs IFU vs risk file classification) until the **structured profile + workflow** loop is stable for pilots.

## Layer 4 — evidence gaps (v1 implemented; deepen over time)

**L4** is the **grounding / rule-maker** layer: **deterministic rules** over structured **Layer 2** signals (and optional **Layer 3** context) produce **evidence-gap** findings with **stable rule ids**, a **versioned rule pack**, and **citations** to guidance or extracted evidence—not opaque scores and not “magic” generative answers. That matches **Trust as the product** above (auditable, human-in-the-loop review). A future **export** (PDF or structured report) should bundle **L3 match results + L4 gaps + versions** for the wedge. Product layer map and sequencing: **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)**. L4 API, **L4+L3 coupling**, and citation expectations: **[docs/L4_EVIDENCE_GAP.md](docs/L4_EVIDENCE_GAP.md)**.

## Authentication and tenancy (where it lives; planned)

**Not an L1–L6 layer** — authentication is a **cross-cutting API concern**.

- **Code placement:** FastAPI **dependencies** (e.g. extend **[backend/app/api/deps.py](backend/app/api/deps.py)** or add `backend/app/api/auth.py`) that validate **JWT**, **session**, or **API key** (provider is a product choice) and expose **`CurrentUser` / `TenantContext`** to routes.
- **Protect first:** Any operation on **user-owned** data: **intake** create/upload, **`device-match` from intake**, **evidence-gap** analysis on private text, saved submissions (future). Enforce **tenant isolation** in queries using **`tenant_id` / `org_id`** resolved from the token—not trust client-supplied tenant strings once auth exists.
- **Pilot bridge:** Early pilots may pass an explicit `tenant_id` until auth ships; then **auth replaces** that with resolved tenant claims and rejects mismatches.
- **Public FDA reference reads:** Policy decision whether **`GET /k510/...`**, product codes, and similar **L1-style** reads stay open for internal tools, require an **API key**, or sit behind the same auth as the app.
- **Later:** Rate limiting, **audit logs** (who accessed which intake/submission), OAuth/OIDC (Auth0, Cognito, Clerk, etc.), SSO/SCIM for enterprise—same era as production-grade KMS, malware scanning, and formal compliance programs.

## MVP limitations and follow-ups (address before scaling)

These are **known gaps** to track—not reasons to stop shipping pilots, but items to resolve as the product hardens.

1. **L4 citations v1** — Guidance rows in the database support **ids and titles**; **paragraph-level** anchors (“this rule cites this section”) stay thin until chunked text or section ids exist. The first slice intentionally ships with **guidance_id + title** and **static** policy citations; tightening citations is a **planned iteration**, not a failure.
2. **L4 + L3 coupling** — `POST /device/evidence-gaps` **always runs an internal L3 pass** for context (see **[docs/L4_EVIDENCE_GAP.md](docs/L4_EVIDENCE_GAP.md)**). That trades a bit of **cost/idempotency** for a **simple client contract**; revisit caching or optional client-supplied L3 JSON only if profiling says so.
3. **`device_submission` `entity_id`** — Intake-aligned persistence uses **`entity_id = intake_id`** (UUID) when calling **`POST /device-match/from-intake`** with `persist_query_features` or when **`POST /device/features`** sets **`submission_entity_id`**. Ad-hoc persists without an intake still use a generated `device_*` id unless you pass **`submission_entity_id`** explicitly.
4. **S3: FDA vs user objects** — Intake blobs use a configurable prefix (**`INTAKE_S3_KEY_PREFIX`**, default `user-intake`) under the same bucket as ETL. **Lifecycle and retention** policies for user uploads should **differ** from immutable FDA ingestion objects when you move to production ops (legal hold, deletion on tenant offboarding).

## Backend (API, ETL, database)

All implementation details, environment variables, and commands:

**[backend/README.md](backend/README.md)**
