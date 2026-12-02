"""Trace-read HTTP calls behind ``cmpnd.Client``'s trace methods.

The implementation of ``list`` and ``show`` over the shared ``_http`` transport.
:class:`cmpnd.Client`'s ``list_traces`` / ``get_trace`` call these directly; the
deprecated :mod:`cmpnd.traces` shim wraps them with a warning. The filter and
verb names match the ``cmpnd traces`` CLI vocabulary — ``list`` filtered by
``query`` / ``program`` / ``module`` / ``deployment`` / ``tags`` / ``labels`` /
``since`` / ``until`` / ``all_history``, and ``show`` for one trace — so the surfaces do not drift.
"""

from __future__ import annotations

import builtins
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from cmpnd_ingest import retry

from . import _account, _http, _timespec, configuration, identity
from . import labels as trace_labels

# The traces route paginates by page number; these verbs offer the friendlier
# limit/offset pair and map it, matching how the CLI presents pagination.
_DEFAULT_LIMIT = 50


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
    limit: int = _DEFAULT_LIMIT,
    offset: int = 0,
    api_key: str | None = None,
    endpoint: str | None = None,
) -> dict[str, Any]:
    """List and search traces, newest first.

    Returns the raw response: ``{"traces": [...], "total": N, ...}``. It also
    carries ``default_window_applied`` and ``start_time_from`` when no time filter
    was given, so the caller can tell an org-wide total from a windowed one. Each
    trace carries its attributes in ``labels``.

    The filters mirror ``cmpnd traces list``: ``query`` searches the indexed span text
    of one program's traces, so it needs ``program``, and a ``query`` without one
    raises ``ValueError`` before anything is sent; ``program`` names the program by
    its name or its program id (``p_…``);
    ``deployment`` is a deployment id. ``labels`` maps a label key to a value, or to
    a list of values any of which matches; a trace matches when its label holds the
    value, as the string or as an element of its list, for every key given. A key the
    trace's tags or metadata set is a label like any other, so ``labels`` finds a
    trace by your own identifier. Reserved keys such as ``dspy.module_class`` and
    ``cmpnd.optimization.phase`` filter like any other. ``module`` is the label
    filter ``{"dspy.module_class": module}``, and ``tags`` the label filter
    ``{"project": tags}``, which matches any of the given projects; naming the same
    key in ``labels`` too raises ``ValueError``. No index serves a label, so without
    ``program`` a label filter reads every trace in the time range and slows as the
    range grows. Pair it with a program or a shorter ``since``. ``since`` /
    ``until`` accept an ISO 8601 timestamp, a bare date (``YYYY-MM-DD``), or a
    duration back from now (``30d``, ``2w``, ``12h``, ``90m``), resolved the same
    way the CLI resolves ``--since`` / ``--until``. An upper bound needs a lower
    one, and ``all_history`` (the CLI's ``--all``) cannot combine with either bound
    — the backend enforces both.

    ``api_key`` / ``endpoint`` override the configured credentials for this call.
    """
    require_program_for_query(query, program)
    body: dict[str, Any] = _pagination(limit, offset)
    if all_history:
        body["max_window"] = True
    for wire_key, val in (
        ("status", status),
        ("q", query),
        ("model", model),
        ("deployment_id", deployment),
    ):
        if val is not None:
            body[wire_key] = val
    if program is not None:
        body.update(program_filter(program))
    # An empty filter filters nothing, so it stays off the wire.
    if filters := label_filter(labels or {}, module=module, projects=tags):
        body["labels"] = filters
    if since is not None:
        body["start_time_from"] = _timespec.resolve_search_time(since)
    if until is not None:
        body["start_time_to"] = _timespec.resolve_search_time(until, end_of_day=True)
    return search(_client(api_key, endpoint), body)


SEARCH_PATH = "/api/v1/traces/search"


