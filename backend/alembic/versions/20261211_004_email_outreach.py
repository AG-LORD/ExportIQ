"""Add AI email outreach campaigns and drafts.

Revision ID: 20261211_004
Revises: 20261211_003
Create Date: 2026-12-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261211_004"
down_revision: Union[str, Sequence[str], None] = "20261211_003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "UPDATE email_campaigns SET status = 'Draft' WHERE status = 'draft'"
    )
    op.create_check_constraint(
        "ck_email_campaigns_status",
        "email_campaigns",
        "status IN ('Draft', 'Ready for Review', 'Approved', 'Archived')",
    )
    op.add_column(
        "email_campaigns",
        sa.Column("product_name", sa.String(length=255), server_default="", nullable=False),
    )
    op.add_column(
        "email_campaigns",
        sa.Column("product_description", sa.Text(), server_default="", nullable=False),
    )
    op.add_column(
        "email_campaigns",
        sa.Column("target_market", sa.String(length=255)),
    )
    op.add_column(
        "email_campaigns",
        sa.Column("tone", sa.String(length=30), server_default="Professional", nullable=False),
    )
    op.add_column(
        "email_campaigns",
        sa.Column("additional_instructions", sa.Text()),
    )
    op.create_table(
        "campaign_leads",
        sa.Column(
            "campaign_id",
            sa.Integer(),
            sa.ForeignKey("email_campaigns.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "lead_id",
            sa.Integer(),
            sa.ForeignKey("leads.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_table(
        "email_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "campaign_id",
            sa.Integer(),
            sa.ForeignKey("email_campaigns.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "lead_id",
            sa.Integer(),
            sa.ForeignKey("leads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="draft", nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("model_name", sa.String(length=100)),
        sa.Column("generation_instructions", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'approved')",
            name="ck_email_drafts_status",
        ),
        sa.UniqueConstraint(
            "campaign_id",
            "lead_id",
            name="uq_email_drafts_campaign_lead",
        ),
    )
    op.create_index("ix_email_drafts_status", "email_drafts", ["status"])


def downgrade() -> None:
    op.drop_constraint(
        "ck_email_campaigns_status",
        "email_campaigns",
        type_="check",
    )
    op.drop_index("ix_email_drafts_status", table_name="email_drafts")
    op.drop_table("email_drafts")
    op.drop_table("campaign_leads")
    op.drop_column("email_campaigns", "additional_instructions")
    op.drop_column("email_campaigns", "tone")
    op.drop_column("email_campaigns", "target_market")
    op.drop_column("email_campaigns", "product_description")
    op.drop_column("email_campaigns", "product_name")
