from typing import Any, List, Mapping, Optional, Sequence

from dlt.common.configuration.container import Container
from dlt.common.destination import DestinationCapabilitiesContext
from dlt.common.libs.pyarrow import get_py_arrow_datatype, pyarrow as pa
from dlt.common.schema.typing import TColumnType

from .exceptions import ValueConversionException
from .helpers import DELETED_TS_COLUMN, SCN_COLUMN, RowChange, TableInfo
from .schema_types import SIGNED_YEAR_KINDS, OracleColumn, column_kind, to_timestamp_tz

_CAST_KINDS = frozenset({"number", "double", "text", "rowid", "date", "timestamp", "timestamp_tz"})
"""Kinds whose MINE_VALUE text pyarrow casts with the same result as the python converters."""


def _convert_in_python(
    texts: Sequence[Optional[str]],
    column: OracleColumn,
    table: TableInfo,
    changes: Sequence[RowChange],
    arrow_type: Any,
) -> Any:
    convert = table.converters[column.name]
    values: List[Any] = []
    for text, change in zip(texts, changes):
        if text is None:
            values.append(None)
            continue
        try:
            values.append(convert(text))
        except (ValueError, ArithmeticError) as e:
            raise ValueConversionException(
                table.name, column.name, text, change.xid, change.commit_scn
            ) from e
    try:
        return pa.array(values, arrow_type)
    except (pa.ArrowInvalid, pa.ArrowTypeError, OverflowError):
        # error path only: find the first value that does not fit the arrow type
        for value, text, change in zip(values, texts, changes):
            if value is None or text is None:
                continue
            try:
                pa.array([value], arrow_type)
            except (pa.ArrowInvalid, pa.ArrowTypeError, OverflowError) as value_error:
                raise ValueConversionException(
                    table.name, column.name, text, change.xid, change.commit_scn
                ) from value_error
        raise


def _column_array(
    column: OracleColumn,
    dlt_type: TColumnType,
    table: TableInfo,
    changes: Sequence[RowChange],
    caps: DestinationCapabilitiesContext,
) -> Any:
    # a decimal without precision never gets here: `ensure_bounded_decimals` raises when the run
    # starts
    arrow_type = get_py_arrow_datatype(dlt_type, caps, "UTC")
    texts = [change.values[column.name] for change in changes]
    kind = column_kind(column)
    if kind in _CAST_KINDS:
        strings = pa.array(texts, pa.string())
        if kind in SIGNED_YEAR_KINDS:
            # the space before a year AD fails the cast, a year BC still fails and raises below
            strings = pa.compute.utf8_ltrim(strings, characters=" ")
        try:
            return strings.cast(arrow_type)
        except (pa.ArrowInvalid, pa.ArrowNotImplementedError):
            # the python converters name the value that does not convert
            pass
    return _convert_in_python(texts, column, table, changes, arrow_type)


def changes_to_arrow(
    changes: Sequence[RowChange], table: TableInfo, columns: Mapping[str, TColumnType]
) -> Any:
    """Converts the changes of one table column by column, with the values of `change_to_row`."""
    # the capabilities of the destination of the running pipeline, as in pg_replication
    caps = (
        Container().get(DestinationCapabilitiesContext)
        or DestinationCapabilitiesContext.generic_capabilities()
    )
    arrays = [_column_array(c, columns[c.name], table, changes, caps) for c in table.columns]
    names = [c.name for c in table.columns]
    arrays.append(pa.array([c.commit_scn for c in changes], pa.int64()))
    names.append(SCN_COLUMN)
    deleted = [None if c.deleted_ts is None else to_timestamp_tz(c.deleted_ts) for c in changes]
    arrays.append(pa.array(deleted, pa.timestamp("us", tz="UTC")))
    names.append(DELETED_TS_COLUMN)
    return pa.Table.from_arrays(arrays, names=names)
