# Layer 4: evidence-gap engine (design)

## Role

L4 is a **deterministic rule pack** (grounding / rule-maker): it turns **Layer 2** structured features and optional **Layer 3** retrieval context into **evidence-gap suggestions** with **stable `gap_id` values**, a **`rules_version`**, and **citations**. It does **not** predict FDA approval.

In the broader **product vision** ([`PRODUCT_ROADMAP.md`](PRODUCT_ROADMAP.md) — **Version A / B**), L4 is the core engine behind **Evidence Planning / Gap analysis** for Version A demos and Version B workflows: outputs stay **schema-shaped and citation-backed** so readiness memos and (later) traceability graphs can reference rule ids and anchors—not loose prose.

## L4 + L3 coupling (decision)

**The server always runs an internal L3 pass** (`match_device` with configurable `match_top_k`) when handling `POST /device/evidence-gaps`.

- **Pros:** Stable, idempotent API; clients do not need to call `/device-match` first; rules can use top guidance / 510(k) ids without a second round trip.
- **Cons:** Extra database work per L4 request. Mitigation: keep `match_top_k` small (default 5); add caching later if needed.

Clients may still call `/device-match` separately for UI; L4 does not require passing prior L3 JSON in the body.

## Inputs

- Combined text from `intended_use` + `device_description`, optionally appended with **intake** `combined_text` when both `tenant_id` and `intake_id` are set.
- `extract_from_text` produces the query `FeaturePayload`.
- Internal L3 produces `DeviceMatchResponse` for rule context (e.g. attaching a guidance citation when network exposure is detected).

## Outputs

See OpenAPI models `EvidenceGap`, `GapCitation`, `EvidenceGapsResponse`. Each gap includes `citations` with `source_type` in `guidance | static | feature_evidence`.

Anchor-capable citations include:

- `chunk_id`
- `start_char`, `end_char`
- `anchor_mode` (`exact_phrase` | `section_match` | `rule_static`)
- `anchor_confidence`

## MVP citation honesty

v1 prefers anchored citations when chunked text exists (guidance / intake / summary entities). If no suitable chunk is available, fallback is explicit (`anchor_mode=rule_static`) with lower confidence.

## Rule versioning

Bump **`RULES_VERSION`** in `app/services/evidence_gap/rules.py` when rule logic or outputs change materially. Pair with tests per rule.

## Anchor fidelity (automated)

`POST /device/evidence-gaps` includes `meta.anchor_fidelity`: citation counts and ratios for **internal** grounding checks (`anchor_coverage`, `non_static_anchor_ratio`, `gap_non_static_anchor_rate`). Human rubric metrics (ESR, P@k, FAR) are documented under [`docs/eval/README.md`](eval/README.md).

## Related code

- Engine: `app/services/evidence_gap/engine.py`
- Rules: `app/services/evidence_gap/rules.py`
- Anchor metrics: `app/services/evidence_gap/anchor_metrics.py`
- API: `POST /device/evidence-gaps`
