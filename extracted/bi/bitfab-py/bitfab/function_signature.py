"""Read a function's parameters without calling it, and send them to Bitfab."""

from __future__ import annotations

import functools
import inspect
import json
import types
import typing
from collections.abc import Callable, Sequence
from typing import Any, Literal, TypedDict

from pydantic import TypeAdapter

ParameterKind = Literal["positional", "keyword", "rest", "keyword_rest"]

MAX_SIGNATURE_BYTES = 64 * 1024
MAX_FUNCTIONS_PER_REQUEST = 100

_KINDS: dict[Any, ParameterKind] = {
    inspect.Parameter.POSITIONAL_ONLY: "positional",
    inspect.Parameter.POSITIONAL_OR_KEYWORD: "positional",
    inspect.Parameter.KEYWORD_ONLY: "keyword",
    inspect.Parameter.VAR_POSITIONAL: "rest",
    inspect.Parameter.VAR_KEYWORD: "keyword_rest",
}

_UNION_TYPES: tuple[Any, ...] = (typing.Union, types.UnionType)


class FunctionParameter(TypedDict):
    """One parameter of a function, as Bitfab stores it.

    Attributes:
        name: The parameter's name.
        kind: ``"positional"``, ``"keyword"`` (keyword-only), ``"rest"``
            (``*args``), or ``"keyword_rest"`` (``**kwargs``).
        required: False when the parameter has a default, and always False
            for ``*args`` and ``**kwargs``.
        type: The annotation as readable text, or None when there is none.
        schema: A JSON schema for the value, with the default when it is
            JSON. For ``*args`` it describes the list of values, and for
            ``**kwargs`` the object of them. None when the annotation cannot
            be described.
    """

    name: str
    kind: ParameterKind
    required: bool
    type: str | None
    schema: dict[str, Any] | None


class FunctionSignature(TypedDict):
    """A function's parameters and docstring, read without calling it.

    Attributes:
        sdkLanguage: Always ``"python"``.
        description: The function's docstring, or None.
        parameters: The parameters in the order the function declares them.
    """

    sdkLanguage: Literal["python"]
    description: str | None
    parameters: list[FunctionParameter]


class SignatureReading(TypedDict):
    """The result of reading one function.

    Attributes:
        signature: The signature, or None when the function could not be read.
        problem: Why it could not be read, or None when it was.
    """

    signature: FunctionSignature | None
    problem: str | None


def read_function_signature(fn: Callable[..., Any]) -> SignatureReading:
    """Read ``fn``'s parameters, types, and docstring without calling it.

    Follows ``__wrapped__`` through decorators, so a function decorated with
    the SDK's ``trace`` or ``span`` reads as the function it wraps. A bound
    method leaves out ``self``. Never raises: a function that cannot be read
    comes back with ``signature`` None and the reason in ``problem``.
    """
    try:
        return {"signature": _read(fn), "problem": None}
    except Exception as error:
        return {"signature": None, "problem": f"{type(error).__name__}: {error}"}


def _read(fn: Callable[..., Any]) -> FunctionSignature:
    signature = inspect.signature(fn)
    hints = _type_hints(fn, signature)
    parameters = [
        _parameter(parameter, hints.get(parameter.name, parameter.annotation))
        for parameter in signature.parameters.values()
    ]
    return _within_size_limit(
        {
            "sdkLanguage": "python",
            "description": inspect.getdoc(fn) or None,
            "parameters": parameters,
        }
    )


def _hint_source(fn: Callable[..., Any]) -> Any:
    target: Any = fn.__func__ if inspect.ismethod(fn) else fn
    target = inspect.unwrap(target)
    while isinstance(target, functools.partial):
        target = inspect.unwrap(target.func)
    if inspect.isclass(target):
        return target.__init__
    if inspect.isfunction(target):
        return target
    return type(target).__call__ if callable(target) else target


def _type_hints(fn: Callable[..., Any], signature: inspect.Signature) -> dict[str, Any]:
    source = _hint_source(fn)
    try:
        return typing.get_type_hints(source, include_extras=True)
    except Exception:
        return _hints_one_by_one(source, signature)


def _hints_one_by_one(source: Any, signature: inspect.Signature) -> dict[str, Any]:
    namespace = dict(getattr(source, "__globals__", None) or {})
    hints: dict[str, Any] = {}
    for parameter in signature.parameters.values():
        annotation = parameter.annotation
        if not isinstance(annotation, str):
            continue
        try:
            hints[parameter.name] = eval(annotation, namespace)
        except Exception:
            hints[parameter.name] = annotation
    return hints


