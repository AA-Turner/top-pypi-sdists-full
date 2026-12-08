"""What destinations and their dbt adapters do differently, where the report depends on it."""

from typing import Any, Dict, Mapping, Optional, Set

from dlt.common import logger
from dlt.destinations.job_client_impl import SqlJobClientBase

# dbt adapter type -> materializations whose `rows_affected` is the rows the node wrote.
# DuckDB and Databricks never set it, views report -1 or nothing on every adapter
ROWS_AFFECTED_MEANS_ROWS: Dict[str, Set[str]] = {
    # psycopg2's rowcount of a create-table-as or of the last DML of an incremental run.
    # inferred from the adapter's code, not measured
    "postgres": {"table", "incremental"},
    # rows a create-table-as wrote, rows changed by insert and merge; scripts report nothing
    "bigquery": {"table", "incremental"},
    # rows changed by insert and merge; a create-table-as reports 1, so `table` is not listed
    "snowflake": {"incremental"},
}
SNOWFLAKE = "snowflake"
SNOWFLAKE_CREATE_TABLE_ROWS = 1
"""what Snowflake's cursor reports for a create-table-as, which also builds an incremental model
on its first run and on a full refresh"""
SNOWFLAKE_DML_ROWS = ("rows_inserted", "rows_updated")
"""fields of Snowflake's adapter response that tell the `1` of a written row from the `1` of a
create-table-as. dbt-snowflake 1.9 reports neither"""
MOTHERDUCK = "motherduck"


def _rows_affected(adapter_response: Mapping[str, Any]) -> Optional[int]:
    rows = adapter_response.get("rows_affected")
    # DB-API drivers give -1 for DDL and views
    if not isinstance(rows, int) or isinstance(rows, bool) or rows < 0:
        return None
    return rows


def rows_written(
    adapter_type: Optional[str], materialized: Optional[str], adapter_response: Mapping[str, Any]
) -> Optional[int]:
    """The adapter's `rows_affected` where it is the rows the node wrote, None otherwise."""
    if materialized not in ROWS_AFFECTED_MEANS_ROWS.get(adapter_type or "", ()):
        return None
    rows = _rows_affected(adapter_response)
    if adapter_type == SNOWFLAKE and rows == SNOWFLAKE_CREATE_TABLE_ROWS:
        if not any(adapter_response.get(name) for name in SNOWFLAKE_DML_ROWS):
            return None
    return rows


def sync_catalog(client: SqlJobClientBase) -> None:
    """Refreshes the catalog MotherDuck serves, synced from the service: it may not hold yet what
    dbt wrote through another connection. Best effort."""
    # other destinations read their catalog live
    if client.config.destination_type != MOTHERDUCK:
        return
    sql_client = client.sql_client
    try:
        sql_client.execute_sql(f"REFRESH DATABASE {sql_client.catalog_name()}")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"Could not refresh the MotherDuck catalog: {exc}")
