# RegBuddy V2 — Agent I/O Contracts

This document defines typed input/output contracts for each agent in the RegBuddy V2 orchestration pipeline. Agents are **plain Python service classes** with Pydantic schemas — not autonomous LLM agents.

**Principles:**

- Every output field that makes a regulatory claim must be **source-grounded** or explicitly marked `insufficient_evidence`.
- All payloads include **version stamps** (`extractor_version`, `rules_version`, `retrieval_version`, `model_version` where applicable).
- Agents write to `agent_outputs` and contribute nodes/edges to the evidence graph.
- Full orchestration flow: [V2_ARCHITECTURE.md](V2_ARCHITECTURE.md).

**Schema namespace:** `app/schemas/v2/` (implementation target).

---

## Shared types

### CitationRef

```json
{
  "source_type": "guidance | k510 | product_code | policy | intake",
  "source_id": "string",
  "chunk_id": "uuid | null",
  "title": "string | null",
  "snippet": "string",
  "anchor_mode": "chunk | title_only | static",
  "corpus_version": "string",
  "embedder_version": "string | null"
}
```

### ProvenanceField

```json
{
  "value": "string | null",
  "source": "asserted | extracted | inferred",
  "confidence": "high | medium | low | unknown",
  "source_document_id": "uuid | null",
  "extractor_version": "string | null",
  "notes": "string | null"
}
```

### AgentEnvelope

Wrapper persisted to `agent_outputs`:

```json
{
  "agent_name": "string",
  "output_schema": "string",
  "schema_version": "1.0.0",
  "model_version": "string | null",
  "created_at": "iso8601",
  "payload": { }
}
```

### ConfidenceTier

Enum: `high` | `medium` | `low` | `insufficient_evidence`

**Policy:** `high` requires ≥2 independent citation anchors or deterministic rule match. `insufficient_evidence` is mandatory when corpus is thin — never upgrade to `medium` by default.

---

## 1. Intake Agent

**Module:** `app/agents/intake.py`  
**Purpose:** Parse uploads and normalize raw text into a structured `DeviceProfile` with per-field provenance.

### Input: `IntakeAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | Owning project |
| `tenant_id` | string | yes | Tenant scope |
| `asserted_fields` | object | yes | User-provided 8 core fields (may be partial) |
| `uploads` | array | no | `{document_id, filename, mime_type, sha256, extracted_text, warnings[]}` |
| `combined_text` | string | no | Legacy / paste blob if no structured fields |
| `intake_id` | UUID | no | Link to `device_intakes` row |

**`asserted_fields` keys:** `device_description`, `intended_use`, `indications_for_use`, `software_function`, `user_population`, `data_inputs_outputs`, `claims`, `risk_controls`

### Output: `IntakeAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `profile_id` | UUID | New `device_profiles.id` |
| `profile_version` | int | Monotonic per project |
| `extractor_version` | string | e.g. `extractor-2.1.0` |
| `device_profile` | DeviceProfile | See below |
| `extraction_warnings` | string[] | Parser / section / OCR issues |
| `graph_entity_ids` | UUID[] | `device` + `claim` entities created |

**DeviceProfile object:**

```json
{
  "device_description": { "value": "...", "source": "asserted", "confidence": "high", "source_document_id": null, "extractor_version": null, "notes": null },
  "intended_use": { },
  "indications_for_use": { },
  "software_function": { },
  "user_population": { },
  "data_inputs_outputs": { },
  "claims": { },
  "risk_controls": { },
  "evidence_artifacts": [
    { "document_id": "uuid", "label": "SRS excerpt", "sha256": "..." }
  ]
}
```

### Errors

| Code | Condition |
|------|-----------|
| `INTAKE_EMPTY` | No asserted fields and no extractable upload text |
| `INTAKE_PARSE_FAILED` | All uploads failed parsing (partial success allowed with warnings) |
| `INTAKE_TENANT_MISMATCH` | `project_id` not owned by `tenant_id` |

### Graph writes

- Entity: `device` (project root)  
- Entities: `claim` per distinct claim line (optional MVP)  
- Edge: `supports` from `claim` → `device` when extracted from upload  

---

## 2. Classification Agent

**Module:** `app/agents/classification.py`  
**Purpose:** Propose product code, device class, and regulatory pathway candidates with cited rationale and dissenting alternatives.

