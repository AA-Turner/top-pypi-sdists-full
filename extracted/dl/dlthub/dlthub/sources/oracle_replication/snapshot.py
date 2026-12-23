from typing import (
    Any,
    Callable,
    Dict,
    Iterator,
    List,
    Literal,
    Optional,
    Tuple,
    Type,
    Union,
    cast,
)

import dlt
from dlt.common.configuration.specs import ConnectionStringCredentials
from dlt.common.libs.sql_alchemy import Engine, MetaData, Table, sa
from dlt.common.schema.typing import TColumnSchema, TTableSchemaColumns
from dlt.common.typing import TDataItem
from dlt.extract import DltResource
from dlt.sources.sql_database import sql_table
from dlt.sources.sql_database.helpers import TableLoader

from .connection import pin_session_settings
from .exceptions import SnapshotLimitException, SnapshotTooOldException, ValueConversionException
from .helpers import DELETED_TS_COLUMN, SCN_COLUMN, TableInfo, meta_columns
from .schema_types import SIGNED_YEAR_KINDS, OracleColumn, column_kind

TBackend = Literal["python", "pyarrow"]

SNAPSHOT_TOO_OLD_CODES = ("ORA-01555", "ORA-01466")
"""Undo is gone, or the table changed after the snapshot SCN."""

MERGE_HINTS = ("hard_delete", "dedup_sort")
"""Column hints of the meta columns that only the `merge` write disposition applies."""


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _quote(name: str) -> str:
    # sa.text reads `:name` as a bind parameter even inside quotes, `\\:` keeps the colon literal
    return _quote_identifier(name).replace(":", "\\:")


def _interval_ym(column: str) -> str:
    return (
        f"CASE WHEN {column} IS NOT NULL THEN"
        f" CASE WHEN {column} < INTERVAL '0-0' YEAR TO MONTH THEN '-' END"
        f" || 'P' || ABS(EXTRACT(YEAR FROM {column})) || 'Y'"
        f" || ABS(EXTRACT(MONTH FROM {column})) || 'M' END"
    )


def _interval_ds(column: str) -> str:
    return (
        f"CASE WHEN {column} IS NOT NULL THEN"
        f" CASE WHEN {column} < INTERVAL '0' DAY THEN '-' END"
        f" || 'P' || ABS(EXTRACT(DAY FROM {column})) || 'DT'"
        f" || ABS(EXTRACT(HOUR FROM {column})) || 'H'"
        f" || ABS(EXTRACT(MINUTE FROM {column})) || 'M'"
        f" || RTRIM(TO_CHAR(ABS(EXTRACT(SECOND FROM {column})), 'FM999999990.999999999'), '.')"
        " || 'S' END"
    )


def _select_expression(
    column: OracleColumn, quote: Callable[[str], str] = _quote_identifier
) -> str:
    # python-oracledb drops the offset of TIMESTAMP WITH TIME ZONE and reads LOCAL TIME ZONE in the
    # database time zone, so both are converted to UTC. intervals load as ISO 8601
    quoted = quote(column.name)
    kind = column_kind(column)
    if kind in ("timestamp_tz", "timestamp_ltz"):
        return f"SYS_EXTRACT_UTC({quoted})"
    if kind == "interval_ym":
        return _interval_ym(quoted)
    if kind == "interval_ds":
        return _interval_ds(quoted)
    return quoted


def _label(expression: sa.ColumnElement[Any], name: str) -> sa.Label[Any]:
    # a quoted label keeps the Oracle name as the result key
    return expression.label(sa.sql.quoted_name(name, quote=True))


def build_snapshot_query(table: TableInfo, schema: str, scn: int) -> sa.Select[Any]:
    """Selects the replicated columns as of `scn`, keyed and formatted like replication."""
    scn_param = sa.bindparam("scn", scn, type_=sa.Integer())
    source = sa.text(f"{_quote(schema)}.{_quote(table.name)} AS OF SCN :scn").bindparams(scn_param)
    columns = [_label(sa.literal_column(_select_expression(c)), c.name) for c in table.columns]
    columns.append(_label(scn_param, SCN_COLUMN))
    columns.append(
        _label(sa.literal_column("CAST(NULL AS TIMESTAMP WITH TIME ZONE)"), DELETED_TS_COLUMN)
    )
    # labels, not a textual select: SQLAlchemy 2.0 would key that by the cursor names, which it
    # reads as lower case
    return sa.select(*columns).select_from(source)


def _fixed_query(query: sa.Select[Any]) -> Callable[..., Any]:
    """Query adapter that replaces the select dlt built with `query`."""

    def adapter(select: Any, table: Table, *args: Any) -> Any:
        return query

    return adapter


