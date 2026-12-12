"""Add secure Gmail integration and send history.

Revision ID: 20261211_005
Revises: 20261211_004
Create Date: 2026-12-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261211_005"
down_revision: Union[str, Sequence[str], None] = "20261211_004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "UPDATE email_history SET status = CASE status "
        "WHEN 'pending' THEN 'Pending' "
        "WHEN 'sent' THEN 'Sent' "
        "WHEN 'failed' THEN 'Failed' "
        "WHEN 'delivery status unknown' THEN 'Delivery status unknown' "
        "ELSE status END"
    )
    op.create_check_constraint(
        "ck_email_history_status",
        "email_history",
        "status IN ('Pending', 'Sent', 'Failed', 'Delivery status unknown')",
    )
    op.create_table(
        "gmail_integrations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_email", sa.String(length=320)),
        sa.Column("encrypted_access_token", sa.LargeBinary(), nullable=False),
        sa.Column("encrypted_refresh_token", sa.LargeBinary()),
        sa.Column("access_token_expiry", sa.DateTime(timezone=True)),
        sa.Column("scopes", sa.String(length=500), nullable=False),
        sa.Column("oauth_state_hash", sa.String(length=64)),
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
    )
    op.add_column(
        "email_history",
        sa.Column("draft_id", sa.Integer()),
    )
    op.add_column(
        "email_history",
        sa.Column("gmail_message_id", sa.String(length=255)),
    )
    op.create_foreign_key(
        "fk_email_history_draft_id",
        "email_history",
        "email_drafts",
        ["draft_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_email_history_draft",
        "email_history",
        ["draft_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_email_history_status",
        "email_history",
        type_="check",
    )
    op.drop_constraint("uq_email_history_draft", "email_history", type_="unique")
    op.drop_constraint(
        "fk_email_history_draft_id",
        "email_history",
        type_="foreignkey",
    )
    op.drop_column("email_history", "gmail_message_id")
    op.drop_column("email_history", "draft_id")
    op.drop_table("gmail_integrations")
