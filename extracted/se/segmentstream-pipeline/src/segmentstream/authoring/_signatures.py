import inspect
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any, get_args, get_origin, get_type_hints

import dagster as dg
import ibis.expr.types as ir

from segmentstream._ingestion._batch import IngestionBatch
from segmentstream.authoring._allow_failure import marks_allow_failure
from segmentstream.authoring._delivery import Delivery
from segmentstream.authoring._errors import invalid
from segmentstream.connections._ga4_bigquery import Ga4QueryResult
from segmentstream.warehouse import WarehouseResource


@dataclass(frozen=True)
class FunctionSignature:
    signature: inspect.Signature
    inputs: tuple[str, ...]
    config: type[dg.Config] | None
    result: str  # table, rows, check, delivery, or unknown
    #: The table inputs annotated ``s.AllowFailure[...]``: their upstream may have failed.
    allow_failure: frozenset[str] = frozenset()


def _subclass(value: object, parent: type | tuple[type, ...]) -> bool:
    return isinstance(value, type) and issubclass(value, parent)


def _return_kind(annotation: object) -> str:
    if annotation is IngestionBatch:
        return "rows"
    if annotation is inspect.Signature.empty:
        return "unknown"
    if _subclass(annotation, ir.Table):
        return "table"
    if annotation is Ga4QueryResult:
        return "table"
    origin = get_origin(annotation)
    if origin is dg.Output and get_args(annotation) == (ir.Table,):
        return "table"
    if annotation is dg.AssetCheckResult:
        return "check"
    if annotation is Delivery:
        return "delivery"
    if _subclass(origin or annotation, Iterable) and not _subclass(
        origin or annotation, (str, bytes, Mapping)
    ):
        args = get_args(annotation)
        row = args[0] if args else None
        # Python 3.12's public IngestionRow is a lazy type alias.
        row = getattr(row, "__value__", row)
        if _subclass(get_origin(row) or row, Mapping):
            return "rows"
    raise invalid(
        "Unsupported return annotation; use ir.Table, an iterable of row mappings, "
        "or s.Delivery for a destination."
    )


def inspect_function(function: Callable[..., Any], concept: str) -> FunctionSignature:
    if inspect.iscoroutinefunction(function) or inspect.isasyncgenfunction(function):
        raise invalid("Authoring functions must be synchronous.")
    if inspect.isgeneratorfunction(function) and concept != "ingestion":
        raise invalid(f"{concept} functions cannot yield; return the result instead.")
    try:
        hints = get_type_hints(function)
        # Read again with extras only for s.AllowFailure; the types are the plain hints above.
        extras = get_type_hints(function, include_extras=True)
    except (NameError, TypeError) as error:
        raise invalid(f"Cannot resolve annotations in {function.__qualname__}: {error}") from error
    allow_failure = _allow_failure(extras, concept)
    signature = inspect.signature(function)
    parameters = [
        p.replace(annotation=hints.get(p.name, p.annotation)) for p in signature.parameters.values()
    ]
    signature = signature.replace(
        parameters=parameters, return_annotation=hints.get("return", signature.return_annotation)
    )
    config = None
    inputs = []
    for parameter in parameters:
        role = _parameter_role(parameter, concept)
        if role == "input":
            inputs.append(parameter.name)
        elif role == "config":
            config = parameter.annotation
    _require_table_inputs(allow_failure, inputs)
    result = _return_kind(signature.return_annotation)
    expected = {"check": "check", "destination": "delivery"}.get(concept, "table")
    if concept != "ingestion" and result not in {"unknown", expected}:
        raise invalid(f"{concept} has an incompatible return annotation.")
    if inspect.isgeneratorfunction(function):
        if result not in {"rows", "unknown"}:
            raise invalid("An ingestion generator must yield row mappings, not tables or events.")
        result = "rows"
    return FunctionSignature(signature, tuple(inputs), config, result, allow_failure)


def _allow_failure(hints: Mapping[str, object], concept: str) -> frozenset[str]:
    """The parameters annotated ``s.AllowFailure[...]``, read from hints with their extras."""
    marked = frozenset(name for name, hint in hints.items() if marks_allow_failure(name, hint))
    if "return" in marked:
        raise invalid("s.AllowFailure marks a table the function reads, not its result.")
    if marked and concept == "check":
        raise invalid(
            "A check reads the table of the asset it checks, after that asset's step; "
            "s.AllowFailure does not apply to checks."
        )
    return marked


def _require_table_inputs(allow_failure: frozenset[str], inputs: list[str]) -> None:
    injected = sorted(allow_failure - set(inputs))
    if injected:
        raise invalid(
            f"s.AllowFailure marks a table input; {injected[0]!r} is injected, not read from a "
            "table."
        )


def _parameter_role(parameter: inspect.Parameter, concept: str) -> str:
    if parameter.kind not in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    ):
        raise invalid(
            f"Parameter {parameter.name!r} must be positional-or-keyword or keyword-only."
        )
    annotation = parameter.annotation
    if parameter.name == "context":
        expected = dg.AssetCheckExecutionContext if concept == "check" else dg.AssetExecutionContext
        if annotation not in (inspect.Parameter.empty, expected):
            raise invalid(
                f"context must use {'s.CheckContext' if concept == 'check' else 's.Context'}."
            )
        return "context"
    if parameter.name == "config":
        if concept == "check" or not _subclass(annotation, dg.Config):
            raise invalid("config requires an s.Config subclass and is not supported on checks.")
        return "config"
    if parameter.name == "warehouse":
        if annotation is not WarehouseResource:
            raise invalid("warehouse must be annotated with s.WarehouseResource.")
        return "warehouse"
    if parameter.default is not inspect.Parameter.empty:
        raise invalid(
            f"Table input {parameter.name!r} cannot have a default; use config for values."
        )
    if annotation is not inspect.Parameter.empty and not _subclass(annotation, ir.Table):
        raise invalid(
            f"Table input {parameter.name!r} must use ir.Table; use config for scalar values."
        )
    return "input"