def require_program_for_query(query: str | None, program: str | None) -> None:
    """Raise ``ValueError`` for a ``query`` without a ``program``.

    The server runs a query only inside one program and refuses a search with a
    query and no program filter. Raising first keeps the request off the wire and
    says what to change. One check for ``list`` and ``Client.list_traces``.
    """
    if query and program is None:
        raise ValueError(
            "query searches inside one program: pass program= with the program's name "
            "or p_ id, or drop query and filter by status, model, labels, deployment or time"
        )


#: How many times a search is sent while serve answers that it is busy with other
#: label searches: the first try and the retries after each wait it asks for.
BUSY_SEARCH_ATTEMPTS = 5

#: The ``error_code`` of serve's 429 for an org-wide label search it did not admit,
#: whether the organization or the whole server task was at its cap.
LABEL_SEARCH_BUSY = "label_search_busy"

# The wait between tries, a seam for tests.
_sleep = time.sleep


def search(
    client: _http.ApiClient,
    body: dict[str, Any],
    *,
    on_wait: Callable[[int, float], None] | None = None,
) -> Any:
    """Send one trace search, waiting out serve's busy answer, and return the answer.

    Serve admits a few org-wide label searches at a time, and answers the next with
    429, ``error_code`` :data:`LABEL_SEARCH_BUSY` and a ``Retry-After``. A search is
    a read, so it is sent again after the wait serve asks for, up to
    :data:`BUSY_SEARCH_ATTEMPTS` tries in all, and then raises ``ApiError`` with
    serve's own message and code, which say whether the organization or the server
    was busy. Any other refusal, a 429 with another code among them, raises at once.
    ``on_wait`` hears each wait, as ``(retry number from 0, seconds)``, before it
    starts. One loop for the CLI and the SDK.
    """
    for attempt in range(BUSY_SEARCH_ATTEMPTS):
        try:
            answer = client.post(SEARCH_PATH, json=body)
        except _http.ApiError as refusal:
            if refusal.status_code != 429 or refusal.error_code != LABEL_SEARCH_BUSY:
                raise
            if attempt == BUSY_SEARCH_ATTEMPTS - 1:
                reason = refusal.detail.get("error")
                raise _http.ApiError(
                    f"the cmpnd server is still busy with other label searches after "
                    f"{BUSY_SEARCH_ATTEMPTS} tries: {reason if isinstance(reason, str) else str(refusal)}. "
                    "Try again shortly, or narrow the search to a program or a shorter time range.",
                    status_code=429,
                    error_code=refusal.error_code,
                    detail=refusal.detail,
                    retry_after=refusal.retry_after,
                ) from refusal
            wait = refusal.retry_after if refusal.retry_after is not None else retry.delay_for(attempt)
            wait = min(wait, retry.MAX_DELAY_SECONDS)
            if on_wait is not None:
                on_wait(attempt, wait)
            _sleep(wait)
            continue
        return answer
    raise AssertionError("unreachable: the last attempt returns or raises")


def program_filter(value: str) -> dict[str, str]:
    """The search-body key for one program filter value.

    A program id (``p_…``) goes in ``program_id`` and anything else is a program
    name, since no name starts with ``p_``. One helper for the CLI and the SDK,
    so the two cannot split.
    """
    text = value.strip()
    if identity.is_program_id(text):
        return {"program_id": text}
    return {"program_name": value}


