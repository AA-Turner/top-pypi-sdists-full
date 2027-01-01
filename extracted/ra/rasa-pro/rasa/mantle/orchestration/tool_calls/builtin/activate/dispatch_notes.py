"""Result mapping and stated-value checks shared by ``activate`` and ``enter``."""

from __future__ import annotations

from typing import Any, Mapping

from rasa.mantle.orchestration.custom_tools.payload import error_from_tool_payload
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    dispatch_hint,
    dispatch_success,
)
from rasa.mantle.orchestration.lifecycle.stated_fields import stated_memory_bag


def note_as_dispatch(content: str | None) -> DispatchResult:
    """Map activate/enter prose or refusal JSON to an explicit status.

    ``None`` is success. Structured ``error`` / ``errors`` payloads are
    errors. Any other non-empty note is guidance kept in history.
    """
    if content is None:
        return dispatch_success(None)
    is_error, _ = error_from_tool_payload(content)
    if is_error:
        return dispatch_error(content)
    return dispatch_hint(content)


def has_stated_fields(tool_args: Mapping[str, Any]) -> bool:
    """Return whether *tool_args* carries a non-empty value bag."""
    fields = stated_memory_bag(tool_args)
    return isinstance(fields, dict) and bool(fields)


def not_saved_after_search(names: list[str]) -> str:
    """Return the note for stated values dropped because a search ran this turn."""
    return (
        f"Not saved: {', '.join(sorted(names))}. A knowledge search ran this "
        "turn, so `set_memory` is withheld. Record these values with "
        "`set_memory` in a later turn."
    )
