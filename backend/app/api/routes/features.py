"""Layer 2 regulatory feature read and on-the-fly extraction endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.guidance_document import GuidanceDocument
from app.models.k510_record import K510Record
from app.schemas.features import (
    DeviceFeaturesRequest,
    DeviceFeaturesResponse,
    GuidanceFeaturesResponse,
    K510FeaturesResponse,
)
from app.schemas.regulatory_features import DEFAULT_EXTRACTOR_VERSION, EntityType
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.regulatory_feature_service import (
    extract_device_submission_text,
    get_latest_features,
    upsert_regulatory_features,
)

router = APIRouter(tags=["regulatory-features"])


@router.get("/k510/{k_number}/features", response_model=K510FeaturesResponse)
def get_k510_features(
    k_number: str,
    db: Session = Depends(get_db),
    extractor_version: str = DEFAULT_EXTRACTOR_VERSION,
) -> K510FeaturesResponse:
    """Return stored extracted features for a 510(k), if present."""
    kn = k_number.strip().upper()
    exists = db.get(K510Record, kn)
    if exists is None:
        raise HTTPException(status_code=404, detail="510(k) record not found")

    payload, evidence = get_latest_features(
        db,
        entity_type=EntityType.k510,
        entity_id=kn,
        extractor_version=extractor_version,
    )
    if payload is None:
        raise HTTPException(
            status_code=404,
            detail="No extracted features for this 510(k); run etl.extract_features first.",
        )
    return K510FeaturesResponse(
        k_number=kn,
        extractor_version=extractor_version,
        features=payload.model_dump(mode="json"),
        evidence=evidence,
    )


@router.get("/guidance/{guidance_id}/features", response_model=GuidanceFeaturesResponse)
def get_guidance_features(
    guidance_id: str,
    db: Session = Depends(get_db),
    extractor_version: str = DEFAULT_EXTRACTOR_VERSION,
) -> GuidanceFeaturesResponse:
    gid = guidance_id.strip()
    g = db.get(GuidanceDocument, gid)
    if g is None:
        raise HTTPException(status_code=404, detail="Guidance document not found")

    payload, evidence = get_latest_features(
        db,
        entity_type=EntityType.guidance,
        entity_id=gid,
        extractor_version=extractor_version,
    )
    if payload is None:
        raise HTTPException(
            status_code=404,
            detail="No extracted features for this guidance; run etl.extract_features first.",
        )
    return GuidanceFeaturesResponse(
        guidance_id=gid,
        extractor_version=extractor_version,
        features=payload.model_dump(mode="json"),
        evidence=evidence,
    )


@router.post("/device/features", response_model=DeviceFeaturesResponse)
def post_device_features(
    body: DeviceFeaturesRequest,
    db: Session = Depends(get_db),
) -> DeviceFeaturesResponse:
    """Extract deterministic features from user-submitted device text (optional persist)."""
    combined = extract_device_submission_text(body.intended_use, body.device_description)
    payload, evidence = extract_from_text(
        combined,
        db=db,
        include_product_codes=True,
    )
    ev = body.extractor_version
    entity_id: str | None = None
    if body.persist:
        entity_id = (body.submission_entity_id or "").strip() or f"device_{uuid.uuid4().hex[:16]}"
        upsert_regulatory_features(
            db,
            entity_type=EntityType.device_submission,
            entity_id=entity_id,
            payload=payload,
            evidence=evidence,
            extractor_version=ev,
        )
        db.commit()

    return DeviceFeaturesResponse(
        entity_id=entity_id,
        extractor_version=ev,
        features=payload.model_dump(mode="json"),
        evidence=[e.model_dump() for e in evidence],
    )
