"""Which config values a `config_inputs` path names: a dotted path into the run's config, `*` any key at
one level (sent under the real key), a list's items each (`<path>[<i>]`). The server's twin:
`app/files/catalog/declared/paths.py`."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: Matches any key at exactly one level.
WILDCARD = "*"
#: A concrete path's list index, `<path>[<i>]`.
_INDEXED = re.compile(r"^(?P<base>.*)\[(?P<index>\d+)\]$")
#: What `get_value_at` answers for a path that names nothing.
MISSING = object()


@dataclass(frozen=True)
class MatchedValue:
    """One value a path names and the concrete path it sits at. Only a non-empty string can be sent; any
    other value is `bad_value`."""

    path: str
    value: Any

    @property
    def is_text(self) -> bool:
        return isinstance(self.value, str) and bool(self.value.strip())


def match_path(config: Any, path: str) -> list[MatchedValue]:
    """Every value ``path`` names in ``config``, in config order: a list gives each item; a missing key,
    or a list on the way, names nothing."""
    found: list[MatchedValue] = []
    _walk(config, path.split("."), [], found)
    return found


def _walk(node: Any, rest: list[str], walked: list[str], found: list[MatchedValue]) -> None:
    if not rest:
        _collect(node, ".".join(walked), found)
        return
    if not isinstance(node, Mapping):
        return
    head, tail = rest[0], rest[1:]
    if head == WILDCARD:
        for key, child in node.items():
            _walk(child, tail, [*walked, str(key)], found)
    elif head in node:
        _walk(node[head], tail, [*walked, head], found)


def _collect(node: Any, path: str, found: list[MatchedValue]) -> None:
    if isinstance(node, (list, tuple)):
        found.extend(MatchedValue(f"{path}[{index}]", item) for index, item in enumerate(node))
    else:
        found.append(MatchedValue(path, node))


def get_value_at(config: Any, path: str) -> Any:
    """The value at one concrete path `match_path` gave (`a.b`, `a.b[2]`), or `MISSING`."""
    indexed = _INDEXED.match(path)
    base = indexed.group("base") if indexed else path
    node = config
    for key in base.split("."):
        if not isinstance(node, Mapping) or key not in node:
            return MISSING
        node = node[key]
    if indexed is not None:
        index = int(indexed.group("index"))
        if not isinstance(node, (list, tuple)) or index >= len(node):
            return MISSING
        node = node[index]
    return node
