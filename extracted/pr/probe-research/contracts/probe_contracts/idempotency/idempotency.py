"""The routes that honour `Idempotency-Key` (0243), defined once. The server's middleware
(`app/core/http/idempotency.py`) keys them; the CLI and SDK read a byte copy
(`agent/src/probe/foundation/idempotency/idempotency.py`) to decide which failed write may be queued
again after its reply was lost (outbox plan T9.1, rules D1-D3). Stdlib only.

APPEND-ONLY: a route never leaves the list and the key life is never lowered, since a released
client may already have queued a write that relies on both. Each entry names the list version
that added it; the server declares every version up to `LIST_VERSION` in `/v1/server/features`
(`get_feature_names`), so a client trusts an entry only on a server that keys it."""

from __future__ import annotations

import re
from typing import Any, NamedTuple
from urllib.parse import unquote
from uuid import uuid4

#: The newest list version. Bump it when appending; the new entries take it as `since`.
LIST_VERSION = 2
#: How long the server keeps a key's receipt: past it, the same key runs the write again. Covers the
#: client's longest resend path (a day's transient budget plus a day's dead-letter retry), 5 days spare.
KEY_TTL_SECONDS = 7 * 24 * 3600
#: The largest request body the server keys; a bigger one passes through unkeyed (`MAX_BODY_BYTES`).
MAX_KEYED_BODY_BYTES = 1024 * 1024
#: `/v1/server/features` names a list version as this prefix plus its number.
FEATURE_PREFIX = "idempotency_routes_v"


class KeyedRoute(NamedTuple):
    """A route whose writes the server keys: a resend with the same key gets the stored answer."""

    method: str
    pattern: re.Pattern[str]
    #: The list version that added it.
    since: int


class ReplaySafeRoute(NamedTuple):
    """A route that is safe to send twice with no key, and why."""

    method: str
    pattern: re.Pattern[str]
    why: str
    #: The body field that makes it so. A write without one gets one (`add_body_key`).
    body_key: str | None = None
    #: Its pattern's group 1 may be a name, which another record can hold later: such a write never waits (`can_wait`).
    is_by_name: bool = False


def _make_keyed(method: str, pattern: str, since: int = 1) -> KeyedRoute:
    return KeyedRoute(method, re.compile(pattern), since)


_EXPERIMENT = r"^/v1/projects/[^/]+/experiments/[^/]+"