def find_year_before_christ(
    engine: Engine, schema: str, table: TableInfo, scn: int
) -> Optional[Tuple[str, str]]:
    """Returns a column of `table` with a year BC as of `scn` and that value, as text."""
    source = f"{_quote(schema)}.{_quote(table.name)} AS OF SCN :scn"
    with engine.connect() as connection:
        for column in table.columns:
            kind = column_kind(column)
            if kind not in SIGNED_YEAR_KINDS:
                continue
            expression = _select_expression(column, _quote)
            text_format = "SYYYY-MM-DD HH24:MI:SS" + ("" if kind == "date" else ".FF6")
            value = connection.execute(
                sa.text(
                    f"SELECT TO_CHAR({expression}, '{text_format}') FROM {source}"
                    f" WHERE {expression} < TIMESTAMP '0001-01-01 00:00:00'"
                    " FETCH FIRST 1 ROWS ONLY"
                ),
                {"scn": scn},
            ).scalar()
            if value is not None:
                return column.name, value
    return None


def _snapshot_loader(
    schema: str, table: TableInfo, scn: int, on_extract: Optional[Callable[[], None]]
) -> Type[TableLoader]:
    class SnapshotTableLoader(TableLoader):
        def load_rows(self, backend_kwargs: Optional[Dict[str, Any]] = None) -> Iterator[TDataItem]:
            if on_extract is not None:
                # runs inside the extract step, whose state is kept only when the step succeeds
                on_extract()
            empty = True
            try:
                for item in super().load_rows(backend_kwargs):
                    empty = False
                    yield item
            except sa.exc.DatabaseError as e:
                code = next((c for c in SNAPSHOT_TOO_OLD_CODES if c in str(e.orig)), None)
                if code is None:
                    raise
                raise SnapshotTooOldException(table.name, scn, code) from e
            except ValueError as e:
                # python-oracledb cannot fetch a year BC into a datetime and does not name the
                # column, so it is looked up
                found = find_year_before_christ(self.engine, schema, table, scn)
                if found is None:
                    raise
                raise ValueConversionException(table.name, found[0], found[1], None, scn) from e
            if empty:
                # dlt truncates a replace table without rows only when it belongs to the resource,
                # and replication runs assign the table to the replication resource
                yield dlt.mark.materialize_table_schema()

    return SnapshotTableLoader


def _snapshot_metadata(schema: str, table: TableInfo, hard_delete: bool) -> MetaData:
    """A table of the replicated and meta columns, so `sql_table` does not reflect.

    Reflection skips invisible columns, whose hints dlt would then drop, and warns about types it
    does not know. The column types are loose: the dlt hints set the loaded types. Table and
    columns keep their Oracle names, so snapshot and replication load to the same table under a
    case sensitive naming convention.
    """
    metadata = MetaData(schema=schema)
    columns = [
        sa.Column(c.name, sa.String(), primary_key=c.name in table.primary_key)
        for c in table.columns
    ]
    columns.extend(sa.Column(name, sa.String()) for name in meta_columns(hard_delete))
    sa.Table(table.name, metadata, *columns)
    return metadata


class SnapshotResource(DltResource):
    """The resource of a snapshot, which refuses `add_limit`: the snapshot records the start
    position of its whole table. dlt clones resources with their class, so copies refuse it too."""

    def add_limit(
        self,
        max_items: Optional[int] = None,
        max_time: Optional[float] = None,
        count_rows: Optional[bool] = False,
    ) -> "SnapshotResource":
        if max_items is None and max_time is None:
            return self
        raise SnapshotLimitException(self.name)


def snapshot_table(
    credentials: Union[ConnectionStringCredentials, Engine],
    schema: str,
    table: TableInfo,
    scn: int,
    hints: TTableSchemaColumns,
    backend: TBackend = "python",
    hard_delete: bool = True,
    metadata: Optional[MetaData] = None,
    on_extract: Optional[Callable[[], None]] = None,
) -> DltResource:
    """Loads `table` as of `scn` with `sql_table`, with the column hints of replication.

    `sql_table` creates the engine from `credentials` and disposes it after reading the table; an
    engine passed instead is left open. `on_extract` is called when the resource starts reading
    the table, also when it has no rows.
    """
    columns: List[TColumnSchema] = [{**hint, "name": name} for name, hint in hints.items()]
    # replication adds the merge hints, a replace table would ignore them with a warning
    columns.extend(
        cast(TColumnSchema, {k: v for k, v in hint.items() if k not in MERGE_HINTS})
        for hint in meta_columns(hard_delete).values()
    )
    if metadata is None:
        metadata = _snapshot_metadata(schema, table, hard_delete)
    resource = sql_table(
        credentials,
        table=table.name,
        schema=schema,
        metadata=metadata,
        backend="sqlalchemy" if backend == "python" else "pyarrow",
        reflection_level="full",
        included_columns=[c.name for c in table.columns] + list(meta_columns(hard_delete)),
        query_adapter_callback=_fixed_query(build_snapshot_query(table, schema, scn)),
        table_loader_class=_snapshot_loader(schema, table, scn, on_extract),
        engine_adapter_callback=pin_session_settings,
        # replace also drops rows deleted while the table was not replicated, see the README;
        # the dict form keeps the resource state, the shorthand resets a replication named like
        # the table
        write_disposition={"disposition": "replace", "exclude_resource_state": True},
        primary_key=list(table.primary_key),
    )
    resource.apply_hints(columns=columns)
    # checked when the limit is set: dlt 1.33 never starts a resource limited to 0 items
    resource.__class__ = SnapshotResource
    return resource
