# RegBuddy V2 Technical Architecture

This document is the canonical technical architecture for **RegBuddy V2**: an agentic, evidence-grounded FDA SaMD 510(k) predicate strategy and evidence-gap workbench. It evolves the existing L1–L4 pipeline (ETL, feature extraction, pg_trgm matching, deterministic evidence-gap rules) into a **project-centric workflow** with hybrid retrieval, an evidence graph, agent orchestration, and human-review gates.

**Related documents:**

- [Product requirements (PRD)](../product/PRD_V2.md)
- [Agent I/O contracts](AGENT_CONTRACTS.md)
- [Evidence-gap engine (L4)](../L4_EVIDENCE_GAP.md)
- [Product roadmap](../PRODUCT_ROADMAP.md)
- [Limits and positioning](../LIMITS_AND_POSITIONING.md)
- [Eval and trust methodology](../eval/README.md)

---

## System overview

RegBuddy V2 is a **hybrid agentic regulatory workbench** built on four pillars:

| Pillar | Role |
|--------|------|
| **Deterministic spine** | Versioned extractors, L4 rule packs, citation validation, confidence rules, and mandatory `insufficient_evidence` states for trust-critical outputs |
| **Retrieval spine** | Hybrid search (pg_trgm + pgvector + L2 feature overlap) over FDA corpus chunks; every hit returns citeable anchors |
| **Agent layer** | Typed service classes orchestrated by a Python workflow runner: intake → classification → predicate → guidance → gaps → drafting → red-team → human review |
| **Evidence graph** | Postgres-first entities and edges linking device profile fields, predicates, product codes, rules, gaps, citations, and reviewer actions |
| **Packet layer** | Single exportable artifact (Markdown + JSON manifest; PDF/DOCX in a later phase) assembled only from graph-backed content |

V2 **does not replace** proven engines. It wraps and orchestrates:

- L1 ETL (`backend/etl/`)
- L2 feature extraction (`backend/app/services/feature_extractors/`)
- L3 matching (`backend/app/services/device_match.py`) — refactored into hybrid retrieval
- L4 evidence gaps (`backend/app/services/evidence_gap/`, `RULES_VERSION = "1.1.0"`)
- Intake and ZIP export (`backend/app/services/intake_service.py`, `intake_export.py`)

**Strategic wedge:** One sellable end-to-end workflow — **SaMD 510(k) Predicate + Evidence-Gap Packet** — with human review as a first-class gate, not a later "platform" phase.

---

## Component diagram

```mermaid
flowchart TB
    subgraph intake [IntakeLayer]
        UI[PilotUI_or_API]
        Upload[PDF_DOCX_Text]
        Parser[parsers/]
        Provenance[ProvenanceTracker]
    end

    subgraph norm [NormalizationLayer]
        IntakeAgent[IntakeAgent]
        DeviceProfile[DeviceProfile]
    end

    subgraph corpus [FDAEvidenceCorpus]
        K510[k510_records]
        PC[product_classifications]
        GD[guidance_documents]
        Chunks[text_chunks]
        Features[regulatory_features]
    end

    subgraph retrieval [RetrievalLayer]
        Lexical[pg_trgm]
        Semantic[pgvector]
        Overlap[feature_overlap]
        HybridRank[HybridRanker]
    end

    subgraph agents [AgentOrchestration]
        ClassAgent[ClassificationAgent]
        PredAgent[PredicateAgent]
        GuideAgent[GuidanceAgent]
        GapAgent[EvidenceGapAgent]
        DraftAgent[DraftingAgent]
        RedTeam[ReviewerRedTeamAgent]
        HumanCtrl[HumanReviewController]
    end

    subgraph graph [EvidenceGraph]
        Entities[graph_entities]
        Edges[graph_edges]
    end

    subgraph output [ExportLayer]
        Packet[PredicateGapPacket]
        ExportMD[Markdown]
        ExportPDF[PDF_DOCX]
    end

    UI --> Upload --> Parser --> Provenance
    Parser --> IntakeAgent --> DeviceProfile
    DeviceProfile --> ClassAgent
    DeviceProfile --> PredAgent
    DeviceProfile --> GuideAgent
    corpus --> HybridRank
    HybridRank --> ClassAgent
    HybridRank --> PredAgent
    HybridRank --> GuideAgent
    ClassAgent --> graph
    PredAgent --> graph
    GuideAgent --> graph
    DeviceProfile --> GapAgent
    HybridRank --> GapAgent
    GapAgent --> graph
    graph --> DraftAgent --> Packet
    Packet --> RedTeam --> HumanCtrl
    HumanCtrl --> ExportMD --> ExportPDF
```

---

## Data flow (end-to-end wedge)

