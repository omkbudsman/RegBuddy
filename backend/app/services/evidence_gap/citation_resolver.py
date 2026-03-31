"""Deterministic citation anchoring for L4 evidence gaps."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.schemas.evidence_gap import GapCitation
from app.services.chunking import find_best_chunk_anchor


def static_citation(rule_id: str, title: str, snippet: str) -> GapCitation:
    return GapCitation(
        source_type="static",
        source_id=None,
        title=title,
        snippet=snippet,
        rule_id=rule_id,
        anchor_mode="rule_static",
        anchor_confidence=0.2,
    )


def anchored_citation_for_entity(
    db: Session,
    *,
    rule_id: str,
    source_type: str,
    source_id: str,
    entity_type: str,
    entity_id: str,
    title: str | None,
    phrases: list[str],
    fallback_snippet: str | None = None,
) -> GapCitation | None:
    """
    Resolve a chunk anchor for an entity.
    Returns None when entity has no chunks.
    """
    chunk = find_best_chunk_anchor(
        db,
        entity_type=entity_type,
        entity_id=entity_id,
        phrases=phrases,
    )
    if chunk is None:
        return None

    lower = chunk.text.lower()
    mode = "section_match"
    conf = 0.6
    snippet = fallback_snippet or chunk.text[:500]
    for p in phrases:
        s = (p or "").strip()
        if not s:
            continue
        idx = lower.find(s.lower())
        if idx >= 0:
            mode = "exact_phrase"
            conf = 0.95
            end = min(len(chunk.text), idx + max(len(s), 180))
            snippet = chunk.text[idx:end]
            break

    return GapCitation(
        source_type=source_type,
        source_id=source_id,
        title=title,
        snippet=snippet[:1000] if snippet else None,
        rule_id=rule_id,
        source_document_id=chunk.source_document_id,
        chunk_id=chunk.chunk_id,
        start_char=chunk.start_char,
        end_char=chunk.end_char,
        anchor_text=chunk.text[:500],
        anchor_confidence=conf,
        anchor_mode=mode,
    )
