"""Source artifact provenance."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.guidance_document import GuidanceDocument
    from app.models.k510_record import K510Record
    from app.models.product_classification import ProductClassification


class SourceDocument(Base):
    """A raw source artifact (API JSON page, PDF, etc.) with storage URIs and parse status."""

    __tablename__ = "source_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_type: Mapped[str] = mapped_column(String(64), index=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(512), nullable=True, index=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    storage_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    text_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    parse_status: Mapped[str] = mapped_column(String(32), default="pending")
    version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    k510_records: Mapped[list[K510Record]] = relationship(
        "K510Record",
        back_populates="source_document",
    )
    product_classifications: Mapped[list[ProductClassification]] = relationship(
        "ProductClassification",
        back_populates="source_document",
    )
    guidance_documents: Mapped[list[GuidanceDocument]] = relationship(
        "GuidanceDocument",
        back_populates="source_document",
    )
