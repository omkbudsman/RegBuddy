"""Single file within a device intake."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.device_intake import DeviceIntake


class IntakeDocument(Base):
    """One uploaded blob + parse outcome."""

    __tablename__ = "intake_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intake_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("device_intakes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    upload_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    parse_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    intake: Mapped[DeviceIntake] = relationship("DeviceIntake", back_populates="documents")
