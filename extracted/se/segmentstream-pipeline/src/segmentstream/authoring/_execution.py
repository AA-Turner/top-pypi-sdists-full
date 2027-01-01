"""Adapt one author invocation to native Dagster's output contract."""

import inspect
from collections.abc import Callable, Iterable, Iterator, Mapping
from datetime import UTC, datetime
from functools import wraps
from typing import Any, cast

import dagster as dg
import ibis
import ibis.expr.operations as ops
import ibis.expr.types as ir
from ibis.expr.operations.udf import AggUDF, InputType, ScalarUDF

from segmentstream._ingestion import (
    IngestionDataError,
    IngestionResource,
    IngestionRow,
    SchemaEvolution,
)
from segmentstream._ingestion._batch import IngestionBatch, validate_scopes
from segmentstream._ingestion._resource import close_iterator
from segmentstream._retries import non_retryable_on_dagster
from segmentstream.authoring._continuation import with_continuation
from segmentstream.authoring._declarations import AssetDeclaration, CheckDeclaration
from segmentstream.authoring._delivery import (
    DELIVERY_METADATA_KEY,
    REJECTED_METADATA_KEY,
    Delivery,
)
from segmentstream.authoring._ingestion_modes import Historical, SnapshotHistory
from segmentstream.authoring._options import MISSING, Partitioning
from segmentstream.authoring._schemas import validate_model_schema
from segmentstream.warehouse import WarehouseMaterializationError


class _Rows(Iterator[IngestionRow]):
    def __init__(self, rows: Iterable[object], asset: str) -> None:
        self._iterator = iter(rows)
        self._asset = asset
        self._closed = False

    def __iter__(self) -> "_Rows":
        return self

    def __next__(self) -> IngestionRow:
        try:
            row = next(self._iterator)
        except StopIteration as end:
            if end.value is not None:
                raise IngestionDataError(
                    f"{self._asset}: ingestion generators must yield rows; a "
                    f"non-None return value would be discarded."
                ) from end
            raise
        if not isinstance(row, Mapping):
            raise IngestionDataError(
                f"{self._asset}: ingestion must yield row mappings, not {type(row).__name__}."
            )
        return cast(IngestionRow, row)

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            close_iterator(self._iterator)


def compute_adapter(declaration: AssetDeclaration | CheckDeclaration) -> Callable[..., Any]:
    original = declaration.signature.signature
    parameters = list(original.parameters.values())
    # Dagster recognizes context only as the first parameter. The author may use keyword-only
    # parameters in any order; the adapter binds natively then invokes the author by name.
    parameters.sort(key=lambda parameter: parameter.name != "context")
    parameters = [
        parameter.replace(kind=inspect.Parameter.POSITIONAL_OR_KEYWORD) for parameter in parameters
    ]
    signature = original.replace(parameters=parameters, return_annotation=inspect.Signature.empty)

    @wraps(declaration.function)
    def invoke(*args: Any, **kwargs: Any) -> Any:
        arguments = signature.bind(*args, **kwargs)
        arguments.apply_defaults()
        if isinstance(declaration, AssetDeclaration) and "context" in arguments.arguments:
            # Dagster's context gains continuation and continue_with (see _continuation).
            arguments.arguments["context"] = with_continuation(arguments.arguments["context"])
        started_at = datetime.now(UTC)
        result = declaration.function(**arguments.arguments)
        if isinstance(declaration, CheckDeclaration):
            if not isinstance(result, dg.AssetCheckResult):
                raise WarehouseMaterializationError(
                    f"Check {declaration.name} must return s.CheckResult."
                )
            return result
        adapted = adapt_result(declaration, result)
        if isinstance(adapted, IngestionResource):
            adapted.extraction_started_at = started_at
        return adapted

    invoke.__signature__ = signature  # type: ignore[attr-defined]
    invoke.__annotations__ = {
        parameter.name: parameter.annotation
        for parameter in parameters
        if parameter.annotation is not inspect.Parameter.empty
    }
    return invoke


def dagster_compute(declaration: AssetDeclaration | CheckDeclaration) -> Callable[..., Any]:
    """The compute function Dagster runs for ``declaration``: :func:`compute_adapter`, where an
    ``s.NonRetryableError`` the author's code raises fails the step without its retries. The
    engine calls :func:`compute_adapter` itself and reads the error where it records the step's
    outcome."""
    invoke = compute_adapter(declaration)

    @wraps(invoke)
    def compute(*args: Any, **kwargs: Any) -> Any:
        with non_retryable_on_dagster():
            return invoke(*args, **kwargs)

    return compute


def adapt_result(declaration: AssetDeclaration, result: object) -> object:
    if declaration.concept == "destination":
        return _delivery_result(declaration, result)
    table = result.value if isinstance(result, dg.Output) else result
    from segmentstream.connections._ga4_bigquery import Ga4QueryResult

    if isinstance(table, Ga4QueryResult):
        if declaration.concept != "model" or table.asset_key != declaration.key.to_user_string():
            raise WarehouseMaterializationError("GA4 query result does not belong to this model.")
        return result
    if isinstance(table, ir.Table):
        _validate_table(declaration, table)
        return result
    if declaration.concept == "model":
        raise WarehouseMaterializationError(
            f"{declaration.key.to_user_string()}: a model must return "
            f"ir.Table or s.Output[ir.Table]."
        )
    return _row_resource(declaration, result)


