"""Every string-list argument also takes one bare string, as a one-item list (`by: "step"`, `refs: "run:x"`), or a
JSON list in a string: the call is normalized raw in `_RetiringMCP.call_tool`, before any check (R12)."""

from __future__ import annotations

import json
from typing import Any

#: Schema keys that describe the list itself; the rest (title, description, default) stay on the parameter.
_ARRAY_KEYS = ("type", "items", "minItems", "maxItems", "uniqueItems")


def get_string_lists(parameters: dict[str, Any]) -> frozenset[str]:
    """The parameters whose input is a list of strings, else null or one string; never a list-or-something-else
    (`browse.latest_metrics` also takes `true`, so a string there is not one key)."""
    names = []
    for name, schema in parameters.get("properties", {}).items():
        branches = schema.get("anyOf", [schema])
        arrays = [branch for branch in branches if branch.get("type") == "array"]
        others = [branch for branch in branches if branch.get("type") != "array"]
        if (
            len(arrays) == 1
            and _is_string(arrays[0].get("items", {}), parameters)
            and all(branch.get("type") == "null" or _is_string(branch, parameters) for branch in others)
        ):
            names.append(name)
    return frozenset(names)


def set_string_form(parameters: dict[str, Any], names: frozenset[str]) -> None:
    """Publish each list's one-string form (its item's schema) so a client that validates first can send it."""
    for name in names:
        schema = parameters["properties"][name]
        if "anyOf" not in schema:
            array = {key: schema.pop(key) for key in _ARRAY_KEYS if key in schema}
            schema["anyOf"] = [array]
        branches = schema["anyOf"]
        item = next(branch for branch in branches if branch.get("type") == "array")["items"]
        if item not in branches:
            branches.append(dict(item))


def to_one_item_lists(arguments: dict[str, Any], names: frozenset[str]) -> dict[str, Any]:
    """`arguments` with each string sent to a list in `names` as a list: a JSON list in a string (`'["a", "b"]'`,
    how some clients send every list) as that list, any other string as a one-item list. Read here, not left to
    FastMCP's pre-parse, because `entity.refs` is checked before it (an advertised string form drew JSON text)."""
    out = dict(arguments)
    for name in names & out.keys():
        value = out[name]
        if isinstance(value, str):
            listed = _read_json_list(value)
            out[name] = [value] if listed is None else listed
    return out


def _is_string(schema: dict[str, Any], parameters: dict[str, Any]) -> bool:
    ref = schema.get("$ref", "")
    if ref.startswith("#/$defs/"):
        schema = parameters.get("$defs", {}).get(ref.removeprefix("#/$defs/"), {})
    return schema.get("type") == "string"


def _read_json_list(text: str) -> list[Any] | None:
    """The list a string holds as JSON, else None (an empty list stays a list, for the list check to refuse)."""
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, list) else None
