"""The SDK owns tests/fixtures/dagster-event-log-schema.sql: Dagster's event log tables.

The platform reads a workspace's Dagster event log when a deployment activates on the engine, and
backend-next's integration test plans that read against this schema. It is Dagster's own
definition, rendered for PostgreSQL at the Dagster version the SDK pins, so the test proves the
plan the real database has. Regenerate it with:

    SEGMENTSTREAM_UPDATE_FIXTURES=1 pnpm run test:pipeline-sdk -- \
        tests/test_dagster_event_log_fixture.py

@legacy pipeline-engine.dagster-materialization-import
"""

import os
from pathlib import Path

import dagster
from dagster._core.storage.event_log.schema import AssetKeyTable, SqlEventLogStorageTable
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/dagster-event-log-schema.sql"


def rendered() -> str:
    dialect = postgresql.dialect()
    statements = [
        f"-- Dagster {dagster.__version__}: event_logs and asset_keys, as Dagster creates them."
    ]
    for table in (SqlEventLogStorageTable, AssetKeyTable):
        statements.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";")
        for index in sorted(table.indexes, key=lambda index: str(index.name)):
            statements.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
    return "\n".join(statements) + "\n"


def test_the_fixture_is_dagsters_own_schema():
    expected = rendered()
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(expected)
    assert FIXTURE.read_text() == expected
