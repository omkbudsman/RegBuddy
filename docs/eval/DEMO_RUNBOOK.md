# Version A demo runbook (~5 minutes)

Repeatable **Readiness Demo** flow investors / pilots can see live—aligned with [PRODUCT_ROADMAP.md](../PRODUCT_ROADMAP.md) **Version A** and [`LIMITS_AND_POSITIONING.md`](../LIMITS_AND_POSITIONING.md).

## What you will show

- Customer intake → **predicate/product-code retrieval** → **deterministic evidence gaps** → **ZIP export** including **`readiness_memo.md`** + **`estar_checklist_static.md`**.

## What you say up front

1. RegBuddy is **human-supervised**—no clearance predictions; **today’s artifact is triage/export** (human-owned filing actions). Roadmap explicitly includes **human-gated filing assistance** (**Version B**); no **unattended** software-initiated submits.
2. Ranked 510(k)s are **candidates for RA review**, not the legal predicate.
3. Gaps are **rule-based suggestions** with citations where available—not an exhaustive FDA checklist.

## Steps (pilot UI)

Prerequisites: backend running (`uvicorn`), Postgres + migrations, optional MinIO/S3 for uploads (paste-only works without S3 if you only use combined text after manual workaround—or use text fields where supported).

1. Open **`/pilot`** on the API origin (e.g. `http://127.0.0.1:8000/pilot`).
2. Set **API base URL**, auth mode (`disabled` + tenant id for local dev).
3. **Create intake** → copy **Intake ID**.
4. **Upload** PDF/DOCX **or** rely on future paste-to-intake workflow; for minimal demo, upload a short SaMD narrative PDF/DOCX (network/cyber + software keywords surface gaps well).
5. **POST /device-match/from-intake** — show ranked codes + similar 510(k)s + guidance.
6. **POST /device/evidence-gaps** with intake — show gaps + `meta.anchor_fidelity`.
7. **GET export ZIP** — unzip on screen; open **`readiness_memo.md`** and **`estar_checklist_static.md`**.

## Steps (API-only variant)

Use `/docs` OpenAPI: same sequence via `POST /intakes`, `POST /intakes/{id}/documents`, `POST /device-match/from-intake`, `POST /device/evidence-gaps`, `GET /intakes/{id}/export`.

## Human vetting handoff (trust gate)

After changing rules or corpus, freeze artifacts for raters:

1. Run `./scripts/freeze_eval_batch.sh` from `backend/` with **`DATABASE_URL`** set ([`EVAL_BATCH_WORKFLOW.md`](EVAL_BATCH_WORKFLOW.md)).
2. Import **`docs/eval/artifacts/vetting_batch_prep.csv`** into **`vetting_batch_template.xlsx`** (Data sheet)—see [`VETTING_STUDY_RULES.md`](VETTING_STUDY_RULES.md).
3. **Rater A** completes labels; **Rater B** reviews blind; reconcile; lock **`labels_v{N}.json`** when ready.
4. Do **not** claim investor-grade validation until **n**, blind procedure, and **inter-rater agreement** are documented ([`INVESTOR_RAG_DASHBOARD.md`](../INVESTOR_RAG_DASHBOARD.md)).

## Optional closing line

“Today’s demo is **Version A**—engines plus memo export. **Version B** adds saved projects, pathway hypotheses, and workflow UX on the same trust spine.”
