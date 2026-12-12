"""Create initial ExportIQ schema.

Revision ID: 20261211_001
Revises:
Create Date: 2026-12-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261211_001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "lead_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("contact_person", sa.String(length=255)),
        sa.Column("email", sa.String(length=320)),
        sa.Column("normalized_email", sa.String(length=320)),
        sa.Column("phone", sa.String(length=50)),
        sa.Column("website", sa.String(length=500)),
        sa.Column("country", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100)),
        sa.Column("city", sa.String(length=100)),
        sa.Column("buyer_type", sa.String(length=50), nullable=False),
        sa.Column("business_category", sa.String(length=100)),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("lead_sources.id", ondelete="SET NULL")),
        sa.Column("email_validation_status", sa.String(length=30), server_default="unverified", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "normalized_email IS NULL OR normalized_email = lower(normalized_email)",
            name="ck_leads_normalized_email",
        ),
        sa.UniqueConstraint("normalized_email", name="uq_leads_normalized_email"),
    )
    op.create_index("ix_leads_company_country", "leads", ["company_name", "country"])
    op.create_index("ix_leads_normalized_email", "leads", ["normalized_email"])
    op.create_index("ix_leads_validation_status", "leads", ["email_validation_status"])
    op.create_table(
        "ai_classifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("buyer_type", sa.String(length=50), nullable=False),
        sa.Column("business_category", sa.String(length=100), nullable=False),
        sa.Column("product_relevance", sa.String(length=30), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("model_name", sa.String(length=100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_classification_confidence",
        ),
        sa.UniqueConstraint("lead_id", name="uq_ai_classifications_lead_id"),
    )
    op.create_table(
        "email_campaigns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("catalogue_path", sa.String(length=500)),
        sa.Column("status", sa.String(length=30), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "email_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("email_campaigns.id", ondelete="SET NULL")),
        sa.Column("recipient_email", sa.String(length=320), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("error_detail", sa.Text()),
        sa.Column("is_follow_up", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "lead_id",
            "campaign_id",
            "recipient_email",
            name="uq_email_history_outreach",
        ),
    )
    op.create_index("ix_email_history_status", "email_history", ["status"])


def downgrade() -> None:
    op.drop_index("ix_email_history_status", table_name="email_history")
    op.drop_table("email_history")
    op.drop_table("email_campaigns")
    op.drop_table("ai_classifications")
    op.drop_index("ix_leads_validation_status", table_name="leads")
    op.drop_index("ix_leads_normalized_email", table_name="leads")
    op.drop_index("ix_leads_company_country", table_name="leads")
    op.drop_table("leads")
    op.drop_table("lead_sources")
