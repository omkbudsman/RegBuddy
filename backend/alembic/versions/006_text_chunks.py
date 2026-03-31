"""Add text_chunks for paragraph-anchored citations."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "006_text_chunks"
down_revision = "005_api_audit_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "text_chunks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chunk_id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.Integer(), nullable=True),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=512), nullable=False),
        sa.Column("section_name", sa.String(length=128), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("start_char", sa.Integer(), nullable=False),
        sa.Column("end_char", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "entity_type",
            "entity_id",
            "chunk_index",
            name="uq_text_chunks_entity_chunk",
        ),
    )
    op.create_index("ix_text_chunks_chunk_id", "text_chunks", ["chunk_id"], unique=True)
    op.create_index("ix_text_chunks_source_document_id", "text_chunks", ["source_document_id"], unique=False)
    op.create_index("ix_text_chunks_entity_type", "text_chunks", ["entity_type"], unique=False)
    op.create_index("ix_text_chunks_entity_id", "text_chunks", ["entity_id"], unique=False)
    op.create_index("ix_text_chunks_section_name", "text_chunks", ["section_name"], unique=False)
    op.create_index("ix_text_chunks_sha256", "text_chunks", ["sha256"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_text_chunks_sha256", table_name="text_chunks")
    op.drop_index("ix_text_chunks_section_name", table_name="text_chunks")
    op.drop_index("ix_text_chunks_entity_id", table_name="text_chunks")
    op.drop_index("ix_text_chunks_entity_type", table_name="text_chunks")
    op.drop_index("ix_text_chunks_source_document_id", table_name="text_chunks")
    op.drop_index("ix_text_chunks_chunk_id", table_name="text_chunks")
    op.drop_table("text_chunks")
