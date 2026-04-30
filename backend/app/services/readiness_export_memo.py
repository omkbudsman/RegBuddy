"""Version A narrative exports for intake ZIP (Markdown templates).

Outputs are triage aids—not regulatory determinations. Copy aligns with docs/LIMITS_AND_POSITIONING.md.
"""

from __future__ import annotations

from typing import Any


_DISCLAIMER = """## Important limits

This memo was produced automatically by RegBuddy (**Version A — Readiness Demo**).

- Outputs are **readiness and triage aids** only—not FDA clearance predictions or exhaustive FDA checklists.
- Ranked **510(k)** rows are **predicate candidates** for your review, **not** FDA's legal predicate unless you establish that independently.
- **Evidence gaps** are rule-based **recommendations** from a versioned rule pack (`rules_version` below)—not everything FDA might request.
- **Human regulatory review** is required before relying on this for filing decisions.

"""


def _md_escape_one_line(s: str, *, max_len: int = 500) -> str:
    t = " ".join((s or "").split())
    if len(t) > max_len:
        t = t[: max_len - 3] + "..."
    return t.replace("|", "\\|")


def render_readiness_memo_md(
    *,
    meta: dict[str, Any],
    match_dump: dict[str, Any],
    gaps_dump: dict[str, Any],
) -> str:
    """Build Markdown memo from export snapshots (dicts from ``model_dump``)."""
    lines: list[str] = []
    lines.append("# RegBuddy — Submission readiness memo (draft)")
    lines.append("")
    lines.append(_DISCLAIMER.strip())
    lines.append("")
    lines.append("## Export snapshot")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|-------|-------|")
    for key in (
        "exported_at",
        "intake_id",
        "tenant_id",
        "extractor_version",
        "rules_version",
        "feature_schema_version",
        "gaps_count",
        "anchor_coverage",
        "total_citations",
        "anchored_citations",
    ):
        if key in meta:
            lines.append(f"| `{key}` | `{meta[key]}` |")
    lines.append("")
    mm = match_dump.get("meta") or {}
    lines.append(f"- **Match extractor:** `{mm.get('extractor_version', '')}`")
    lines.append(f"- **Feature schema:** `{mm.get('feature_schema_version', '')}`")
    af = (gaps_dump.get("meta") or {}).get("anchor_fidelity")
    if isinstance(af, dict):
        lines.append("")
        lines.append("### Citation anchoring (internal)")
        lines.append("")
        lines.append("| anchor_fidelity field | value |")
        lines.append("|-----------------------|-------|")
        for k, v in sorted(af.items(), key=lambda kv: kv[0]):
            lines.append(f"| `{k}` | `{v}` |")

    pcs = match_dump.get("product_code_candidates") or []
    lines.append("")
    lines.append("## Product code candidates (classification triage)")
    lines.append("")
    if not pcs:
        lines.append("_None returned._")
    else:
        for row in pcs[:10]:
            pc = row.get("product_code") or "?"
            name = _md_escape_one_line(str(row.get("device_name") or ""))
            tier = row.get("confidence_tier") or ""
            sc = row.get("score_components") or {}
            final = sc.get("final") if isinstance(sc, dict) else row.get("score")
            lines.append(f"- **`{pc}`** — {name or '_no name_'} — tier: `{tier}` — score: `{final}`")

    k510s = match_dump.get("similar_k510_records") or []
    lines.append("")
    lines.append("## Similar 510(k) rows (predicate candidates—not legal predicates)")
    lines.append("")
    if not k510s:
        lines.append("_None returned._")
    else:
        for row in k510s[:10]:
            kn = row.get("k_number") or "?"
            dn = _md_escape_one_line(str(row.get("device_name") or ""))
            tier = row.get("confidence_tier") or ""
            sc = row.get("score_components") or {}
            final = sc.get("final") if isinstance(sc, dict) else row.get("score")
            lines.append(f"- **`{kn}`** — {dn or '_no name_'} — tier: `{tier}` — score: `{final}`")

    guides = match_dump.get("relevant_guidance") or []
    lines.append("")
    lines.append("## Relevant guidance (retrieval hits)")
    lines.append("")
    if not guides:
        lines.append("_None returned._")
    else:
        for row in guides[:8]:
            gid = row.get("guidance_id") or "?"
            title = _md_escape_one_line(str(row.get("title") or ""))
            lines.append(f"- **`{gid}`** — {title or '_no title_'}")

    gaps = gaps_dump.get("gaps") or []
    lines.append("")
    lines.append("## Evidence gap suggestions (Layer 4 rules)")
    lines.append("")
    if not gaps:
        lines.append("_No gaps triggered on this text._")
    else:
        for g in gaps:
            gid = g.get("gap_id") or "?"
            sev = g.get("severity") or ""
            title = _md_escape_one_line(str(g.get("title") or ""))
            cat = g.get("category") or ""
            lines.append(f"### `{gid}` ({sev}) — {title}")
            lines.append("")
            rat = _md_escape_one_line(str(g.get("rationale") or ""), max_len=1200)
            lines.append(rat if rat else "_No rationale._")
            lines.append("")
            cits = g.get("citations") or []
            if cits:
                lines.append("**Citations (summarized)**")
                for i, c in enumerate(cits[:6], start=1):
                    st = c.get("source_type") or ""
                    sid = c.get("source_id") or ""
                    tit = _md_escape_one_line(str(c.get("title") or ""), max_len=200)
                    mode = c.get("anchor_mode") or ""
                    lines.append(
                        f"{i}. `{st}` `{sid}` — {_md_escape_one_line(tit, max_len=180)} "
                        f"— anchor_mode=`{mode}`"
                    )
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(
        "_Bundle JSON companions in this ZIP: `device_match.json`, `evidence_gaps.json`, `meta.json`._"
    )
    lines.append("")
    return "\n".join(lines)


def render_estar_checklist_static_md() -> str:
    """Static eSTAR-oriented reminders for SaMD / device software 510(k) readiness (non-authoritative).

    FDA updates eSTAR periodically—this list is a **prompt** for RA teams to map artifacts,
    not a guarantee of completeness or alignment with the latest PDF/HTML submission builder.
    """
    return """# eSTAR-oriented readiness checklist (static prompts)

**Not authoritative.** FDA's electronic Submission Template And Resources (eSTAR) defines required prompts.
Use this only as an internal packing aide alongside RegBuddy exports. Update mappings when FDA revises eSTAR.

- [ ] **Device descriptive info** — intended use, indications, device description consistent across labeling draft vs predicate narrative.
- [ ] **Substantial equivalence** — predicate comparison / SE narrative drafted; predicates **chosen by RA**, not software rankings alone.
- [ ] **Software / cybersecurity** — software documentation, architecture-level description, cyber risk/threat thinking where networked (align with current FDA cyber guidance expectations).
- [ ] **Risk management** — ISO 14971-aligned risk file ties to hazards and controls cited in submission.
- [ ] **Verification & validation** — V&V summaries trace to identified risks and essential performance where applicable.
- [ ] **Human factors / usability** — IEC 62366-1 alignment where HF submission elements apply.
- [ ] **Labeling** — IFU / labeling drafts consistent with intended use and validated claims.
- [ ] **Performance / bench / clinical** — whichever evidence types apply to your device and predicate story.
- [ ] **Attachments & completeness** — cross-check that each referenced study, diagram, or trace record is attached or cited.

RegBuddy **does not** file to FDA or certify eSTAR completeness—human sign-off remains mandatory.

See also: `readiness_memo.md` and JSON artifacts in this ZIP.
"""
