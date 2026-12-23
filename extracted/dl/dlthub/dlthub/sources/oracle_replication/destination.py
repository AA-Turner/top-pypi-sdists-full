from typing import List, Optional, Sequence, Set, Tuple

import dlt
from dlt.common.arithmetics import DEFAULT_NUMERIC_PRECISION, DEFAULT_NUMERIC_SCALE
from dlt.common.configuration.container import Container
from dlt.common.pipeline import PipelineContext
from dlt.common.schema import Schema
from dlt.common.schema.typing import TColumnSchema, TTableSchemaColumns
from dlt.common.schema.utils import get_dlt_prefix_by_naming_convetion, is_dlt_table_or_column
from dlt.extract.source import SourceSchemaInjectableContext

from .exceptions import (
    IncompatibleColumnTypeException,
    NotNullColumnGoneException,
    NullInNotNullColumnException,
    SnapshotSchemaNotFoundException,
)
from .helpers import RowChange, TableInfo
from .schema_types import (
    COLUMN_TYPE_HINTS,
    column_type_fits,
    format_column_type,
    format_oracle_type,
)


def get_destination_schema(
    snapshot_pipeline: Optional[dlt.Pipeline], first_run: bool
) -> Optional[Schema]:
    """Returns the schema of the tables loaded before, None outside of a pipeline run.

    The first run takes the schema of `snapshot_pipeline` if given, later runs the schema of the
    running pipeline.
    """
    if first_run and snapshot_pipeline is not None:
        if not snapshot_pipeline.default_schema_name:
            raise SnapshotSchemaNotFoundException(snapshot_pipeline.pipeline_name)
        return snapshot_pipeline.default_schema
    container = Container()
    if not container[PipelineContext].is_active() or SourceSchemaInjectableContext not in container:
        return None
    pipeline = dlt.current.pipeline()
    # the source schema of a resource is a copy without data tables
    schema_name = dlt.current.source_schema().name
    return pipeline.schemas[schema_name] if schema_name in pipeline.schemas else None


def keep_destination_types(
    table: TableInfo,
    hints: TTableSchemaColumns,
    user_columns: Optional[TTableSchemaColumns],
    schema: Optional[Schema],
) -> Tuple[TTableSchemaColumns, List[str]]:
    """Gives columns loaded before their destination types; returns the hints and warnings.

    A type that may not fit raises unless a `columns` hint sets it; a `nullable: True` hint wins
    over a NOT NULL destination column; NOT NULL destination columns that are no longer
    replicated raise.
    """
    if schema is None:
        return hints, []
    table_name = schema.naming.normalize_table_identifier(table.name)
    if table_name not in schema.tables:
        return hints, []
    existing = schema.get_table_columns(table_name)
    by_name = {column.name: column for column in table.columns}
    kept = dict(hints)
    for name, hint in hints.items():
        column = existing.get(schema.naming.normalize_identifier(name))
        if not column or not column.get("data_type"):
            continue
        user_hint = (user_columns or {}).get(name, {})
        keeps_not_null = column.get("nullable") is False and "nullable" not in user_hint
        if "data_type" in user_hint:
            # the user's type is used as it is, NOT NULL in the destination stays
            if keeps_not_null:
                kept[name] = {**hint, "nullable": False}
            continue
        if not column_type_fits(
            column, by_name[name], (DEFAULT_NUMERIC_PRECISION, DEFAULT_NUMERIC_SCALE)
        ):
            raise IncompatibleColumnTypeException(
                table.name, name, format_column_type(column), format_oracle_type(by_name[name])
            )
        merged: TColumnSchema = {k: v for k, v in hint.items() if k not in COLUMN_TYPE_HINTS}  # type: ignore[assignment]
        for key in COLUMN_TYPE_HINTS:
            if column.get(key) is not None:
                merged[key] = column[key]  # type: ignore[literal-required]
        if keeps_not_null:
            merged["nullable"] = False
        kept[name] = merged
    source = {schema.naming.normalize_identifier(column.name) for column in table.columns}
    dlt_prefix = get_dlt_prefix_by_naming_convetion(schema.naming)
    gone = sorted(
        name
        for name in existing
        if name not in source and not is_dlt_table_or_column(name, dlt_prefix)
    )
    gone_not_null = [name for name in gone if existing[name].get("nullable") is False]
    if gone_not_null:
        raise NotNullColumnGoneException(table.name, gone_not_null)
    warnings = []
    if gone:
        warnings.append(
            f"Columns {', '.join(gone)} of {table.name} are no longer replicated: they stay in"
            " the destination and new rows get NULL."
        )
    return kept, warnings


def not_null_columns(hints: TTableSchemaColumns) -> Set[str]:
    return {name for name, hint in hints.items() if hint.get("nullable") is False}


def check_not_null(changes: Sequence[RowChange], not_null: Set[str]) -> None:
    """Raises for NULL in a NOT NULL destination column; deleted rows are not checked."""
    for change in changes:
        if change.deleted_ts is not None:
            continue
        for name in not_null:
            if change.values.get(name) is None:
                raise NullInNotNullColumnException(change.table, name, change.xid)