### Input: `ClassificationAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `device_profile` | DeviceProfile | yes | Latest normalized profile |
| `retrieval_hits` | RetrievalHit[] | yes | From hybrid search (product codes, classifications, guidance) |
| `retrieval_version` | string | yes | Ranker config version |

### Output: `ClassificationAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `candidates` | ClassificationCandidate[] | Top 5, ranked |
| `primary_recommendation_id` | string | ID of top candidate (not a legal determination) |
| `open_questions` | string[] | Ambiguities requiring human input |
| `insufficient_evidence` | boolean | True if no candidate meets citation threshold |
| `graph_entity_ids` | UUID[] | `product_code`, `pathway` entities |

**ClassificationCandidate:**

```json
{
  "candidate_id": "cls-001",
  "product_code": "DQK",
  "device_class": "II",
  "regulation_number": "21 CFR 892.2050",
  "pathway_hypothesis": "510(k)",
  "confidence_tier": "medium",
  "rationale": "string (template-filled, cites sources)",
  "citations": [ CitationRef ],
  "dissenting_alternatives": [
    {
      "product_code": "QAS",
      "reason": "Overlapping IU but different technology per ...",
      "citations": [ CitationRef ]
    }
  ],
  "score_components": {
    "lexical": 0.72,
    "semantic": 0.61,
    "feature_overlap": 0.45
  }
}
```

### Errors

| Code | Condition |
|------|-----------|
| `CLASSIFICATION_NO_HITS` | Empty retrieval; return `insufficient_evidence: true` |
| `CLASSIFICATION_PROFILE_INCOMPLETE` | Missing `intended_use` and `software_function` |

### Guardrails

- Must include ≥1 dissenting alternative when top 2 candidates within score delta < 0.1  
- Never output "this is your product code" — language is **hypothesis / candidate** only  
- Every candidate must have ≥1 `CitationRef` or `confidence_tier = insufficient_evidence`  

---

## 3. Predicate Agent

**Module:** `app/agents/predicate.py`  
**Purpose:** Rank cleared predicate candidates and produce intended-use / technological-characteristics comparison table.

### Input: `PredicateAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `device_profile` | DeviceProfile | yes | |
| `retrieval_hits` | RetrievalHit[] | yes | 510(k) records + summary chunks |
| `classification_context` | ClassificationAgentOutput | no | Selected or top product codes |
| `retrieval_version` | string | yes | |
| `max_candidates` | int | no | Default 10 |

### Output: `PredicateAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `candidates` | PredicateCandidate[] | Ranked list |
| `comparison_table` | ComparisonRow[] | IU + tech characteristics matrix |
| `strategy_summary` | string | Template summary (not legal predicate determination) |
| `insufficient_evidence` | boolean | |
| `graph_entity_ids` | UUID[] | `predicate` entities + `similar_to` edges |

**PredicateCandidate:**

```json
{
  "candidate_id": "pred-001",
  "k_number": "K123456",
  "device_name": "string",
  "product_code": "DQK",
  "clearance_date": "2019-06-15",
  "confidence_tier": "medium",
  "similarity_rationale": "string",
  "citations": [ CitationRef ],
  "score_components": { "lexical": 0.8, "semantic": 0.7, "feature_overlap": 0.55 },
  "differences": [
    { "dimension": "intended_use", "subject": "...", "predicate": "...", "assessment": "similar | different | unclear", "citations": [] }
  ]
}
```

**ComparisonRow:**

```json
{
  "dimension": "intended_use | technology | software_function | data_io | user_population",
  "subject_summary": "string",
  "predicate_k_number": "K123456",
  "predicate_summary": "string",
  "assessment": "similar | different | unclear",
  "citations": [ CitationRef ]
}
```

### Errors

| Code | Condition |
|------|-----------|
| `PREDICATE_NO_MATCHES` | Zero 510(k) hits above minimum score |
| `PREDICATE_SUMMARY_MISSING` | K record exists but no parseable summary sections |

### Guardrails

- Prohibited phrases: "legal predicate", "FDA will accept", "substantially equivalent" as conclusion  
- Required: `comparison_table` with ≥3 dimensions for top 3 candidates  
- Wraps `predicate_assessment.py` where applicable for score decomposition  

---

## 4. Guidance Agent

