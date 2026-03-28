"""Structured text extracted from 510(k) summary PDFs."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.k510_record import K510Record


class K510SummarySection(Base):
    """Structured sections and full text extracted from a 510(k) summary document (one row per K)."""

    __tablename__ = "k510_summary_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    k_number: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("k510_records.k_number", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    intended_use_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    device_description_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    predicate_comparison_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    software_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    performance_testing_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    cybersecurity_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    human_factors_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    substantial_equivalence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    full_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    k510_record: Mapped[K510Record] = relationship(
        "K510Record",
        back_populates="summary_sections",
    )
