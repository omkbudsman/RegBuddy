#!/usr/bin/env python3
"""Embed text_chunks into embedding_chunks for hybrid retrieval."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.text_chunk import TextChunk
from app.services.retrieval.hybrid import embed_text

EMBEDDER_VERSION = "hash-v1"


def embed_chunks(db: Session, *, limit: int | None = None) -> int:
    q = select(TextChunk).order_by(TextChunk.id)
    if limit:
        q = q.limit(limit)
    chunks = db.execute(q).scalars().all()
    count = 0
    for ch in chunks:
        emb = embed_text(ch.text[:8000])
        emb_literal = "[" + ",".join(f"{v:.8f}" for v in emb) + "]"
        db.execute(
            text("DELETE FROM embedding_chunks WHERE chunk_id = :chunk_id"),
            {"chunk_id": ch.chunk_id},
        )
        db.execute(
            text(
                """
                INSERT INTO embedding_chunks (entity_type, entity_id, chunk_id, embedding, embedder_version)
                VALUES (:entity_type, :entity_id, :chunk_id, CAST(:emb AS vector), :version)
                ON CONFLICT DO NOTHING
                """
            ),
            {
                "entity_type": ch.entity_type,
                "entity_id": ch.entity_id,
                "chunk_id": ch.chunk_id,
                "emb": emb_literal,
                "version": EMBEDDER_VERSION,
            },
        )
        count += 1
    db.commit()
    return count


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=None)
    args = p.parse_args()
    db = SessionLocal()
    try:
        n = embed_chunks(db, limit=args.limit)
        print(f"embedded {n} chunks")
    finally:
        db.close()


if __name__ == "__main__":
    main()
