"""Shape-aware anonymization for string leaves inside ``BotUttered.data``."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from rasa.mantle.content.static_buttons import (
    SET_MEMORY_PREFIX,
    SetMemoryPayloadError,
    is_set_memory_payload,
    parse_static_set_memory_payload,
)
from rasa.shared.constants import INTENT_MESSAGE_PREFIX

_QUOTE_CHARS = ('"', "'")
# Bare `/<name>` payload: slot-masked only, never sent to GLiNER.
_BARE_COMMAND_PATTERN = re.compile(r"^/[A-Za-z0-9_.\-]+$")
# Intent with entities, `/name{json}`; optional `@<confidence>` is part of the prefix.
_JSON_COMMAND_PATTERN = re.compile(
    r"^(?P<prefix>/[A-Za-z0-9_.\-]+(?:@[0-9]+(?:\.[0-9]+)?)?)(?P<body>\{.*\})$",
    re.DOTALL,
)
# Slot setting, `/name(key=value, ...)`; greedy body so values may contain `)`.
_PAREN_COMMAND_PATTERN = re.compile(
    r"^(?P<prefix>/[A-Za-z0-9_.\-]+)\((?P<body>.*)\)$",
    re.DOTALL,
)
# Each part must be `key=value` with an identifier key; otherwise do a full scan.
_ASSIGNMENT_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")


@dataclass(frozen=True)
class _Maskers:
    """Callbacks for values (slots plus GLiNER), structure (slots only), and numbers."""

    text: Callable[[str], str]
    slots: Callable[[str], str]
    number: Optional[Callable[[Union[int, float], Optional[str]], Any]] = None


def anonymize_payload_string(
    value: str,
    anonymize_text: Callable[[str], str],
    anonymize_slots: Callable[[str], str],
    anonymize_number: Optional[
        Callable[[Union[int, float], Optional[str]], Any]
    ] = None,
) -> str:
    """Anonymize a string leaf from ``BotUttered.data`` while preserving command shape.

    Plain text is passed directly to *anonymize_text*. For recognized command-style
    payloads, values are anonymized with *anonymize_text* while command names and
    keys get only *anonymize_slots*, so GLiNER never rewrites them. Bare
    ``/<name>`` payloads get only *anonymize_slots*. Numeric leaves in JSON
    commands use *anonymize_number* when provided. Unparseable command-like
    strings fall back to a full scan via *anonymize_text*.

    Args:
        value: String leaf from ``BotUttered.data``.
        anonymize_text: Callback that applies slot masking and GLiNER to free text.
        anonymize_slots: Callback that applies only known sensitive slot masking.
        anonymize_number: Optional callback for numeric leaves in JSON commands,
            receiving ``(number, containing_key)``.

    Returns:
        The anonymized string.
    """
    if not value:
        return value

    maskers = _Maskers(
        text=anonymize_text, slots=anonymize_slots, number=anonymize_number
    )

    if value.startswith(INTENT_MESSAGE_PREFIX):
        return _anonymize_slash_command(value, maskers)

    if is_set_memory_payload(value):
        return _anonymize_set_memory_payload(value, maskers)

    return anonymize_text(value)


def _anonymize_slash_command(value: str, maskers: _Maskers) -> str:
    if _BARE_COMMAND_PATTERN.match(value):
        return maskers.slots(value)

    json_match = _JSON_COMMAND_PATTERN.match(value)
    if json_match is not None:
        anonymized_json = _anonymize_json_command_body(
            json_match.group("body"), maskers
        )
        if anonymized_json is not None:
            prefix = maskers.slots(json_match.group("prefix"))
            return f"{prefix}{anonymized_json}"

    paren_match = _PAREN_COMMAND_PATTERN.match(value)
    if paren_match is not None:
        anonymized_args = _anonymize_paren_command_body(
            paren_match.group("body"), maskers
        )
        if anonymized_args is not None:
            prefix = maskers.slots(paren_match.group("prefix"))
            return f"{prefix}({anonymized_args})"

    return maskers.text(value)


def _anonymize_set_memory_payload(value: str, maskers: _Maskers) -> str:
    try:
        parse_static_set_memory_payload(value)
    except SetMemoryPayloadError:
        return maskers.text(value)

    body = value[len(SET_MEMORY_PREFIX) :]
    ref_part, raw_value = body.split("=", 1)
    # Leave `ref_part` untouched: it is a builder-authored `memory.<scope>.<entry>` ref.
    anonymized_value = maskers.text(raw_value)
    return f"{SET_MEMORY_PREFIX}{ref_part}={anonymized_value}"


def _reject_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _anonymize_json_command_body(body: str, maskers: _Maskers) -> Optional[str]:
    try:
        parsed = json.loads(body, object_pairs_hook=_reject_duplicate_keys)
        if not isinstance(parsed, dict):
            return None
        anonymized = _anonymize_json_values(parsed, maskers)
        if anonymized == parsed:
            return body
        return json.dumps(anonymized, ensure_ascii=False, allow_nan=False)
    except (ValueError, RecursionError):
        return None


def _anonymize_json_values(
    value: Any, maskers: _Maskers, containing_key: Optional[str] = None
) -> Any:
    if isinstance(value, str):
        return maskers.text(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if maskers.number is not None:
            return maskers.number(value, containing_key)
        return value
    if isinstance(value, dict):
        anonymized: Dict[str, Any] = {}
        for key, item in value.items():
            unique_key = _unique_key(maskers.slots(key), anonymized)
            anonymized[unique_key] = _anonymize_json_values(
                item, maskers, containing_key=key
            )
        return anonymized
    if isinstance(value, list):
        return [
            _anonymize_json_values(item, maskers, containing_key=containing_key)
            for item in value
        ]
    return value


def _unique_key(key: str, taken: Dict[str, Any]) -> str:
    if key not in taken:
        return key
    suffix = 2
    while f"{key}_{suffix}" in taken:
        suffix += 1
    return f"{key}_{suffix}"


def _anonymize_paren_command_body(body: str, maskers: _Maskers) -> Optional[str]:
    if not body.strip():
        return body

    parts = _split_comma_separated_assignments(body)
    if parts is None:
        return None

    rebuilt: List[str] = []
    for part in parts:
        parsed_part = _anonymize_assignment_part(part, maskers)
        if parsed_part is None:
            return None
        rebuilt.append(parsed_part)

    return ",".join(rebuilt)


def _split_comma_separated_assignments(body: str) -> Optional[List[str]]:
    parts: List[str] = []
    current: List[str] = []
    quote_char: Optional[str] = None
    escaped = False

    for char in body:
        if escaped:
            current.append(char)
            escaped = False
            continue
        if quote_char is not None:
            current.append(char)
            if char == "\\":
                escaped = True
            elif char == quote_char:
                quote_char = None
            continue
        if char in _QUOTE_CHARS:
            quote_char = char
            current.append(char)
        elif char == ",":
            parts.append("".join(current))
            current = []
        else:
            current.append(char)

    if quote_char is not None:
        return None

    parts.append("".join(current))
    return parts


def _anonymize_assignment_part(part: str, maskers: _Maskers) -> Optional[str]:
    if "=" not in part:
        return None
    raw_key, raw_val = part.split("=", 1)
    if not _ASSIGNMENT_KEY_PATTERN.match(raw_key.strip()):
        return None

    leading_ws, inner, trailing_ws = _split_whitespace(raw_val)
    if len(inner) >= 2 and inner[0] == inner[-1] and inner[0] in _QUOTE_CHARS:
        quote = inner[0]
        anonymized_inner = f"{quote}{maskers.text(inner[1:-1])}{quote}"
    else:
        anonymized_inner = maskers.text(inner)
    return f"{maskers.slots(raw_key)}={leading_ws}{anonymized_inner}{trailing_ws}"


def _split_whitespace(text: str) -> Tuple[str, str, str]:
    stripped_left = text.lstrip()
    leading = text[: len(text) - len(stripped_left)]
    stripped_both = stripped_left.rstrip()
    trailing = stripped_left[len(stripped_both) :]
    return leading, stripped_both, trailing
