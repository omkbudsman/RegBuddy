"""FDA guidance documents."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.source_document import SourceDocument


class GuidanceDocument(Base):
    """FDA guidance metadata and optional full text; keyed by a stable ``guidance_id``."""

    __tablename__ = "guidance_documents"

    guidance_id: Mapped[str] = mapped_column(String(256), primary_key=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    issuing_center: Mapped[str | None] = mapped_column(String(256), nullable=True)
    guidance_status: Mapped[str | None] = mapped_column(String(128), nullable=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    topic_tags: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    software_relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    full_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("source_documents.id", ondelete="SET NULL"),
        nullable=True,
    )

    source_document: Mapped[SourceDocument | None] = relationship(
        "SourceDocument",
        back_populates="guidance_documents",
    )
