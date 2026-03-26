"""Persist and load regulatory feature rows."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.regulatory_feature import RegulatoryFeature
from app.schemas.regulatory_features import (
    DEFAULT_EXTRACTOR_VERSION,
    EvidenceItem,
    EntityType,
    FeaturePayload,
    evidence_to_json,
)

def upsert_regulatory_features(
    db: Session,
    *,
    entity_type: EntityType,
    entity_id: str,
    payload: FeaturePayload,
    evidence: list[EvidenceItem],
    extractor_version: str = DEFAULT_EXTRACTOR_VERSION,
) -> None:
    """Insert or update features for one entity version."""
    row = {
        "entity_type": entity_type.value,
        "entity_id": entity_id,
        "features_json": payload.model_dump(mode="json"),
        "evidence_json": evidence_to_json(evidence),
        "extractor_version": extractor_version,
    }
    ins = insert(RegulatoryFeature).values(**row)
    stmt = ins.on_conflict_do_update(
        index_elements=[
            RegulatoryFeature.entity_type,
            RegulatoryFeature.entity_id,
            RegulatoryFeature.extractor_version,
        ],
        set_={
            "features_json": ins.excluded.features_json,
            "evidence_json": ins.excluded.evidence_json,
            "extracted_at": func.now(),
        },
    )
    db.execute(stmt)


def get_latest_features(
    db: Session,
    *,
    entity_type: EntityType,
    entity_id: str,
    extractor_version: str = DEFAULT_EXTRACTOR_VERSION,
) -> tuple[FeaturePayload | None, list[dict[str, Any]]]:
    """Load features for entity + version."""
    rf = db.execute(
        select(RegulatoryFeature).where(
            RegulatoryFeature.entity_type == entity_type.value,
            RegulatoryFeature.entity_id == entity_id,
            RegulatoryFeature.extractor_version == extractor_version,
        )
    ).scalar_one_or_none()
    if rf is None:
        return None, []
    raw_ev = rf.evidence_json
    if raw_ev is None:
        evidence_list: list[dict[str, Any]] = []
    elif isinstance(raw_ev, list):
        evidence_list = list(raw_ev)
    else:
        # Defensive: malformed JSONB should not break reads.
        evidence_list = []
    return FeaturePayload.model_validate(rf.features_json), evidence_list


def extract_device_submission_text(intended_use: str, device_description: str) -> str:
    """Combine user submission fields for extraction."""
    return f"{intended_use}\n{device_description}".strip()
