"""Heuristic device matching using pg_trgm and keyword overlap."""

from __future__ import annotations

import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.device_match import (
    DeviceMatchRequest,
    DeviceMatchResponse,
    ScoredGuidance,
    ScoredK510,
    ScoredProductCode,
)


def _combine_query(body: DeviceMatchRequest) -> str:
    return f"{body.intended_use}\n{body.device_description}".strip()


def _token_overlap(query: str, candidate: str | None) -> float:
    if not candidate:
        return 0.0
    q_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", query.lower()) if len(t) > 2}
    c_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", candidate.lower()) if len(t) > 2}
    if not q_tokens:
        return 0.0
    return len(q_tokens & c_tokens) / len(q_tokens)


def _blend(trgm: float, overlap: float) -> float:
    return round(min(1.0, 0.55 * trgm + 0.45 * overlap), 4)


def match_device(db: Session, body: DeviceMatchRequest) -> DeviceMatchResponse:
    """Return ranked product codes, 510(k) rows, and guidance using similarity + keyword overlap."""
    q = _combine_query(body)
    if not q:
        return DeviceMatchResponse(
            product_code_candidates=[],
            similar_k510_records=[],
            relevant_guidance=[],
        )

    product_codes: list[ScoredProductCode] = []
    k510_rows: list[ScoredK510] = []
    guidance_rows: list[ScoredGuidance] = []

    pc_sql = text(
        """
        SELECT product_code,
               device_name,
               generic_name,
               GREATEST(
                 similarity(COALESCE(device_name, ''), :q),
                 similarity(COALESCE(generic_name, ''), :q),
                 similarity(
                   COALESCE(device_name, '') || ' ' || COALESCE(generic_name, ''),
                   :q
                 )
               ) AS sim
        FROM product_classifications
        WHERE COALESCE(device_name, '') || COALESCE(generic_name, '') <> ''
        ORDER BY sim DESC
        LIMIT 15
        """
    )
    for row in db.execute(pc_sql, {"q": q}).mappings():
        dn = row["device_name"]
        gn = row["generic_name"]
        sim = float(row["sim"] or 0.0)
        ov = max(_token_overlap(q, dn or ""), _token_overlap(q, gn or ""))
        product_codes.append(
            ScoredProductCode(
                product_code=row["product_code"],
                score=_blend(sim, ov),
                device_name=dn,
                generic_name=gn,
                rationale=f"trgm={sim:.3f}, keyword_overlap={ov:.3f}",
            )
        )

    k_sql = text(
        """
        SELECT k_number, device_name, product_code,
               similarity(COALESCE(device_name, ''), :q) AS sim
        FROM k510_records
        WHERE device_name IS NOT NULL AND device_name <> ''
        ORDER BY sim DESC
        LIMIT 15
        """
    )
    for row in db.execute(k_sql, {"q": q}).mappings():
        dn = row["device_name"]
        sim = float(row["sim"] or 0.0)
        ov = _token_overlap(q, dn or "")
        k510_rows.append(
            ScoredK510(
                k_number=row["k_number"],
                score=_blend(sim, ov),
                device_name=dn,
                product_code=row["product_code"],
                rationale=f"trgm={sim:.3f}, keyword_overlap={ov:.3f}",
            )
        )

    g_sql = text(
        """
        SELECT guidance_id, title,
               similarity(COALESCE(title, ''), :q) AS sim
        FROM guidance_documents
        WHERE title IS NOT NULL AND title <> ''
        ORDER BY sim DESC
        LIMIT 15
        """
    )
    for row in db.execute(g_sql, {"q": q}).mappings():
        title = row["title"]
        sim = float(row["sim"] or 0.0)
        ov = _token_overlap(q, title or "")
        guidance_rows.append(
            ScoredGuidance(
                guidance_id=row["guidance_id"],
                score=_blend(sim, ov),
                title=title,
                rationale=f"trgm={sim:.3f}, keyword_overlap={ov:.3f}",
            )
        )

    product_codes.sort(key=lambda x: x.score, reverse=True)
    k510_rows.sort(key=lambda x: x.score, reverse=True)
    guidance_rows.sort(key=lambda x: x.score, reverse=True)

    return DeviceMatchResponse(
        product_code_candidates=product_codes[:10],
        similar_k510_records=k510_rows[:10],
        relevant_guidance=guidance_rows[:10],
    )
