import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import event


MIGRATION_PATH = (
    Path(__file__).parents[1]
    / "alembic"
    / "versions"
    / "20261212_006_preserve_email_history.py"
)
spec = importlib.util.spec_from_file_location("preserve_email_history_migration", MIGRATION_PATH)
assert spec is not None and spec.loader is not None
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def create_legacy_database():
    engine = sa.create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    metadata = sa.MetaData()
    leads = sa.Table(
        "leads",
        metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
    )
    history = sa.Table(
        "email_history",
        metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "lead_id",
            sa.Integer(),
            sa.ForeignKey("leads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("recipient_email", sa.String(320), nullable=False),
        sa.Column("subject", sa.String(500), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
    )
    metadata.create_all(engine)
    return engine, leads, history


def run_migration(connection, operation) -> None:
    with Operations.context(MigrationContext.configure(connection)):
        operation()


def test_migration_changes_lead_delete_to_set_null_and_preserves_history() -> None:
    engine, leads, history = create_legacy_database()
    with engine.begin() as connection:
        connection.execute(leads.insert().values(id=1))
        connection.execute(
            history.insert().values(
                id=1,
                lead_id=1,
                recipient_email="buyer@example.com",
                subject="Historical subject",
                status="Sent",
            )
        )
        run_migration(connection, migration.upgrade)
        connection.execute(leads.delete().where(leads.c.id == 1))

        retained = connection.execute(sa.select(history)).mappings().one()
        assert retained["lead_id"] is None
        assert retained["recipient_email"] == "buyer@example.com"
        assert retained["subject"] == "Historical subject"
        assert retained["status"] == "Sent"


def test_downgrade_refuses_to_orphan_or_discard_retained_history() -> None:
    engine, leads, history = create_legacy_database()
    with engine.begin() as connection:
        connection.execute(leads.insert().values(id=1))
        connection.execute(
            history.insert().values(
                id=1,
                lead_id=1,
                recipient_email="buyer@example.com",
                subject="Historical subject",
                status="Sent",
            )
        )
        run_migration(connection, migration.upgrade)
        connection.execute(leads.delete().where(leads.c.id == 1))

        with pytest.raises(RuntimeError, match="no linked lead"):
            run_migration(connection, migration.downgrade)


def test_downgrade_restores_legacy_constraints_when_reversible() -> None:
    engine, _leads, _history = create_legacy_database()
    with engine.begin() as connection:
        run_migration(connection, migration.upgrade)
        run_migration(connection, migration.downgrade)

        columns = {
            row["name"]: row
            for row in connection.exec_driver_sql(
                "PRAGMA table_info(email_history)"
            ).mappings()
        }
        foreign_keys = connection.exec_driver_sql(
            "PRAGMA foreign_key_list(email_history)"
        ).mappings().all()
        assert columns["lead_id"]["notnull"] == 1
        assert foreign_keys[0]["on_delete"] == "CASCADE"
