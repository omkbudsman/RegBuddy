# RegBuddy Layer 2 — Backend

PostgreSQL + FastAPI + Alembic + S3-compatible storage. Layer 2 includes **openFDA ingestion** (510(k) metadata + classifications), **510(k) summary PDF fetch/parse**, **seed-driven FDA guidance ingestion**, and **retrieval APIs** (including heuristic device match via `pg_trgm`).

## Product roadmap

**North star, layer-by-layer status, Neo4j vs Postgres, Airflow vs cron, AI approaches, and founder checklist questions** are documented in the repo (version-controlled):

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
- `POST /device-match` — body: `intended_use`, `device_description`; returns ranked product codes, similar 510(k)s, guidance (requires data in DB + `pg_trgm`; blends with stored Layer 2 features when present)
- `GET /k510/{k_number}/features` — stored deterministic features for a 510(k) (after `etl.extract_features`)
- `GET /guidance/{guidance_id}/features` — stored features for guidance
- `POST /device/features` — extract features from user text (optional `persist` to save a `device_submission` row)
- OpenAPI: `http://127.0.0.1:8000/docs`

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
| Services | `app/services/` (including `guidance_*`, `feature_extractors`, `regulatory_feature_service`) |
| Parsers | `parsers/` |
| ETL | `etl/` |

## What remains (product / ops)

- Hardening FDA HTML selectors when site templates change (mitigate with tests + narrow seeds).
- UI, LLM reasoning layers, approval prediction (out of scope for Layer 2).
- MAUDE, recalls, De Novo, PMA, QMS (out of product scope).
