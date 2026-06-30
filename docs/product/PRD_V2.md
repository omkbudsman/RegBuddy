# RegBuddy V2 — Product Requirements Document

**Product:** RegBuddy V2  
**Wedge:** SaMD 510(k) Predicate + Evidence-Gap Packet  
**Status:** Approved for 12-week MVP build  
**Canonical architecture:** [V2_ARCHITECTURE.md](../architecture/V2_ARCHITECTURE.md)

---

## Executive summary

RegBuddy V2 converts a SaMD device narrative and uploaded artifacts into a **reviewable regulatory strategy packet** — product-code candidates, ranked predicates with comparison tables, evidence-gap findings with rule IDs and citations, a draft strategy memo, and a reviewer checklist — always **human-reviewed** before treated as final.

It is **not** a generic FDA chatbot and **does not** predict clearance.

---

## Problem statement

SaMD teams and regulatory consultants spend **weeks** manually searching FDA databases, comparing predicates, and mapping guidance to evidence plans — often discovering gaps late in the submission cycle.

Existing alternatives fail in predictable ways:

| Alternative | Failure mode |
|-------------|--------------|
| Generic LLM chatbots | Untrusted outputs, hallucinated citations, no audit trail |
| Static FDA databases | No workflow, no gap mapping, no packet assembly |
| Consultant-only process | Expensive, slow, knowledge trapped in individuals |
| QMS / eQMS platforms | Document control, not predicate strategy or gap reasoning |

The expensive moment: **the final internal check before a SaMD team locks a 510(k)** — when leadership asks whether the predicate is defensible, software evidence is complete, and avoidable deficiencies are lurking.

**Product sentence:** *We help SaMD teams catch weak predicates and missing software evidence before 510(k) submission.*

---

## Ideal customer profile (ICP) and buyer

### Primary ICP

**Regulatory consultants** (1–20 person firms) performing SaMD 510(k) submissions for multiple clients.

- High volume of similar workflows
- Need client-ready artifacts, not chat transcripts
- Sensitive to citation quality and professional liability

### Secondary ICP

**SaMD startups** with an RA lead but no full internal regulatory affairs team.

- First or second 510(k)
- Limited predicate search expertise
- Need structured triage before engaging expensive consultants

### Buyer personas

| Persona | Title | Buying trigger |
|---------|-------|----------------|
| Principal consultant | RA consultant owner | Client deadline; wants faster first-pass triage |
| RA lead | Head of Regulatory | Predicate uncertainty before locking submission strategy |
| Quality / regulatory exec | VP Quality / Regulatory | Risk reduction before external spend |

### Explicit exclusions (for now)

- Pharma / drug devices
- Hardware-only Class II (non-software)
- Enterprise QMS buyers seeking document control replacement
- Buyers seeking approval prediction or autonomous filing

---

## Jobs to be done

1. **"Help me find and defend a predicate before we commit."**  
   Rank similar cleared devices with cited intended-use and technological-characteristics comparison — not a black-box "best predicate."

2. **"Tell me what software / cyber / clinical evidence we're missing — with guidance citations."**  
   Map gaps to stable rule IDs and public guidance excerpts, not vague "you should do more testing."

3. **"Give me a client-ready packet I can review and edit, not a chat transcript."**  
   Export Markdown + JSON with version manifest, rule IDs, and reviewer sign-off trail.

---

## User stories (MVP)

| ID | Story | Acceptance hint |
|----|-------|-----------------|
| US-1 | As an RA lead, I create a project and paste intended use plus upload an SRS excerpt so the system extracts a structured profile. | `device_profiles` populated with asserted vs extracted fields |
| US-2 | As a consultant, I see top 5 predicate candidates with IU/tech comparison and cited rationale. | Predicate table with ≥3 comparison dimensions per row |
| US-3 | As a QA reviewer, I see evidence gaps mapped to rule IDs and guidance excerpts. | Each gap has `gap_id`, `rule_id`, and citation object |
| US-4 | As a partner, I accept / edit / reject memo sections and export a packet. | Export blocked until required sections reviewed |
| US-5 | As an API consumer, I fetch machine-readable JSON with full version manifest. | `packet_json` includes `rules_version`, `extractor_version`, `retrieval_version` |
| US-6 | As a reviewer, I see red-team flags on unsupported citations before sign-off. | Critical findings block `approved` status |

---

## MVP scope

### In scope

- **Regulatory path:** SaMD 510(k) only
- **Workflow:** Single end-to-end packet (predicate + evidence gaps)
- **Languages:** English text; PDF and DOCX upload
- **Retrieval:** Hybrid (pg_trgm + pgvector) on guidance and k510 summary sections
- **Rules:** 10–15 L4 SaMD rules (expand from current 7)
- **Export:** Markdown + JSON + ZIP manifest
- **UI:** Pilot 6-step workflow at `/pilot`
- **Eval:** 30-case SaMD corpus with regression CI
- **Review:** Per-section accept / edit / reject with audit trail

