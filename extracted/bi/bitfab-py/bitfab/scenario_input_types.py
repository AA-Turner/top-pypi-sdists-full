"""Turn a hand-written scenario input into the types the function declares."""

from __future__ import annotations

import inspect
import typing
from collections.abc import Callable
from typing import Any

from pydantic import TypeAdapter, ValidationError

from bitfab.warn_once import warn_once

_INPUT_META_WITHOUT_TYPES = frozenset({"kwarg_names"})


def input_meta_has_recorded_types(input_meta: Any) -> bool:
    """Whether an input's meta carries types the SDK recorded from a real call."""
    if not isinstance(input_meta, dict):
        return False
    return bool(set(input_meta) - _INPUT_META_WITHOUT_TYPES)


def _annotations(fn: Callable[..., Any]) -> tuple[inspect.Signature, dict[str, Any]]:
    signature = inspect.signature(fn)
    target: Any = fn.__func__ if inspect.ismethod(fn) else fn
    target = inspect.unwrap(target)
    try:
        hints = typing.get_type_hints(target, include_extras=True)
    except Exception:
        hints = {
            name: parameter.annotation
            for name, parameter in signature.parameters.items()
            if not isinstance(parameter.annotation, str)
        }
    return signature, hints


def _is_open(annotation: Any) -> bool:
    return (
        annotation is inspect.Parameter.empty
        or annotation is Any
        or isinstance(annotation, str)
    )


def _converted(fn_name: str, name: str, annotation: Any, value: Any) -> Any:
    if _is_open(annotation):
        return value
    try:
        adapter = TypeAdapter(annotation)
    except Exception:
        return value
    try:
        converted = adapter.validate_python(value)
    except ValidationError as error:
        problem = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc']) or 'value'}: {issue['msg']}"
            for issue in error.errors()
        )
    except Exception as error:
        problem = str(error)
    else:
        return value if _same(converted, value) else converted
    warn_once(
        f"scenario-input-type:{fn_name}:{name}",
        f"the scenario input for parameter '{name}' of {fn_name} does not fit "
        f"its annotation, so it is passed as written: {problem}",
    )
    return value


def _same(converted: Any, value: Any) -> bool:
    try:
        return bool(converted == value)
    except Exception:
        return False


def convert_to_annotated_types(
    fn: Callable[..., Any], args: list[Any], kwargs: dict[str, Any]
) -> tuple[list[Any], dict[str, Any]]:
    """Turn plain JSON arguments into the types ``fn``'s parameters declare.

    A value that already fits its annotation, or has none, is left as it is.
    A value that cannot be turned into its type is passed as written, with
    one warning naming the parameter.
    """
    try:
        signature, hints = _annotations(fn)
    except Exception:
        return args, kwargs
    fn_name = getattr(fn, "__qualname__", None) or repr(fn)
    parameters = list(signature.parameters.values())
    positional = [
        parameter
        for parameter in parameters
        if parameter.kind
        in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    by_name = {
        parameter.name: parameter
        for parameter in parameters
        if parameter.kind
        in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    }
    rest = next(
        (p for p in parameters if p.kind is inspect.Parameter.VAR_POSITIONAL), None
    )
    keyword_rest = next(
        (p for p in parameters if p.kind is inspect.Parameter.VAR_KEYWORD), None
    )

    def convert(parameter: inspect.Parameter | None, value: Any) -> Any:
        if parameter is None:
            return value
        annotation = hints.get(parameter.name, parameter.annotation)
        return _converted(fn_name, parameter.name, annotation, value)

    new_args = [
        convert(positional[index] if index < len(positional) else rest, value)
        for index, value in enumerate(args)
    ]
    new_kwargs = {
        name: convert(by_name.get(name, keyword_rest), value)
        for name, value in kwargs.items()
    }
    return new_args, new_kwargs
