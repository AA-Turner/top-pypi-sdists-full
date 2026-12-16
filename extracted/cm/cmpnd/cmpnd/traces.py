"""Deprecated programmatic trace reads. Use ``cmpnd.Client`` instead.

``cmpnd.traces.list`` / ``cmpnd.traces.show`` remain for backwards compatibility
and still work, but warn: the data verbs belong on a client, not on bare
``cmpnd``. Read traces through ``cmpnd.Client().list_traces(...)`` and
``cmpnd.Client().get_trace(trace_id)``. The implementation lives in
:mod:`cmpnd._traces`, which the client calls directly.
"""

from __future__ import annotations

import builtins
import warnings
from collections.abc import Mapping
from typing import Any

from . import _traces


def list(
    *,
    status: str | None = None,
    query: str | None = None,
    model: str | None = None,
    program: str | None = None,
    module: str | None = None,
    deployment: str | None = None,
    tags: builtins.list[str] | None = None,
    labels: Mapping[str, str | builtins.list[str]] | None = None,
    since: str | None = None,
    until: str | None = None,
    all_history: bool = False,
    limit: int = 50,
    offset: int = 0,
    cursor: str | None = None,
    api_key: str | None = None,
    endpoint: str | None = None,
) -> dict[str, Any]:
    """Deprecated: use ``cmpnd.Client().list_traces(...)``."""
    _warn("list", "list_traces")
    return _traces.list(
        status=status,
        query=query,
        model=model,
        program=program,
        module=module,
        deployment=deployment,
        tags=tags,
        labels=labels,
        since=since,
        until=until,
        all_history=all_history,
        limit=limit,
        offset=offset,
        cursor=cursor,
        api_key=api_key,
        endpoint=endpoint,
    )


def show(
    trace_id: str, *, expand: bool = False, api_key: str | None = None, endpoint: str | None = None
) -> dict[str, Any]:
    """Deprecated: use ``cmpnd.Client().get_trace(trace_id)``."""
    _warn("show", "get_trace")
    return _traces.show(trace_id, expand=expand, api_key=api_key, endpoint=endpoint)


def _warn(old: str, new: str) -> None:
    warnings.warn(
        f"cmpnd.traces.{old}() is deprecated; use cmpnd.Client().{new}() instead.",
        DeprecationWarning,
        stacklevel=3,
    )