**Module:** `app/agents/guidance.py`  
**Purpose:** Retrieve and attach relevant FDA guidance excerpts for the device profile and classification context.

### Input: `GuidanceAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `device_profile` | DeviceProfile | yes | |
| `retrieval_hits` | RetrievalHit[] | yes | Guidance chunks from hybrid search |
| `classification_context` | ClassificationAgentOutput | no | Narrows guidance relevance |
| `retrieval_version` | string | yes | |
| `max_documents` | int | no | Default 8 |

### Output: `GuidanceAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `guidance_items` | GuidanceItem[] | Ranked excerpts |
| `insufficient_evidence` | boolean | True if only title-level anchors available |
| `graph_entity_ids` | UUID[] | `guidance` entities + `supports` edges |

**GuidanceItem:**

```json
{
  "guidance_id": "string",
  "title": "string",
  "relevance_rationale": "string",
  "excerpts": [
    {
      "chunk_id": "uuid",
      "section_label": "string | null",
      "text": "string",
      "citation": CitationRef
    }
  ],
  "applicability_tags": ["SaMD", "cybersecurity", "software_validation"],
  "confidence_tier": "high | medium | low | insufficient_evidence"
}
```

### Errors

| Code | Condition |
|------|-----------|
| `GUIDANCE_NO_CHUNKS` | No chunk-level hits; may return title-only with `insufficient_evidence: true` |
| `GUIDANCE_STALE_CORPUS` | `corpus_version` below minimum (warning, not hard fail) |

### Guardrails

- `chunk_id` required for `confidence_tier` above `low`  
- Title-only citations must set `anchor_mode: title_only` and cap confidence at `low`  

---

## 5. EvidenceGap Agent

**Module:** `app/agents/evidence_gap.py`  
**Purpose:** Run L4 deterministic rules and map missing evidence to stable `gap_id`, rule IDs, and citations.

### Input: `EvidenceGapAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `device_profile` | DeviceProfile | yes | |
| `l3_context` | object | yes | Hybrid match context (internal L3 pass) |
| `guidance_context` | GuidanceAgentOutput | no | Attached guidance for citation resolver |
| `predicate_context` | PredicateAgentOutput | no | Predicate-informed gaps |
| `rules_version` | string | yes | e.g. `1.1.0` |

### Output: `EvidenceGapAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `gaps` | EvidenceGap[] | Findings |
| `rules_version` | string | Echo |
| `meta` | object | `anchor_fidelity`, rule pack metadata |
| `insufficient_evidence` | boolean | Profile too thin to fire rules meaningfully |
| `graph_entity_ids` | UUID[] | `gap` entities + `requires` / `missing` edges |

**EvidenceGap:**

```json
{
  "gap_id": "gap-L4-SAMD-003-abc123",
  "rule_id": "L4-SAMD-003",
  "title": "Cybersecurity documentation gap",
  "severity": "critical | major | minor | informational",
  "status": "missing | partial | satisfied | unknown",
  "description": "string",
  "recommended_action": "string",
  "citations": [ CitationRef ],
  "triggered_by": {
    "profile_fields": ["software_function", "risk_controls"],
    "l2_signals": ["network_connectivity"]
  },
  "predicate_refs": ["K123456"]
}
```

### Errors

| Code | Condition |
|------|-----------|
| `GAP_RULE_PACK_MISSING` | Unknown `rules_version` |
| `GAP_L3_FAILED` | Internal L3 context could not be built |

### Guardrails

- Must preserve **parity** with `POST /device/evidence-gaps` for equivalent input (regression test)  
- Never emit clearance prediction or "FDA will request" as certainty — use "evidence may be expected per …"  
- Stable `rule_id` format: `L4-SAMD-###`  

---

## 6. Drafting Agent

**Module:** `app/agents/drafting.py`  
**Purpose:** Assemble memo, checklist, and tables from evidence graph snapshot only.

### Input: `DraftingAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `workflow_run_id` | UUID | yes | |
| `graph_snapshot` | GraphSnapshot | yes | Entities + edges at draft time |
| `classification` | ClassificationAgentOutput | yes | |
| `predicates` | PredicateAgentOutput | yes | |
| `guidance` | GuidanceAgentOutput | yes | |
| `gaps` | EvidenceGapAgentOutput | yes | |
| `template_version` | string | yes | e.g. `packet-memo-1.0.0` |
| `llm_enabled` | boolean | no | Default false |

