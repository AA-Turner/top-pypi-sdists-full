"""An app's configuration as TOML text, and the repository names it may hold."""

from __future__ import annotations

import re

from action_platform.core.exception import TemplateError

_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
    "\b": "\\b",
    "\f": "\\f",
}

OWNER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+\Z")
REPO_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$"
)


def toml_str(value: str) -> str:
    """`value` as a TOML basic string, quotes included: anything the user typed stays inside the quotes."""
    out = []

    for ch in value:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif ord(ch) < 0x20 or ch == "\x7f":
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)

    return '"' + "".join(out) + '"'


def toml_key(key: str) -> str:
    return key if BARE_KEY.match(key) else toml_str(key)


def toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, int | float):
        return str(value)

    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"

    if isinstance(value, dict):
        pairs = ", ".join(f"{toml_key(k)} = {toml_value(v)}" for k, v in value.items())

        return f"{{ {pairs} }}" if pairs else "{}"

    return toml_str(str(value))


def dump_toml(data: dict, prefix: str = "") -> str:
    """The tables of a configuration as text: scalars of a table first, then its sub-tables as `[a.b]` and its arrays of tables as `[[a.b]]`; a table inside one of those entries is inline."""
    lines: list[str] = []
    arrays = {k: v for k, v in data.items() if _is_array_of_tables(v)}
    scalars = {
        k: v for k, v in data.items() if not isinstance(v, dict) and k not in arrays
    }
    tables = {k: v for k, v in data.items() if isinstance(v, dict)}

    if prefix and (scalars or not tables):
        lines.append(f"[{prefix}]")

    for key, value in scalars.items():
        lines.append(f"{key} = {toml_value(value)}")

    if prefix and (scalars or not tables):
        lines.append("")

    for key, value in tables.items():
        lines.append(dump_toml(value, f"{prefix}.{key}" if prefix else key))

    for key, items in arrays.items():
        path = f"{prefix}.{key}" if prefix else key

        for item in items:
            lines.append(f"[[{path}]]")
            lines.extend(f"{k} = {toml_value(v)}" for k, v in item.items())
            lines.append("")

    return "\n".join(line for line in lines if line is not None).rstrip("\n") + "\n"


def _is_array_of_tables(value: object) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, dict) for item in value)
    )


def check_owner(owner: str) -> str:
    if not OWNER_RE.match(owner):
        raise TemplateError(f"invalid repository owner: {owner!r}")

    return owner


def check_repo(repo: str) -> str:
    if not REPO_RE.match(repo):
        raise TemplateError(f"invalid repository name: {repo!r} (expected owner/name)")

    return repo
