# RegBuddy: product vision, roadmap, and technology choices

This document is the **version-controlled** product plan for RegBuddy (also summarized from internal strategy notes). It is meant to stay in the repo as the long-lived reference for scope, sequencing, and tradeoffs.

---

## North star

**Vision:** A **human-supervised, agentic FDA 510(k) evidence and submission-readiness platform**, **SaMD-first**, expanding to broader software-heavy 510(k)s as the wedge proves out. The product is **not** a generic regulatory chatbot: it is a **workflow** composed of **specialized agents** (intake → pathway hypotheses → predicate strategy → evidence planning → gaps/traceability → eSTAR-oriented readiness → exports), backed by **deterministic rules and citation-grounded retrieval**. **Humans remain accountable** for final regulatory conclusions and filing decisions; we **do not** promise FDA clearance or unsupervised submission to FDA systems.

**Core differentiator:** A **living evidence graph**—persistent structured relationships among device profile elements, claims, software functions, hazards/controls, requirements, V&V evidence, predicate **candidates**, product codes, guidance citations, and submission/readiness sections—so outputs emphasize **traceability**, not loose prose.

**Explicit non-goals:** We do **not** position the product as “predict FDA approval.” Prefer **readiness, gaps, structured hypotheses, and reviewer-style concerns** grounded in sources. **Drugs / pharma** are a **much later** expansion (only after a mature device business); they are **not** the near-term engineering path.

**Architecture implication:** Agents orchestrate **existing engines** (retrieval, rules, extracts) and future structured generators; trust comes from **citations, provenance, versioning, evaluation, and mandatory human review on high-stakes conclusions**—not from opaque scores or unconstrained LLM text.

---

## Two product versions

We ship **one north-star vision** (human-supervised agentic readiness + evidence graph) through **two concrete product shapes**. Pitches and demos should say **which version** is live.

| | **Version A — Readiness Demo (barebones)** | **Version B — Agentic Platform MVP** |
|---|-------------------------------------------|----------------------------------------|
| **Goal** | Credible **artifact + demo** fast: predicate candidates, citation-backed gaps, memo/checklist export | **Workflow product**: saved projects, structured profile, pathway hypotheses, predicate selection, evidence plan, eSTAR map UX, human-review records |
| **Typical surfaces** | `/pilot`, APIs, ZIP + templated **`readiness_memo.md`**, static eSTAR prompts | Multi-step UI + **persisted state**, orchestration over engines |
| **What exists today** | Most of this already (L3/L4 + intake + export); memo/checklist glue optional | To build: projects/profiles, assessments, review/sign-off, richer UI |
| **Buyer story** | “See gaps and predicate candidates with sources—here’s your memo.” | “Run the readiness workflow end-to-end inside the product.” |
| **Moat claim** | Honest **trust** story + eval on engines; narrow workflow claim | Adds **data model + traceability** toward evidence graph |

Version A is **not** a downgrade—it is the **fast wedge** that proves engine value. Version B is where **repeatable revenue and the graph** compound.

---

## Version B — Agentic Platform MVP (workflow slice; near-term build target)

**Product MVP:** SaMD 510(k) **Evidence Gap Analyzer + Predicate Strategy + eSTAR Readiness Map + regulatory memo/export**, implemented as a **project-centric flow** (saved state, not only one-off API calls).

**Target user journey:**

1. Create **device project**
2. Complete **structured device intake** (+ uploads)
3. Run **pathway assessment** (hypotheses + open questions; **requires explicit human review** before “locking”)
4. Run **predicate search** → **predicate strategy table**
5. **Select** candidate predicate(s) for planning context
6. Generate **evidence plan / checklist** (mapped to guidance where possible)
7. Surface **missing/partial evidence** (deterministic rules + citations)
8. Produce **reviewer-style readiness concerns** (retrieval + rules first; optional narrow LLM phrasing later—always citation-bound)
9. **eSTAR readiness map** (section expectations + attachment checklist; **no claim of filing for the user**)
10. **Export** regulatory memo / bundle for RA sign-off

**Engineering reality:** Today’s repo delivers **strong building blocks** (L1–L4 + intake + ZIP export); Version B requires **projects/profiles**, **orchestration**, **persisted assessments**, **eSTAR mapping layer**, and **human-review records**—see root README **Agentic product map**.

---

## Version A — Readiness Demo (barebones / shortest calendar path)

Same as the historical **“Ultra-thin MVP”** label: use when you need a **credible artifact fast** and defer Version B scope.

**In scope**

- Existing **`/pilot`** or scripted calls: create intake → upload/paste → **`/device-match`** → **`/device/evidence-gaps`**.
- One **export** that bundles: match JSON, gaps JSON, versions—and a generated **`readiness_memo.md`** (or PDF) filled from those payloads **plus** a **static** list of eSTAR-relevant sections / attachment prompts (no interactive map UI required).
- Copy and disclaimers aligned with **[LIMITS_AND_POSITIONING.md](LIMITS_AND_POSITIONING.md)**.

