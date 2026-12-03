from __future__ import annotations

import datetime
from typing import ClassVar, Optional

import dlt
from dlt.common.data_types import TDataType
from dlt.common.schema.typing import C_DLT_LOAD_ID
from dlt.common.schema.utils import get_root_table

from dlthub.data_quality import _engine
from dlthub.data_quality.metrics import _base


class total_row_count(_base.DatasetMetricDefinition):
    """Total row count in dataset"""

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def expr(self, dataset: dlt.Dataset) -> int:
        if not dataset.schema.data_table_names(seen_data_only=True):
            return 0
        return sum(row[1] for row in dataset.row_counts().fetchall())


class load_row_count(_base.DatasetMetricDefinition):
    """Load row count across all tables in dataset.

    NOTE this is computed after the load phase. The meaning
    of this value depends on the `write_disposition` used.
    """

    return_type: ClassVar[Optional[TDataType]] = "bigint"

    def expr(self, dataset: dlt.Dataset) -> int:
        load_id = dataset.latest_load_id()
        if load_id is None:
            return 0
        schema = dataset.schema
        load_id_column = schema.naming.normalize_identifier(C_DLT_LOAD_ID)
        # rows of nested tables belong to the load of their root rows
        table_names = [
            table_name
            for table_name in schema.data_table_names(seen_data_only=True)
            if load_id_column in get_root_table(schema.tables, table_name)["columns"]
        ]
        if not table_names:
            return 0
        counts = dataset.row_counts(table_names=table_names, load_id=load_id)
        return sum(row[1] for row in counts.fetchall())


class latest_loaded_at(_base.DatasetMetricDefinition):
    """Latest loaded at timestamp"""

    return_type: ClassVar[Optional[TDataType]] = "timestamp"

    def expr(self, dataset: dlt.Dataset) -> Optional[datetime.datetime]:
        naming = dataset.schema.naming
        value = (
            dataset.loads_table()
            .where(naming.normalize_identifier("schema_name"), "eq", dataset.schema.name)
            .select(naming.normalize_identifier("inserted_at"))
            .max()
            .fetchscalar()
        )
        return _engine.coerce_measure_value(value, {"data_type": "timestamp"})  # type: ignore[no-any-return]
