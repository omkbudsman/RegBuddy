# RegBuddy V2

**Evidence-grounded FDA SaMD 510(k) predicate strategy and evidence-gap workbench.**

RegBuddy V2 helps regulatory consultants and SaMD startups convert a device narrative and uploaded artifacts into a **reviewable regulatory strategy packet** — with citations, rule IDs, and human sign-off. It is **not** a generic FDA chatbot and **does not** predict clearance.

---

## Product vision

Own the expensive moment before a SaMD team locks a 510(k): *Is our predicate defensible? What software evidence are we missing? What will reviewers likely probe?*

RegBuddy answers with **source-grounded** product-code candidates, ranked predicates, evidence-gap tables, and an exportable packet — always **human-reviewed** before treated as final.

The **core differentiator** is a **living evidence graph**: traceable links among device narrative, claims, predicates, product codes, guidance citations, evidence gaps, and reviewer actions — structured traceability, not only prose.

RegBuddy remains **trust-first**: deterministic rules and citation-backed retrieval are the spine; optional LLM steps are **narrow, schema-bound, and reviewed**, never a substitute for RA judgment.

---

## Initial wedge

**SaMD 510(k) Predicate + Evidence-Gap Packet**

| Inputs | Outputs |
|--------|---------|
| Device description, intended use, software function, users/population, data I/O, claims, risk controls | Classification / pathway / product-code candidates with confidence and dissent |
| Optional PDF / DOCX / text uploads | Ranked predicate candidates with IU / tech comparison table |
| | Evidence-gap table mapped to rule IDs and guidance excerpts |
| | Draft predicate strategy memo and reviewer checklist |
| | Exportable Markdown / JSON packet (+ PDF / DOCX later) |

Full product spec: **[docs/product/PRD_V2.md](docs/product/PRD_V2.md)**

---

## What RegBuddy does

- Ingests text and documents with provenance tracking (filename, hash, tenant, extraction warnings)
- Normalizes a structured **device profile** (asserted vs extracted fields)
- **Hybrid retrieval** over FDA 510(k)s, product codes, and guidance (pg_trgm + pgvector + feature overlap)
- **Deterministic evidence-gap rules** with stable IDs and anchored citations (L4)
- **Agent-orchestrated** packet assembly with red-team challenges
- **Human accept / edit / reject** workflow with audit trail
- **Evaluation harness** for citation precision, predicate recall, and reviewer agreement

## What RegBuddy does not do

- Predict FDA approval or clearance likelihood
- Provide legal or regulatory advice
- Submit to FDA without explicit human action
- Replace QMS, eQMS, or RA judgment
- Run unattended or autonomous filing workflows

See **[docs/LIMITS_AND_POSITIONING.md](docs/LIMITS_AND_POSITIONING.md)** and **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)** for scope boundaries and long-term vision.

---

## Architecture summary

| Layer | Technology |
|-------|------------|
| API | FastAPI, Python 3.11+ |
| Database | PostgreSQL 16 (pg_trgm + pgvector) |
| Storage | S3-compatible (MinIO in dev) |
| Retrieval | Lexical + semantic + feature overlap |
| Rules | Versioned deterministic rule packs (L4) |
| Agents | Python orchestrator over typed services |
| Graph | Postgres entities / edges (evidence graph) |
| UI | Pilot workflow UI at `/pilot` |

| Document | Contents |
|----------|----------|
| **[docs/architecture/V2_ARCHITECTURE.md](docs/architecture/V2_ARCHITECTURE.md)** | System design, data flow, DB schema, API, retrieval, eval, security |
| **[docs/architecture/AGENT_CONTRACTS.md](docs/architecture/AGENT_CONTRACTS.md)** | Typed I/O contracts per agent |
| **[docs/L4_EVIDENCE_GAP.md](docs/L4_EVIDENCE_GAP.md)** | L4 evidence-gap engine (v1, wrapped by V2) |
| **[backend/README.md](backend/README.md)** | API routes, ETL, environment, commands |

V2 **evolves** the existing L1–L4 pipeline; it does not replace ETL, feature extraction, or the evidence-gap rule engine.

---

## MVP capabilities