1. **Create project** — Tenant-scoped `projects` row (`status = draft`).
2. **Intake** — Structured fields plus optional uploads → parsers (`backend/parsers/`) → `intake_documents`, `combined_text`, SHA-256 provenance.
3. **Normalize** — Intake Agent produces `device_profiles.profile_json` with asserted vs extracted fields and `extractor_version`.
4. **Retrieve** — Hybrid search over product codes, 510(k) records, guidance chunks, and summary sections.
5. **Classify** — Classification Agent proposes pathway/class/product-code candidates with dissenting alternatives (all cited).
6. **Predicate** — Predicate Agent ranks candidates and builds intended-use / technological-characteristics comparison table (cited).
7. **Guidance** — Guidance Agent attaches relevant guidance excerpts (chunk-anchored).
8. **Gaps** — Evidence-Gap Agent runs L4 rules plus graph links (`gap_id`, rule ID, citations).
9. **Draft** — Drafting Agent assembles memo, checklist, and tables from **graph nodes only** (no free-form invention).
10. **Red-team** — Challenges unsupported citations, overconfidence, and missing `insufficient_evidence` states.
11. **Human review** — Accept / edit / reject per section; only `status = approved` packets are treated as final.
12. **Export** — Markdown packet, machine-readable JSON, version manifest, optional ZIP; PDF/DOCX in phase 2.

---

## Agent orchestration

### Sequence flow

```mermaid
sequenceDiagram
    participant User
    participant Orchestrator
    participant IntakeAgent
    participant Retrieval
    participant ClassAgent
    participant PredAgent
    participant GapAgent
    participant DraftAgent
    participant RedTeam
    participant HumanReview

    User->>Orchestrator: POST /v2/projects/{id}/run
    Orchestrator->>IntakeAgent: normalize(device_narrative, uploads)
    IntakeAgent-->>Orchestrator: DeviceProfile
    Orchestrator->>Retrieval: hybrid_search(profile)
    Retrieval-->>Orchestrator: ranked_chunks_with_citations
    par parallel_after_retrieval
        Orchestrator->>ClassAgent: propose_pathway(corpus_hits)
        Orchestrator->>PredAgent: rank_predicates(corpus_hits)
        Orchestrator->>GapAgent: analyze_gaps(profile, L3_context)
    end
    ClassAgent-->>Orchestrator: classification_candidates
    PredAgent-->>Orchestrator: predicate_table
    GapAgent-->>Orchestrator: evidence_gaps
    Orchestrator->>DraftAgent: assemble_packet(graph_snapshot)
    DraftAgent-->>Orchestrator: draft_packet
    Orchestrator->>RedTeam: challenge(draft_packet)
    RedTeam-->>Orchestrator: findings + revised_confidence
    Orchestrator-->>User: packet(status=needs_review)
    User->>HumanReview: accept/edit/reject sections
    HumanReview-->>User: packet(status=approved)
```

### Implementation (MVP)

- **Orchestrator:** Python workflow runner — no Celery or Airflow in MVP.
- **Persistence:** Single `workflow_runs` row with `steps_json` (per-agent timings, versions, errors).
- **Agents:** Plain service classes with typed inputs/outputs — not a heavy multi-agent framework.
- **LLM policy:** Optional, schema-bound, **post-retrieval only** (e.g., phrasing memo sections from structured graph). Default path is **template + deterministic**; LLM behind `LLM_ENABLED=false` feature flag.

| Agent | Primary tools | Guardrails |
|-------|--------------|------------|
| Intake Agent | PDF/DOCX parsers, section detector, L2 extractor | Schema-bound `DeviceProfile`; mark asserted vs extracted |
| Classification Agent | Hybrid retrieval, product code lookup | Must cite classification/guidance; include dissenting PC candidates |
| Predicate Agent | Hybrid retrieval, `predicate_assessment.py` | No "legal predicate" language; comparison table required |
| Guidance Agent | Guidance chunk retrieval | Chunk ID + anchor required or `insufficient_evidence` |
| Evidence-Gap Agent | L4 `engine.py`, citation resolver | Stable `gap_id`; never predict clearance |
| Drafting Agent | Jinja templates + graph traversal | Only graph-backed sentences; version stamps |
| Red-Team Agent | Citation validator, confidence rules | Flags unsupported claims, missing dissent, static-only citations |
| Human Review Controller | Audit log, `review_decisions` | Blocks export until review recorded |

Full I/O schemas: [AGENT_CONTRACTS.md](AGENT_CONTRACTS.md).

### Project status machine

