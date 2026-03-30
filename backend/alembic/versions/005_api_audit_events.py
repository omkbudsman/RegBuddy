"""API audit events table."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "005_api_audit_events"
down_revision = "004_device_intakes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "api_audit_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("tenant_id", sa.String(length=256), nullable=False),
        sa.Column("actor_sub", sa.String(length=256), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=512), nullable=False),
        sa.Column("path", sa.String(length=512), nullable=True),
        sa.Column("client_ip", sa.String(length=64), nullable=True),
        sa.Column("detail_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_api_audit_events_tenant_created",
        "api_audit_events",
        ["tenant_id", "created_at"],
        unique=False,
    )
    op.create_index("ix_api_audit_events_action", "api_audit_events", ["action"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_api_audit_events_action", table_name="api_audit_events")
    op.drop_index("ix_api_audit_events_tenant_created", table_name="api_audit_events")
    op.drop_table("api_audit_events")