- [x] FDA corpus ETL (510(k), classifications, guidance)
- [x] L2 feature extraction + L4 evidence gaps
- [x] pg_trgm device matching
- [x] Tenant intakes + document upload + ZIP export
- [x] V2 schema models (`projects`, `device_profiles`, graph tables — migrations 007–009)
- [ ] Project-centric workflow API (`/v2/projects`)
- [ ] Hybrid retrieval (pgvector embeddings)
- [ ] Agent orchestration + evidence graph builder
- [ ] Predicate + gap packet export v2
- [ ] Red-team + human review gates
- [ ] Pilot UI 6-step workflow

---

## Roadmap

| Phase | Weeks | Focus |
|-------|-------|-------|
| **Foundation** | 1–4 | Schema, projects API, device profile, hybrid retrieval |
| **Agents** | 5–8 | Orchestrator, classification / predicate / gap agents, graph, drafting |
| **Review + ship** | 9–12 | Red-team, human review, export v2, eval expansion, paid pilots |

1. **Weeks 1–4:** Schema, projects, hybrid retrieval  
2. **Weeks 5–8:** Agents, graph, packet drafting  
3. **Weeks 9–12:** Red-team, eval expansion, pilot UI, paid pilot  

Long-term sequencing, Version A/B context, and technology choices: **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)**

Investor-facing readiness: **[docs/INVESTOR_RAG_DASHBOARD.md](docs/INVESTOR_RAG_DASHBOARD.md)**

---

## Trust and audit principles

- Every claim cites a source chunk or is marked **unsupported** / `insufficient_evidence`
- Extractor, rule, embedder, and model versions stamped on all outputs
- **Human review required** before `approved` packet status
- Reviewer edits stored as evaluation labels (with consent)
- No opaque scores without decomposable components
- Red-team pass required before export (no critical findings open)

**Trust evaluation** (metrics, vetting protocol, corpus splits): **[docs/eval/README.md](docs/eval/README.md)**. CI runs `pytest` on the backend on each push/PR (see `.github/workflows/ci.yml`).

**Gates (sequencing):** Trust → customer data → revenue. Details in **[docs/PRODUCT_ROADMAP.md](docs/PRODUCT_ROADMAP.md)** and the trust dashboard above.

---

## Local development

```bash
cd backend
docker compose up -d          # Postgres + MinIO
cp .env.example .env
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
# Pilot UI: http://localhost:8000/pilot
# API docs: http://localhost:8000/docs
```

Environment variables, ETL jobs, and v1 API details: **[backend/README.md](backend/README.md)**

---

## Repository structure

```
RegBuddy/
├── README.md
├── docs/
│   ├── architecture/          # V2 architecture, agent contracts
│   │   ├── V2_ARCHITECTURE.md
│   │   └── AGENT_CONTRACTS.md
│   ├── product/
│   │   └── PRD_V2.md
│   ├── eval/                  # Eval corpus, thresholds, runbooks
│   ├── LIMITS_AND_POSITIONING.md
│   ├── PRODUCT_ROADMAP.md
│   ├── INVESTOR_RAG_DASHBOARD.md
│   ├── L4_EVIDENCE_GAP.md
│   └── S3_DATA_LIFECYCLE.md
└── backend/
    ├── app/
    │   ├── agents/            # Agent services (V2)
    │   ├── workflows/         # Orchestration (V2)
    │   ├── services/          # Retrieval, gaps, export, graph
    │   ├── models/            # ORM incl. v2_project.py
    │   └── api/               # v1 + v2 routes
    ├── etl/                   # FDA ingest + embedding jobs
    ├── parsers/               # PDF / DOCX
    └── tests/
```

---

## Limitations and disclaimers

RegBuddy is a **decision-support tool** for regulatory professionals. Outputs are hypotheses and gap suggestions grounded in public FDA data — **not** submission-ready legal determinations. Users are responsible for all regulatory conclusions and FDA interactions.

**Known MVP gaps** (tracked, not blockers for pilots):

- L4 citations v1 may use guidance ID + title before paragraph-level anchors are universal
- PDF / DOCX export polish deferred behind Markdown + JSON
- Full trace matrix UI and eSTAR coach are post-MVP (see product roadmap)

Data handling and retention: **[docs/S3_DATA_LIFECYCLE.md](docs/S3_DATA_LIFECYCLE.md)**
