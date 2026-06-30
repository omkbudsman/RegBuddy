"""Hybrid retrieval: lexical (pg_trgm) + optional semantic (pgvector)."""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.schemas.v2 import HybridRetrieveRequest, RetrievalHit
from app.services.device_match import blend_text_similarity, match_device
from app.schemas.device_match import DeviceMatchRequest

RETRIEVAL_VERSION = "hybrid-1.0.0"
_EMBED_DIM = 384


def _token_overlap(query: str, candidate: str | None) -> float:
    if not candidate:
        return 0.0
    q_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", query.lower()) if len(t) > 2}
    c_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", candidate.lower()) if len(t) > 2}
    if not q_tokens:
        return 0.0
    return len(q_tokens & c_tokens) / len(q_tokens)


def _hash_embed(query: str, dim: int = _EMBED_DIM) -> list[float]:
    """Deterministic pseudo-embedding for environments without sentence-transformers."""
    vec = [0.0] * dim
    tokens = re.findall(r"[A-Za-z0-9]+", query.lower())
    for tok in tokens:
        h = int(hashlib.sha256(tok.encode()).hexdigest(), 16)
        idx = h % dim
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed_text(query: str, settings: Settings | None = None) -> list[float]:
    _ = settings
    return _hash_embed(query)


def _semantic_hits(db: Session, query: str, *, top_k: int) -> list[dict[str, Any]]:
    try:
        emb = embed_text(query)
        emb_literal = "[" + ",".join(f"{v:.8f}" for v in emb) + "]"
        rows = db.execute(
            text(
                """
                SELECT entity_type, entity_id, chunk_id,
                       1 - (embedding <=> CAST(:emb AS vector)) AS semantic_score
                FROM embedding_chunks
                ORDER BY embedding <=> CAST(:emb AS vector)
                LIMIT :limit
                """
            ),
            {"emb": emb_literal, "limit": top_k},
        ).mappings().all()
        return [dict(r) for r in rows]
    except Exception:
        return []


def _lexical_guidance(db: Session, query: str, *, top_k: int) -> list[dict[str, Any]]:
    rows = db.execute(
        text(
            """
            SELECT guidance_id AS source_id, title,
                   similarity(title, :q) AS trgm
            FROM guidance_documents
            WHERE title IS NOT NULL
            ORDER BY trgm DESC
            LIMIT :limit
            """
        ),
        {"q": query, "limit": top_k},
    ).mappings().all()
    out = []
    for r in rows:
        trgm = float(r["trgm"] or 0)
        kw = _token_overlap(query, r["title"])
        out.append(
            {
                "source_type": "guidance",
                "source_id": r["source_id"],
                "snippet": r["title"],
                "lexical_score": blend_text_similarity(trgm, kw),
                "semantic_score": 0.0,
            }
        )
    return out


def hybrid_retrieve(db: Session, body: HybridRetrieveRequest, settings: Settings | None = None) -> list[RetrievalHit]:
    settings = settings or get_settings()
    w_lex = 0.55
    w_sem = 0.25 if body.corpus in ("guidance", "all") else 0.0
    w_rest = 1.0 - w_lex - w_sem

    hits: list[RetrievalHit] = []
    if body.corpus in ("guidance", "all"):
        sem_map = {f"{r['entity_type']}:{r['entity_id']}": float(r["semantic_score"]) for r in _semantic_hits(db, body.query_text, top_k=body.top_k)}
        for row in _lexical_guidance(db, body.query_text, top_k=body.top_k):
            key = f"guidance:{row['source_id']}"
            sem = sem_map.get(key, 0.0)
            final = w_lex * row["lexical_score"] + w_sem * sem
            hits.append(
                RetrievalHit(
                    source_type="guidance",
                    source_id=row["source_id"],
                    snippet=row["snippet"],
                    lexical_score=row["lexical_score"],
                    semantic_score=sem,
                    final_score=round(final, 4),
                )
            )

    if body.corpus in ("k510", "product_code", "all"):
        match = match_device(
            db,
            DeviceMatchRequest(
                intended_use=body.query_text,
                device_description=body.query_text,
                top_k=body.top_k,
            ),
            settings=settings,
        )
        for pc in match.relevant_product_codes:
            text_score = pc.score_components.text_composite if pc.score_components else pc.score
            hits.append(
                RetrievalHit(
                    source_type="product_code",
                    source_id=pc.product_code,
                    snippet=pc.device_name,
                    lexical_score=text_score,
                    final_score=round(w_rest * pc.score + w_lex * text_score, 4),
                )
            )
        for k in match.relevant_k510s:
            text_score = k.score_components.text_composite if k.score_components else k.score
            hits.append(
                RetrievalHit(
                    source_type="k510",
                    source_id=k.k_number,
                    snippet=k.device_name,
                    lexical_score=text_score,
                    final_score=round(w_rest * k.score + w_lex * text_score, 4),
                )
            )

    hits.sort(key=lambda h: h.final_score, reverse=True)
    return hits[: body.top_k]
