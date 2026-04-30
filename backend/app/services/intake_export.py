"""ZIP export of L3 + L4 for an intake (pilot / money gate)."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.device_match import DeviceMatchRequest
from app.schemas.regulatory_features import EntityType
from app.services.device_match import match_device
from app.services.evidence_gap import analyze_evidence_gaps
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.intake_service import get_combined_text
from app.services.readiness_export_memo import (
    render_estar_checklist_static_md,
    render_readiness_memo_md,
)
from app.services.regulatory_feature_service import get_latest_features


def build_intake_export_zip(db: Session, *, tenant_id: str, intake_id: str) -> bytes:
    """Return a ZIP with match, gaps, optional stored features, and meta (versions)."""
    text = get_combined_text(db, intake_id, tenant_id)
    if text is None:
        raise ValueError("intake_not_found")
    if not text.strip():
        raise ValueError("no_text")

    settings = get_settings()
    match = match_device(
        db,
        DeviceMatchRequest(
            intended_use="",
            device_description=text,
            top_k=10,
            include_query_features=True,
        ),
    )
    gaps = analyze_evidence_gaps(
        db,
        intended_use="",
        device_description="",
        tenant_id=tenant_id,
        intake_id=intake_id,
        match_top_k=5,
    )
    total_citations = sum(len(g.citations) for g in gaps.gaps)
    anchored_citations = 0
    for g in gaps.gaps:
        for c in g.citations:
            if c.chunk_id:
                anchored_citations += 1
    anchor_coverage = round((anchored_citations / total_citations), 4) if total_citations else 0.0

    fp, ev = get_latest_features(
        db,
        entity_type=EntityType.device_submission,
        entity_id=intake_id.strip(),
        extractor_version=settings.extractor_version,
    )
    stored_payload = None
    if fp is not None:
        stored_payload = {
            "extractor_version": settings.extractor_version,
            "features": fp.model_dump(mode="json"),
            "evidence_items": ev,
        }

    _, evidence = extract_from_text(text, db=db, include_product_codes=True)
    l2_on_the_fly = {
        "extractor_version": settings.extractor_version,
        "evidence_item_count": len(evidence),
    }

    meta = {
        "exported_at": datetime.now(tz=timezone.utc).isoformat(),
        "intake_id": intake_id,
        "tenant_id": tenant_id,
        "extractor_version": settings.extractor_version,
        "rules_version": gaps.rules_version,
        "feature_schema_version": match.meta.feature_schema_version,
        "gaps_count": len(gaps.gaps),
        "total_citations": total_citations,
        "anchored_citations": anchored_citations,
        "anchor_coverage": anchor_coverage,
    }

    match_dump = match.model_dump(mode="json")
    gaps_dump = gaps.model_dump(mode="json")
    memo_md = render_readiness_memo_md(meta=meta, match_dump=match_dump, gaps_dump=gaps_dump)
    estar_md = render_estar_checklist_static_md()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("meta.json", json.dumps(meta, indent=2))
        zf.writestr("device_match.json", json.dumps(match_dump, indent=2, default=str))
        zf.writestr("evidence_gaps.json", json.dumps(gaps_dump, indent=2, default=str))
        zf.writestr("layer2_fresh_extract_summary.json", json.dumps(l2_on_the_fly, indent=2))
        zf.writestr("readiness_memo.md", memo_md)
        zf.writestr("estar_checklist_static.md", estar_md)
        if stored_payload is not None:
            zf.writestr("regulatory_features_stored.json", json.dumps(stored_payload, indent=2, default=str))
    buf.seek(0)
    return buf.read()
