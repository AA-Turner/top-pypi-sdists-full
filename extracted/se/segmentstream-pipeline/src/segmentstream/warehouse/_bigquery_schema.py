"""Translate a declared Ibis schema to BigQuery REST fields."""

from typing import Any

import ibis
from ibis.backends.sql.datatypes import BigQueryType

from segmentstream.warehouse._errors import WarehouseMaterializationError


def declared_fields(schema: ibis.Schema) -> list[Any]:
    from google.cloud import bigquery

    return [bigquery.SchemaField.from_api_repr(field) for field in declared_field_reprs(schema)]


def declared_field_reprs(schema: ibis.Schema) -> list[dict[str, Any]]:
    """Serialize a model schema without requiring the BigQuery runtime extra."""

    result: list[dict[str, Any]] = []
    for name, dtype in schema.items():
        repeated = dtype.is_array()
        value = dtype.value_type if repeated else dtype
        if value.is_array():
            raise WarehouseMaterializationError("BigQuery does not support nested arrays.")
        options: dict[str, Any] = {}
        if value.is_struct():
            field_type = "RECORD"
            options["fields"] = declared_field_reprs(ibis.schema(value.fields))
        elif value.is_decimal():
            precision, scale = value.precision, value.scale
            if precision is None or scale is None:
                raise WarehouseMaterializationError("Declare decimal precision and scale.")
            if 0 <= scale <= 9 and max(1, scale) <= precision <= scale + 29:
                field_type = "NUMERIC"
            elif 0 <= scale <= 38 and max(1, scale) <= precision <= scale + 38:
                field_type = "BIGNUMERIC"
            else:
                raise WarehouseMaterializationError(f"Unsupported BigQuery decimal: {value}.")
            options.update(precision=precision, scale=scale)
        else:
            field_type = BigQueryType.to_string(value)
        result.append(
            {
                "name": name,
                "type": field_type,
                "mode": "REPEATED" if repeated else "NULLABLE" if dtype.nullable else "REQUIRED",
                **options,
            }
        )
    return result