### Output: `DraftingAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `packet` | PredicateGapPacket | Full packet JSON |
| `markdown_sections` | object | Keyed by `section_key` |
| `checklist` | ChecklistItem[] | Reviewer checklist |
| `version_manifest` | VersionManifest | All version stamps |
| `draft_hash` | string | SHA-256 of canonical packet JSON |

**PredicateGapPacket (top-level):**

```json
{
  "packet_id": "uuid",
  "project_id": "uuid",
  "status": "draft",
  "sections": {
    "executive_summary": { "content": "...", "citation_ids": ["cit-001"] },
    "classification_summary": { },
    "predicate_strategy": { },
    "comparison_table": { },
    "evidence_gaps": { },
    "guidance_appendix": { },
    "reviewer_checklist": { }
  },
  "citations_index": { "cit-001": CitationRef },
  "version_manifest": {
    "rules_version": "1.1.0",
    "extractor_version": "extractor-2.1.0",
    "retrieval_version": "hybrid-1.0.0",
    "template_version": "packet-memo-1.0.0",
    "model_version": null
  }
}
```

**ChecklistItem:**

```json
{
  "item_id": "chk-001",
  "section_key": "predicate_strategy",
  "prompt": "Confirm predicate K123456 IU alignment with subject device",
  "linked_gap_ids": [],
  "linked_citation_ids": ["cit-001"],
  "required": true
}
```

### Errors

| Code | Condition |
|------|-----------|
| `DRAFT_GRAPH_EMPTY` | No graph entities to draft from |
| `DRAFT_UNGROUNDED_CLAIM` | Template references missing graph node (hard fail in dev) |

### Guardrails

- **No free-form invention:** Every sentence maps to a graph node or template slot  
- LLM (if enabled) may only rephrase `structured_bullets[]` — input/output schema-validated  
- Persists `packet_snapshots` row with `status = draft`  

---

## 7. RedTeam Agent

**Module:** `app/agents/red_team.py`  
**Purpose:** Challenge weak claims, unsupported citations, overconfident language, and missing dissent.

### Input: `RedTeamAgentInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `packet` | PredicateGapPacket | yes | Post-drafting packet |
| `graph_snapshot` | GraphSnapshot | yes | For cross-check |
| `agent_outputs` | AgentEnvelope[] | no | Upstream payloads for consistency checks |

### Output: `RedTeamAgentOutput`

| Field | Type | Description |
|-------|------|-------------|
| `findings` | RedTeamFinding[] | |
| `revised_confidence` | object | Per-section downgrades where needed |
| `pass` | boolean | False if any `critical` finding open |
| `packet_patch` | object | Optional auto-fixes (confidence downgrades only) |

**RedTeamFinding:**

```json
{
  "finding_id": "rt-001",
  "severity": "critical | warning | informational",
  "category": "unsupported_citation | overconfident_language | missing_dissent | static_only_citation | prohibited_claim | insufficient_evidence_missing",
  "section_key": "predicate_strategy",
  "message": "Citation cit-003 chunk_id not found in corpus",
  "suggested_action": "Remove claim or replace citation",
  "citation_ids": ["cit-003"],
  "auto_resolved": false
}
```

### Errors

| Code | Condition |
|------|-----------|
| `REDTEAM_VALIDATOR_UNAVAILABLE` | Citation resolver offline |

### Guardrails

- `critical` findings set packet `status = needs_review` and block `approved`  
- Checks: citation validator, prohibited phrase list, dissent presence when classification score delta < 0.1, static-only gap citations flagged  
- Does **not** rewrite memo prose — only flags and confidence downgrades  

### Finding categories

| Category | Trigger |
|----------|---------|
| `unsupported_citation` | `chunk_id` fails resolver lookup |
| `overconfident_language` | Prohibited phrase or `high` confidence without anchors |
| `missing_dissent` | Top classification candidates too close without alternative |
| `static_only_citation` | Gap cites only static policy with no chunk |
| `prohibited_claim` | Clearance prediction, legal predicate determination |
| `insufficient_evidence_missing` | Thin corpus but section claims `medium`+ confidence |

---

## 8. HumanReview Controller

