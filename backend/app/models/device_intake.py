"""User-owned submission intake (uploads); not FDA L1 source_documents."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.intake_document import IntakeDocument


class DeviceIntake(Base):
    """Logical bundle of user-uploaded device documents for one analysis session."""

    __tablename__ = "device_intakes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(256), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    combined_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    documents: Mapped[list[IntakeDocument]] = relationship(
        "IntakeDocument",
        back_populates="intake",
        cascade="all, delete-orphan",
        order_by="IntakeDocument.upload_order",
    )