| Status | Meaning |
|--------|---------|
| `draft` | Project created; intake incomplete or not yet run |
| `running` | Workflow in progress |
| `needs_review` | Packet drafted; red-team complete; awaiting human decisions |
| `approved` | All required sections reviewed; export permitted |
| `archived` | Read-only; retained for audit |

---

## Database schema summary

### Existing tables (retained)

`source_documents`, `k510_records`, `k510_summary_sections`, `product_classifications`, `guidance_documents`, `regulatory_features`, `text_chunks`, `device_intakes`, `intake_documents`, `api_audit_events`.

### New tables (migrations 007–009)

| Table | Purpose |
|-------|---------|
| `projects` | Tenant-scoped workflow container (`id`, `tenant_id`, `name`, `status`, timestamps) |
| `device_profiles` | Versioned structured profile JSON with `extractor_version`, optional `source_intake_id` |
| `workflow_runs` | Orchestration trace (`run_type`, `status`, `steps_json`, `rules_version`, `retrieval_version`) |
| `agent_outputs` | Per-agent typed payloads keyed by `workflow_run_id` |
| `graph_entities` | Evidence graph nodes (`entity_type`, `external_ref`, `properties_json`, `source_agent`) |
| `graph_edges` | Typed relationships (`supports`, `contradicts`, `similar_to`, `requires`, `missing`, `reviewed_by`) with `citation_refs` |
| `review_decisions` | Human accept/edit/reject per `section_key` with content hashes |
| `packet_snapshots` | Immutable packet JSON, `markdown_uri`, `export_hash`, link to `workflow_run_id` |
| `embedding_chunks` | pgvector embeddings over `text_chunks` (`embedder_version`, HNSW index) |

SQLAlchemy models: `backend/app/models/v2_project.py`.

**Neo4j deferral:** Revisit only if Postgres recursive CTE traversals exceed **200ms p95** on real project graphs (unlikely before 50+ pilot customers).

---

## API endpoints

