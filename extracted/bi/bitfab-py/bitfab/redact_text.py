from __future__ import annotations

import copy
import dataclasses
import inspect
from collections.abc import Callable, Mapping
from types import SimpleNamespace
from typing import Any

from bitfab import subtree
from bitfab.warn_once import warn_once

REDACT_FAILED = "[redact failed]"


def takes_two(function: Callable[..., Any]) -> bool:
    try:
        parameters = list(inspect.signature(function).parameters.values())
    except (TypeError, ValueError):
        return False
    positional = (
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
    )
    return len([p for p in parameters if p.kind in positional]) >= 2


def redacted_value(
    value: Any, redact: Callable[[str], str], keep_objects: bool = False
) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, (bytes, bytearray)):
        return f"[{len(value)} bytes]"
    if isinstance(value, Mapping):
        return {
            key: redacted_value(item, redact, keep_objects)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        items = [redacted_value(item, redact, keep_objects) for item in value]
        return items if isinstance(value, list) else tuple(items)
    fields = getattr(value, "__dict__", None)
    if fields is None:
        return value
    plain_data = (
        hasattr(type(value), "model_fields")
        or dataclasses.is_dataclass(value)
        or isinstance(value, SimpleNamespace)
    )
    if not plain_data:
        return value if keep_objects else redact(repr(value))
    copied = copy.copy(value)
    for name, item in fields.items():
        object.__setattr__(copied, name, redacted_value(item, redact, keep_objects))
    return copied


class RedactedError(Exception):
    original: BaseException


def redacted_error(error: Exception, redact: Callable[[str], str]) -> RedactedError:
    made: RedactedError = type(type(error).__name__, (RedactedError,), {})(
        redact(str(error))
    )
    made.original = error
    return made


def never_raising_redact(
    redact: Callable[..., str], integration: str
) -> Callable[[str, Any], str]:
    passes_context = takes_two(redact)

    def safely(text: str, context: Any) -> str:
        try:
            if passes_context:
                return subtree.unrecorded(redact, text, context)
            return subtree.unrecorded(redact, text)
        except Exception as error:
            warn_once(
                f"{integration}-redact-failed",
                f"redact raised {type(error).__name__}, so the text it was given "
                "was left out of the recording.",
            )
            return REDACT_FAILED

    return safely
