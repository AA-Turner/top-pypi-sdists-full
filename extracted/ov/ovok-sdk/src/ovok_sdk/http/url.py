"""URL path and query encoding."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from urllib.parse import quote, urlencode

QueryValue = str | int | float | bool | Sequence[str] | None
QueryParams = Mapping[str, QueryValue]

LIST_SEPARATOR = ","
PATH_SEPARATOR = "/"


def join_path(*parts: str) -> str:
    """Join path parts with single slashes, dropping empty parts and outer slashes."""
    trimmed = (part.strip(PATH_SEPARATOR) for part in parts)
    return PATH_SEPARATOR.join(part for part in trimmed if part)


def path_segment(value: str) -> str:
    """Percent-encode `value` for use as one path segment, including any `/`."""
    return quote(value, safe="")


def to_query_string(params: QueryParams) -> str:
    """Ovok's encoding: `?a=1&b=x,y`, a list comma-joined and None skipped.

    Returns:
        The query string with its leading `?`, or `""` when there are no parameters.
    """
    pairs = [(key, _joined(value)) for key, value in params.items() if value is not None]
    return _prefixed(urlencode(pairs))


def to_search_query(params: QueryParams) -> str:
    """FHIR's encoding: a list repeats its key, which FHIR reads as AND; write "a,b" for OR.

    Returns:
        The query string with its leading `?`, or `""` when there are no parameters.
    """
    pairs = [f"{path_segment(key)}={path_segment(value)}" for key, raw in params.items() for value in _values(raw)]
    return _prefixed("&".join(pairs))


def _joined(value: QueryValue) -> str:
    return LIST_SEPARATOR.join(_values(value))


def _values(value: QueryValue) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [_text(entry) for entry in value]
    return [_text(value)]


def _text(value: object) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _prefixed(query: str) -> str:
    return f"?{query}" if query else ""
