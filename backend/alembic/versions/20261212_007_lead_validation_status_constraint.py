"""Constrain system-managed email validation statuses.

Revision ID: 20261212_007
Revises: 20261212_006
Create Date: 2026-12-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261212_007"
down_revision: Union[str, Sequence[str], None] = "20261212_006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_constraint_name = "ck_leads_email_validation_status"
_allowed_statuses = "'valid', 'invalid', 'unverified'"


def upgrade() -> None:
    op.execute(
        sa.text(
            f"""
            UPDATE leads
            SET email_validation_status = CASE
                WHEN lower(trim(email_validation_status)) IN ({_allowed_statuses})
                    THEN lower(trim(email_validation_status))
                ELSE 'unverified'
            END
            WHERE email_validation_status IS NULL
                OR email_validation_status != lower(trim(email_validation_status))
                OR lower(trim(email_validation_status)) NOT IN ({_allowed_statuses})
            """
        )
    )
    with op.batch_alter_table("leads") as batch_op:
        batch_op.create_check_constraint(
            _constraint_name,
            f"email_validation_status IN ({_allowed_statuses})",
        )


def downgrade() -> None:
    with op.batch_alter_table("leads") as batch_op:
        batch_op.drop_constraint(_constraint_name, type_="check")
