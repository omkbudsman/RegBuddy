"""pgvector extension and embedding_chunks for hybrid retrieval."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "009_pgvector"
down_revision = "008_evidence_graph"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
    op.execute(
        sa.text(
            """
            CREATE TABLE embedding_chunks (
                id SERIAL PRIMARY KEY,
                entity_type VARCHAR(64) NOT NULL,
                entity_id VARCHAR(256) NOT NULL,
                chunk_id VARCHAR(36) NOT NULL,
                embedding vector(384) NOT NULL,
                embedder_version VARCHAR(64) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    op.create_index(op.f("ix_embedding_chunks_entity_type"), "embedding_chunks", ["entity_type"], unique=False)
    op.create_index(op.f("ix_embedding_chunks_entity_id"), "embedding_chunks", ["entity_id"], unique=False)
    op.create_index(op.f("ix_embedding_chunks_chunk_id"), "embedding_chunks", ["chunk_id"], unique=False)
    op.execute(
        sa.text(
            "CREATE INDEX ix_embedding_chunks_embedding_hnsw "
            "ON embedding_chunks USING hnsw (embedding vector_cosine_ops)"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP INDEX IF EXISTS ix_embedding_chunks_embedding_hnsw"))
    op.drop_index(op.f("ix_embedding_chunks_chunk_id"), table_name="embedding_chunks")
    op.drop_index(op.f("ix_embedding_chunks_entity_id"), table_name="embedding_chunks")
    op.drop_index(op.f("ix_embedding_chunks_entity_type"), table_name="embedding_chunks")
    op.drop_table("embedding_chunks")