**Versioning:** `/v2/*` namespace is additive; v1 endpoints remain during migration.

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/v2/projects` | Create project |
| `GET` | `/v2/projects/{id}` | Project + latest profile + run status |
| `PATCH` | `/v2/projects/{id}` | Update name / status |
| `POST` | `/v2/projects/{id}/intake` | Structured fields + uploads (wraps intake service) |
| `GET` | `/v2/projects/{id}/profile` | Latest `device_profiles` |
| `POST` | `/v2/projects/{id}/run` | Trigger full orchestration |
| `GET` | `/v2/projects/{id}/runs/{run_id}` | Step trace + agent outputs |
| `GET` | `/v2/projects/{id}/graph` | Entities + edges for UI |
| `GET` | `/v2/projects/{id}/packet` | Latest draft packet JSON |
| `POST` | `/v2/projects/{id}/review` | Human accept / edit / reject per section |
| `GET` | `/v2/projects/{id}/export` | ZIP: JSON + Markdown + manifest |
| `GET` | `/v2/projects/{id}/export.pdf` | PDF render (export phase 2) |
| `POST` | `/v2/retrieve` | Debug / hybrid retrieval endpoint |
| `GET` | `/health` | Health check (unchanged) |

**Auth:** JWT tenant principal (`backend/app/api/deps.py`); all `/v2/*` routes tenant-scoped. Local dev may use `AUTH_MODE=disabled`.

**Long-running runs:** If `/run` exceeds ~5s, return `202 Accepted` with poll URL on `workflow_runs/{run_id}`.

---

## Retrieval strategy

### Hybrid ranker

MVP replaces monolithic `device_match.py` scoring over time with a configurable ranker:

```
final_score = w_lex * trigram_score
            + w_sem * cosine_similarity
            + w_feat * feature_overlap
            + w_pc  * product_code_boost
```

| Corpus | Lexical (pg_trgm) | Semantic (pgvector) | Feature overlap |
|--------|-------------------|---------------------|-----------------|
| Product codes | `device_name`, `generic_name` | Description chunks (later) | L2 `likely_product_codes` |
| 510(k) records | `device_name` | Summary section chunks (IU, software) | L2 regulatory features |
| Guidance | `title` | Body chunks via `text_chunks` | Relevance score + semantic |

### Citation contract

Every retrieval hit returns:

```json
{
  "source_type": "guidance | k510 | product_code | policy",
  "source_id": "string",
  "chunk_id": "uuid | null",
  "snippet": "string",
  "anchor_mode": "chunk | title_only | static",
  "corpus_version": "string",
  "embedder_version": "string | null"
}
```

### Embedding pipeline

- Batch job: `backend/etl/embed_chunks.py`
- Priority: guidance + k510 summary sections (highest ROI)
- Default model: `sentence-transformers/all-MiniLM-L6-v2` (384-dim); configurable
- Index: HNSW on `embedding_chunks.embedding`

**Tradeoff:** Ship pgvector in weeks 3–4, but keep pg_trgm as the **primary explainability layer**. Semantic search augments recall; it never replaces cited chunks in user-facing claims.

---

## Evaluation strategy

Builds on [`docs/eval/`](../eval/README.md) infrastructure. Human labels bind to `batch_id` + `rules_version` + `extractor_version`.

| Eval layer | Corpus | Purpose |
|------------|--------|---------|
| **eval-1 (v1 L4)** | `sample_cases.json` corpus `eval-1` | Trust gate for L4 citation quality on current rules |
| **eval-2 (V2 packet)** | 30 SaMD cases (expanded) | Citation precision on full packet (predicates + gaps + memo) |
| **eval-3 (hybrid retrieval)** | Predicate gold set | Predicate recall@5, product-code accuracy |

| Metric | Definition | Pilot target |
|--------|------------|--------------|
| Citation precision | % citations with valid chunk anchor | ≥ 85% |
| Predicate recall@5 | Gold predicate in top 5 | ≥ 60% |
| Product-code accuracy@3 | Gold PC in top 3 | ≥ 70% |
| Gap usefulness | Reviewer rates gap actionable (1–5) | Mean ≥ 3.5 |
| Reviewer edit distance | Levenshtein on memo vs draft | Track; decrease over time |
| Red-team pass rate | Zero unsupported claims after red-team | ≥ 90% |
| Insufficient-evidence rate | Sections correctly flagged when corpus thin | Manual audit |

**Regression:** Freeze batch via `backend/scripts/freeze_eval_batch.sh`; CI runs L3/L4 + packet snapshot diff on PR.

**Proprietary labels:** Reviewer edits in `review_decisions` (with consent) complement gap–citation rubric labels.

---

## Security and tenancy

| Phase | Controls |
|-------|----------|
| **Now** | `tenant_id` on all user-owned rows; JWT optional (`AUTH_MODE=disabled` local) |
| **Pilot** | API keys per tenant; audit all mutating `/v2/*` calls to `api_audit_events` |
| **Later** | Org RBAC, SSO, encryption at rest, malware scan on upload, OCR policy, retention/deletion cron per [S3_DATA_LIFECYCLE.md](../S3_DATA_LIFECYCLE.md) |

**Data isolation:** Row-level `tenant_id` filter in all queries; integration tests for cross-tenant denial.

**Upload policy (production placeholders):** MIME allowlist, size limits, malware scanning, tenant-scoped S3 prefixes (`INTAKE_S3_KEY_PREFIX`).

---

## Build now vs later

| Now (12-week MVP) | Later |
|-------------------|-------|
| Project + device profile schema | Neo4j graph DB |
| Hybrid retrieval (pgvector on guidance + k510 sections) | De Novo / PMA, MAUDE, recalls, warning letters |
| Agent orchestration (Python runner) | Celery / Airflow |
| L4 rules expansion (10–15 SaMD rules) | LLM-heavy drafting |
| Evidence graph in Postgres | Full trace matrix UI |
| Markdown + JSON packet export | PDF / DOCX polish |
| Red-team deterministic checks | ML confidence calibration |
| Pilot UI workflow steps | Full eSTAR coach |
| 30-case eval set | 200+ case proprietary corpus |
| v1 API compatibility during pilot | v1 deprecation after 2 pilot sign-offs |

---

## Key tradeoffs

1. **Postgres graph vs Neo4j** — JSONB + edges sufficient for MVP packet scope.
2. **Hybrid retrieval in MVP** — Predicate / IU similarity is the core wedge; lexical scores remain the explainability default.
3. **LLM usage** — Template-first drafting; LLM optional for phrasing only after graph assembly.
4. **Pilot UI vs new frontend** — Extend vanilla JS pilot at `/pilot`; React when workflow stabilizes.
5. **v1 API compatibility** — Maintain v1 routes through pilot; v2 is additive until cutover.

---

## Trust gate continuity

V2 inherits the in-progress **Rater A / Rater B** eval on frozen eval-1 L4 batch. Labels bind to `rules_version` 1.1.0 and do **not** automatically transfer to V2 packet outputs or hybrid retrieval — those require **eval-2** after engine changes.

Until eval-1 labels are locked (`labels_v1.json`, `trust_thresholds.json`), investor-grade "validated" claims remain **Amber** per [INVESTOR_RAG_DASHBOARD.md](../INVESTOR_RAG_DASHBOARD.md). V2 foundation work (docs, schema, projects API) can proceed in parallel; **L4 rule edits and hybrid retrieval cutover** should wait for the trust gate checkpoint or an explicit new eval batch.
