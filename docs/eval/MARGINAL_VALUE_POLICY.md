# L4 marginal-value policy (draft)

This document is a **template** for deciding when a change to the L4 rule pack is an **unacceptable regression**, using leave-one-out ablation output (`l4_ablation_latest.json`). Fill numeric cutoffs after you profile **your locked corpus**; do not treat this file as a release gate until it is ratified.

## Version binding

Marginal reports apply only to the stated:

- `rules_version` (must match the frozen `batch_meta_*.json` from the same export run),
- `corpus_id` / case list (same `sample_cases.json` or successor),
- engine entrypoint (`analyze_evidence_gaps` with default `enabled_rule_keys`).

If `rules_version` changes, regenerate ablation and re-baseline expectations.

## What the JSON means (recall)

Per case, per `omitted_rule_key`:

- **`lost_gap_ids`** — gaps present with the full pack, missing when that rule is off (the rule’s **positive marginal contribution** on that case).
- **`gained_gap_ids`** — gaps that appear only when that rule is off (unexpected interaction / ordering effects).

## Draft regression criteria (edit after profiling)

Use **both** per-case and cross-batch checks:

1. **Primary (expected separability)**  
   For each rule key `K`, on cases where the baseline includes gap `G` and `G` is attributed to `K` in your rubric, omitting `K` should yield `G ∈ lost_gap_ids` (and typically `gained_gap_ids` empty). Document allowed exceptions (e.g. multi-trigger gaps).

2. **Unexpected gains**  
   Non-empty **`gained_gap_ids`** for an omitted rule may indicate cross-rule coupling. Set a tolerance after baseline, e.g.  
   - *Draft placeholder:* flag if any case has `len(gained_gap_ids) > 0` until you have a corpus-specific allowance.

3. **Silent removal**  
   A release that **removes** a `gap_id` from baseline without a corresponding documented rule change or intentional policy update is a **functional regression** for vetting — treat like a breaking change for that corpus’s labels.

4. **Cross-case summary**  
   Optionally track per-rule aggregates: number of cases where `lost_gap_ids` is non-empty when omitting `K` (rule “activation breadth”). Large drops after a code change warrant review.

## Escalation

- If ablation and snapshots disagree with **`rules_version`** alignment, stop — fix export pipeline before interpreting deltas.
- If human labels contradict ablation (e.g. raters say a citation supports a gap but ablation says another rule owns the gap), record under **disputes** in the locked label file; do not override human ESR with ablation alone.

## Status

- [ ] Ratified by owner / date  
- [ ] Linked from `docs/eval/trust_thresholds.json` → `marginal_ablation`  
- [ ] First gate applied on a named frozen batch (`batch_id`)
