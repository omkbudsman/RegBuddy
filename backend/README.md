# RegBuddy Layer 2 — Backend

PostgreSQL + FastAPI + Alembic + S3-compatible storage serving a **human-supervised agentic 510(k) readiness** vision (see **[../docs/PRODUCT_ROADMAP.md](../docs/PRODUCT_ROADMAP.md)**): **Version A** = engines + intake + ZIP export (includes **`readiness_memo.md`** + **`estar_checklist_static.md`**); **planned** companion **study ledger** artifact (RA/QA V&V expectations scaffold). **Version B** = coached workflow MVP, persisted **trace UX**, human-gated filing assist—not unattended submit. Today’s backend emphasizes **openFDA ingestion** (510(k) metadata + classifications), **510(k) summary PDF fetch/parse**, **seed-driven FDA guidance ingestion**, and **retrieval + rule APIs** (device match via `pg_trgm`, Layer 2 features, Layer 4 evidence gaps). **Project orchestration and evidence-graph persistence** target Version B.

## Product roadmap

**Product vision, agentic MVP sequencing, layer status, trust gates, and technology choices** are documented in the repo (version-controlled):

**[../docs/PRODUCT_ROADMAP.md](../docs/PRODUCT_ROADMAP.md)**

## Prerequisites

- Python **3.11+**
- **Docker** (Postgres; MinIO for ETL that writes object storage)

## Quick start

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

```bash
docker compose up -d postgres minio
export DATABASE_URL=postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy
alembic upgrade head
```

## Run the API

```bash
source .venv/bin/activate
export DATABASE_URL=postgresql://regbuddy:regbuddy@127.0.0.1:5432/regbuddy
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- `GET /health` — liveness + DB check
- `GET /k510/{k_number}` — 510(k) row + optional parsed summary sections
- `GET /product-code/{product_code}` — product classification
- `POST /device-match` — body: `intended_use`, `device_description`, optional `top_k` (1–25, default 10), optional `include_query_features`. Returns ranked **product code** matches (classification strength), **similar 510(k)** rows (predicate *candidates* vs your text—not FDA’s legal predicate), and **guidance** by title. Each hit includes structured `score_components`, optional `feature_overlap` when `regulatory_features` exist, `confidence_tier`, deterministic explainability (`matched_terms`, `penalty_reasons`, `candidate_basis`), optional `predicate_candidate_assessment` / `classification_candidate_assessment`, and `meta` (`extractor_version`, `feature_schema_version`, `query_feature_fingerprint`). Requires DB + `pg_trgm`; blends with stored Layer 2 features when `EXTRACTOR_VERSION` aligns with `etl.extract_features`.
- `GET /k510/{k_number}/features` — stored deterministic features for a 510(k) (after `etl.extract_features`)
- `GET /guidance/{guidance_id}/features` — stored features for guidance
- `POST /device/features` — extract features from user text (optional `persist`; optional `submission_entity_id` for `regulatory_features.entity_id`, e.g. intake UUID)
- `POST /device-match/from-intake` — same as `/device-match` using **`combined_text`** from **`POST /intakes`** uploads (`tenant_id`, `intake_id`); optional `persist_query_features` stores features with `entity_id=intake_id`. With **`AUTH_MODE=jwt`**, omit `tenant_id` in JSON; tenant comes from the JWT `tenant_id` claim.
- `POST /device/evidence-gaps` — **L4** deterministic gap suggestions (`rules_version`, citations); `meta.anchor_fidelity` reports internal anchor coverage ratios; citations include anchor fields when chunk data exists (`chunk_id`, offsets, `anchor_mode`, `anchor_confidence`) with explicit static fallback. Runs internal L3 for context (see **[../docs/L4_EVIDENCE_GAP.md](../docs/L4_EVIDENCE_GAP.md)**). With intake + JWT, send `intake_id` only (tenant from token). Internal `analyze_evidence_gaps(..., enabled_rule_keys=...)` supports leave-one-out rule ablation (see scripts below).
- `POST /intakes` — create intake (form: `tenant_id` when **`AUTH_MODE=disabled`**; with JWT, no `tenant_id` in form). `POST /intakes/{id}/documents` — upload PDF/DOCX (**requires `S3_*`**). `GET /intakes/{id}` — status (`?tenant_id=` when auth disabled). `GET /intakes/{id}/export` — **ZIP** bundle (L3 + L4 + versions + **`readiness_memo.md`** + **`estar_checklist_static.md`** + optional stored features). `DELETE /intakes/{id}` — **purge** intake rows, `regulatory_features` for that submission, and **S3 objects** under the intake prefix (does not touch FDA ETL keys). Mutating intake actions write audit rows to **`api_audit_events`** (after migration `005`).
- **Pilot UI** — static app at **`/pilot`** (create intake → upload → match / gaps / export). **CORS** is wide-open for dev (`*`); tighten for production.
- OpenAPI: `http://127.0.0.1:8000/docs`

