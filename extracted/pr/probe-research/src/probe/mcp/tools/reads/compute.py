"""compute: the team's GPUs in the Compute page's words (clusters, machines, GPUs, jobs, queue), each view one or two SDK
reads (`sdk/client/resources/compute`). Read-only; registering GPUs or a job queue is the `compute-setup` skill."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from probe.foundation.mcp_sdk.mcp_sdk import ToolError

from ....foundation.compat.compat import StrEnum
from ....foundation.token_budget.token_budget import Budget
from ....sdk import errors
from ...delivery import accounting
from probe.sdk.client import describe_idle_action, group_daemon_updates, read_run_compute, summarize_series
from ....shared.reads.machines import (
    build_fleet_view,
    build_machine_view,
    find_machines,
    get_cluster_name,
    get_gpus,
    get_machine_name,
    get_state,
)
from ....shared.reads.search_contract import EnvelopeState, MissingMarker
from probe.mcp.tools.reads.metrics import _CURSOR_TOKEN_SLACK
from probe.mcp.tools.shaping.cursors import _delivery_cursor_stand_in
from probe.mcp.tools.shaping.shaping import _largest

#: At most this many points per series key in view=history: 7 days is 10,080 windows per key per GPU.
HISTORY_POINTS = 60
IDLE_OFF = "Idle alerts are off for this team."
RUN_UNREADABLE = "No such run, or you can't read it."
#: view=history `gpu`: machine-level series only, no GPU's.
MACHINE_LEVEL = "machine"
#: The server's caps (`app/compute/reads/store.py`, `app/compute/reports/idle.py`); it does not say when it hit one,
#: so a full answer is read as cut and says so in `note`.
SERVER_HISTORY_POINTS = 20_000
SERVER_MACHINES = 1000
SERVER_IDLE_ALERTS = 200
#: The update commands given, and the machines named in each: they ride every page of view=machines.
MAX_UPDATES = 5
MAX_UPDATE_MACHINES = 20
HISTORY_CUT = ("The server stops at 20,000 points, so later series or the end of the last one are missing: narrow "
               "`keys`, `gpu` or `since`/`until`.")
UPDATES_CUT = "Only the first 1,000 machines were checked for `daemon_updates`: read view=machines by `cluster` for the rest."
MACHINES_CUT = "The server lists at most 1,000 machines; more may exist: narrow by `cluster`, `state`, `capacity` or `provider`."
IDLE_CUT = "The server lists the newest 200 alerts; older ones are left out."
#: The queue's 404 for an unknown `cluster`; any other 404 with `run` set is the run.
CLUSTER_NOT_FOUND = "cluster not found"
#: An idle alert's fields the tool leaves out: the raw process scan (up to 256 KiB each) and the agent session id,
#: which the server does not yet hide for a run the reader cannot read (the machine view does).
_IDLE_HIDDEN = ("scan",)
_IDLE_DETAIL_HIDDEN = ("last_agent_session_id",)
#: A row's fields that name it across reads (never its live readings): a cursor resumes after the row it ended on.
_IDENTITY_FIELDS = ("id", "scheduler", "job_id", "reader_cluster", "key", "machine_id", "gpu_uuid", "dims", "at")
#: Tokens a native cursor (`<offset>.<row mark>`) adds inside delivery's cursor past its 4-digit stand-in.
_MARK_TOKENS = 24
_NOT_THIS_VIEW ="compute: that cursor is not from this view; drop it to read from the start"


class ComputeView(StrEnum):
    """What to read; see the tool description."""

    CLUSTERS = "clusters"
    MACHINES = "machines"
    MACHINE = "machine"
    HISTORY = "history"
    QUEUE = "queue"
    IDLE = "idle"
    USAGE = "usage"
    RUN = "run"


#: Views whose rows name runs (jobs, stints, GPU occupants).
_RUN_VIEWS = frozenset({ComputeView.RUN, ComputeView.QUEUE, ComputeView.MACHINE, ComputeView.MACHINES})


@dataclass(frozen=True)
class ComputeQuery:
    """The tool's arguments; each view reads the ones it names. "" is absent."""

    cluster: str = ""
    machine: str = ""
    run: str = ""
    state: str = ""
    capacity: str = ""
    provider: str = ""
    keys: list[str] = field(default_factory=list)
    gpu: str = ""
    from_at: str = ""
    to_at: str = ""
    bucket: str = ""
    should_include_cleared: bool = False
    cursor: str | None = None
    token_budget: int = 2000