**Out of scope (explicitly deferred to Version B)**

- Regulatory pathway classifier, human-review persistence, graph database, structured canonical profile beyond today’s text/features, document-generation agents.

**Time order-of-magnitude (solo)**

- **~15–30 focused hours** often suffices for a **first memo-from-JSON + checklist** pipeline—roughly **2–6 calendar weeks** at **6–8 hrs/week**.
- A **weekend spike** (~8–12 hrs) can produce an **internal-only** demo using existing ZIP export + templated Markdown.

---

## Execution bandwidth (solo / part-time)

- **Version A:** Weeks of calendar time at low weekly hours (see Version A section)—demo-ready **barebones** is realistic soon if scope stays tight.
- **Version B:** At roughly **6–8 hours/week** solo, expect **many months** (often **on the order of a year**) for a **credible** workflow MVP—not wall-clock weeks—unless bandwidth increases or scope drops.

Compress ruthlessly: ship **Version A** with a polished narrative export while Version B is in progress.

---

## Three-way comparison: dense MVP doc vs layered roadmap vs engineering horizons

All three directions agree on the **wedge**: **SaMD + 510(k)**, **evidence gaps + predicate strength**, **no QMS for MVP**, **deterministic/rules before heavy ML**, **explainability**.

| Dimension | Dense “SaMD 510(k) Regulatory AI” MVP doc | Layered roadmap (L1 data → eval) | Horizon A/B/C (engineering staging) |
|-----------|---------------------------------------------|-----------------------------------|-------------------------------------|
| **Core promise** | Evidence gap + readiness; AI request / reviewer-question framing | Predicate + evidence-gap first; then readiness | **A:** data + similarity + explainability; **B:** workflows; **C:** moat (embeddings, LLM guardrails, more corpora) |
| **Data breadth** | Wide: MAUDE, recalls, **AI request letters**, guidance, summaries | Foundation first; skip QMS, drugs, enterprise maze early | More corpora when scope expands |
| **“Knowledge graph”** | Postgres + **Neo4j** | Retrieval + rules + citations; graph DB not mandatory | Postgres + JSONB + features first (current stack) |
| **User surface** | `POST /submission-analysis` + dashboard | Structured intake + report with citations | API-first, then minimal UI |
| **ML / LLM** | Rule engine + AI reasoning layer | Rules first; ML much later | LLM optional, narrow, after baselines |

**Reconciliation:** The **layered roadmap** is the best **product sequencing**. The **dense MVP doc** is the strongest **vision** (especially **AI request letters** as ground truth). The **horizon** framing is the best **staging** for *this* codebase (ship on Postgres before Neo4j/Airflow unless pain is proven).

---

## Map: product “layers” vs current codebase

| Layer / surface | Meaning | RegBuddy today (approx.) |
|-----------------|---------|----------------------------|
| **L1 FDA data store** | Metadata, summaries, classifications, guidance, S3, provenance | **Largely implemented** |
| **L2 features** | Section splitters, regulatory signals, standards, AI/ML, network, etc. | **Implemented** (`regulatory_features`, extractors, `extract_features`) |
| **L3 predicate / match** | Product codes, similar 510(k)s, guidance; structured scores | **Implemented** (`POST /device-match`, structured scores + overlap, `POST /device-match/from-intake`). **Predicate “brief” / strength narrative** as a first-class product object still **evolving** |
| **L4 evidence-gap engine** | Rules → missing evidence, citations | **v1 implemented** (`POST /device/evidence-gaps`, versioned rule pack, internal L3 for context, `meta.anchor_fidelity`). **Human rubric metrics** (ESR, P@k, FAR), **locked gate corpus**, and **per-rule marginal reports** are **ongoing** (see `docs/eval/README.md`) |
| **L5 readiness scoring** | Readiness index, gap categories | **Not implemented** (building blocks: L3 + L4 outputs) |
| **L6 reviewer-question prediction** | Likely questions / deficiency patterns | **Not implemented**; strongest with **AI request letter** dataset if prioritized later |
| **Intake + user artifacts** | Uploads, combined text, tenant-scoped intakes; **future: canonical device profile** | **Implemented** (`POST /intakes`, PDF/DOCX → S3). **JWT/auth** exists but production hardening continues—see root README. **Agentic workflow UI** (project dashboard → pathway → predicate strategy → eSTAR map) + **structured profile** still **to build** |
| **Explainability + eval** | Citations, reproducibility, falsifiable claims | **Partial** — structured L3/L4 APIs; **curated eval set** and **public limits doc** still needed for full **trust** gate |