## Authentication and tenancy

- **`AUTH_MODE=disabled`** (default for local dev): clients pass **`tenant_id`** in forms or query strings; **no** bearer token. Suitable only for trusted networks.
- **`AUTH_MODE=jwt`**: set a long random **`JWT_SECRET`** (≥32 bytes recommended for HS256). Clients send **`Authorization: Bearer <jwt>`** where the JWT includes **`tenant_id`** (required) and optional **`sub`** (user id for audit). Intake routes **ignore** client-supplied `tenant_id` unless it matches the token (then it is redundant).

Mint a token (with `JWT_SECRET` set in the environment):

```bash
python -c "from app.core.config import get_settings; from app.services.auth_jwt import issue_access_token; print(issue_access_token(tenant_id='my-tenant', subject='dev', settings=get_settings()))"
```

See **[../docs/S3_DATA_LIFECYCLE.md](../docs/S3_DATA_LIFECYCLE.md)** for prefixes and deletion behavior.

## ETL (recommended order)

Configure `S3_*` in `.env` for non–dry-run jobs. MinIO defaults match `docker-compose.yml` (port **9000**).

1. **510(k) metadata** (openFDA)

   ```bash
   python -m etl.ingest_510k_metadata --dry-run --max-pages 1 --limit 10
   python -m etl.ingest_510k_metadata --max-pages 5 --limit 100
   ```

2. **Classifications** (openFDA)

   ```bash
   python -m etl.ingest_classifications --dry-run --max-pages 1 --limit 10
   python -m etl.ingest_classifications --max-pages 5 --limit 100
   ```

3. **510(k) summary PDFs** → S3 + `source_documents`

   ```bash
   python -m etl.fetch_510k_summaries --limit 50
   ```

4. **Parse summaries** → `k510_summary_sections` + extracted text in S3

   ```bash
   python -m etl.parse_510k_summaries --limit 50
   ```

5. **Guidance** (seed-driven HTML discovery; PDF preferred per document)

   Optional: `GUIDANCE_SEED_URLS` in `.env` (comma-separated). Defaults are FDA hub pages (search, SaMD, innovators resource index).

   ```bash
   python -m etl.ingest_guidance --dry-run --max-documents 10
   python -m etl.ingest_guidance --max-documents 25 --min-score 0.0
   ```

6. **Layer 2 feature extraction** → `regulatory_features` (deterministic signals + evidence JSON)

   ```bash
   python -m etl.extract_features --dry-run --entity-type k510 --limit 5
   python -m etl.extract_features --entity-type all
   ```

Optional: `OPENFDA_API_KEY` for higher openFDA rate limits.

