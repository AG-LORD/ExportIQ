"""Add advanced lead management fields.

Revision ID: 20261211_003
Revises: 20261211_002
Create Date: 2026-12-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261211_003"
down_revision: Union[str, Sequence[str], None] = "20261211_002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column(
            "lead_status",
            sa.String(length=30),
            server_default="new",
            nullable=False,
        ),
    )
    op.create_index("ix_leads_lead_status", "leads", ["lead_status"])


def downgrade() -> None:
    op.drop_index("ix_leads_lead_status", table_name="leads")
    op.drop_column("leads", "lead_status")
