"""User device intakes and uploaded documents (MVP intake layer)."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "004_device_intakes"
down_revision = "003_pc_trgm"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "device_intakes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("combined_text", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_device_intakes_tenant_id", "device_intakes", ["tenant_id"], unique=False)

    op.create_table(
        "intake_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("intake_id", sa.String(length=36), nullable=False),
        sa.Column("upload_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("original_filename", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=128), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=1024), nullable=False),
        sa.Column("parse_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["intake_id"], ["device_intakes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_intake_documents_intake_id", "intake_documents", ["intake_id"], unique=False)
    op.create_index("ix_intake_documents_sha256", "intake_documents", ["sha256"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_intake_documents_sha256", table_name="intake_documents")
    op.drop_index("ix_intake_documents_intake_id", table_name="intake_documents")
    op.drop_table("intake_documents")
    op.drop_index("ix_device_intakes_tenant_id", table_name="device_intakes")
    op.drop_table("device_intakes")
