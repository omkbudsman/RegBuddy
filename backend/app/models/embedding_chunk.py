"""Embedding chunks for hybrid retrieval (pgvector)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Vector type registered at migration time; ORM uses generic type for portability.
try:
    from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
except ImportError:
    from sqlalchemy import Text as Vector  # type: ignore[misc,assignment]


class EmbeddingChunk(Base):
    __tablename__ = "embedding_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    chunk_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    embedding = mapped_column(Vector(384), nullable=False)
    embedder_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
