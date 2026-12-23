"""Replicates Oracle tables with LogMiner: an initial snapshot, then committed changes.

Before the first run, as a DBA: enable ARCHIVELOG, minimal supplemental logging, (ALL) COLUMNS
logging on each table and grant the mining privileges; `init_replication` names every missing
step with the statement that fixes it.
"""

import dlt
from dlt.sources.credentials import ConnectionStringCredentials

from dlthub.sources.oracle_replication import (
    init_replication,
    replication_resource,
    uninitialized_tables,
)

TABLES = ["ORDERS", "ITEMS"]


def replicate(credentials: ConnectionStringCredentials, schema_name: str) -> None:
    """Loads the tables once, then on every run the changes committed since the last run.

    The same code runs every time; schedule it well within the redo retention of the database.
    """
    pipeline = dlt.pipeline("oracle_replication", destination="duckdb")
    # tables without a start position get a snapshot, which replaces their rows and records the
    # position in the state; it runs on its own, before replication
    missing = uninitialized_tables(pipeline, TABLES)
    if missing:
        pipeline.run(init_replication(credentials, schema_name, missing, initial_snapshot=True))
    pipeline.run(replication_resource(credentials, schema_name, TABLES).add_limit(max_time=600))


if __name__ == "__main__":
    local = ConnectionStringCredentials(
        "oracle+oracledb://cdc:cdc@localhost:1521/?service_name=FREEPDB1"
    )
    replicate(local, "APP")
