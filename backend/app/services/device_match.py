"""Heuristic device matching using pg_trgm, keyword overlap, and Layer 2 feature overlap."""

from __future__ import annotations

import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.device_match import (
    DeviceMatchRequest,
    DeviceMatchResponse,
    ScoredGuidance,
    ScoredK510,
    ScoredProductCode,
)
from app.schemas.regulatory_features import EntityType, FeaturePayload
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.feature_overlap import overlap_score
from app.services.regulatory_feature_service import get_latest_features

# Weight for combining text similarity with structured feature overlap when DB features exist.
_FEATURE_BLEND = 0.35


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


def _load_pair_features(
    db: Session,
    entity_type: EntityType,
    entity_id: str,
    *,
    extractor_version: str,
) -> FeaturePayload | None:
    payload, _ = get_latest_features(
        db,
        entity_type=entity_type,
        entity_id=entity_id,
        extractor_version=extractor_version,
    )
    return payload


def match_device(db: Session, body: DeviceMatchRequest) -> DeviceMatchResponse:
    """Return ranked product codes, 510(k) rows, and guidance using similarity + keyword + features."""
    q = _combine_query(body)
    if not q:
        return DeviceMatchResponse(
            product_code_candidates=[],
            similar_k510_records=[],
            relevant_guidance=[],
        )

    query_payload, _ = extract_from_text(q, db=db, include_product_codes=True)
    likely_pc = {c.product_code for c in query_payload.likely_product_codes[:15]}
    extractor_version = get_settings().extractor_version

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
        base = _blend(sim, ov)
        pc = row["product_code"]
        boost = 0.08 if pc in likely_pc else 0.0
        final = round(min(1.0, base + boost), 4)
        rationale = f"trgm={sim:.3f}, keyword_overlap={ov:.3f}"
        if boost:
            rationale += f", feature_pc_boost={boost:.3f}"
        product_codes.append(
            ScoredProductCode(
                product_code=pc,
                score=final,
                device_name=dn,
                generic_name=gn,
                rationale=rationale,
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
        base = _blend(sim, ov)
        kn = row["k_number"]
        stored = _load_pair_features(
            db, EntityType.k510, kn, extractor_version=extractor_version
        )
        if stored is not None:
            fo, matched, missing = overlap_score(query_payload, stored)
            final = round(
                (1.0 - _FEATURE_BLEND) * base + _FEATURE_BLEND * fo,
                4,
            )
            rationale = (
                f"trgm={sim:.3f}, keyword_overlap={ov:.3f}; "
                f"feature_overlap={fo:.3f}, matched={matched[:8]}, missing={missing[:8]}"
            )
        else:
            final = base
            rationale = f"trgm={sim:.3f}, keyword_overlap={ov:.3f} (no stored features)"

        k510_rows.append(
            ScoredK510(
                k_number=kn,
                score=final,
                device_name=dn,
                product_code=row["product_code"],
                rationale=rationale,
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
        base = _blend(sim, ov)
        gid = row["guidance_id"]
        stored = _load_pair_features(
            db, EntityType.guidance, gid, extractor_version=extractor_version
        )
        if stored is not None:
            fo, matched, missing = overlap_score(query_payload, stored)
            final = round(
                (1.0 - _FEATURE_BLEND) * base + _FEATURE_BLEND * fo,
                4,
            )
            rationale = (
                f"trgm={sim:.3f}, keyword_overlap={ov:.3f}; "
                f"feature_overlap={fo:.3f}, matched={matched[:8]}, missing={missing[:8]}"
            )
        else:
            final = base
            rationale = f"trgm={sim:.3f}, keyword_overlap={ov:.3f} (no stored features)"

        guidance_rows.append(
            ScoredGuidance(
                guidance_id=gid,
                score=final,
                title=title,
                rationale=rationale,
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