### Core intake fields (8)

1. Device description  
2. Intended use / indications for use  
3. Software function description  
4. User / patient population  
5. Data inputs and outputs  
6. Claims  
7. Risk controls  
8. Optional uploaded artifacts (PDF / DOCX / text)

### MVP outputs

- Product-code / pathway / class candidates with confidence tier and dissenting alternatives  
- Ranked predicate candidates (top 10) with comparison table  
- Evidence-gap table (`gap_id`, rule ID, severity, citations)  
- Draft predicate strategy memo (graph-backed)  
- Reviewer checklist  
- Machine-readable JSON packet + Markdown export  

---

## Non-goals

| Non-goal | Rationale |
|----------|-----------|
| FDA approval / clearance prediction | Legal and trust risk; explicit positioning constraint |
| Autonomous or unattended FDA filing | Human-gated only; see [LIMITS_AND_POSITIONING.md](../LIMITS_AND_POSITIONING.md) |
| De Novo / PMA pathways | Wedge is 510(k) SaMD |
| eQMS / QMS integration | Workflow depth before integrations |
| Multi-language support | English MVP |
| Native mobile app | Pilot UI is web |
| Generic regulatory chat | Workflow-native packet only |
| Full eSTAR coach / trace matrix UI | Deferred to post-MVP (Version B depth) |
| Unconstrained LLM document generation | Template + graph-backed drafting only |

---

## Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1 | Project CRUD with tenant isolation on all user-owned data |
| FR-2 | Structured intake (8 core fields) + file upload with provenance (filename, hash, extraction warnings) |
| FR-3 | Device profile with asserted / extracted provenance per field |
| FR-4 | Classification candidates (top 5) with confidence tier and dissenting alternatives, all cited |
| FR-5 | Predicate ranking (top 10) with IU / tech comparison table |
| FR-6 | Evidence-gap table with stable `gap_id`, `rule_id`, and citations |
| FR-7 | Draft memo + reviewer checklist assembled from evidence graph only |
| FR-8 | Red-team findings on unsupported claims, overconfidence, static-only citations |
| FR-9 | Human review per section (accept / edit / reject) with content hashes |
| FR-10 | Export JSON + Markdown + version manifest in ZIP |
| FR-11 | API parity with UI for all workflow steps |
| FR-12 | Hybrid retrieval debug endpoint for engineering and pilot tuning |
| FR-13 | Workflow run trace (`steps_json`) persisted per orchestration |
| FR-14 | Evidence graph queryable via `GET /v2/projects/{id}/graph` |

---

## Nonfunctional requirements

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-1 | P95 API latency for full `/run` (excluding optional LLM) | < 8s on pilot hardware |
| NFR-2 | Uptime (pilot, single-region) | 99.5% |
| NFR-3 | Reproducibility | Same corpus + rule versions → same deterministic outputs |
| NFR-4 | Audit | All mutating `/v2/*` calls logged to `api_audit_events` |
| NFR-5 | Accessibility (pilot UI) | WCAG 2.1 AA (stretch) |
| NFR-6 | Security | Cross-tenant access denial; row-level `tenant_id` filters |
| NFR-7 | Data retention | Configurable per [S3_DATA_LIFECYCLE.md](../S3_DATA_LIFECYCLE.md) |

---

## UX flow

```mermaid
flowchart LR
    A[NewProject] --> B[DeviceIntake]
    B --> C[ProfileReview]
    C --> D[RunAnalysis]
    D --> E[ReviewPacket]
    E --> F[HumanDecisions]
    F --> G[Export]
```

### Step-by-step

1. **New project** — Name, tenant context; `status = draft`.
2. **Device intake** — Form fields + drag-drop upload; parsers extract supplemental text.
3. **Profile review** — Edit extracted fields; mark fields as asserted vs extracted; save profile version.
4. **Run analysis** — Progress stepper: classify → predicate → guidance → gaps → draft → red-team.
5. **Review packet** — Side-by-side citations; red-team flags with severity (critical / warning).
6. **Human decisions** — Per-section accept / edit / reject; notes optional.
7. **Export** — Download JSON / Markdown / ZIP when `status = approved`.

**Empty / error states:**

- Thin intake → gaps flagged `insufficient_evidence` where corpus cannot support claims  
- Parser failure → surfaced in provenance with partial profile  
- Red-team critical findings → export blocked until resolved or overridden with documented reason  

---

## Success metrics (90-day pilot)

| Metric | Target |
|--------|--------|
| Paid pilots | 3 @ $2–5K each |
| Packets reviewed to `approved` | ≥ 5 per pilot |
| Citation precision (eval set) | ≥ 85% |
| Reviewer usefulness rating | ≥ 70% rate packet ≥ 4/5 |
| Median time-to-first-packet | < 30 minutes |
| Predicate recall@5 (eval-3) | ≥ 60% |
| Red-team pass rate | ≥ 90% |