def _read_clusters(client: Any, query: ComputeQuery) -> dict:
    if not query.cluster:
        clusters, machines = client.list_compute_clusters(), client.list_compute_machines() or []
        return {"clusters": clusters, **_build_updates(machines),
                **({"note": UPDATES_CUT} if len(machines) >= SERVER_MACHINES else {})}
    return {"cluster": query.cluster, "machines": client.list_cluster_machines(query.cluster)}


def _read_machines(client: Any, query: ComputeQuery) -> dict:
    """Which machine has room, a row each: 50 fit one answer. Everything else of a machine is view=machine."""
    machines = client.list_compute_machines(state=query.state or None, capacity=query.capacity or None,
                                      provider=query.provider or None, cluster=query.cluster or None) or []
    view = build_fleet_view(machines)
    return {"columns": view.table.columns, "machines": view.table.rows,
            **({"same_for_all": view.same_for_all} if view.same_for_all else {}),
            **({"notes": view.notes} if view.notes else {}),
            **_build_updates(machines), **({"note": MACHINES_CUT} if len(machines) >= SERVER_MACHINES else {})}


def _build_updates(machines: Iterable[dict]) -> dict:
    """`daemon_updates`: the machines whose Probe is out of date, what they cannot show and the command for each; {} when
    none is. The command once per group, not once per machine: 40 machines of one cluster share it."""
    groups = [{**{key: value for key, value in group.items() if value != []},
               "machines": [f"{machine['name']} ({machine['daemon_version']})" for machine in group["machines"][:MAX_UPDATE_MACHINES]],
               "machine_count": len(group["machines"])}
              for group in group_daemon_updates(machines)]
    if not groups:
        return {}
    more = sum(group["machine_count"] for group in groups[MAX_UPDATES:])
    return {"daemon_updates": groups[:MAX_UPDATES], **({"more_out_of_date_machines": more} if more else {})}


def _find_machine_id(client: Any, ref: str) -> str:
    """An id as given; else the one machine shown under that name."""
    try:
        return str(uuid.UUID(ref))
    except ValueError:
        pass
    # The plain list leaves retired machines out.
    matches = find_machines(client.list_compute_machines() or (), ref) or find_machines(client.list_compute_machines(state="retired") or (), ref)
    if len(matches) == 1:
        return str(matches[0]["id"])
    if not matches:
        raise ToolError(f"no machine is named {ref!r}: see view=machines")
    raise ToolError(f"{len(matches)} machines are named {ref!r}; give one id: "
                    + ", ".join(str(machine.get("id")) for machine in matches[:MAX_UPDATE_MACHINES]))


def _format_minute(stamp: Any) -> str | None:
    """`2026-12-28 01:52 UTC`: an agent compares times, so never "2h ago"."""
    try:
        at = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return f"{at.astimezone(timezone.utc):%Y-%m-%d %H:%M} UTC" if at.tzinfo else None


def _read_machine(client: Any, query: ComputeQuery) -> dict:
    """One machine in words; the raw numbers of its curves are view=history."""
    machine = client.get_compute_machine(_find_machine_id(client, query.machine))
    view = build_machine_view(machine, _format_minute)
    held = machine.get("held") or {}
    facts = {
        "id": machine.get("id"), "name": get_machine_name(machine), "dashboard_name": machine.get("display_name"), "state": get_state(machine),
        "held_because": held.get("reason"),
        "last_report": _format_minute(machine.get("last_report_at")), "GPUs": get_gpus(machine), "cluster": get_cluster_name(machine),
        "provider": machine.get("provider"), "instance": machine.get("instance_type"), "probe-node": machine.get("daemon_version"),
    }
    lists = {"running_jobs": view.running, "ended_jobs": view.ended, "events": view.events}
    parts = {"gpus": view.gpus, "disks": view.disks, "network_cards": view.network_cards}
    return {"machine": {key: value for key, value in facts.items() if value is not None}, "free": dict(view.free),
            "health": view.health, "notes": view.notes, **_build_updates([machine]),
            # An empty list is a fact (nothing runs); a list left out is one this machine cannot give.
            **{name: table.to_dict() if table.rows else [] for name, table in lists.items() if table is not None},
            **{name: table.to_dict() for name, table in parts.items() if table is not None and table.rows}}


