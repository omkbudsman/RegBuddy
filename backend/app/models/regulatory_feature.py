"""Versioned extracted regulatory features per entity (510(k), guidance, device submission)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RegulatoryFeature(Base):
    """Deterministic feature bundle + evidence; keyed by entity and extractor version."""

    __tablename__ = "regulatory_features"
    __table_args__ = (
        UniqueConstraint(
            "entity_type",
            "entity_id",
            "extractor_version",
            name="uq_regulatory_features_entity_version",
        ),
        Index("ix_regulatory_features_entity_type_id", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(512), nullable=False)
    features_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    evidence_json: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, server_default="[]")
    extractor_version: Mapped[str] = mapped_column(String(32), nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
