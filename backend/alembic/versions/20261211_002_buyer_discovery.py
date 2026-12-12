"""Add buyer discovery metadata.

Revision ID: 20261211_002
Revises: 20261211_001
Create Date: 2026-12-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261211_002"
down_revision: Union[str, Sequence[str], None] = "20261211_001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("address", sa.String(length=500)))
    op.add_column("leads", sa.Column("google_place_id", sa.String(length=255)))
    op.add_column("leads", sa.Column("google_rating", sa.Float()))
    op.add_column("leads", sa.Column("discovery_query", sa.String(length=500)))
    op.add_column("leads", sa.Column("discovered_at", sa.DateTime(timezone=True)))
    op.add_column("leads", sa.Column("identity_key", sa.String(length=64)))
    op.create_index(
        "ix_leads_google_place_id",
        "leads",
        ["google_place_id"],
        unique=True,
    )
    op.create_index(
        "ix_leads_identity_key",
        "leads",
        ["identity_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_leads_identity_key", table_name="leads")
    op.drop_index("ix_leads_google_place_id", table_name="leads")
    op.drop_column("leads", "identity_key")
    op.drop_column("leads", "discovered_at")
    op.drop_column("leads", "discovery_query")
    op.drop_column("leads", "google_rating")
    op.drop_column("leads", "google_place_id")
    op.drop_column("leads", "address")
