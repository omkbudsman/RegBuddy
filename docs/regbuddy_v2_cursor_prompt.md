# Cursor Prompt: Create RegBuddy V2 Plan, Architecture, README, and Product Specification

You are acting as a principal product architect, FDA SaMD regulatory workflow expert, startup CTO, and pragmatic full-stack engineer. Your task is to redesign the current RegBuddy project into RegBuddy V2: an agentic, evidence-grounded FDA regulatory workbench focused first on SaMD 510(k) predicate strategy and evidence-gap analysis.

Do **not** start coding yet. First produce a rigorous implementation plan and documentation set that can guide development.

## Context
RegBuddy currently ingests public FDA-related data, extracts structured regulatory signals, and supports retrieval/matching workflows. The existing README emphasizes:
- SaMD-focused FDA 510(k) regulatory intelligence.
- PostgreSQL `pg_trgm` lexical matching now, semantic/vector retrieval later.
- One narrow workflow wedge rather than many shallow features.
- Source-grounded outputs, versioning, human review, red-teaming, and auditability.
- API spine + thin pilot UI.
- Upload intake for PDF/DOCX/text routed into the same extraction/matching pipeline.
- Planned L4 evidence gaps using deterministic rules with stable rule IDs and citations.
- Future auth, tenancy, audit logs, and production security.

## Strategic Redesign
RegBuddy V2 should **not** be a generic FDA chatbot or approval predictor. It should be a workflow-native regulatory assistant that converts a device narrative and uploaded artifacts into a reviewable regulatory strategy packet.

### Initial Wedge
Build one end-to-end workflow:
**SaMD 510(k) Predicate + Evidence-Gap Packet**

Inputs:
- Device description.
- Intended use / indications for use.
- Software function description.
- User/patient population.
- Data inputs and outputs.
- Claims and risk controls.
- Optional uploaded PDF/DOCX/text artifacts.

Outputs:
- Product-code/pathway/class candidates with confidence and dissenting alternatives.
- Ranked predicate candidates with cited rationale.
- Intended-use and technological-characteristics comparison table.
- Evidence-gap table mapped to rules/guidance/source excerpts.
- Draft predicate strategy memo.
- Reviewer checklist.
- Exportable PDF/DOCX/Markdown packet.
- Machine-readable JSON output for API users.

## Architecture Requirements
Design RegBuddy V2 as a hybrid agentic system:

1. **Intake Layer**
   - Text paste and file upload.
   - PDF/DOCX parsing.
   - Section detection.
   - Provenance tracking: filename, hash, tenant, extraction warnings.

2. **Normalization Layer**
   - Convert raw text into structured device profile.
   - Extract intended use, indications, claims, device type, software function, data inputs, users, risks, controls, and evidence artifacts.
   - Store normalized text and extracted fields with extractor versioning.

3. **FDA Evidence Corpus**
   - FDA 510(k) metadata.
   - Product codes.
   - Device classification records.
   - Guidance documents.
   - Public summaries and decision documents where available.
   - Future: De Novo/PMA, recalls, MAUDE, warning letters, recognized consensus standards.

4. **Retrieval Layer**
   - Keep `pg_trgm` for transparent lexical matching.
   - Add hybrid retrieval earlier than the current README suggests: lexical + semantic retrieval + deterministic feature overlap.
   - Use semantic retrieval mainly for guidance chunks, summary PDFs, intended-use similarity, and predicate search.
   - Retrieval must return citations, source IDs, chunk IDs, and version metadata.

5. **Regulatory Evidence Graph**
   - Entities: device, predicate, product code, pathway, class, guidance, rule, claim, feature, evidence artifact, gap.
   - Edges: supports, contradicts, similar_to, requires, missing, reviewed_by, accepted/rejected/edited.
   - Prefer Postgres-first schema initially; Neo4j only if graph traversals become a measured bottleneck.