ALLOWLIST: tuple[KeyedRoute, ...] = (
    # The daemon's `probe` writes (0243, R12/T3). Not groups' or artifacts' notes: gone 2026-10-16 (410).
    _make_keyed("POST", r"^/v1/(?:projects|runs)/[^/]+/sub-notes$"),
    _make_keyed("PATCH", r"^/v1/(?:projects|runs)/[^/]+/sub-notes$"),
    _make_keyed("PATCH", r"^/v1/sub-notes/[^/]+$"),
    _make_keyed("POST", r"^/v1/projects$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/groups$"),
    _make_keyed("PATCH", r"^/v1/runs/[^/]+$"),
    _make_keyed("PATCH", r"^/v1/projects/[^/]+$"),
    _make_keyed("PATCH", r"^/v1/groups/[^/]+$"),
    _make_keyed("POST", r"^/v1/artifacts/[^/]+/move$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/papers$"),
    _make_keyed("PATCH", r"^/v1/papers/[^/]+$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/references$"),
    _make_keyed("POST", r"^/v1/relations$"),
    # A run's data use: an upsert, but a replay must not add its evidence entry twice.
    _make_keyed("POST", r"^/v1/runs/[^/]+/uses$"),
    _make_keyed("POST", r"^/v1/runs/[^/]+/views$"),
    _make_keyed("PATCH", r"^/v1/views/[^/]+$"),
    # The move-to-trash deletes (0261) only.
    _make_keyed("DELETE", r"^/v1/(?:runs|groups|projects)/[^/]+$"),
    # The experiment API's twins of the writes above (X21).
    _make_keyed("POST", r"^/v1/projects/[^/]+/experiments$"),
    _make_keyed("POST", _EXPERIMENT + r"/fork$"),
    _make_keyed("PATCH", _EXPERIMENT + r"$"),
    _make_keyed("DELETE", _EXPERIMENT + r"$"),
    _make_keyed("POST", _EXPERIMENT + r"/groups$"),
    _make_keyed("POST", _EXPERIMENT + r"/sub-notes$"),
    _make_keyed("PATCH", _EXPERIMENT + r"/sub-notes$"),
    # 0548: a plan's stage links and stage updates. Not the plan save: REPLAY_SAFE.
    _make_keyed("PUT", r"^/v1/projects/[^/]+/plan/links$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/decisions$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/plan/stages/[^/]+/updates$"),
    # T9.1: every other route a queued CLI or daemon write sends (D3).
    _make_keyed("POST", r"^/v1/(?:projects|workspaces)/[^/]+/best$"),
    _make_keyed("POST", r"^/v1/sources$"),
    _make_keyed("POST", r"^/v1/evals$"),
    _make_keyed("POST", r"^/v1/catalog/datasets$"),
    _make_keyed("POST", r"^/v1/artifacts/[^/]+/versions$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/code-sources$"),
    _make_keyed("POST", r"^/v1/projects/[^/]+/commits/[^/]+/mark$"),
    _make_keyed("POST", r"^/v1/runs/[^/]+/edits$"),
    _make_keyed("POST", r"^/v1/edits/[^/]+/revert$"),
    _make_keyed("POST", r"^/v1/compute/directives/[^/]+/replies$"),
    _make_keyed("POST", r"^/v1/sessions/[^/]+/messages$"),
    _make_keyed("POST", r"^/v1/runs/[^/]+/commands/[^/]+$"),
    _make_keyed("POST", r"^/v1/runs/[^/]+/samples/evidence/documents/[^/]+$"),
    # Whole-value PUTs a second person can edit (E15): resent after a newer edit, a keyed one
    # replays its answer instead of putting the old value back. Summary and visuals carry
    # `expected_version`: unkeyed, a resend of one that landed would 409 and dead-letter.
    _make_keyed("PUT", r"^/v1/projects/[^/]+/summary$"),
    _make_keyed("PUT", r"^/v1/projects/[^/]+(?:/experiments/[^/]+)?/visuals$"),
    _make_keyed("PUT", r"^/v1/projects/[^/]+/panes/[^/]+$"),
    _make_keyed("PUT", r"^/v1/projects/[^/]+/preview$"),
    _make_keyed("PUT", r"^/v1/chart-settings$"),
    _make_keyed("PUT", r"^/v1/runs/[^/]+/(?:chart-title|key-metrics)$"),
    # T9.1 (E1): the SDK's fail-open writes, so a 5xx still queues them.
    _make_keyed("POST", r"^/v1/(?:runs|projects|experiments)/[^/]+/artifacts$"),
    _make_keyed("POST", _EXPERIMENT + r"/artifacts$"),
    _make_keyed("POST", _EXPERIMENT + r"/versions$"),
    _make_keyed("POST", r"^/v1/runs/[^/]+/(?:inputs|outputs|delivery-stalled|writer-gone)$"),
    _make_keyed("DELETE", r"^/v1/relations/[^/]+$"),
    # v2 (T9.13): unlinks a queued CLI write sends; each deletes no data. A metric PUT is a whole value a second
    # person can edit (E15), so keyed, not replay-safe.
    _make_keyed("PUT", r"^/v1/projects/[^/]+/metric$", since=2),
    _make_keyed("DELETE", r"^/v1/projects/[^/]+/metric$", since=2),
    _make_keyed("PUT", _EXPERIMENT + r"/metric$", since=2),
    _make_keyed("DELETE", _EXPERIMENT + r"/metric$", since=2),
    _make_keyed("DELETE", r"^/v1/(?:projects|workspaces)/[^/]+/best$", since=2),
    _make_keyed("DELETE", r"^/v1/projects/[^/]+/references/[^/]+$", since=2),
)


def _make_safe(method: str, pattern: str, why: str) -> ReplaySafeRoute:
    return ReplaySafeRoute(method, re.compile(pattern), why)


def _make_thread_write(method: str, pattern: str, why: str) -> ReplaySafeRoute:
    """A thread is private text, and `PROJECT` or `PROJECT#12` can be another team project's by the time it is sent."""
    return ReplaySafeRoute(method, re.compile(pattern), why, body_key="request_key", is_by_name=True)


#: Routes off the list on purpose, each safe to send twice: the drain resends them after a lost
#: reply as it always has. Hot telemetry stays off the list (a key costs a row per request).
REPLAY_SAFE: tuple[ReplaySafeRoute, ...] = (
    _make_safe("POST", r"^/v1/runs/[^/]+/(?:metrics|steps|steps/batch|timeline/events|samples/batch|samples/points)$",
          "points, steps, Timeline events and samples are stored by their own identity (ON CONFLICT DO NOTHING)"),
    _make_safe("POST", r"^/ingest/", "the ingest queue stores each item by its own identity (ON CONFLICT DO NOTHING)"),
    _make_safe("POST", r"^/v1/runs/[^/]+/writers/[^/]+/release$", "releasing a released lease changes nothing"),
    _make_safe("POST", r"^/v1/runs/[^/]+/launches/[^/]+/release$",
               "it releases the launch's leases still beating: a resend finds none (outbox T9.9, A19)"),
    _make_safe("POST", r"^/v1/runs$", "a create carries its creation key (0268): a resend answers the same run"),
    _make_safe("POST", r"^/v1/projects/[^/]+/pins$", "pinning a pinned view answers the existing pin (200)"),
    _make_safe("PUT", r"^/v1/projects/[^/]+/plan$", "a resend is the same plan on the same base version"),
    _make_safe("POST", r"^/v1/team-note/sync$", "it merges against `base_version`; a resend merges nothing new"),
    _make_safe("PUT", r"^/v1/catalog/manifests/[^/]+$", "content-addressed: the path is the body's hash"),
    _make_safe("POST", r"^/v1/runs/[^/]+/interruptions$",
               "one preemption notice per attempt (run_interruptions_attempt_uq): a resend answers it (outbox T9.19)"),
    _make_safe("POST", r"^/v1/runs/[^/]+/execution-record$",
               "content-addressed: a resend answers the same record and sets the run's env_ref to the same hash"),
    _make_thread_write("POST", r"^/v1/projects/([^/]+)/threads$",
                       "its own `request_key`, kept on the thread's history: a resend answers that thread as it is now"),
    _make_thread_write("PATCH", r"^/v1/threads/([^/]+)$", "its own `request_key`: a resend changes nothing"),
    _make_thread_write("POST", r"^/v1/threads/([^/]+)/(?:comments|attempts)$",
                       "its own `request_key`: a resend adds nothing"),
)


