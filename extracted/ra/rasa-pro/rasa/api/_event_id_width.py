"""Facts about the width of ``events.id`` shared by the store and the migration tool."""

from __future__ import annotations

import sqlalchemy as sa
import structlog

from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()

EVENTS_TABLE_NAME = "events"
POSTGRESQL_DIALECT = "postgresql"
MYSQL_DIALECTS = frozenset({"mysql", "mariadb"})
MIGRATABLE_DIALECTS = frozenset({POSTGRESQL_DIALECT}) | MYSQL_DIALECTS
MIGRATION_COMMAND = "python -m rasa.api.tracker.migrate_event_ids"
DATABASE_URL_ENV_VAR = "TRACKER_DB_URL"


class EventIdColumnNotFoundError(RasaException):
    """Raised when the events table has no ``id`` column."""


def events_id_is_64_bit(inspector: sa.Inspector) -> bool:
    """Return whether the ``id`` column of the events table is a 64-bit integer.

    Raises:
        EventIdColumnNotFoundError: When the events table has no ``id`` column.
    """
    id_column = next(
        (
            column
            for column in inspector.get_columns(EVENTS_TABLE_NAME)
            if column["name"] == "id"
        ),
        None,
    )
    if id_column is None:
        raise EventIdColumnNotFoundError(
            f"The '{EVENTS_TABLE_NAME}' table has no 'id' column."
        )
    return isinstance(id_column["type"], sa.BigInteger)


def warn_if_event_ids_are_32_bit(
    engine: sa.Engine, *, component: str = "sql_tracker_store"
) -> None:
    """Warn when ``events.id`` is 32-bit on a database where that can overflow.

    Runs at startup, so a failed check is logged at debug level and never raised.
    Only PostgreSQL, MySQL and MariaDB are checked. SQLite and Oracle cannot overflow
    at 2^31, and the migration tool has no plan for any other database.

    Args:
        engine: Engine of the database that holds the ``events`` table.
        component: Prefix of the log event keys, naming the store that owns the
            table (the tracker store and the event broker each have one).
    """
    if engine.dialect.name not in MIGRATABLE_DIALECTS:
        return

    try:
        inspector = sa.inspect(engine)
        if not inspector.has_table(EVENTS_TABLE_NAME) or events_id_is_64_bit(inspector):
            return
    except (sa.exc.SQLAlchemyError, EventIdColumnNotFoundError) as error:
        structlogger.debug(f"{component}.events_id_check_failed", error=str(error))
        return

    structlogger.warning(
        f"{component}.events_id_is_32_bit",
        event_info=(
            "events.id is a 32-bit column, so inserts fail once ids reach "
            f"2,147,483,647. Stop Rasa, set {DATABASE_URL_ENV_VAR} to the database "
            f"URL, then run `{MIGRATION_COMMAND}` to print the migration plan. "
            "Add --apply to run it. See the tracker store documentation for the "
            "full steps."
        ),
    )
