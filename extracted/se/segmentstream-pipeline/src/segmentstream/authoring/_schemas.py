"""Declared model contracts and validation of returned expression schemas."""

from collections.abc import Mapping

import ibis
from ibis.backends.sql.datatypes import BigQueryType

from segmentstream._ingestion import ResourceSchema
from segmentstream.authoring._errors import invalid
from segmentstream.authoring._options import MISSING, Missing, PartitionChoice, Partitioning
from segmentstream.warehouse._configuration import require_warehouse_identifier
from segmentstream.warehouse._errors import WarehouseMaterializationError


def require_model_schema(schema: ResourceSchema | Missing, choice: PartitionChoice) -> ibis.Schema:
    if schema is MISSING or not isinstance(schema, (ibis.Schema, Mapping)):
        raise invalid(
            "Every model requires an explicit schema: "
            "use a column-to-type mapping or ibis.schema(...).",
            parameter="schema",
        )
    try:
        value = ibis.schema(dict(schema.items()))
    except Exception as error:
        raise invalid(f"Invalid model schema: {error}", parameter="schema") from error
    if not value:
        raise invalid("A model schema cannot be empty.", parameter="schema")
    _validate_columns(value)
    if isinstance(choice, Partitioning.Daily) and (
        choice.column not in value or not value[choice.column].is_date()
    ):
        raise invalid(
            f"Daily model schema must contain DATE column {choice.column!r}.", parameter="schema"
        )
    return value


def _validate_columns(schema: ibis.Schema) -> None:
    names = set()
    for name, dtype in schema.items():
        try:
            require_warehouse_identifier(name, description=f"column {name!r}")
            if name.casefold() in names:
                raise ValueError("Column names must be unique without regard to letter case.")
            names.add(name.casefold())
            if dtype.is_null() or dtype.is_unknown():
                raise ValueError("A concrete warehouse type is required.")
            # Reuse the warehouse SQL compiler's type support without the row loader's widening.
            BigQueryType.from_ibis(dtype).sql(dialect="bigquery")
        except Exception as error:
            raise invalid(
                f"Invalid model schema column {name!r} ({dtype}): {error}", parameter="schema"
            ) from error


def validate_model_schema(expected: ibis.Schema, actual: ibis.Schema, *, asset: str) -> None:
    if expected == actual:
        return
    differences = []
    missing = [name for name in expected.names if name not in actual]
    extra = [name for name in actual.names if name not in expected]
    if missing:
        differences.append(f"missing columns: {', '.join(missing)}")
    if extra:
        differences.append(f"unexpected columns: {', '.join(extra)}")
    if not missing and not extra and expected.names != actual.names:
        differences.append(f"column order: expected {expected.names}, received {actual.names}")
    for name, dtype in expected.items():
        if name in actual and dtype != actual[name]:
            differences.append(f"column {name!r}: expected {dtype}, received {actual[name]}")
    raise WarehouseMaterializationError(
        f"{asset}: returned table schema differs from its declared schema; "
        f"{'; '.join(differences)}. Update the declaration or explicitly project/cast the model "
        "expression. The target table has not been modified."
    )
