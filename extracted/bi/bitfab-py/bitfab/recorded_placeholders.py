from __future__ import annotations

import inspect
import re
from collections.abc import Mapping, Sequence
from typing import Any, Callable

_PLACEHOLDER_PATTERN = re.compile(r"^<[A-Za-z_][\w.<>]*(: [\w ()]+)?>$")


def is_recorded_placeholder(value: Any) -> bool:
    return isinstance(value, str) and _PLACEHOLDER_PATTERN.match(value) is not None


def _parameter_names(fn: Callable[..., Any], positional_count: int) -> list[str]:
    try:
        parameters = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        parameters = []
    positional = [
        parameter.name
        for parameter in parameters
        if parameter.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]
    return [
        positional[index] if index < len(positional) else f"argument {index + 1}"
        for index in range(positional_count)
    ]


def _placeholders_in(name: str, value: Any) -> list[tuple[str, str]]:
    if is_recorded_placeholder(value):
        return [(name, value)]
    if isinstance(value, Mapping):
        return [
            (f"{name}.{key}", nested)
            for key, nested in value.items()
            if is_recorded_placeholder(nested)
        ]
    return []


def recorded_placeholder_parameters(
    fn: Callable[..., Any], args: Sequence[Any], kwargs: Mapping[str, Any]
) -> list[tuple[str, str]]:
    names = _parameter_names(fn, len(args))
    found: list[tuple[str, str]] = []
    for name, value in zip(names, args):
        found.extend(_placeholders_in(name, value))
    for key, value in kwargs.items():
        found.extend(_placeholders_in(str(key), value))
    return found


def recorded_placeholder_hint(
    fn: Callable[..., Any], args: Sequence[Any], kwargs: Mapping[str, Any]
) -> str | None:
    found = recorded_placeholder_parameters(fn, args, kwargs)
    if not found:
        return None
    named = ", ".join(
        f'parameter `{name}` was recorded as "{placeholder}"'
        for name, placeholder in found
    )
    return (
        f"Bitfab: {named}, the text the SDK stores for a value it cannot record, "
        "such as a function. The scenario run passed that text back in. Set it in this "
        "registry entry's input adapter (adapt_inputs)."
    )
