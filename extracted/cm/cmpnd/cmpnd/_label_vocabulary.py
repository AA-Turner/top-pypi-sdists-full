"""Label vocabulary HTTP calls behind ``cmpnd.Client``'s label methods.

``GET /api/v1/labels`` lists the label keys an org's traces carry and their
values, with counts. ``PUT`` and ``DELETE`` on ``/api/v1/labels/hidden`` hide a
value from the label picker and show it again. A hide is the org's setting and
never touches a trace, so a filter on a hidden value still matches. The CLI's
``cmpnd labels`` commands call the same functions.
"""

from __future__ import annotations

from typing import Any

from . import _http
from . import labels as trace_labels

VOCABULARY_PATH = "/api/v1/labels"
HIDDEN_PATH = "/api/v1/labels/hidden"


def list_vocabulary(
    client: _http.ApiClient,
    *,
    key: str | None = None,
    include_hidden: bool = False,
    after: str | None = None,
    after_key: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """One page of the org's label vocabulary: ``{"keys": [...]}``, each key with its values.

    A page holds up to 500 keys; when more follow it names ``next_after_key``, which
    ``after_key`` takes to read the next page. ``key`` lists that key alone, and
    ``after`` pages its values past one; it needs ``key``, and ``after_key`` takes
    none. ``limit`` is the values per key, 1 to 500. ``include_hidden`` also lists
    the values the org hid, marked ``hidden``.
    """
    if after is not None and key is None:
        raise ValueError("after needs key: it pages one key's values")
    if after_key is not None and key is not None:
        raise ValueError("after_key takes no key: it pages the keys")
    params: dict[str, str] = {}
    if key is not None:
        _check_key(key)
        params["key"] = key
    if include_hidden:
        params["include_hidden"] = "true"
    if after is not None:
        params["after"] = after
    if after_key is not None:
        params["after_key"] = after_key
    if limit is not None:
        params["limit"] = str(limit)
    return client.get(VOCABULARY_PATH, params=params)


def set_hidden(client: _http.ApiClient, key: str, value: object, *, hidden: bool) -> None:
    """Hide one label value from the picker, or show it again.

    Hiding a hidden value, or showing one that is not hidden, changes nothing.
    """
    _check_key(key)
    if not isinstance(value, str):
        raise ValueError(f"label value must be a string, got {type(value).__name__}")
    problem = trace_labels.value_problem(key, value)
    if problem is not None:
        raise ValueError(problem)
    body = {"key": key, "value": value}
    if hidden:
        client.put(HIDDEN_PATH, json=body)
    else:
        client.delete(HIDDEN_PATH, json=body)


def _check_key(key: object) -> None:
    problem = trace_labels.key_problem(key)
    if problem is not None:
        raise ValueError(problem)