**Module:** `app/services/review/controller.py`  
**Purpose:** Capture accept / edit / reject decisions per section; gate export on required reviews.

### Input: `HumanReviewInput`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `project_id` | UUID | yes | |
| `packet_id` | UUID | yes | Target `packet_snapshots.id` |
| `decisions` | ReviewDecisionItem[] | yes | One or more section actions |
| `editor_user_id` | string | yes | From JWT principal |
| `tenant_id` | string | yes | |

**ReviewDecisionItem:**

```json
{
  "section_key": "predicate_strategy",
  "action": "accept | edit | reject",
  "edited_content": "string | null",
  "notes": "string | null",
  "consent_store_labels": true
}
```

### Output: `HumanReviewOutput`

| Field | Type | Description |
|-------|------|-------------|
| `project_status` | string | `needs_review` or `approved` |
| `packet_status` | string | Updated packet status |
| `decisions_recorded` | ReviewDecisionRecord[] | Persisted rows |
| `prior_hash` | string | Packet hash before change |
| `new_hash` | string | Packet hash after change |
| `export_allowed` | boolean | True only when all required sections accepted/edited |
| `blocking_sections` | string[] | Sections still pending |

**ReviewDecisionRecord (DB row):**

```json
{
  "id": "uuid",
  "section_key": "predicate_strategy",
  "action": "edit",
  "editor_user_id": "user-abc",
  "prior_hash": "sha256...",
  "new_hash": "sha256...",
  "notes": "Adjusted predicate rationale per client call",
  "created_at": "iso8601"
}
```

### Errors

| Code | Condition |
|------|-----------|
| `REVIEW_PACKET_NOT_FOUND` | Invalid `packet_id` |
| `REVIEW_CRITICAL_FINDINGS_OPEN` | Red-team critical findings unresolved |
| `REVIEW_CONCURRENT_EDIT` | Packet hash mismatch (optimistic lock) |
| `REVIEW_TENANT_MISMATCH` | Cross-tenant access |

### Required sections for `approved` (MVP)

1. `classification_summary`  
2. `predicate_strategy`  
3. `evidence_gaps`  
4. `executive_summary`  

### Guardrails

- All decisions append to `review_decisions` and `api_audit_events`  
- `edit` updates `packet_snapshots.packet_json` and recomputes `export_hash`  
- `reject` returns section to `needs_review` with reviewer notes  
- Edits with `consent_store_labels: true` may be used for eval (edit distance metrics)  

---

## Orchestrator composition

`POST /v2/projects/{id}/run` executes agents in this order:

```
Intake (if profile stale)
  → Retrieval (shared)
  → [Classification | Predicate | Guidance | EvidenceGap] (parallel)
  → Graph merge
  → Drafting
  → RedTeam
  → status = needs_review
```

HumanReview is **user-triggered** via `POST /v2/projects/{id}/review`, not part of the automated run.

### `workflow_runs.steps_json` trace shape

```json
{
  "steps": [
    { "agent": "intake", "status": "completed", "duration_ms": 1200, "output_schema": "IntakeAgentOutput" },
    { "agent": "retrieval", "status": "completed", "duration_ms": 800, "hit_count": 42 },
    { "agent": "classification", "status": "completed", "duration_ms": 450 },
    { "agent": "predicate", "status": "completed", "duration_ms": 520 },
    { "agent": "evidence_gap", "status": "completed", "duration_ms": 1100 },
    { "agent": "drafting", "status": "completed", "duration_ms": 300 },
    { "agent": "red_team", "status": "completed", "duration_ms": 150, "findings_count": 2 }
  ],
  "rules_version": "1.1.0",
  "retrieval_version": "hybrid-1.0.0",
  "extractor_version": "extractor-2.1.0"
}
```

---

## Versioning policy

| Artifact | Version field | Bump trigger |
|----------|---------------|--------------|
| Extractor | `extractor_version` | L2 signal logic change |
| Rules | `rules_version` | Any L4 rule add/change |
| Retrieval | `retrieval_version` | Weight / embedder / index change |
| Templates | `template_version` | Memo section structure change |
| LLM | `model_version` | Model or prompt schema change |
| Agent contract | `schema_version` | Breaking I/O change (avoid in MVP) |

Breaking schema changes require a new `output_schema` string and migration note in this document.
