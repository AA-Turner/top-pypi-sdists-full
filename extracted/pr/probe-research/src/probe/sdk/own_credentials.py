"""Probe's own credentials (run tokens, API keys, ingest and node tokens) out of text: the one scan left on
while the SDK's full credential scan is off (ffe0722ea4), cheap enough for every log chunk and request body."""

from __future__ import annotations

import json
from collections.abc import Container
from typing import Any

from ..foundation.transcripts.credential_scan import _RULES

#: The gate's rules for Probe's own token shapes (`credential_scan/rules.py`): one list, never a copy.
_OWN_RULES = tuple(rule for rule in _RULES if rule.name.startswith("probe-"))
#: The literal prefixes those shapes start with; text holding none of them is returned untouched.
_PREFIXES = tuple(sorted({keyword for rule in _OWN_RULES for keyword in rule.keywords}))


def redact_own_credentials(text: str) -> tuple[str, tuple[str, ...]]:
    """``(text, rules that replaced something)``, each match as ``<redacted:{rule}>`` like the gate's."""
    if not any(prefix in text for prefix in _PREFIXES):
        return text, ()
    replaced: list[str] = []
    for rule in _OWN_RULES:
        text, count = rule.pattern.subn(f"<redacted:{rule.name}>", text)
        replaced.extend([rule.name] * count)
    return text, tuple(replaced)


def to_redacted_json(
    body: Any, *, found: list[tuple[str, tuple[str, ...]]] | None = None, as_typed: Container[str] = ()
) -> str:
    """``json.dumps(body)`` with Probe's own credentials out of every string; each place one was goes on ``found`` as
    (JSON pointer, rules). Strings are redacted BEFORE encoding: in the dumped text an escape (`\\n`, `\\t`) sits
    against the token and its rule's `\\b` never matches. Bodies with no Probe prefix are dumped once and returned
    as they are. The text of a top-level field in ``as_typed`` is left alone."""
    text = json.dumps(body)
    if not any(prefix in text for prefix in _PREFIXES):
        return text
    found = [] if found is None else found
    if as_typed and isinstance(body, dict):
        typed = {key: value for key, value in body.items() if key in as_typed and isinstance(value, str)}
        return json.dumps({
            key: value if key in typed else _redact_value(value, f"/{key}", found) for key, value in body.items()
        })
    return json.dumps(_redact_value(body, "", found))


def _redact_value(value: Any, path: str, found: list[tuple[str, tuple[str, ...]]]) -> Any:
    if isinstance(value, str):
        clean, rules = redact_own_credentials(value)
        if rules:
            found.append((path or "/", tuple(dict.fromkeys(rules))))
        return clean
    if isinstance(value, dict):
        clean_items = {}
        for key, item in value.items():
            clean_key = _redact_value(key, f"{path}/(a name)", found)
            clean_items[clean_key] = _redact_value(item, f"{path}/{clean_key}", found)
        return clean_items
    if isinstance(value, (list, tuple)):
        return [_redact_value(item, f"{path}/{index}", found) for index, item in enumerate(value)]
    return value
