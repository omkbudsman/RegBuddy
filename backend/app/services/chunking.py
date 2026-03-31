"""Deterministic text chunking + persistence for citation anchoring."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.text_chunk import TextChunk

_PARA_SPLIT = re.compile(r"\n\s*\n+")


@dataclass
class ChunkSpec:
    section_name: str | None
    text: str
    start_char: int
    end_char: int
    chunk_index: int
    sha256: str


def _normalize_text(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def chunk_text(
    text: str,
    *,
    section_name: str | None = None,
    max_chars: int = 1200,
    start_index: int = 0,
    global_offset: int = 0,
) -> tuple[list[ChunkSpec], int]:
    """
    Deterministically chunk text by paragraph boundaries.

    Returns `(chunks, next_chunk_index)`.
    """
    normalized = _normalize_text(text).strip()
    if not normalized:
        return [], start_index

    paras = [p.strip() for p in _PARA_SPLIT.split(normalized) if p.strip()]
    chunks: list[ChunkSpec] = []
    ci = start_index
    cursor = global_offset
    for para in paras:
        if len(para) <= max_chars:
            parts = [para]
        else:
            # Hard-wrap long paragraphs deterministically.
            parts = [para[i : i + max_chars] for i in range(0, len(para), max_chars)]
        for part in parts:
            start = cursor
            end = start + len(part)
            chunks.append(
                ChunkSpec(
                    section_name=section_name,
                    text=part,
                    start_char=start,
                    end_char=end,
                    chunk_index=ci,
                    sha256=hashlib.sha256(part.encode("utf-8")).hexdigest(),
                )
            )
            ci += 1
            cursor = end + 2  # represent paragraph separator
    return chunks, ci


def build_chunks_for_sections(
    sections: list[tuple[str | None, str]],
    *,
    max_chars: int = 1200,
) -> list[ChunkSpec]:
    """Build ordered chunks across named sections preserving deterministic offsets."""
    all_chunks: list[ChunkSpec] = []
    chunk_index = 0
    global_offset = 0
    for sec_name, sec_text in sections:
        if not sec_text or not sec_text.strip():
            continue
        chunks, next_idx = chunk_text(
            sec_text,
            section_name=sec_name,
            max_chars=max_chars,
            start_index=chunk_index,
            global_offset=global_offset,
        )
        all_chunks.extend(chunks)
        chunk_index = next_idx
        if chunks:
            global_offset = chunks[-1].end_char + 2
    return all_chunks


def replace_entity_chunks(
    db: Session,
    *,
    entity_type: str,
    entity_id: str,
    source_document_id: int | None,
    chunks: list[ChunkSpec],
) -> None:
    """Delete existing chunks for an entity and insert deterministic replacements."""
    db.execute(
        delete(TextChunk).where(
            TextChunk.entity_type == entity_type,
            TextChunk.entity_id == entity_id,
        )
    )
    for c in chunks:
        db.add(
            TextChunk(
                chunk_id=str(uuid.uuid4()),
                source_document_id=source_document_id,
                entity_type=entity_type,
                entity_id=entity_id,
                section_name=c.section_name,
                chunk_index=c.chunk_index,
                start_char=c.start_char,
                end_char=c.end_char,
                text=c.text,
                sha256=c.sha256,
            )
        )


def find_best_chunk_anchor(
    db: Session,
    *,
    entity_type: str,
    entity_id: str,
    phrases: list[str],
) -> TextChunk | None:
    """
    Return the best matching chunk:
    1) exact phrase hit (first phrase order)
    2) fallback first chunk for the entity.
    """
    rows = db.execute(
        select(TextChunk)
        .where(
            TextChunk.entity_type == entity_type,
            TextChunk.entity_id == entity_id,
        )
        .order_by(TextChunk.chunk_index)
    ).scalars().all()
    if not rows:
        return None
    for phrase in phrases:
        p = (phrase or "").strip().lower()
        if not p:
            continue
        for r in rows:
            if p in r.text.lower():
                return r
    return rows[0]
