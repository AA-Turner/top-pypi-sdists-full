import sqlite3

MEASUREMENT_BUFFER_SCHEMA_VERSION = 1
UNVERSIONED_SCHEMA_VERSION = 0

_SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS buffered_measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        connector_key TEXT NOT NULL,
        dataset_key_type TEXT NOT NULL CHECK (dataset_key_type IN ('id', 'ref_name')),
        dataset_key_value TEXT NOT NULL,
        observed_at_us INTEGER NOT NULL,
        value TEXT NOT NULL,
        request_key TEXT,
        parked_reason TEXT,
        parked_at_us INTEGER,
        CHECK (parked_reason IS NULL OR request_key IS NOT NULL),
        CHECK ((parked_reason IS NULL) = (parked_at_us IS NULL))
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS buffered_measurements_unassigned_observation
    ON buffered_measurements (
        connector_key, dataset_key_type, dataset_key_value, observed_at_us
    )
    WHERE request_key IS NULL
    """,
    """
    CREATE INDEX IF NOT EXISTS buffered_measurements_request
    ON buffered_measurements (connector_key, request_key)
    """,
)


class MeasurementBufferSchemaVersionError(Exception):
    pass


def setup_measurement_buffer_schema(*, connection: sqlite3.Connection) -> None:
    stored_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if stored_version not in (
        UNVERSIONED_SCHEMA_VERSION,
        MEASUREMENT_BUFFER_SCHEMA_VERSION,
    ):
        raise MeasurementBufferSchemaVersionError(
            f"measurement buffer schema version {stored_version} is not supported, expected {MEASUREMENT_BUFFER_SCHEMA_VERSION}"
        )
    for statement in _SCHEMA_STATEMENTS:
        connection.execute(statement)
    connection.execute(f"PRAGMA user_version = {MEASUREMENT_BUFFER_SCHEMA_VERSION}")