**Bottom line:** The repo is past “filing cabinet” on **L1–L2** with a **functional L3 + L4 API** wedge and **intake**. The **updated vision** (root README: **agentic product map**, **core bet**, **gates**) is to add an **orchestration + project layer** on top—**human-supervised agents**, **evidence graph**, **eSTAR readiness**—without abandoning the deterministic spine: deepen **trust**, then **customer data**, then **money** (workflow UI, pilots)—not to chase “more layers” for their own sake.

### Sequencing gates (trust → data → money) vs layers

**Gates are not layers.** **Trust** is cross-cutting: it shows up in **honest L4 citations**, **L3 explainability**, **versioning**, and **eval**. **Layer 4** remains the main **product** place where evidence-gap claims are made; **deepening L4** (rules, citations, tests) is a primary **Phase A** activity under the **trust** gate. **Layer 5/6** and **integrations** stay **later** unless a clear buyer pulls them forward.

---

## Synthesized next steps (minimize wasted build)

1. **Trust gate (first):** small **eval** set + **limits** doc; deepen **L4** (rules + citation shape) and **L3** (predicate strategy narrative)—see root README **Gates** and **Core bet**.
2. **Agentic MVP spine:** **device project + canonical profile** persistence; thin orchestration over existing `device-match` / `evidence-gaps`; **eSTAR readiness map** + memo export; **human review** records for pathway/readiness—before broad doc-generation agents.
3. **Data gate:** **auth**, **tenancy**, **audit**, **S3 lifecycle** for user vs FDA objects—before treating customer uploads as production-grade.
4. **Money gate:** **workflow UI** (dashboard → intake → pathway → predicates → checklist → gaps → eSTAR → export), pilot packaging tied to **measured** outcomes.
5. **AI request letters:** either **prioritize ingestion + labeling** or **defer** and use guidance + 510(k) text as a weaker proxy for reviewer-concern proxies.
6. **Defer Neo4j / Airflow** until a **proven** need (see sections below); ship **evidence graph** edges in Postgres first.
7. **Intake** exists; **expand** structured fields + provenance (sectioning, OCR policy) as the agentic workflow demands—not before project/profile exists.

---

## Horizons (engineering / product maturity)

### Horizon A — Regulatory data + explainable similarity

Stable ingestion, quality metrics, structured explainability in APIs, extractor versioning.

### Horizon B — Regulatory workflow agent

Auth, orgs, **device projects**, saved profiles and assessment snapshots, **predicate selection**, comparison workflows, **human review / sign-off** on pathway and readiness artifacts, orchestrated multi-step runs.

### Horizon C — Differentiated intelligence

**Evidence graph** depth (trace edges beyond gap citations), targeted LLM extraction with guardrails, hybrid retrieval, expanded corpora (e.g. AI request letters if labeled), formal evaluation dashboards, structured document generation tied to graph IDs.

---

## Neo4j: what it is and why this project might use it (later)

**What it is:** Neo4j is a **graph database**. Data is stored as **nodes** (entities) and **relationships** (edges), e.g. `Device -[:HAS_RISK]-> Risk -[:MITIGATED_BY]-> Test`.

**Why it appears in “regulatory knowledge graph” designs:** Many regulatory questions are naturally **relational**: device → hazards → standards → tests → guidance paragraphs → similar predicates. Traversing “what connects to what” in a few hops is a **graph-shaped** query.

**Why you might *not* need it yet:** PostgreSQL already stores **510(k)s, guidance, features (JSONB), and provenance**. A large share of MVP value is **retrieval + rules + citations**, which fits **SQL + JSONB + indexes** (what you have). Neo4j adds **ops cost** (another datastore, sync, backups), **team skill**, and **ETL complexity**.

**Rule of thumb:** Introduce Neo4j when you have **concrete queries** that are painful in Postgres (e.g. multi-hop pattern matching at scale, interactive graph exploration in the UI). Until then, **avoid**.

---

## Apache Airflow: what it is and why this project might use it (later)

**What it is:** **Airflow** is a **workflow scheduler** for data pipelines: DAGs of tasks with retries, dependencies, monitoring, and backfills (e.g. “ingest openFDA nightly → parse summaries → extract features”).

**Why it helps:** When ETL grows beyond a few **manual CLI scripts**, you want **schedules**, **failure alerts**, **idempotent reruns**, and **visibility**—Airflow is built for that.

**Why you might *not* need it yet:** Cron + Docker + a thin runner, or **GitHub Actions**, can cover **early-stage** scheduled jobs. Airflow has a **learning curve** and **hosting overhead** (or managed cost).

**Rule of thumb:** Add Airflow when you have **multiple recurring pipelines**, **SLAs**, and **non-engineers** who need run history—or when cron becomes unmaintainable.

---

## How AI can be used (three approaches) — pros and cons

