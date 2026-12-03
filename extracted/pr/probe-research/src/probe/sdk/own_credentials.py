"""Probe's own credentials (run tokens, API keys, ingest and node tokens) out of text: the one scan left on
while the SDK's full credential scan is off (ffe0722ea4), cheap enough for every log chunk and request body."""

from __future__ import annotations

import json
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


def to_redacted_json(body: Any) -> str:
    """``json.dumps(body)`` with Probe's own credentials out of every string. Strings are redacted BEFORE
    encoding: in the dumped text an escape (`\\n`, `\\t`) sits against the token and its rule's `\\b` never
    matches. Bodies with no Probe prefix are dumped once and returned as they are."""
    text = json.dumps(body)
    if not any(prefix in text for prefix in _PREFIXES):
        return text
    return json.dumps(_redact_value(body))


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_own_credentials(value)[0]
    if isinstance(value, dict):
        return {_redact_value(key): _redact_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(item) for item in value]
    return value
