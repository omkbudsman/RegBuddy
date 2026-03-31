# Evaluation sample set (trust gate)

This folder holds a **small, curated** set of **device text cases** used to check that **Layer 2 extraction** (and downstream expectations) behave in a **falsifiable** way—not to claim statistical coverage.

## Files

- **`sample_cases.json`** — Each case has `id`, `intended_use`, `device_description`, and `expect` flags (e.g. `expect_network_signals`, `expect_ai_ml`) that **pytest** can assert against **deterministic extractors** (no Postgres required for these tests).

## How to run

From the **backend** directory:

```bash
source .venv/bin/activate
pytest tests/test_eval_sample_cases.py -q
```

## How to extend

1. Add a case to `sample_cases.json` with clear **expect** booleans tied to **observable** extractor outputs.
2. Extend `tests/test_eval_sample_cases.py` if you add new expectation keys.
3. Record **`EXTRACTOR_VERSION`** when reporting results; bump extractors intentionally when changing behavior.

For full **L3** end-to-end checks (pg_trgm), use integration tests with Postgres (`RUN_INTEGRATION_TESTS=1`).

## Phase A trust thresholds (minimum)

- **L3 determinism:** identical request + unchanged DB should yield identical structured explainability fields (`score_components`, `candidate_basis`, `matched_terms`, `penalty_reasons`).
- **L4 anchor fidelity:** when chunked source exists, at least one citation per applicable gap should carry anchor metadata (`chunk_id`, offsets, `anchor_mode != rule_static`).
- **Rule efficiency:** prefer merged/generalized rules; adding rules without measurable precision/coverage gain is treated as regression debt.

## Relationship to versions

- Feature extraction: **`EXTRACTOR_VERSION`** / schema in API meta.
- Evidence gaps: **`rules_version`** in `POST /device/evidence-gaps` responses.

See also [../LIMITS_AND_POSITIONING.md](../LIMITS_AND_POSITIONING.md).
