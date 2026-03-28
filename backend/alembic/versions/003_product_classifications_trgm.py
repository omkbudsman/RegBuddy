"""GIN trigram indexes on product_classifications for L3 /device-match."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "003_pc_trgm"
down_revision = "002_regulatory_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_pc_device_name_trgm",
        "product_classifications",
        ["device_name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"device_name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_pc_generic_name_trgm",
        "product_classifications",
        ["generic_name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"generic_name": "gin_trgm_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_pc_generic_name_trgm", table_name="product_classifications")
    op.drop_index("ix_pc_device_name_trgm", table_name="product_classifications")
