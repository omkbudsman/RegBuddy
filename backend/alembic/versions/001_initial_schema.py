"""Initial schema: source docs, k510, classifications, guidance, pg_trgm."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))

    op.create_table(
        "source_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("external_id", sa.String(length=512), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("published_date", sa.Date(), nullable=True),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("storage_uri", sa.Text(), nullable=True),
        sa.Column("mime_type", sa.String(length=255), nullable=True),
        sa.Column("text_uri", sa.Text(), nullable=True),
        sa.Column(
            "parse_status",
            sa.String(length=32),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("version", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_source_documents_content_hash"),
        "source_documents",
        ["content_hash"],
        unique=False,
    )
    op.create_index(
        op.f("ix_source_documents_external_id"),
        "source_documents",
        ["external_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_source_documents_source_type"),
        "source_documents",
        ["source_type"],
        unique=False,
    )

    op.create_table(
        "k510_records",
        sa.Column("k_number", sa.String(length=32), nullable=False),
        sa.Column("device_name", sa.Text(), nullable=True),
        sa.Column("applicant", sa.Text(), nullable=True),
        sa.Column("product_code", sa.String(length=16), nullable=True),
        sa.Column("advisory_committee", sa.String(length=128), nullable=True),
        sa.Column("date_received", sa.Date(), nullable=True),
        sa.Column("decision_date", sa.Date(), nullable=True),
        sa.Column("decision", sa.String(length=64), nullable=True),
        sa.Column("summary_url", sa.Text(), nullable=True),
        sa.Column("statement_url", sa.Text(), nullable=True),
        sa.Column("raw_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("source_document_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["source_documents.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("k_number"),
    )
    op.create_index(
        op.f("ix_k510_records_product_code"),
        "k510_records",
        ["product_code"],
        unique=False,
    )

    op.create_table(
        "k510_summary_sections",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("k_number", sa.String(length=32), nullable=False),
        sa.Column("intended_use_text", sa.Text(), nullable=True),
        sa.Column("device_description_text", sa.Text(), nullable=True),
        sa.Column("predicate_comparison_text", sa.Text(), nullable=True),
        sa.Column("software_text", sa.Text(), nullable=True),
        sa.Column("performance_testing_text", sa.Text(), nullable=True),
        sa.Column("risk_text", sa.Text(), nullable=True),
        sa.Column("cybersecurity_text", sa.Text(), nullable=True),
        sa.Column("human_factors_text", sa.Text(), nullable=True),
        sa.Column("substantial_equivalence_text", sa.Text(), nullable=True),
        sa.Column("full_text", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["k_number"], ["k510_records.k_number"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("k_number"),
    )
    op.create_index(
        op.f("ix_k510_summary_sections_k_number"),
        "k510_summary_sections",
        ["k_number"],
        unique=False,
    )

    op.create_table(
        "product_classifications",
        sa.Column("product_code", sa.String(length=16), nullable=False),
        sa.Column("device_name", sa.Text(), nullable=True),
        sa.Column("generic_name", sa.Text(), nullable=True),
        sa.Column("regulation_number", sa.String(length=64), nullable=True),
        sa.Column("medical_specialty", sa.String(length=128), nullable=True),
        sa.Column("review_panel", sa.String(length=128), nullable=True),
        sa.Column("device_class", sa.String(length=32), nullable=True),
        sa.Column("review_office", sa.String(length=256), nullable=True),
        sa.Column("is_exempt", sa.Boolean(), nullable=True),
        sa.Column("exemption_limitations_text", sa.Text(), nullable=True),
        sa.Column("raw_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("source_document_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["source_documents.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("product_code"),
    )

    op.create_table(
        "guidance_documents",
        sa.Column("guidance_id", sa.String(length=256), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("issuing_center", sa.String(length=256), nullable=True),
        sa.Column("guidance_status", sa.String(length=128), nullable=True),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("topic_tags", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("software_relevance_score", sa.Float(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("pdf_uri", sa.Text(), nullable=True),
        sa.Column("text_uri", sa.Text(), nullable=True),
        sa.Column("full_text", sa.Text(), nullable=True),
        sa.Column("source_document_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["source_documents.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("guidance_id"),
    )

    op.create_index(
        "ix_k510_device_name_trgm",
        "k510_records",
        ["device_name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"device_name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_guidance_title_trgm",
        "guidance_documents",
        ["title"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"title": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_guidance_title_trgm", table_name="guidance_documents")
    op.drop_index("ix_k510_device_name_trgm", table_name="k510_records")
    op.drop_table("guidance_documents")
    op.drop_table("product_classifications")
    op.drop_table("k510_summary_sections")
    op.drop_table("k510_records")
    op.drop_table("source_documents")
    op.execute(sa.text("DROP EXTENSION IF EXISTS pg_trgm"))
