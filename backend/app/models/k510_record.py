"""FDA 510(k) clearance records."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.k510_summary_section import K510SummarySection
    from app.models.source_document import SourceDocument


class K510Record(Base):
    """A single FDA 510(k) clearance row keyed by ``k_number``."""

    __tablename__ = "k510_records"

    k_number: Mapped[str] = mapped_column(String(32), primary_key=True)
    device_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    applicant: Mapped[str | None] = mapped_column(Text, nullable=True)
    product_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    advisory_committee: Mapped[str | None] = mapped_column(String(128), nullable=True)
    date_received: Mapped[date | None] = mapped_column(Date, nullable=True)
    decision_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    decision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    statement_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("source_documents.id", ondelete="SET NULL"),
        nullable=True,
    )

    source_document: Mapped[SourceDocument | None] = relationship(
        "SourceDocument",
        back_populates="k510_records",
    )
    summary_sections: Mapped[K510SummarySection | None] = relationship(
        "K510SummarySection",
        back_populates="k510_record",
        uselist=False,
    )