def _parameter(parameter: inspect.Parameter, annotation: Any) -> FunctionParameter:
    kind = _KINDS[parameter.kind]
    has_default = parameter.default is not inspect.Parameter.empty
    schema = _schema(annotation, kind)
    if schema is not None and has_default:
        default = _json_value(parameter.default)
        if default is not _NOT_JSON:
            schema["default"] = default
    return {
        "name": parameter.name,
        "kind": kind,
        "required": kind in ("positional", "keyword") and not has_default,
        "type": type_text(annotation),
        "schema": schema,
    }


def _schema(annotation: Any, kind: ParameterKind) -> dict[str, Any] | None:
    if isinstance(annotation, str):
        return None
    value_type = Any if annotation is inspect.Parameter.empty else annotation
    if kind == "rest":
        value_type = list[value_type]  # type: ignore[valid-type]
    elif kind == "keyword_rest":
        value_type = dict[str, value_type]  # type: ignore[valid-type]
    try:
        schema = TypeAdapter(value_type).json_schema()
    except Exception:
        return None
    return schema if isinstance(schema, dict) else None


_NOT_JSON = object()


def _json_value(value: Any) -> Any:
    try:
        return json.loads(json.dumps(value, allow_nan=False))
    except Exception:
        return _NOT_JSON


def type_text(annotation: Any) -> str | None:
    """Render an annotation as readable text, such as ``list[Order] | None``."""
    if annotation is inspect.Parameter.empty:
        return None
    try:
        return _render(annotation)
    except Exception:
        return repr(annotation)


def _render(annotation: Any) -> str:
    if isinstance(annotation, str):
        return annotation
    if annotation is None or annotation is type(None):
        return "None"
    if annotation is Any:
        return "Any"
    if annotation is Ellipsis:
        return "..."
    if isinstance(annotation, list):
        return "[" + ", ".join(_render(item) for item in annotation) + "]"
    if isinstance(annotation, typing.ForwardRef):
        return annotation.__forward_arg__
    if isinstance(annotation, typing.TypeVar):
        return annotation.__name__
    origin = typing.get_origin(annotation)
    arguments = typing.get_args(annotation)
    if origin is typing.Annotated:
        return _render(arguments[0])
    if origin in _UNION_TYPES:
        return " | ".join(_render(argument) for argument in arguments)
    if origin is Literal:
        return "Literal[" + ", ".join(repr(argument) for argument in arguments) + "]"
    if origin is not None:
        name = _render(origin)
        if not arguments:
            return name
        return f"{name}[{', '.join(_render(argument) for argument in arguments)}]"
    if isinstance(annotation, type):
        return annotation.__qualname__
    return repr(annotation).replace("typing.", "")


def _size(signature: FunctionSignature) -> int:
    return len(json.dumps(signature, default=str).encode("utf-8"))


def _within_size_limit(signature: FunctionSignature) -> FunctionSignature:
    if _size(signature) <= MAX_SIGNATURE_BYTES:
        return signature
    by_size = sorted(
        (
            parameter
            for parameter in signature["parameters"]
            if parameter["schema"] is not None
        ),
        key=lambda parameter: len(json.dumps(parameter["schema"], default=str)),
        reverse=True,
    )
    for parameter in by_size:
        parameter["schema"] = None
        if _size(signature) <= MAX_SIGNATURE_BYTES:
            return signature
    description = signature["description"]
    if description is not None:
        overflow = _size(signature) - MAX_SIGNATURE_BYTES
        kept = description.encode("utf-8")[: max(0, len(description) - overflow)]
        signature["description"] = kept.decode("utf-8", errors="ignore") or None
    return signature


def _render_default(parameter: FunctionParameter) -> str:
    schema = parameter["schema"] or {}
    if "default" in schema:
        return " = " + json.dumps(schema["default"])
    return " = ..."


def _render_parameter(parameter: FunctionParameter) -> str:
    prefix = {"rest": "*", "keyword_rest": "**"}.get(parameter["kind"], "")
    text = prefix + parameter["name"]
    if parameter["type"] is not None:
        text += f": {parameter['type']}"
    if parameter["kind"] in ("positional", "keyword") and not parameter["required"]:
        text += _render_default(parameter)
    return text


def render_parameters(signature: FunctionSignature) -> str:
    """Render a signature's parameters the way Python declares them."""
    parts: list[str] = []
    keyword_marker_needed = not any(
        parameter["kind"] == "rest" for parameter in signature["parameters"]
    )
    for parameter in signature["parameters"]:
        if parameter["kind"] == "keyword" and keyword_marker_needed:
            parts.append("*")
            keyword_marker_needed = False
        parts.append(_render_parameter(parameter))
    return "(" + ", ".join(parts) + ")"


