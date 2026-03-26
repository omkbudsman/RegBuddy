"""Orchestrate deterministic extractors over one or more text blobs."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.k510_summary_section import K510SummarySection
from app.schemas.regulatory_features import EvidenceItem, FeaturePayload
from app.services.feature_extractors.ai_ml import extract_ai_ml
from app.services.feature_extractors.cyber_testing_hf import (
    extract_cybersecurity,
    extract_human_factors,
    extract_testing,
)
from app.services.feature_extractors.network_cloud import extract_network_cloud
from app.services.feature_extractors.product_code_candidates import rank_product_codes
from app.services.feature_extractors.standards import extract_standards


def _merge_evidence(*lists: list[EvidenceItem]) -> list[EvidenceItem]:
    out: list[EvidenceItem] = []
    for lst in lists:
        out.extend(lst)
    return out


def extract_from_text(
    combined_text: str,
    *,
    db: Session | None = None,
    include_product_codes: bool = True,
    section_sources: dict[str, str] | None = None,
) -> tuple[FeaturePayload, list[EvidenceItem]]:
    """
    Run all extractors on *combined_text*.

    *section_sources* maps logical names to text for finer-grained evidence sources.
    """
    text = combined_text or ""
    src = "combined"
    all_evidence: list[EvidenceItem] = []

    # Intended use summary: first ~500 chars of intended_use-like content if passed in sections
    intended_summary: str | None = None
    if section_sources:
        iu = section_sources.get("intended_use_text")
        if iu:
            intended_summary = iu.strip()[:800] or None

    std_m, ev_s = extract_standards(text, source=src)
    ai, ev_a = extract_ai_ml(text, source=src)
    nc, ev_n = extract_network_cloud(text, source=src)
    cy, ev_c = extract_cybersecurity(text, source=src)
    ts, ev_t = extract_testing(text, source=src)
    hf, ev_h = extract_human_factors(text, source=src)
    all_evidence.extend(_merge_evidence(ev_s, ev_a, ev_n, ev_c, ev_t, ev_h))

    software_types: list[str] = []
    if "software" in text.lower():
        software_types.append("software_mentioned")
    if ai.present:
        software_types.append("ai_ml_related")

    payload = FeaturePayload(
        intended_use_summary=intended_summary,
        software_function_types=software_types,
        ai_ml=ai,
        network_cloud=nc,
        cybersecurity=cy,
        validation_testing=ts,
        human_factors=hf,
        standards=std_m,
        likely_product_codes=[],
    )

    if include_product_codes and db is not None:
        pcs, ev_p = rank_product_codes(text, db)
        payload.likely_product_codes = pcs
        all_evidence.extend(ev_p)

    return payload, all_evidence


def texts_from_k510_sections(sec: K510SummarySection | None) -> tuple[str, dict[str, str]]:
    """Concatenate section texts for extraction; return section map for evidence."""
    if sec is None:
        return "", {}

    parts: list[str] = []
    sources: dict[str, str] = {}

    fields = [
        "intended_use_text",
        "device_description_text",
        "predicate_comparison_text",
        "software_text",
        "performance_testing_text",
        "risk_text",
        "cybersecurity_text",
        "human_factors_text",
        "substantial_equivalence_text",
        "full_text",
    ]
    for name in fields:
        val = getattr(sec, name, None)
        if val and str(val).strip():
            sources[name] = str(val)
            parts.append(str(val))

    return "\n\n".join(parts), sources


def extract_for_k510_record(
    *,
    k_number: str,
    sec: K510SummarySection | None,
    device_name: str | None,
    db: Session,
    include_product_codes: bool = True,
) -> tuple[FeaturePayload, list[EvidenceItem]]:
    """Build combined text from summary sections + metadata; run pipeline."""
    body, section_sources = texts_from_k510_sections(sec)
    meta_bits = [device_name or "", k_number]
    combined = "\n\n".join(x for x in [body, " ".join(meta_bits)] if x.strip())
    return extract_from_text(
        combined,
        db=db,
        include_product_codes=include_product_codes,
        section_sources=section_sources,
    )


def extract_for_guidance(
    *,
    title: str | None,
    full_text: str | None,
    db: Session,
    include_product_codes: bool = True,
) -> tuple[FeaturePayload, list[EvidenceItem]]:
    combined = "\n\n".join(x for x in (title or "", full_text or "") if x and x.strip())
    return extract_from_text(combined, db=db, include_product_codes=include_product_codes)
