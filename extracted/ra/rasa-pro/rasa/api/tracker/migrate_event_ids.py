"""Widen an existing ``events.id`` column to a 64-bit integer.

Tables created before the change use a 32-bit ``id``. On PostgreSQL the sequence
then stops at 2,147,483,647 and inserts fail. Run this tool against the tracker
store database while Rasa is stopped. Without ``--apply`` it only prints the plan::

    python -m rasa.api.tracker.migrate_event_ids
    python -m rasa.api.tracker.migrate_event_ids --apply

The database is a SQLAlchemy URL read from the ``TRACKER_DB_URL`` environment
variable. It is not a command-line argument, because arguments are visible to other
users in the process list and the URL contains the password.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional, Sequence

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict

from rasa.api._event_id_width import (
    DATABASE_URL_ENV_VAR,
    EVENTS_TABLE_NAME,
    MYSQL_DIALECTS,
    POSTGRESQL_DIALECT,
    events_id_is_64_bit,
)
from rasa.api.tracker.v1.sql import create_engine_kwargs
from rasa.shared.exceptions import RasaException

MAX_BIGINT = 9223372036854775807
LOCK_TIMEOUT = "10s"
NO_OVERFLOW_DIALECTS = frozenset({"sqlite", "oracle"})


class EventsTableNotFoundError(RasaException):
    """Raised when the database has no ``events`` table to migrate."""


class MigrationPlan(BaseModel):
    """SQL statements that widen ``events.id``, plus notes for the operator.

    The plan is built from what the database looks like at that moment. Build one
    before applying to see what would run, and build another afterwards to confirm
    the migration worked.

    Attributes:
        dialect: SQLAlchemy dialect name of the database.
        statements: SQL to run, in order. Empty means there is nothing to run: the
            id is already 64-bit, the database cannot overflow, or the dialect needs
            manual steps (see ``notes``).
        notes: Messages for the operator, such as downtime and disk requirements.
    """

    model_config = ConfigDict(frozen=True)

    dialect: str
    statements: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def needs_migration(self) -> bool:
        """Return whether applying this plan changes the database."""
        return bool(self.statements)


def build_plan(
    dialect_name: str,
    *,
    id_is_64_bit: bool,
    sequence_name: Optional[str] = None,
    sequence_cycles: bool = False,
    table_size: Optional[str] = None,
) -> MigrationPlan:
    """Build the migration plan for one dialect without touching the database.

    Args:
        dialect_name: SQLAlchemy dialect name, such as ``postgresql``.
        id_is_64_bit: Whether ``events.id`` is already a 64-bit integer.
        sequence_name: Qualified name of the sequence that owns ``events.id``
            (PostgreSQL only).
        sequence_cycles: Whether that sequence is set to cycle (PostgreSQL only).
        table_size: Human-readable size of the table and its indexes, reported so
            the operator can check free disk space (PostgreSQL only).

    Returns:
        The plan. Statements run in order, and each is empty when nothing is needed.

    Raises:
        RasaException: For PostgreSQL when the id has no owned sequence, because
            widening the column without its sequence would break inserts.
    """
    if id_is_64_bit:
        return MigrationPlan(
            dialect=dialect_name,
            notes=("events.id is already 64-bit; no migration needed.",),
        )
    if dialect_name == POSTGRESQL_DIALECT:
        return _postgresql_plan(sequence_name, sequence_cycles, table_size)
    if dialect_name in MYSQL_DIALECTS:
        return _mysql_plan(dialect_name)
    if dialect_name in NO_OVERFLOW_DIALECTS:
        return MigrationPlan(
            dialect=dialect_name,
            notes=(
                f"{dialect_name}: no migration needed, its integer id cannot "
                "overflow at 2^31.",
            ),
        )
    return MigrationPlan(
        dialect=dialect_name,
        notes=(
            f"Unsupported dialect '{dialect_name}': migrate events.id to a 64-bit "
            "integer manually, together with any sequence that feeds it.",
        ),
    )


def plan_for_engine(engine: sa.Engine) -> MigrationPlan:
    """Inspect the database behind ``engine`` and return its migration plan.

    Raises:
        EventsTableNotFoundError: When the database has no ``events`` table.
    """
    inspector = sa.inspect(engine)
    if not inspector.has_table(EVENTS_TABLE_NAME):
        raise EventsTableNotFoundError(
            f"No '{EVENTS_TABLE_NAME}' table found; nothing to migrate."
        )

    dialect_name = engine.dialect.name
    id_is_64_bit = events_id_is_64_bit(inspector)
    if dialect_name != POSTGRESQL_DIALECT or id_is_64_bit:
        return build_plan(dialect_name, id_is_64_bit=id_is_64_bit)

    sequence_name, sequence_cycles = _postgresql_sequence(engine)
    table_size = _postgresql_table_size(engine)
    return build_plan(
        dialect_name,
        id_is_64_bit=False,
        sequence_name=sequence_name,
        sequence_cycles=sequence_cycles,
        table_size=table_size,
    )


def apply_plan(engine: sa.Engine, plan: MigrationPlan) -> None:
    """Run ``plan`` in one transaction.

    On PostgreSQL the transaction fails fast if the table lock cannot be taken, rather
    than queueing behind running queries.
    """
    with engine.begin() as connection:
        if plan.dialect == POSTGRESQL_DIALECT:
            connection.exec_driver_sql(f"SET LOCAL lock_timeout = '{LOCK_TIMEOUT}'")
        for statement in plan.statements:
            connection.exec_driver_sql(statement)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print the migration plan for ``TRACKER_DB_URL`` and apply it with ``--apply``.

    Returns:
        ``0`` on success, ``1`` when the events table is missing, the database
        rejects a statement, or the migration cannot be planned.
    """
    args = _parse_args(argv)
    url = sa.engine.make_url(os.environ[DATABASE_URL_ENV_VAR])
    engine = sa.create_engine(url, **create_engine_kwargs(url))
    try:
        plan = plan_for_engine(engine)
        _print_plan(plan)
        if not plan.needs_migration:
            return 0
        if not args.apply:
            print("Dry run: nothing changed. Re-run with --apply to execute.")
            return 0
        try:
            apply_plan(engine, plan)
        except sa.exc.SQLAlchemyError as error:
            raise _apply_failure(engine, error) from error
        _verify_migrated(engine)
        print("Migration applied.")
        return 0
    except RasaException as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except sa.exc.SQLAlchemyError as error:
        print(f"Error: {_database_message(error)}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


def _apply_failure(engine: sa.Engine, error: sa.exc.SQLAlchemyError) -> RasaException:
    """Describe a failed apply by asking the database what state it is in now.

    The error alone cannot tell whether the commit reached the server, so the
    plan is rebuilt from the database before the operator is told anything.
    """
    reason = _database_message(error)
    try:
        still_pending = plan_for_engine(engine).needs_migration
    except (RasaException, sa.exc.SQLAlchemyError) as recheck_error:
        return RasaException(
            f"The migration failed ({reason}), and checking the database afterwards "
            f"failed too ({_database_message(recheck_error)}). The database state is "
            "unknown. Check events.id before you start Rasa."
        )
    if still_pending:
        return RasaException(f"The migration failed and nothing was changed: {reason}")
    return RasaException(
        f"The migration was applied, but the command then failed: {reason}. "
        "events.id is now 64-bit."
    )


def _database_message(error: sa.exc.SQLAlchemyError) -> str:
    """Return the driver's own message, without SQLAlchemy's SQL and help link."""
    return str(getattr(error, "orig", None) or error).strip()


def _verify_migrated(engine: sa.Engine) -> None:
    """Raise when a fresh look at the database still finds statements to run."""
    if plan_for_engine(engine).needs_migration:
        raise RasaException("events.id is still 32-bit after applying the plan.")


def _postgresql_plan(
    sequence_name: Optional[str],
    sequence_cycles: bool,
    table_size: Optional[str],
) -> MigrationPlan:
    if sequence_name is None:
        raise RasaException(
            "events.id has no owned sequence, so it cannot be widened safely. "
            "Migrate it manually."
        )

    statements: list[str] = []
    if sequence_cycles:
        statements.append(f"ALTER SEQUENCE {sequence_name} NO CYCLE")
    statements.append(f"ALTER SEQUENCE {sequence_name} AS bigint MAXVALUE {MAX_BIGINT}")
    statements.append(f"ALTER TABLE {EVENTS_TABLE_NAME} ALTER COLUMN id TYPE bigint")

    notes = [
        "Stop Rasa before applying: the column change rewrites the table and blocks "
        "reads and writes while it runs.",
    ]
    if table_size is not None:
        notes.append(
            f"The table and its indexes use {table_size}. The rewrite needs about "
            "that much free disk space."
        )
    return MigrationPlan(
        dialect=POSTGRESQL_DIALECT,
        statements=tuple(statements),
        notes=tuple(notes),
    )


def _mysql_plan(dialect_name: str) -> MigrationPlan:
    return MigrationPlan(
        dialect=dialect_name,
        statements=(
            f"ALTER TABLE {EVENTS_TABLE_NAME} MODIFY id BIGINT NOT NULL AUTO_INCREMENT",
        ),
        notes=(
            "Stop Rasa before applying: the column change rebuilds the table and "
            "blocks writes while it runs.",
        ),
    )


def _postgresql_sequence(engine: sa.Engine) -> tuple[Optional[str], bool]:
    with engine.connect() as connection:
        sequence_name = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": EVENTS_TABLE_NAME},
        ).scalar_one()
        if sequence_name is None:
            return None, False
        sequence_cycles = connection.execute(
            sa.text(
                "SELECT seqcycle FROM pg_sequence "
                "WHERE seqrelid = CAST(:sequence_name AS regclass)"
            ),
            {"sequence_name": sequence_name},
        ).scalar_one()
    return sequence_name, bool(sequence_cycles)


def _postgresql_table_size(engine: sa.Engine) -> str:
    with engine.connect() as connection:
        return connection.execute(
            sa.text("SELECT pg_size_pretty(pg_total_relation_size(:table_name))"),
            {"table_name": EVENTS_TABLE_NAME},
        ).scalar_one()


def _print_plan(plan: MigrationPlan) -> None:
    print(f"Dialect: {plan.dialect}")
    for note in plan.notes:
        print(f"Note: {note}")
    for statement in plan.statements:
        print(f"SQL: {statement};")


def _parse_args(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Widen the events.id column to a 64-bit integer."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Run the plan. Without this flag the tool only prints it.",
    )
    args = parser.parse_args(argv)
    if not os.environ.get(DATABASE_URL_ENV_VAR):
        parser.error(f"set the {DATABASE_URL_ENV_VAR} environment variable")
    return args


if __name__ == "__main__":
    sys.exit(main())
