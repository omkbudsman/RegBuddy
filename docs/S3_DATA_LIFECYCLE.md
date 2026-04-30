# S3 data lifecycle: user intake vs FDA / ETL

RegBuddy uses one **bucket** (see `S3_BUCKET`) with a **logical prefix** (`S3_KEY_PREFIX`) prepended to every object key. **Isolation is by key prefix**, not separate buckets—sufficient for many pilots when combined with IAM policies that restrict prefixes per environment.

## Prefixes

| Area | Logical key pattern (before `S3_KEY_PREFIX`) | Purpose |
|------|-----------------------------------------------|---------|
| **User intake** | `{INTAKE_S3_KEY_PREFIX}/{tenant_id}/{intake_id}/docs/...` | Uploaded PDF/DOCX originals (customer data). |
| **FDA / ETL** | `openfda/...`, `k510/...`, `guidance/...` | Cached API pages, 510(k) summary PDFs, guidance artifacts. |

`INTAKE_S3_KEY_PREFIX` defaults to `user-intake` so intake paths never collide with `k510/` or `openfda/`.

## Retention and deletion

- **User intake:** Deleting an intake via **`DELETE /intakes/{intake_id}`** removes database rows (device intake, documents) and **deletes** stored objects under that intake’s prefix (including listing the prefix under MinIO/S3). Associated **`regulatory_features`** rows for `entity_type=device_submission` and `entity_id=intake_id` are removed. **FDA/ETL keys are never touched** by this endpoint.
- **FDA / ETL:** Retention is **operational** (cost, compliance). Treat as **cache**: you may delete old `openfda/` or `k510/` objects under your own policy; **do not** delete intake prefixes without a tenant deletion request.

## Pilot checklist

- Rotate `S3_*` credentials; restrict bucket policy to required prefixes.
- Backups: **Postgres** holds metadata; **S3** holds blobs—backup both for recovery.
- Document **who** may call tenant delete (API auth + `AUTH_MODE=jwt`).

See also [LIMITS_AND_POSITIONING.md](LIMITS_AND_POSITIONING.md) and [README.md](../README.md) **Gates** (customer data). **[Version A vs Version B](PRODUCT_ROADMAP.md#two-product-versions)** product framing lives in [PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md)—storage patterns must scale with **projects** and audit requirements as Version B ships.