**Leading indicators during build:**

- Demo runbook completable end-to-end by week 10  
- eval-2 batch frozen by week 11  
- Zero critical red-team findings on 3 internal gold cases  

---

## Pilot plan

### Design partners (weeks 10–12)

- **2 regulatory consultant firms** (free or discounted)  
- **Weekly 30-minute feedback** on packet usefulness and citation quality  
- **Deliverable:** Annotated RegBuddy packet vs their manual baseline for 1–2 devices each  

### Onboarding

1. Signed pilot agreement + data handling addendum  
2. Consent form for storing reviewer edits as evaluation labels  
3. 60-minute kickoff: intake best practices, review workflow, export expectations  
4. Async packet review within 5 business days per device  

### Success criteria for pilot exit

- At least one partner willing to pay for a second engagement  
- Documented case study (anonymized) with time-saved estimate  
- eval-2 rater study initiated on full packet citations  

---

## Pricing assumptions

| Tier | Price | Includes |
|------|-------|----------|
| **Pilot engagement** | $2,500–$5,000 | 3–5 devices; weekly feedback; export + API access |
| **SaaS (post-pilot)** | $500–1,500 / mo per seat | Saved projects, workflow runs, export |
| **Per-packet (consultants)** | $300–800 / packet | Pay-per-analysis for low-volume users |
| **API tier** | Usage-based add-on | Integrators; later phase |

Pricing is tied to **measured** pilot outcomes — not slideware. See [INVESTOR_RAG_DASHBOARD.md](../INVESTOR_RAG_DASHBOARD.md) for trust gate status before scaling commercial claims.

---

## Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Hallucinated citations | Medium | High | Deterministic drafting; red-team validator; `insufficient_evidence` state |
| Weak predicate recall | Medium | High | Hybrid retrieval; human override; eval-driven weight tuning |
| Consultant distrust of AI | Medium | High | Human-in-loop; cite everything; no approval claims |
| Scope creep to full Version B | High | Medium | Lock wedge; defer trace UI and eSTAR coach |
| Solo bandwidth | High | Medium | Agents as functions; no Airflow / Neo4j in MVP |
| Eval label scarcity | Medium | Medium | Start with 10 gold cases; expand during pilot |
| L4 changes invalidate eval-1 | Low | High | Gate rule bumps on locked labels or new eval batch |
| Upload security (malware, PII) | Low | High | MIME allowlist, size limits, production scan policy |

---

## 12-week implementation roadmap

| Week | Milestone | Key deliverables |
|------|-----------|------------------|
| **1–2** | Foundation | V2 docs; schema migrations; `projects` + `device_profiles`; v2 project API |
| **3–4** | Hybrid retrieval | pgvector migration; embedding ETL; `services/retrieval/hybrid.py` |
| **5–6** | Agents (1) | Workflow orchestrator; Classification + Predicate agents |
| **7** | Agents (2) | Evidence graph tables; Gap agent integration |
| **8** | Packet | Drafting agent; `PredicateGapPacket` JSON schema |
| **9** | Review | Red-team agent; human review API + `review_decisions` |
| **10** | Export + UI | Packet export v2; pilot UI 6-step workflow |
| **11** | Eval | 30-case corpus expansion; regression CI |
| **12** | Pilot | Design partner onboarding; hardening; trust re-baseline (eval-2) kickoff |

### Parallel track: trust gate (weeks 0–2)

Complete Rater A → blind Rater B → reconcile → `labels_v1.json` → `trust_thresholds.json` on frozen eval-1 L4 batch. Can run in parallel with weeks 1–2 foundation work. Hybrid retrieval and L4 rule changes should not ship until checkpoint or explicit eval-2 plan.

---

## Dependencies and references

| Document | Role |
|----------|------|
| [V2_ARCHITECTURE.md](../architecture/V2_ARCHITECTURE.md) | Technical design |
| [AGENT_CONTRACTS.md](../architecture/AGENT_CONTRACTS.md) | Agent I/O schemas |
| [PRODUCT_ROADMAP.md](../PRODUCT_ROADMAP.md) | Long-term vision and Version A/B context |
| [LIMITS_AND_POSITIONING.md](../LIMITS_AND_POSITIONING.md) | Claims boundaries |
| [eval/README.md](../eval/README.md) | Trust methodology |
| [L4_EVIDENCE_GAP.md](../L4_EVIDENCE_GAP.md) | Evidence-gap engine |
| [backend/README.md](../../backend/README.md) | API and local dev |

---

## Open questions (post-MVP)

1. PDF/DOCX export quality bar — in-app render vs external template?  
2. API key vs JWT-only for consultant channel?  
3. When to ingest AI request letters for reviewer-concern proxies?  
4. React frontend trigger — after how many pilot customers?  

These are intentionally deferred; the 12-week plan does not block on them.