These are the three common patterns; you can mix them over time.

### 1) Classical ML / small models (classification, ranking)

**Examples:** Train a model to predict “likely AI request topic” from features; rank predicates with a learned re-ranker on top of rules.

**Pros:** Can be **fast at inference**, **cheaper** than LLMs at scale, easier to **evaluate** with fixed metrics if labels exist.

**Cons:** Needs **labeled data** (often the bottleneck). **Cold start** is hard. Less flexible on long-tail wording than LLMs.

**Best when:** You have **structured labels** (e.g. tagged AI letters, curated examples).

---

### 2) LLMs (extraction, summarization, Q&A over retrieved context)

**Examples:** “Given this 510(k) summary chunk + user device description, list likely documentation gaps” with **strict JSON schema** and **citations** to retrieved chunks only.

**Pros:** **Strong on messy text** and varied phrasing. Rapid to prototype **new question types** without retraining from scratch.

**Cons:** **Hallucination risk** (fatal in regulated positioning unless constrained). **Cost and latency**. **Evaluation** is harder. **Compliance** scrutiny (logging, redaction, human review).

**Best when:** You enforce **retrieval-augmented** workflows, **schema validation**, **no uncited claims**, and **human-in-the-loop** for high-stakes outputs.

---

### 3) Hybrid: rules + retrieval + optional LLM “last mile”

**Examples:** Deterministic extractors and **evidence JSON** (already in the codebase) → retrieve top-k similar 510(k)s and guidance → **only then** ask an LLM to phrase “likely reviewer focus areas” with **mandatory citations** to those sources.

**Pros:** **Trust path**: rules prove structure; retrieval grounds text; LLM only **articulates** what is already supported. Easiest to **defend** to consultants and investors as “not a black box.”

**Cons:** More **engineering glue**. Still need **evals** and **UX** for review.

**Best when:** You want a **credible MVP** for a **human-supervised regulatory readiness platform** without promising magic.

**Recommendation for RegBuddy:** The codebase already aligns with **deterministic-first**. The natural order is **hybrid (3)** first, add **classical ML (1)** when AI-request labels exist, expand **LLM (2)** only with **guardrails**.

---

## Is “complete in 3 months then raise funding” feasible?

**Honest answer:** **A credible fundraiseable milestone in ~3 months is feasible** if you define “complete” narrowly: **demo + pilot narrative + metrics**, not the full agentic platform (graph, pathway agent, multi-agent doc generation).

For **solo part-time (~6–8 hrs/week)**, three calendar months is usually **not** enough for **Version B** unless bandwidth increases—use **[Version A](#version-a--readiness-demo-barebones--shortest-calendar-path)** for near-term demos while Version B is built.

**What ~3 months full-time (or heavy part-time) can plausibly include:**

- Hardened **L3** (structured match responses, clearer predicate story).
- A first **L4 evidence-gap** experience (rules + citations to guidance/510(k) chunks).
- A **minimal UI or scripted demo** that tells the story.
- A **small eval notebook** (even 20–50 curated cases) to show you measure quality.

**What usually takes longer than 3 months:**

- **AI request letter** dataset at production quality.
- **Neo4j + Airflow** production ops (unless you defer them, which is wise).
- **Validated** “reviewer question prediction” that sophisticated buyers trust.

**Funding reality:** Investors often fund **team + wedge + early proof**, not a finished platform. Your story is stronger with **one painful workflow solved end-to-end** than with **many half-built layers**.

**Large raises (~\$10M and similar):** Usually depend on **traction** (revenue, pilots, logos), **team depth**, and **market narrative**—not a barebones demo alone. Use **Version A** to prove technical credibility and momentum; use **Version B** as the investable **scalable product** arc. This is **not investment advice**; outcomes vary widely by fund, vintage, and geography—see also **[INVESTOR_RAG_DASHBOARD.md](INVESTOR_RAG_DASHBOARD.md)** § Fundraising narrative.

---

## Questions to clarify (non-technical founder checklist)

Answer these when you can—they drive architecture and pitch:

1. **Who pays first?** (Regulatory consultant as channel? Startup RA lead? Quality head?)
2. **What is the first “aha” in 5 minutes?** (Predicate suggestions? Gap list? Side-by-side with a prior 510(k)?)
3. **Will customers accept cloud SaaS** or do you need on-prem / VPC for day one?
4. **How wrong can the product be** before it damages trust? (Sets bar for eval and human review.)
5. **Do you have access to real submissions or redacted examples** for testing, or only public FDA data?
6. **Is the near-term revenue path pilot contracts** or **design partner** (free) for proof?

---

## Related repository docs

- [Backend setup, API, ETL](../backend/README.md)
- [Root README — Version A / B summary](../README.md)
- [Limits and positioning](LIMITS_AND_POSITIONING.md)
