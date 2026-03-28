"""Heuristic device matching."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.schemas.device_match import DeviceMatchRequest, DeviceMatchResponse
from app.schemas.intake import DeviceMatchFromIntakeRequest
from app.schemas.regulatory_features import EntityType
from app.services.device_match import match_device
from app.services.feature_extractors.pipeline import extract_from_text
from app.services.intake_service import get_combined_text
from app.services.regulatory_feature_service import upsert_regulatory_features

router = APIRouter(tags=["device-match"])


@router.post(
    "/device-match",
    response_model=DeviceMatchResponse,
    summary="L3 heuristic match (product codes, similar 510(k)s, guidance)",
)
def device_match(
    body: DeviceMatchRequest,
    db: Session = Depends(get_db),
) -> DeviceMatchResponse:
    """
    Ranks FDA product classifications, cleared 510(k) device names, and guidance titles using
    ``pg_trgm`` plus keyword overlap, blended with stored Layer 2 features when present.

    **510(k) rows** are *similarity candidates* vs your text—not FDA's legal predicate.
    Use ``meta.extractor_version`` with ``etl.extract_features`` for reproducible feature overlap.
    """
    return match_device(db, body)


@router.post(
    "/device-match/from-intake",
    response_model=DeviceMatchResponse,
    summary="L3 match using normalized text from a tenant intake",
)
def device_match_from_intake(
    body: DeviceMatchFromIntakeRequest,
    db: Session = Depends(get_db),
) -> DeviceMatchResponse:
    """
    Loads ``combined_text`` for ``(tenant_id, intake_id)`` and runs the same pipeline as
    ``POST /device-match`` with that text as ``device_description``.

    When ``persist_query_features`` is true, stores Layer 2 features under
    ``entity_type=device_submission`` and ``entity_id=intake_id`` (aligned with intake UUID).
    """
    text = get_combined_text(db, body.intake_id, body.tenant_id)
    if text is None:
        raise HTTPException(status_code=404, detail="Intake not found for tenant")
    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Intake has no extracted text yet; upload at least one parseable document.",
        )
    settings = get_settings()
    req = DeviceMatchRequest(
        intended_use="",
        device_description=text,
        top_k=body.top_k,
        include_query_features=body.include_query_features,
    )
    if body.persist_query_features:
        payload, evidence = extract_from_text(text, db=db, include_product_codes=True)
        upsert_regulatory_features(
            db,
            entity_type=EntityType.device_submission,
            entity_id=body.intake_id.strip(),
            payload=payload,
            evidence=list(evidence),
            extractor_version=settings.extractor_version,
        )
        db.commit()
    return match_device(db, req)
