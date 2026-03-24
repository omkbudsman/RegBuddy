"""FDA product classification (product code) records."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.source_document import SourceDocument


class ProductClassification(Base):
    """FDA product classification for a ``product_code`` (openFDA-aligned fields + ``raw_json``)."""

    __tablename__ = "product_classifications"

    product_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    device_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    generic_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    regulation_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    medical_specialty: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_panel: Mapped[str | None] = mapped_column(String(128), nullable=True)
    device_class: Mapped[str | None] = mapped_column(String(32), nullable=True)
    review_office: Mapped[str | None] = mapped_column(String(256), nullable=True)
    is_exempt: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    exemption_limitations_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("source_documents.id", ondelete="SET NULL"),
        nullable=True,
    )

    source_document: Mapped[SourceDocument | None] = relationship(
        "SourceDocument",
        back_populates="product_classifications",
    )