_ID = re.compile(r"[0-9a-fA-F]{8}(?:-?[0-9a-fA-F]{4}){3}-?[0-9a-fA-F]{12}")
#: The texts of a link that stay one record's: an id (the link's own, to take it off), a file at a version, what a run
#: holds, a session. A run's best, newest or step-400 checkpoint moves.
_FIXED_LINK = re.compile(
    rf"(?:[a-z_]+:)?{_ID.pattern}|artifact:{_ID.pattern}@(?:[0-9]+|{_ID.pattern})|session:.+"
    rf"|(?:job|episode|task|sample|timeline_event|metric):{_ID.pattern}/.+", re.DOTALL)


def _strip_query(path: str) -> str:
    """The path the server matches: no query string."""
    return path.split("?", 1)[0]


def find_keyed_route(method: str, path: str) -> KeyedRoute | None:
    """The list entry keying this request, or None."""
    method, path = method.upper(), _strip_query(path)
    return next((route for route in ALLOWLIST if route.method == method and route.pattern.match(path)), None)


def is_covered(method: str, path: str) -> bool:
    """Does this request honour `Idempotency-Key`?"""
    return find_keyed_route(method, path) is not None


def read_path(path: str) -> str:
    """The path a client sends as the server matches it: decoded, no query string."""
    return unquote(_strip_query(path))


def _find_safe_route(method: str, path: str) -> ReplaySafeRoute | None:
    method, path = method.upper(), read_path(path)
    return next((route for route in REPLAY_SAFE if route.method == method and route.pattern.match(path)), None)


def is_replay_safe(method: str, path: str) -> bool:
    """Is this request safe to send twice with no key?"""
    return _find_safe_route(method, path) is not None


def can_wait(method: str, path: str, body: Any = None) -> bool:
    """May this write sit in the outbox? Not one that names its target, or anything in its body, by a name another may
    hold by then."""
    route = _find_safe_route(method, path)
    if route is None or not route.is_by_name:
        return True
    [target] = route.pattern.findall(read_path(path))
    places = [body.get(field) for field in ("before_id", "after_id")] if isinstance(body, dict) else []
    return (
        all(_ID.fullmatch(one) for one in (target, *places) if isinstance(one, str))
        and not list_links_by_name(body)
        and all(person == "me" or _ID.fullmatch(person) for person in _list_texts(body, "assignees"))
    )


def list_links_by_name(body: Any) -> list[str]:
    """The links of a thread write whose text may be another record's later (`_FIXED_LINK`)."""
    comment = body.get("comment") if isinstance(body, dict) else None
    return [link for link in (*_list_texts(body, "links"), *_list_texts(comment, "links")) if not _FIXED_LINK.fullmatch(link)]


def _list_texts(body: Any, field: str) -> list[str]:
    """The texts `links` or `assignees` holds: a list, or what an edit adds and removes."""
    held = body.get(field) if isinstance(body, dict) else None
    lists = held.values() if isinstance(held, dict) else [held]
    return [one for listed in lists if isinstance(listed, (list, tuple)) for one in listed if isinstance(one, str)]


def add_body_key(method: str, path: str, body: Any) -> Any:
    """`body`, with a key of its own where the route is replay-safe only by one and `body` has none."""
    route = _find_safe_route(method, path)
    if route is None or route.body_key is None or not isinstance(body, dict) or body.get(route.body_key):
        return body
    return {**body, route.body_key: str(uuid4())}


def get_feature_name(version: int) -> str:
    """The `/v1/server/features` name of one list version."""
    return f"{FEATURE_PREFIX}{version}"


def get_feature_names(version: int = LIST_VERSION) -> list[str]:
    """Every list version a server at `version` keys, as feature names: a version only adds routes."""
    return [get_feature_name(n) for n in range(1, version + 1)]