def label_filter(
    labels: object,
    *,
    module: str | None = None,
    projects: Sequence[str] | None = None,
) -> dict[str, str | builtins.list[str]]:
    """The search body's ``labels``: each key to a value or to a list of values.

    ``module`` adds the filter ``dspy.module_class`` = ``module``, and ``projects``
    the filter ``project`` = any of ``projects``. An empty one adds nothing. Naming
    either key in ``labels`` as well raises ``ValueError``.

    Refuses, with a ``ValueError``, a key that cannot name a label and a value that
    is not a string or a non-empty list of strings. It holds the filter to the caps
    serve's search refuses past: at most ``MAX_KEYS`` keys, and per key at most
    ``MAX_LIST_LENGTH`` values of at most ``MAX_VALUE_BYTES`` bytes. One helper for
    the CLI and the SDK, so the two cannot split.
    """
    if not isinstance(labels, Mapping):
        raise ValueError("labels must be a dict of label keys to a value or a list of values")
    labels = dict(cast("Mapping[object, object]", labels))
    for key, value in ((trace_labels.MODULE_CLASS, module), (trace_labels.PROJECT, projects)):
        if not value:
            continue
        if key in labels:
            raise ValueError(f"{key!r} is filtered twice: name it once, as a label or through its own option")
        labels[key] = value if isinstance(value, str) else [*value]
    if len(labels) > trace_labels.MAX_KEYS:
        raise ValueError(f"a label filter names at most {trace_labels.MAX_KEYS} keys, not {len(labels)}")
    out: dict[str, str | builtins.list[str]] = {}
    for key, value in labels.items():
        problem = trace_labels.key_problem(key)
        if problem is not None:
            raise ValueError(problem)
        assert isinstance(key, str)
        if isinstance(value, str):
            _check_filter_value(key, value)
            out[key] = value
            continue
        # This module's own `list` shadows the builtin, hence `builtins.list`.
        if not isinstance(value, (builtins.list, tuple)) or not all(isinstance(v, str) for v in value):
            raise ValueError(f"label filter {key!r} must be a string or a list of strings")
        if not value:
            raise ValueError(f"label filter {key!r} needs at least one value")
        if len(value) > trace_labels.MAX_LIST_LENGTH:
            raise ValueError(
                f"label filter {key!r} names at most {trace_labels.MAX_LIST_LENGTH} values, not {len(value)}"
            )
        for v in value:
            _check_filter_value(key, v)
        out[key] = [*value]
    return out


def _check_filter_value(key: str, value: str) -> None:
    if len(value.encode("utf-8")) > trace_labels.MAX_VALUE_BYTES:
        raise ValueError(f"label filter {key!r} has a value longer than {trace_labels.MAX_VALUE_BYTES} bytes")


def show(trace_id: str, *, api_key: str | None = None, endpoint: str | None = None) -> dict[str, Any]:
    """Fetch one trace and its spans: ``{"schema_version": 2, "trace": {...}, "spans": [...]}``.

    ``schema_version`` versions the answer. A span carries no labels of its own;
    the trace's ``labels`` hold them. ``component_signatures`` is JSON, or ``None``.

    ``api_key`` / ``endpoint`` override the configured credentials for this call.
    """
    return _client(api_key, endpoint).get(f"/api/v1/traces/{trace_id}")


def _client(api_key: str | None, endpoint: str | None) -> _http.ApiClient:
    """Build a transport from the resolved credentials.

    Resolution order: an explicit ``api_key`` / ``endpoint`` argument, then whatever
    ``cmpnd.configure()`` set, then the ``CMPND_API_KEY`` / ``CMPND_ENDPOINT``
    environment, then the key ``cmpnd login`` stored for the endpoint (see
    :mod:`cmpnd._account`). The endpoint falls back to the public platform when
    nothing names one; a missing API key raises, since no read is possible without one.
    """
    cfg = configuration.get_config()
    resolved_endpoint = _account.endpoint(endpoint, cfg.endpoint if cfg else None)
    resolved_key = _account.api_key(api_key, resolved_endpoint, cfg.api_key if cfg else None)
    if not resolved_key:
        raise _http.ApiError(_account.missing_key_message(resolved_endpoint))
    return _http.ApiClient(resolved_key, resolved_endpoint)


def _pagination(limit: int, offset: int) -> dict[str, Any]:
    """Map the caller's limit/offset onto the route's page/page_size.

    The route addresses rows by page, so the offset must be a whole multiple of the
    limit — the same rule the CLI's pagination helper enforces.
    """
    if limit <= 0:
        raise _http.ApiError("limit must be positive")
    if offset < 0:
        raise _http.ApiError("offset must not be negative")
    if offset % limit != 0:
        lower = (offset // limit) * limit
        raise _http.ApiError(
            f"offset must be a multiple of limit (the traces route paginates by page); "
            f"try offset {lower} or {lower + limit}"
        )
    return {"page": offset // limit + 1, "page_size": limit}
