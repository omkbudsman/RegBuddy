# RegBuddy: product vision, roadmap, and technology choices

This document is the **version-controlled** product plan for RegBuddy (also summarized from internal strategy notes). It is meant to stay in the repo as the long-lived reference for scope, sequencing, and tradeoffs.

---

## North star

**Vision:** A **trust-first FDA regulatory agent** for med-device teams, starting with **510(k) SaMD** pre-submission readiness and expanding scope as trust is earned. In near-term terms, this models key review dynamics: helping teams reduce time and cost in consultant/FDA loops by surfacing **missing evidence, weak predicates, and likely reviewer focus** *before* submission.

**Explicit non-goals:** We do **not** position the product as “predict FDA approval.” Prefer **readiness, gaps, and likely questions.** **Drugs / pharma** are a **much later** expansion (only after a mature device business); they are **not** the near-term engineering path.

**Architecture implication:** The agent is a **model of evidence + similarity to priors + structured signals**, not a literal guarantee of regulatory outcomes. Trust comes from **citations, provenance, evaluation, and human review controls**—not from opaque scores.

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
| **Intake + user artifacts** | Uploads, combined text, tenant-scoped intakes | **MVP implemented** (`POST /intakes`, PDF/DOCX → S3; **auth** still **planned**—see root README). **Wizard UI** + **export report** still **thin / planned** |
| **Explainability + eval** | Citations, reproducibility, falsifiable claims | **Partial** — structured L3/L4 APIs; **curated eval set** and **public limits doc** still needed for full **trust** gate |

**Bottom line:** The repo is past “filing cabinet” on **L1–L2** with a **functional L3 + L4 API** wedge and **intake**. The **updated vision** (see root README: **core bet**, **gates**, **product goals**) is to turn this wedge into an FDA regulatory agent **in stages**: deepen **trust** (eval, citations, predicate narrative), then **customer data** (auth, audit, lifecycle), then **money** (UI, export, pilots)—not to chase “more layers” for their own sake.

### Sequencing gates (trust → data → money) vs layers

**Gates are not layers.** **Trust** is cross-cutting: it shows up in **honest L4 citations**, **L3 explainability**, **versioning**, and **eval**. **Layer 4** remains the main **product** place where evidence-gap claims are made; **deepening L4** (rules, citations, tests) is a primary **Phase A** activity under the **trust** gate. **Layer 5/6** and **integrations** stay **later** unless a clear buyer pulls them forward.

---

## Synthesized next steps (minimize wasted build)

1. **Trust gate (first):** small **eval** set + **limits** doc; deepen **L4** (rules + citation shape) and **L3** (predicate brief / strength narrative)—see root README **Gates** and **Core bet**.
2. **Data gate:** **auth**, **tenancy**, **audit**, **S3 lifecycle** for user vs FDA objects—before treating customer uploads as production-grade.
3. **Money gate:** **thin UI**, **export** (report bundle), pilot packaging tied to **measured** outcomes.
4. **AI request letters:** either **prioritize ingestion + labeling** or **defer** and use guidance + 510(k) text as a weaker proxy.
5. **Defer Neo4j / Airflow** until a **proven** need (see sections below); ship on Postgres first.
6. **Intake** MVP exists; **expand** only as needed (sectioning, OCR policy)—after trust + data foundations.

---

## Horizons (engineering / product maturity)

### Horizon A — Regulatory data + explainable similarity

Stable ingestion, quality metrics, structured explainability in APIs, extractor versioning.

### Horizon B — Regulatory workflow agent

Auth, orgs, saved submissions, comparison workflows, human review of extracted signals.

### Horizon C — Differentiated intelligence

Targeted LLM extraction with guardrails, hybrid retrieval, expanded corpora, formal evaluation dashboards.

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

**Best when:** You want a **credible MVP** for an FDA regulatory agent without promising magic.

**Recommendation for RegBuddy:** The codebase already aligns with **deterministic-first**. The natural order is **hybrid (3)** first, add **classical ML (1)** when AI-request labels exist, expand **LLM (2)** only with **guardrails**.

---

## Is “complete in 3 months then raise funding” feasible?

**Honest answer:** **A credible fundraiseable milestone in ~3 months is feasible** if you define “complete” narrowly: **demo + pilot narrative + metrics**, not the full dense MVP doc (Neo4j, broad corpora, full reasoning stack).

**What ~3 months can plausibly include:**

- Hardened **L3** (structured match responses, clearer predicate story).
- A first **L4 evidence-gap** experience (rules + citations to guidance/510(k) chunks).
- A **minimal UI or scripted demo** that tells the story.
- A **small eval notebook** (even 20–50 curated cases) to show you measure quality.

**What usually takes longer than 3 months:**

- **AI request letter** dataset at production quality.
- **Neo4j + Airflow** production ops (unless you defer them, which is wise).
- **Validated** “reviewer question prediction” that sophisticated buyers trust.

**Funding reality:** Investors often fund **team + wedge + early proof**, not a finished platform. Your story is stronger with **one painful workflow solved end-to-end** than with **many half-built layers**.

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