RegisterStatus = Literal["new", "updated", "unchanged", "not sent"]

_STATUS_TEXT: dict[RegisterStatus, str] = {
    "new": "new to Bitfab",
    "updated": "already in Bitfab, parameters updated",
    "unchanged": "already in Bitfab, unchanged",
}


class RegisteredFunction(TypedDict):
    """What happened to one function's parameters.

    Attributes:
        name: The function's registry name.
        traceFunctionKey: The trace function key it is sent under.
        signature: Its parameters, or None when they could not be read.
        status: ``"new"`` when Bitfab had not seen the function,
            ``"updated"`` when its parameters changed, ``"unchanged"``, or
            ``"not sent"``.
        reason: Why it was not sent, or None when it was.
    """

    name: str
    traceFunctionKey: str
    signature: FunctionSignature | None
    status: RegisterStatus
    reason: str | None


RUNS_ELSEWHERE_ATTRIBUTE = "_bitfab_runs_elsewhere"


def runs_elsewhere_than_this_process(fn: Callable[..., Any]) -> str | None:
    where = getattr(fn, RUNS_ELSEWHERE_ATTRIBUTE, None)
    return where if isinstance(where, str) else None


def register_functions(
    functions: Sequence[tuple[str, str, Callable[..., Any], Any]],
) -> list[RegisteredFunction]:
    """Read each ``(name, trace_function_key, fn, client)`` and send its parameters.

    Never calls a function. A function whose parameters cannot be read, or
    whose trace function key an earlier one already sends, is not sent. Each
    client sends its functions at most 100 a request, and a failed request
    marks only its own functions not sent.
    """
    outcomes: list[RegisteredFunction] = []
    first_by_key: dict[str, str] = {}
    by_client: dict[int, tuple[Any, list[RegisteredFunction]]] = {}
    for name, key, fn, client in functions:
        runs_elsewhere = runs_elsewhere_than_this_process(fn)
        if runs_elsewhere is not None:
            outcomes.append(
                {
                    "name": name,
                    "traceFunctionKey": key,
                    "signature": None,
                    "status": "not sent",
                    "reason": (
                        f"it stands in for a function that runs in {runs_elsewhere}, "
                        "so Bitfab keeps the parameters that function recorded"
                    ),
                }
            )
            continue
        reading = read_function_signature(fn)
        outcome: RegisteredFunction = {
            "name": name,
            "traceFunctionKey": key,
            "signature": reading["signature"],
            "status": "not sent",
            "reason": None,
        }
        outcomes.append(outcome)
        if reading["signature"] is None:
            outcome["reason"] = f"could not read its parameters: {reading['problem']}"
            continue
        first = first_by_key.get(key)
        if first is not None:
            outcome["reason"] = (
                f'it shares the trace function key "{key}" with "{first}", '
                "whose parameters were sent"
            )
            continue
        first_by_key[key] = name
        by_client.setdefault(id(client), (client, []))[1].append(outcome)
    for client, group in by_client.values():
        for start in range(0, len(group), MAX_FUNCTIONS_PER_REQUEST):
            _send_batch(client, group[start : start + MAX_FUNCTIONS_PER_REQUEST])
    return outcomes


def _send_batch(client: Any, batch: list[RegisteredFunction]) -> None:
    try:
        response = client.http_client.save_function_signatures(
            [
                {
                    "traceFunctionKey": outcome["traceFunctionKey"],
                    "signature": outcome["signature"],
                }
                for outcome in batch
            ]
        )
    except Exception as error:
        for outcome in batch:
            outcome["reason"] = str(error)
        return
    answers = {
        entry.get("traceFunctionKey"): entry
        for entry in response.get("functions") or []
        if isinstance(entry, dict)
    }
    for outcome in batch:
        answer = answers.get(outcome["traceFunctionKey"])
        if answer is None:
            outcome["reason"] = "Bitfab did not answer for this function"
        elif answer.get("created"):
            outcome["status"] = "new"
        elif answer.get("changed"):
            outcome["status"] = "updated"
        else:
            outcome["status"] = "unchanged"


def describe_registered_function(outcome: RegisteredFunction) -> str:
    """One line naming the function, its parameters, and what happened to it."""
    name = outcome["name"]
    key = outcome["traceFunctionKey"]
    label = name if key == name else f"{name} ({key})"
    signature = outcome["signature"]
    parameters = "" if signature is None else f" {render_parameters(signature)}"
    status = (
        f"not sent: {outcome['reason']}"
        if outcome["status"] == "not sent"
        else _STATUS_TEXT[outcome["status"]]
    )
    return f"{label}{parameters}  {status}"
