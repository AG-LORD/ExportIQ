"""Preserve email history when leads are deleted.

Revision ID: 20261212_006
Revises: 20261211_005
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261212_006"
down_revision: Union[str, Sequence[str], None] = "20261211_005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_old_lead_foreign_key = "email_history_lead_id_fkey"
_new_lead_foreign_key = "fk_email_history_lead_id"
_foreign_key_naming = {"fk": "%(table_name)s_%(column_0_name)s_fkey"}


def upgrade() -> None:
    with op.batch_alter_table(
        "email_history",
        naming_convention=_foreign_key_naming,
    ) as batch_op:
        batch_op.drop_constraint(_old_lead_foreign_key, type_="foreignkey")
        batch_op.alter_column(
            "lead_id",
            existing_type=sa.Integer(),
            nullable=True,
        )
        batch_op.create_foreign_key(
            _new_lead_foreign_key,
            "leads",
            ["lead_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    email_history = sa.table(
        "email_history",
        sa.column("lead_id", sa.Integer()),
    )
    has_unlinked_history = op.get_bind().execute(
        sa.select(sa.literal(1))
        .select_from(email_history)
        .where(email_history.c.lead_id.is_(None))
        .limit(1)
    ).first()
    if has_unlinked_history is not None:
        raise RuntimeError(
            "Cannot downgrade while email history contains records with no linked lead."
        )

    with op.batch_alter_table(
        "email_history",
        naming_convention=_foreign_key_naming,
    ) as batch_op:
        batch_op.drop_constraint(_new_lead_foreign_key, type_="foreignkey")
        batch_op.alter_column(
            "lead_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.create_foreign_key(
            _old_lead_foreign_key,
            "leads",
            ["lead_id"],
            ["id"],
            ondelete="CASCADE",
        )