def _delivery_result(declaration: AssetDeclaration, result: object) -> dg.MaterializeResult:
    if not isinstance(result, Delivery):
        raise WarehouseMaterializationError(
            f"{declaration.key.to_user_string()}: a destination must return s.Delivery."
        )
    # A destination stores no table: its materialization records what reached the connection.
    return dg.MaterializeResult(
        metadata={
            DELIVERY_METADATA_KEY: dg.MetadataValue.json(
                {
                    # @legacy pipeline.get-secret: one without a connection names none.
                    **(
                        {"connection": declaration.destination}
                        if declaration.destination is not None
                        else {}
                    ),
                    "sent": result.sent,
                    "rejected": result.rejected,
                }
            ),
            "dagster/row_count": result.sent,
            REJECTED_METADATA_KEY: result.rejected,
        }
    )


def _validate_table(declaration: AssetDeclaration, table: ir.Table) -> None:
    asset = declaration.key.to_user_string()
    options = declaration.ingestion
    if options is not None:
        if options.mode is not None and not (
            isinstance(options.mode, Historical) and not options.mode.replace_by
        ):
            raise IngestionDataError(f"{asset}: explicit ingestion modes require row results.")
        if options.primary_key or options.schema_evolution is not MISSING:
            raise IngestionDataError(
                f"{asset}: primary_key and schema_evolution require row "
                f"ingestion, not an Ibis result."
            )
        if options.schema is not None and options.schema != table.schema():
            raise IngestionDataError(
                f"{asset}: returned table schema differs from the declared "
                f"schema (columns, types, or nullability)."
            )
    choice = declaration.options.partitioning
    if isinstance(choice, Partitioning.Daily):
        schema = table.schema()
        if choice.column not in schema or not schema[choice.column].is_date():
            raise WarehouseMaterializationError(
                f"{asset}: returned table must contain DATE partition column {choice.column!r}."
            )
    if declaration.concept == "model":
        assert declaration.model_schema is not None
        validate_model_schema(declaration.model_schema, table.schema(), asset=asset)
        validate_sql_table(table, asset=asset)


def validate_sql_table(table: ir.Table, *, asset: str) -> None:
    for node in table.op().find(
        (ops.InMemoryTable, ops.DatabaseTable, ops.SQLQueryResult, ScalarUDF, AggUDF)
    ):
        unsupported = isinstance(node, ops.InMemoryTable)
        if isinstance(node, (ScalarUDF, AggUDF)):
            unsupported = node.__input_type__ is not InputType.BUILTIN
        if isinstance(node, (ops.DatabaseTable, ops.SQLQueryResult)):
            unsupported = node.source.name != "bigquery"
        if unsupported:
            raise WarehouseMaterializationError(
                f"{asset}: model expression contains unsupported "
                f"{type(node).__name__}. Models execute as warehouse SQL; "
                f"move Python data preparation or backend transfers to s.ingestion."
            )
    try:
        ibis.to_sql(table, dialect="bigquery")
    except Exception as error:
        raise WarehouseMaterializationError(
            f"{asset}: model expression cannot compile as warehouse SQL: {error}"
        ) from error


def _row_resource(declaration: AssetDeclaration, rows: object) -> IngestionResource:
    asset = declaration.key.to_user_string()
    options = declaration.ingestion
    assert options is not None
    scopes: tuple[Mapping[str, str | int], ...] = ()
    if isinstance(rows, IngestionBatch):
        batch = rows
        rows = batch.rows
        try:
            if options.mode is None or options.schema is None:
                raise IngestionDataError("IngestionBatch requires an explicit ingestion mode.")
            scopes = validate_scopes(options.mode.replace_by, batch.scopes, options.schema)
        except Exception:
            close_iterator(rows)
            raise
    elif options.mode is not None and options.mode.replace_by:
        close_iterator(rows)
        raise IngestionDataError(
            "Scoped ingestion must return an IngestionBatch with scope values."
        )
    invalid_kind = isinstance(rows, (Mapping, str, bytes, dg.Output, IngestionResource)) or hasattr(
        rows, "__dataframe__"
    )
    if invalid_kind or not isinstance(rows, Iterable):
        raise IngestionDataError(
            f"{asset}: ingestion must return ir.Table (optionally in "
            f"s.Output) or an iterable of row mappings."
        )
    if options.schema is None:
        try:
            raise IngestionDataError(
                f"{asset}: row ingestion requires an explicit schema before consuming rows."
            )
        finally:
            close_iterator(rows)
    resource = IngestionResource(
        name=declaration.key.path[-1],
        schema=options.schema,
        rows=_Rows(rows, asset),
        primary_key=options.primary_key,
        replacement_scopes=scopes,
        schema_evolution=options.schema_evolution
        if isinstance(options.schema_evolution, SchemaEvolution)
        else SchemaEvolution.ADDITIVE,
    )
    resource.retain_history = isinstance(options.mode, SnapshotHistory)
    return resource
