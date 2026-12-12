import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.exc import IntegrityError


MIGRATION_PATH = (
    Path(__file__).parents[1]
    / "alembic"
    / "versions"
    / "20261212_007_lead_validation_status_constraint.py"
)
spec = importlib.util.spec_from_file_location(
    "lead_validation_status_migration",
    MIGRATION_PATH,
)
assert spec is not None and spec.loader is not None
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def run_migration(connection, operation) -> None:
    with Operations.context(MigrationContext.configure(connection)):
        operation()


def test_migration_normalizes_legacy_statuses_before_adding_constraint() -> None:
    engine = sa.create_engine("sqlite://")
    metadata = sa.MetaData()
    leads = sa.Table(
        "leads",
        metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email_validation_status", sa.String(30), nullable=False),
    )
    metadata.create_all(engine)

    with engine.begin() as connection:
        connection.execute(
            leads.insert(),
            [
                {"id": 1, "email_validation_status": "unverified"},
                {"id": 2, "email_validation_status": " VALID "},
                {"id": 3, "email_validation_status": "legacy-status"},
            ],
        )
        run_migration(connection, migration.upgrade)

        statuses = connection.execute(
            sa.select(leads.c.id, leads.c.email_validation_status).order_by(leads.c.id)
        ).all()
        assert statuses == [
            (1, "unverified"),
            (2, "valid"),
            (3, "unverified"),
        ]
        with pytest.raises(IntegrityError):
            connection.execute(
                leads.insert().values(id=4, email_validation_status="legacy-status")
            )

    with engine.begin() as connection:
        run_migration(connection, migration.downgrade)
    engine.dispose()