6. **Agent Orchestration Layer**
   Design named agents with tools and deterministic guardrails:
   - Intake Agent: extracts and normalizes device profile.
   - Classification Agent: proposes product code/pathway/class candidates.
   - Predicate Agent: ranks predicates and explains similarity/differences.
   - Guidance Agent: retrieves relevant FDA guidance and source excerpts.
   - Evidence-Gap Agent: maps missing evidence to rule IDs and citations.
   - Drafting Agent: creates memo, tables, and packet sections.
   - Reviewer/Red-Team Agent: challenges weak claims, unsupported citations, and overconfident conclusions.
   - Human Review Controller: captures accept/edit/reject decisions.

7. **Rules and Controls Layer**
   - Deterministic rules with stable IDs.
   - Rule packs with versioning.
   - Citation validation.
   - Confidence calibration.
   - Hallucination checks.
   - Mandatory “insufficient evidence” state.
   - Never present output as legal/regulatory advice or clearance prediction.

8. **Export and Workflow Layer**
   - Generate packet exports in Markdown first, then PDF/DOCX.
   - Include every source citation, rule ID, model version, extractor version, and reviewer action.
   - Support app UI and API endpoints from the same backend.

9. **Evaluation Layer**
   - Build a curated 20–50 device eval set.
   - Track citation precision, predicate recall, product-code accuracy, gap usefulness, reviewer edit distance, and red-team pass rate.
   - Store reviewer edits as high-signal proprietary labels with consent.

10. **Security / Tenancy Layer**
   - Early pilot tenant IDs are acceptable, but architecture must anticipate JWT/API key auth.
   - All user-owned data must be tenant isolated.
   - Include audit logs, upload retention, deletion, and production malware/OCR policy placeholders.

## Deliverables
Produce the following documents in one response:

### 1. RegBuddy V2 Technical Architecture Plan
Include:
- System overview.
- Component diagram in Mermaid.
- Data flow.
- Agent orchestration flow.
- Database schema proposal.
- API endpoint proposal.
- Retrieval strategy.
- Evaluation strategy.
- Security/tenancy assumptions.
- What to build now vs later.

### 2. New README.md
Write a polished README for the redesigned project.
It should include:
- Product vision.
- Initial wedge.
- What RegBuddy does and does not do.
- Architecture summary.
- MVP capabilities.
- Roadmap.
- Trust/audit principles.
- Local development placeholder.
- Repository structure.
- Limitations/disclaimers.

### 3. Product Development / Specification Document
Write a PRD/spec with:
- Problem statement.
- ICP and buyer.
- Jobs-to-be-done.
- User stories.
- MVP scope.
- Non-goals.
- Functional requirements.
- Nonfunctional requirements.
- UX flow.
- Success metrics.
- Pilot plan.
- Pricing assumptions.
- Risks and mitigations.
- 12-week implementation roadmap.

### 4. Repository Refactor Plan
Recommend:
- New folder structure.
- Which modules to keep from current backend.
- Which modules to rewrite.
- Migration sequence.
- Testing strategy.
- Naming conventions.
- Documentation structure.

### 5. Cursor Execution Plan
Break implementation into safe, atomic tasks that Cursor can execute one at a time.
For each task include:
- Objective.
- Files likely touched.
- Acceptance criteria.
- Tests.
- Risks.

## Constraints
- Bias toward a working pilot over an overbuilt enterprise platform.
- Do not introduce exotic infrastructure unless it clearly improves the wedge.
- Prefer Postgres-first architecture for MVP.
- Use hybrid retrieval, but keep citations and explainability central.
- Every agent output must be source-grounded or clearly marked as unsupported.
- Human-in-the-loop review is required before any output is treated as final.
- Avoid claiming FDA approval prediction.
- Keep the business model in mind: the first product must be demoable, sellable, and useful to regulatory consultants or SaMD startups.

## Output Format
Use clear markdown headings. Be specific enough that an engineer can begin implementation immediately after reading the plan. Do not write generic startup fluff. Make tradeoffs explicit.
