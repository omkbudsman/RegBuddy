"""Heuristic device matching using pg_trgm, keyword overlap, and Layer 2 feature overlap."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Literal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.schemas.device_match import (
    DeviceMatchRequest,
    DeviceMatchResponse,
    FeatureOverlapDetail,
    MatchMeta,
    MatchScoreComponents,
    QueryFeaturesSummary,
    ScoredGuidance,
    ScoredK510,
    ScoredProductCode,
)
from app.schemas.regulatory_features import (
    FEATURE_SCHEMA_VERSION,
    EntityType,
    FeaturePayload,
)
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.predicate_assessment import (
    k510_predicate_candidate_assessment,
    product_code_classification_candidate_assessment,
)
from app.services.feature_overlap import (
    boolean_signal_keys,
    overlap_score_detail,
    standard_canonicals,
)
from app.services.regulatory_feature_service import get_latest_features

# Text leg: blend pg_trgm similarity with token overlap (not env-tunable; keep stable defaults).
_TEXT_TRGM_WEIGHT = 0.55
_TEXT_KEYWORD_WEIGHT = 0.45

# Deterministic confidence buckets for eval (not regulatory truth).
_TIER_HIGH_FINAL = 0.55
_TIER_HIGH_MIN_SUPPORT = 0.22
_TIER_MEDIUM_FINAL = 0.32
_TIER_MEDIUM_MIN_SUPPORT = 0.12
_CANDIDATE_QUERY_LIMIT = 15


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


def _matched_terms(query: str, candidate: str | None, *, limit: int = 12) -> list[str]:
    if not candidate:
        return []
    q_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", query.lower()) if len(t) > 2}
    c_tokens = {t for t in re.findall(r"[A-Za-z0-9]+", candidate.lower()) if len(t) > 2}
    return sorted(list(q_tokens & c_tokens))[:limit]


def _penalty_reasons(
    *,
    trigram: float,
    keyword_overlap: float,
    has_stored_features: bool,
    has_pc_boost: bool = False,
    include_no_stored: bool = True,
) -> list[str]:
    penalties: list[str] = []
    if keyword_overlap < 0.08:
        penalties.append("low_keyword_overlap")
    if trigram < 0.08:
        penalties.append("low_trigram_similarity")
    if include_no_stored and not has_stored_features:
        penalties.append("no_stored_features")
    if not has_pc_boost:
        penalties.append("no_feature_product_code_boost")
    return penalties


def blend_text_similarity(trgm: float, keyword_overlap: float) -> float:
    """Combine trigram similarity and normalized token overlap into [0, 1]."""
    return round(
        min(
            1.0,
            _TEXT_TRGM_WEIGHT * trgm + _TEXT_KEYWORD_WEIGHT * keyword_overlap,
        ),
        4,
    )


def _min_support(final: float, trgm: float, feature_overlap: float | None) -> float:
    if feature_overlap is None:
        return min(final, trgm)
    return min(final, trgm, feature_overlap)


def confidence_tier(
    final: float,
    trgm: float,
    feature_overlap: float | None,
) -> Literal["high", "medium", "low"] | None:
    """Coarse tier from final score and weakest leg; None when no signal."""
    if final <= 0.0:
        return None
    support = _min_support(final, trgm, feature_overlap)
    if final >= _TIER_HIGH_FINAL and support >= _TIER_HIGH_MIN_SUPPORT:
        return "high"
    if final >= _TIER_MEDIUM_FINAL or support >= _TIER_MEDIUM_MIN_SUPPORT:
        return "medium"
    return "low"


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


def _query_feature_fingerprint(payload: FeaturePayload) -> str:
    obj = {
        "likely_pc": [c.product_code for c in payload.likely_product_codes[:15]],
        "standards": standard_canonicals(payload)[:20],
        "boolean": boolean_signal_keys(payload),
        "sw_types": sorted(payload.software_function_types),
    }
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()[:16]


def _query_features_summary(payload: FeaturePayload) -> QueryFeaturesSummary:
    return QueryFeaturesSummary(
        likely_product_codes=payload.likely_product_codes[:10],
        standards=standard_canonicals(payload)[:15],
        boolean_signals=boolean_signal_keys(payload),
        software_function_types=list(payload.software_function_types),
    )


def _rationale_product_code(trgm: float, ov: float, boost: float, final: float) -> str:
    parts = [f"trgm={trgm:.3f}", f"keyword_overlap={ov:.3f}"]
    if boost > 0.0:
        parts.append(f"feature_pc_boost={boost:.3f}")
    parts.append(f"final={final:.3f}")
    return ", ".join(parts)


def _rationale_k510_or_guidance(
    trgm: float,
    ov: float,
    base: float,
    *,
    feature_overlap: float | None,
    matched: list[str] | None,
    missing: list[str] | None,
    final: float,
) -> str:
    parts = [f"trgm={trgm:.3f}", f"keyword_overlap={ov:.3f}", f"text_composite={base:.3f}"]
    if feature_overlap is not None:
        parts.append(f"feature_overlap={feature_overlap:.3f}")
        if matched is not None:
            parts.append(f"matched={matched[:8]}")
        if missing is not None:
            parts.append(f"missing={missing[:8]}")
    else:
        parts.append("(no stored features)")
    parts.append(f"final={final:.3f}")
    return "; ".join(parts)


def _meta(settings: Settings, fingerprint: str | None) -> MatchMeta:
    return MatchMeta(
        extractor_version=settings.extractor_version,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        query_feature_fingerprint=fingerprint,
    )


def _feature_blended_components(
    *,
    db: Session,
    entity_type: EntityType,
    entity_id: str,
    query: str,
    candidate_text: str | None,
    trigram: float,
    base_text_score: float,
    query_payload: FeaturePayload,
    feature_blend: float,
    extractor_version: str,
) -> tuple[
    float,
    str,
    MatchScoreComponents,
    FeatureOverlapDetail | None,
    Literal["high", "medium", "low"] | None,
    list[str],
    bool,
]:
    """Return normalized scoring/explainability fields for k510/guidance rows."""
    ov = _token_overlap(query, candidate_text or "")
    stored = _load_pair_features(
        db, entity_type, entity_id, extractor_version=extractor_version
    )
    if stored is not None:
        fo, matched, missing, std_ix = overlap_score_detail(query_payload, stored)
        final = round((1.0 - feature_blend) * base_text_score + feature_blend * fo, 4)
        fo_detail: FeatureOverlapDetail | None = FeatureOverlapDetail(
            matched_keys=matched,
            missing_keys=missing,
            standards_intersection=std_ix,
        )
        rationale = _rationale_k510_or_guidance(
            trigram,
            ov,
            base_text_score,
            feature_overlap=fo,
            matched=matched,
            missing=missing,
            final=final,
        )
        tier = confidence_tier(final, trigram, fo)
        components = MatchScoreComponents(
            trgm=trigram,
            keyword_overlap=ov,
            text_composite=base_text_score,
            feature_overlap=fo,
            feature_blend_weight=feature_blend,
            product_code_boost=None,
            final=final,
        )
        penalties = _penalty_reasons(
            trigram=trigram,
            keyword_overlap=ov,
            has_stored_features=True,
            has_pc_boost=True,
        )
        return final, rationale, components, fo_detail, tier, penalties, True

    final = base_text_score
    rationale = _rationale_k510_or_guidance(
        trigram,
        ov,
        base_text_score,
        feature_overlap=None,
        matched=None,
        missing=None,
        final=final,
    )
    tier = confidence_tier(final, trigram, None)
    components = MatchScoreComponents(
        trgm=trigram,
        keyword_overlap=ov,
        text_composite=base_text_score,
        feature_overlap=None,
        feature_blend_weight=None,
        product_code_boost=None,
        final=final,
    )
    penalties = _penalty_reasons(
        trigram=trigram,
        keyword_overlap=ov,
        has_stored_features=False,
        has_pc_boost=True,
    )
    return final, rationale, components, None, tier, penalties, False


def match_device(db: Session, body: DeviceMatchRequest) -> DeviceMatchResponse:
    """Return ranked product codes, 510(k) rows, and guidance using similarity + keyword + features."""
    settings = get_settings()
    feature_blend = settings.device_match_feature_blend
    pc_boost_default = settings.device_match_pc_boost

    q = _combine_query(body)
    top_k = body.top_k

    if not q:
        return DeviceMatchResponse(
            product_code_candidates=[],
            similar_k510_records=[],
            relevant_guidance=[],
            meta=_meta(settings, None),
            query_features=None,
        )

    query_payload, _ = extract_from_text(q, db=db, include_product_codes=True)
    likely_pc = {c.product_code for c in query_payload.likely_product_codes[:15]}
    extractor_version = settings.extractor_version
    fingerprint = _query_feature_fingerprint(query_payload)
    query_features = _query_features_summary(query_payload) if body.include_query_features else None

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
        LIMIT :limit
        """
    )
    for row in db.execute(pc_sql, {"q": q, "limit": _CANDIDATE_QUERY_LIMIT}).mappings():
        dn = row["device_name"]
        gn = row["generic_name"]
        sim = float(row["sim"] or 0.0)
        ov = max(_token_overlap(q, dn or ""), _token_overlap(q, gn or ""))
        base = blend_text_similarity(sim, ov)
        pc = row["product_code"]
        boost = pc_boost_default if pc in likely_pc else 0.0
        final = round(min(1.0, base + boost), 4)
        tier = confidence_tier(final, sim, None)
        matched_terms = _matched_terms(q, f"{dn or ''} {gn or ''}")
        penalties = _penalty_reasons(
            trigram=sim,
            keyword_overlap=ov,
            has_stored_features=False,
            has_pc_boost=boost > 0.0,
            include_no_stored=False,
        )
        pc_components = MatchScoreComponents(
            trgm=sim,
            keyword_overlap=ov,
            text_composite=base,
            feature_overlap=None,
            feature_blend_weight=None,
            product_code_boost=boost if boost > 0.0 else None,
            final=final,
        )
        product_codes.append(
            ScoredProductCode(
                product_code=pc,
                score=final,
                device_name=dn,
                generic_name=gn,
                rationale=_rationale_product_code(sim, ov, boost, final),
                score_components=pc_components,
                feature_overlap=None,
                has_stored_features=False,
                confidence_tier=tier,
                matched_terms=matched_terms,
                penalty_reasons=penalties,
                candidate_basis="classification_text_similarity",
                classification_candidate_assessment=product_code_classification_candidate_assessment(
                    product_code=pc,
                    device_name=dn,
                    tier=tier,
                    components=pc_components,
                ),
            )
        )

    k_sql = text(
        """
        SELECT k_number, device_name, product_code,
               similarity(COALESCE(device_name, ''), :q) AS sim
        FROM k510_records
        WHERE device_name IS NOT NULL AND device_name <> ''
        ORDER BY sim DESC
        LIMIT :limit
        """
    )
    for row in db.execute(k_sql, {"q": q, "limit": _CANDIDATE_QUERY_LIMIT}).mappings():
        dn = row["device_name"]
        sim = float(row["sim"] or 0.0)
        base = blend_text_similarity(sim, _token_overlap(q, dn or ""))
        kn = row["k_number"]
        final, rationale, components, fo_detail, tier, penalties, has_stored_features = (
            _feature_blended_components(
                db=db,
                entity_type=EntityType.k510,
                entity_id=kn,
                query=q,
                candidate_text=dn,
                trigram=sim,
                base_text_score=base,
                query_payload=query_payload,
                feature_blend=feature_blend,
                extractor_version=extractor_version,
            )
        )

        k510_rows.append(
            ScoredK510(
                k_number=kn,
                score=final,
                device_name=dn,
                product_code=row["product_code"],
                rationale=rationale,
                score_components=components,
                feature_overlap=fo_detail,
                has_stored_features=has_stored_features,
                confidence_tier=tier,
                matched_terms=_matched_terms(q, dn),
                penalty_reasons=penalties,
                candidate_basis="k510_device_name_similarity",
                predicate_candidate_assessment=k510_predicate_candidate_assessment(
                    k_number=kn,
                    device_name=dn,
                    tier=tier,
                    components=components,
                    has_stored_features=has_stored_features,
                    fo_detail=fo_detail,
                ),
            )
        )

    g_sql = text(
        """
        SELECT guidance_id, title,
               similarity(COALESCE(title, ''), :q) AS sim
        FROM guidance_documents
        WHERE title IS NOT NULL AND title <> ''
        ORDER BY sim DESC
        LIMIT :limit
        """
    )
    for row in db.execute(g_sql, {"q": q, "limit": _CANDIDATE_QUERY_LIMIT}).mappings():
        title = row["title"]
        sim = float(row["sim"] or 0.0)
        base = blend_text_similarity(sim, _token_overlap(q, title or ""))
        gid = row["guidance_id"]
        final, rationale, components, fo_detail, tier, penalties, has_stored_features = (
            _feature_blended_components(
                db=db,
                entity_type=EntityType.guidance,
                entity_id=gid,
                query=q,
                candidate_text=title,
                trigram=sim,
                base_text_score=base,
                query_payload=query_payload,
                feature_blend=feature_blend,
                extractor_version=extractor_version,
            )
        )

        guidance_rows.append(
            ScoredGuidance(
                guidance_id=gid,
                score=final,
                title=title,
                rationale=rationale,
                score_components=components,
                feature_overlap=fo_detail,
                has_stored_features=has_stored_features,
                confidence_tier=tier,
                matched_terms=_matched_terms(q, title),
                penalty_reasons=penalties,
                candidate_basis="guidance_title_similarity",
            )
        )

    product_codes.sort(key=lambda x: (-x.score, x.product_code))
    k510_rows.sort(key=lambda x: (-x.score, x.k_number))
    guidance_rows.sort(key=lambda x: (-x.score, x.guidance_id))

    return DeviceMatchResponse(
        product_code_candidates=product_codes[:top_k],
        similar_k510_records=k510_rows[:top_k],
        relevant_guidance=guidance_rows[:top_k],
        meta=_meta(settings, fingerprint),
        query_features=query_features,
    )