## Environment variables

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Postgres connection string |
| `S3_*` | MinIO / S3 endpoint and credentials |
| `OPENFDA_API_KEY` | Optional openFDA key |
| `GUIDANCE_SEED_URLS` | Optional comma-separated seed URLs for guidance discovery |
| `LOG_LEVEL` | Logging level |
| `EXTRACTOR_VERSION` | Layer 2 extractor version; must match `etl.extract_features` for `/device-match` to use stored features |
| `DEVICE_MATCH_FEATURE_BLEND` | Weight in `(1-w)*text + w*feature_overlap` when stored features exist (default `0.35`) |
| `DEVICE_MATCH_PC_BOOST` | Score boost when a classification’s product code is in query `likely_product_codes` (default `0.08`) |
| `INTAKE_MAX_UPLOAD_BYTES` | Max size per intake upload (default ~15 MiB) |
| `INTAKE_ALLOWED_MIME_TYPES` | Comma-separated MIME allowlist for uploads |
| `INTAKE_S3_KEY_PREFIX` | S3 key segment for user uploads (default `user-intake`; separates from FDA ETL keys) |
| `AUTH_MODE` | `disabled` (default) or `jwt` |
| `JWT_SECRET` | HS256 signing key (required when `AUTH_MODE=jwt`) |
| `JWT_ALGORITHM` | Default `HS256` |
| `DEPLOYMENT_ENV` | `dev` / `pilot` / `prod` (safe defaults like CORS hardening) |
| `CORS_ALLOW_ORIGINS` | Comma-separated CORS allowlist (`*` only recommended in dev) |

## Tests

```bash
pytest tests/ -q
```

Integration tests (`test_health.py`, `test_device_match.py`, `test_features_api.py`, …) run when `RUN_INTEGRATION_TESTS=1` and Postgres is migrated.

## Layout

| Area | Location |
|------|----------|
| Settings | `app/core/config.py` |
| DB | `app/db/` |
| Models | `app/models/` |
| API routes | `app/api/routes/` |
| Services | `app/services/` (including `guidance_*`, `feature_extractors`, `regulatory_feature_service`, `intake_service`, `evidence_gap/`) |
| Parsers | `parsers/` |
| ETL | `etl/` |

## Eval sample cases (trust gate)

Curated corpus, methodology, vetting study rules, and Excel template live under **[../docs/eval/](../docs/eval/)**. Run (no Postgres required for extractor + anchor unit tests):

```bash
pytest tests/test_eval_sample_cases.py tests/test_predicate_assessment.py tests/test_anchor_metrics.py -q
```

**Scripts** (from `backend/` after `pip install -e ".[dev]"`):

| Script | Purpose |
|--------|---------|
| `python scripts/generate_vetting_template.py` | Writes `../docs/eval/vetting_batch_template.xlsx` (human vetting workbook). |
| `python scripts/l4_marginal_ablation.py` | Leave-one-out L4 rule report (requires `DATABASE_URL` + migrated Postgres). |
| `python scripts/export_l4_eval_artifacts.py` | Anchor baseline markdown, frozen evidence-gap JSON snapshots, `batch_meta_*.json`, and `vetting_batch_prep.csv` under `docs/eval/artifacts/` (requires `DATABASE_URL` + migrated Postgres). |
| `./scripts/freeze_eval_batch.sh` | Runs export + `l4_marginal_ablation.py` with the same corpus; verifies `rules_version` match. See `../docs/eval/EVAL_BATCH_WORKFLOW.md`. |

See **[../docs/LIMITS_AND_POSITIONING.md](../docs/LIMITS_AND_POSITIONING.md)** for public-facing positioning and layer semantics.

## What remains (product / ops)

- Hardening FDA HTML selectors when site templates change (mitigate with tests + narrow seeds).
- Richer workflow UI beyond `/pilot`; optional guarded LLM layers; approval prediction (out of scope—see **[../docs/LIMITS_AND_POSITIONING.md](../docs/LIMITS_AND_POSITIONING.md)**).
- MAUDE, recalls, De Novo, PMA, QMS (out of product scope).

**L3 indexes:** `k510_records.device_name` and `guidance_documents.title` already have GIN `pg_trgm` indexes from the initial migration; `003_pc_trgm` adds GIN indexes on `product_classifications.device_name` and `generic_name` for faster product-code retrieval at scale.