def _read_history(client: Any, query: ComputeQuery) -> dict:
    """Each series as last/min/mean/max and at most HISTORY_POINTS points, never the raw windows; `agg` says
    whether a point is a window's mean or max."""
    gpu_uuid = "" if query.gpu == MACHINE_LEVEL else (query.gpu or None)
    answer = client.get_machine_history(_find_machine_id(client, query.machine), keys=query.keys or None, gpu_uuid=gpu_uuid,
                                     from_at=query.from_at or None, to_at=query.to_at or None)
    raw = list(answer.get("series") or ())
    summary = {key: value for key, value in answer.items() if key != "series"}
    if sum(len(series.get("points") or ()) for series in raw) >= SERVER_HISTORY_POINTS:
        summary["note"] = HISTORY_CUT
    series = summarize_series(answer, max_points=HISTORY_POINTS)
    for out, source in zip(series, raw):
        if source.get("agg") is not None:
            out["agg"] = source["agg"]
    return {**summary, "series": series}


def _read_idle(client: Any, query: ComputeQuery) -> dict:
    try:
        alerts = client.list_idle_alerts(should_include_cleared=query.should_include_cleared)
    except errors.NotFoundError:
        raise ToolError(IDLE_OFF) from None
    shown = [_hide_idle_fields(alert) for alert in alerts or ()]
    cut = {"note": IDLE_CUT} if len(shown) >= SERVER_IDLE_ALERTS else {}
    action = client.get_idle_action()
    return {"alerts": shown, **cut, "idle_action": {**action, "means": describe_idle_action(action)}}


def _hide_idle_fields(alert: dict) -> dict:
    kept = {key: value for key, value in alert.items() if key not in _IDLE_HIDDEN}
    if isinstance(kept.get("detail"), dict):
        kept["detail"] = {key: value for key, value in kept["detail"].items() if key not in _IDLE_DETAIL_HIDDEN}
    return kept


def _read_run(client: Any, query: ComputeQuery) -> dict:
    """The stints lead the first page only: a run that moved machines has hundreds, which would leave no room for curves."""
    answer = read_run_compute(client, query.run, max_points=HISTORY_POINTS)
    if query.cursor:
        del answer["stints"]
    return {"run": query.run, **answer}


#: Each view: the arguments it needs, its read, and the list it pages by `token_budget` (None: never paged).
READS: dict[ComputeView, tuple[tuple[str, ...], Callable[[Any, ComputeQuery], dict], str | None]] = {
    ComputeView.CLUSTERS: ((), _read_clusters, None),
    ComputeView.MACHINES: ((), _read_machines, "machines"),
    ComputeView.MACHINE: (("machine",), _read_machine, None),
    ComputeView.HISTORY: (("machine",), _read_history, "series"),
    ComputeView.QUEUE: ((), lambda c, q: c.get_compute_queue(cluster=q.cluster or None, run=q.run or None), "jobs"),
    ComputeView.IDLE: ((), _read_idle, None),
    ComputeView.USAGE: ((), lambda c, q: c.get_compute_usage(
        from_at=q.from_at or None, to_at=q.to_at or None, bucket=q.bucket or None, cluster=q.cluster or None), "series"),
    ComputeView.RUN: (("run",), _read_run, "curves"),
}


def _get_row_mark(row: Any) -> str:
    """A short name for one row from its identity fields, the same on every read whatever its live readings. A table's
    row is named by its first cell."""
    if isinstance(row, list):
        row = row[:1]
    named = {name: row.get(name) for name in _IDENTITY_FIELDS if name in row} if isinstance(row, dict) else row
    return hashlib.sha256(json.dumps(named, sort_keys=True, default=str).encode()).hexdigest()[:10]


