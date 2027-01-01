"""Substitute current memory values into response templates."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Mapping

import structlog

from rasa.mantle.builtin_skills import INTERRUPTED_SKILL_NAME_FALLBACK
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.content.static_buttons import (
    ConfirmationPayloadKind,
    classify_confirmation_payload,
)
from rasa.mantle.memory.manager import INTERRUPTED_SKILL_NAME_ENTRY

if TYPE_CHECKING:
    from rasa.mantle.memory.manager import MemoryManager
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

# Only ``{memory.<namespace>.<entry>}`` placeholders; only the original *template*
# is scanned so substituted values cannot introduce new placeholders.
_PLACEHOLDER_RE = re.compile(
    r"\{memory\.([^}]+)\}",
    re.ASCII,
)
_INTERRUPTED_SKILL_NAME_SLOT = f"system.{INTERRUPTED_SKILL_NAME_ENTRY}"


def substitute_memory_placeholders(template: str, tracker_handle: TrackerHandle) -> str:
    """Replace memory placeholders in *template* with current values.

    Matches ``{memory.<namespace>.<entry>}`` in a single pass over *template*
    only. Legacy ``{session.*}`` and bare ``{entry}`` forms are left unchanged at
    delivery time (``rasa train`` rejects unscoped placeholders in new YAML).
    Resolved values are inserted verbatim and
    are never re-scanned, so user-controlled memory cannot inject additional
    placeholders into the output.

    Missing, denied, or unset values leave the placeholder unchanged and log
    a warning — except for
    ``system.interrupted_skill_name``, which falls back
    to a generic label so resume prompts never leak raw placeholders.
    """
    memory = tracker_handle.memory
    skill_id, _ = tracker_handle.memory_scope()
    memory_values = {
        name: entry.value for name, entry in memory.read_all(skill_id).items()
    }

    parts: list[str] = []
    last_end = 0
    for match in _PLACEHOLDER_RE.finditer(template):
        parts.append(template[last_end : match.start()])
        parts.append(
            _resolve_memory_placeholder(match, memory, skill_id, memory_values)
        )
        last_end = match.end()
    parts.append(template[last_end:])
    return "".join(parts)


def _resolve_memory_placeholder(
    match: re.Match[str],
    memory: MemoryManager,
    skill_id: str,
    memory_values: dict[str, object],
) -> str:
    del memory, skill_id
    return _resolve_memory_slot(match, match.group(1), memory_values)


def _resolve_memory_slot(
    match: re.Match[str],
    ref: str,
    memory_values: dict[str, object],
) -> str:
    if "." not in ref:
        structlogger.warning(
            "mantle.skill_executor.utterance.unqualified_slot",
            slot_name=ref,
            placeholder=match.group(0),
        )
        return match.group(0)

    value = memory_values.get(ref)
    if value is None:
        # The resume prompt is spoken to the user, so a missing label must
        # read as a sentence instead of leaking the raw placeholder.
        if ref == _INTERRUPTED_SKILL_NAME_SLOT:
            structlogger.warning(
                "mantle.skill_executor.utterance.missing_interrupted_skill_name",
                slot_name=ref,
                placeholder=match.group(0),
            )
            return INTERRUPTED_SKILL_NAME_FALLBACK
        structlogger.warning(
            "mantle.skill_executor.utterance.missing_slot",
            slot_name=ref,
            placeholder=match.group(0),
        )
        return match.group(0)
    return str(value)


def omit_confirmation_payload_buttons(
    buttons: tuple[ResponseButton, ...],
    *,
    response_name: str | None,
) -> tuple[ResponseButton, ...]:
    """Drop reserved confirmation payloads from the buttons passed in.

    This does not look at other responses. Callers skip it for a
    confirmation question, including cancel's ask. ``resolve_response_name``
    and ``expand_button_source`` are the callers: a memory placeholder or a
    source button can otherwise place the reserved key on a different
    response, and a tap would then pass the offer check.
    """
    kept: list[ResponseButton] = []
    omitted = 0
    for button in buttons:
        payload = button.payload
        if (
            payload is not None
            and classify_confirmation_payload(payload)
            is not ConfirmationPayloadKind.NOT_CONFIRMATION
        ):
            omitted += 1
            continue
        kept.append(button)
    if omitted:
        structlogger.info(
            "mantle.confirmation_button.payload_omitted",
            response_name=response_name,
            omitted_count=omitted,
        )
    return tuple(kept)


def resolve_response_buttons(
    buttons: tuple[ResponseButton, ...],
    tracker_handle: TrackerHandle,
) -> tuple[ResponseButton, ...]:
    """Substitute memory placeholders in button titles and payloads.

    Omitted payloads are filled from the resolved title so channels always
    receive a payload string.
    """
    resolved: list[ResponseButton] = []
    for button in buttons:
        title = substitute_memory_placeholders(button.title, tracker_handle)
        payload = (
            title
            if button.payload is None
            else substitute_memory_placeholders(button.payload, tracker_handle)
        )
        resolved.append(ResponseButton(title=title, payload=payload))
    return tuple(resolved)


def substitute_custom_payload(
    custom: Mapping[str, Any] | None,
    tracker_handle: TrackerHandle,
) -> dict[str, Any] | None:
    """Substitute memory placeholders in string values inside a ``custom`` object.

    Walks nested objects and lists. Replaces string values with
    :func:`substitute_memory_placeholders` and leaves numbers, booleans,
    null, and object keys unchanged. Builds a new tree so the registry copy
    is not mutated. Returns ``None`` when *custom* is ``None``.
    """
    if custom is None:
        return None
    return {
        key: _substitute_custom_value(item, tracker_handle)
        for key, item in custom.items()
    }


def _substitute_custom_value(
    value: object,
    tracker_handle: TrackerHandle,
) -> object:
    if isinstance(value, str):
        return substitute_memory_placeholders(value, tracker_handle)
    if isinstance(value, Mapping):
        return {
            key: _substitute_custom_value(item, tracker_handle)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_substitute_custom_value(item, tracker_handle) for item in value]
    return value