def _get_start(cursor: str | None, rows: list) -> int:
    """Where a page starts: just after the row the cursor ended on, found again however the list moved since,
    so a row that left or joined before it neither skips nor repeats one."""
    if not cursor:
        return 0
    offset, _, mark = cursor.partition(".")
    if not (offset.isascii() and offset.isdigit() and mark):
        raise ToolError(_NOT_THIS_VIEW)
    offset = int(offset)
    if 0 < offset <= len(rows) and _get_row_mark(rows[offset - 1]) == mark:
        return offset
    for index, row in enumerate(rows):
        if _get_row_mark(row) == mark:
            return index + 1
    raise ToolError("compute: the row that cursor ended on is gone; read again without it")


class ComputeToolMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def read_compute(self, view: ComputeView, query: ComputeQuery) -> dict:
        """One view's answer. A view missing an argument it needs is refused, naming it; a refusal the server
        explains (usage off, a history window over 7 days) is its sentence; a run you can't read says so."""
        view = ComputeView(view)
        needed, read, rows_key = READS[view]
        missing = [name for name in needed if not getattr(query, name)]
        if missing:
            raise ToolError(f"compute view={view.value} needs {' and '.join(f'`{name}`' for name in missing)}")
        try:
            answer = dict(read(self.source.client, query) or {})
        except errors.NotFoundError as exc:
            is_run = view is ComputeView.RUN or (view is ComputeView.QUEUE and exc.detail != CLUSTER_NOT_FOUND)
            if query.run and is_run and not errors.is_route_absent(exc):
                raise ToolError(RUN_UNREADABLE) from None
            if errors.is_route_absent(exc):
                raise ToolError(f"this Probe server predates compute view={view.value}: update the server") from None
            raise ToolError(str(exc)) from exc
        except errors.ValidationError as exc:
            raise ToolError(str(exc)) from exc
        caveats = [MissingMarker.TRUNCATED_BY_RESPONSE_BUDGET] * ("note" in answer)
        if view in _RUN_VIEWS and accounting.session_work_to_hide() is not None:
            # The compute routes cannot leave out the watched session's own runs, so they may be here.
            caveats.append(MissingMarker.SESSION_WORK_EXCLUSION_UNSUPPORTED)
        if rows_key is None:
            return self._envelope(answer, state=EnvelopeState.PARTIAL if caveats else EnvelopeState.COMPLETE,
                                  missing=caveats or None)
        return self._build_row_page(answer, rows_key, query, caveats)

    def _build_row_page(self, answer: dict, rows_key: str, query: ComputeQuery, caveats: list[str]) -> dict:
        """As many whole rows of `rows_key` as fit `token_budget` from the cursor's row on; the rest of the answer
        (a queue's readers and how fresh each is) rides every page. One row always goes, for delivery to cut."""
        rows = list(answer.get(rows_key) or [])
        start = _get_start(query.cursor, rows)
        remaining = len(rows) - start
        budget = Budget(query.token_budget)
        stand_in = _delivery_cursor_stand_in()

        def build(count: int, next_cursor: str | None) -> dict:
            page = {**answer, rows_key: rows[start:start + count]}
            if start or count < remaining:
                page["page"] = {"list": rows_key, "offset": start, "count": count, "total": len(rows)}
            more = start + count < len(rows)
            missing = [MissingMarker.TRUNCATED_BY_TOKEN_BUDGET] * more + caveats
            return self._envelope(page, state=EnvelopeState.PARTIAL if missing else EnvelopeState.COMPLETE,
                                  missing=missing or None, next_cursor=next_cursor)

        def fits(count: int) -> bool:
            more = count < remaining
            reserve = _CURSOR_TOKEN_SLACK + _MARK_TOKENS if more else 0
            return budget.fits(build(count, stand_in if more else None), reserve=reserve)

        kept = _largest(remaining, fits) or min(1, remaining)
        end = start + kept
        return build(kept, f"{end}.{_get_row_mark(rows[end - 1])}" if end < len(rows) else None)
