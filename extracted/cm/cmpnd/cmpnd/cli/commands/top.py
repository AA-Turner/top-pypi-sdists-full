"""Top-level Docker-style shortcuts: ps, status, logs, inspect, run.

These render human-readable output by default and accept ``--json`` for
scripting. They share helpers for time formatting, status coloring, and
client-side deployment-id prefix resolution.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from argparse import ArgumentParser, ArgumentTypeError, Namespace, _SubParsersAction
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cmpnd_ingest.endpoints import Endpoints

from ... import _deployments, deployment_runs, provider_failures
from ...deployment_metadata import DeploymentMetadataError
from .. import api_client, deprecation, label_args, pagination, trace_render
from . import deployments as deployment_commands
from . import feedback as feedback_commands

# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------

_USE_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None

_C = {
    "reset": "\x1b[0m",
    "dim": "\x1b[2m",
    "bold": "\x1b[1m",
    "red": "\x1b[31m",
    "green": "\x1b[32m",
    "yellow": "\x1b[33m",
    "blue": "\x1b[34m",
    "grey": "\x1b[90m",
}


# The budget's help, shared by `cmpnd optimize` and `optimizations continue`. The budget and
# a run's `total_metric_calls` count the same thing. gepa checks the budget before each
# iteration and finishes the iteration in flight, so a run can spend more than its budget.
MAX_METRIC_CALLS_HELP = (
    "Budget for the search, as metric calls (one per example the metric scores). The search starts no "
    "iteration once it has spent the budget and finishes the iteration in flight, so a run can spend "
    "more. Required unless --auto or --max-proposals is given"
)

MAX_PROPOSALS_HELP = (
    "Budget for the search, as proposals. A proposal sends one minibatch's results to the reflection "
    "model and gets one candidate back, and the run stops after this many, accepted or rejected. With "
    "--max-metric-calls, the run stops at whichever it reaches first"
)

# The run's labels' help, shared by `cmpnd optimize` and `optimizations continue`.
OPTIMIZATION_LABEL_HELP = (
    "A label on every trace the run produces, its rollouts, metric calls and reflections; repeat for "
    "several. Repeat a key to set it to the list of its values (--label teams=search --label teams=support)"
)


def _c(s: str, color: str) -> str:
    if not _USE_COLOR:
        return s
    return f"{_C[color]}{s}{_C['reset']}"


_STATUS_COLOR = {
    "ready": "green",
    "parsing": "yellow",
    "optimizing": "yellow",
    "pending": "grey",
    "failed": "red",
}

# Trace statuses come from a different vocabulary than deployment statuses
# (ok/error/incomplete/in_progress vs ready/parsing/...), so map them
# separately rather than overloading _STATUS_COLOR.
_TRACE_STATUS_COLOR = {
    "ok": "green",
    "error": "red",
    "incomplete": "yellow",
    "in_progress": "yellow",
}


def _status(s: str) -> str:
    return _c(s, _STATUS_COLOR.get(s, "grey"))


def _trace_status(s: str) -> str:
    return _c(s, _TRACE_STATUS_COLOR.get(s, "grey"))


def _short_id(deployment_id: str) -> str:
    """A deployment id as a table shows it: a legacy UUID cut to 12 hex digits, a ``d_`` id whole.

    A ``d_`` id is short already, and any cut of it names no deployment.
    """
    if not deployment_id or deployment_id.startswith("d_"):
        return deployment_id or ""
    s = deployment_id.replace("-", "")
    return s[:12]


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except (ValueError, TypeError):
        return None


def _age(ts: str | None) -> str:
    dt = _parse_iso(ts)
    if dt is None:
        return "—"
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    delta = now - dt
    secs = int(delta.total_seconds())
    if secs < 0:
        return "future"
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m"
    if secs < 86400:
        return f"{secs // 3600}h"
    return f"{secs // 86400}d"


def _truncate(s: str, n: int) -> str:
    if len(s) <= n:
        return s
    return s[: n - 1] + "…"


# --------------------------------------------------------------------------
# Hint rendering: CLI vs interactive shell
# --------------------------------------------------------------------------
#
# When the same handler is driven from the bare `cmpnd` shell, suggesting
# `cmpnd run <id> ...` is wrong — the user is already in the REPL. The
# shell flips _SHELL_MODE at startup; helpers below branch on it. Keep the
# attribute-name scheme here in sync with `cmpnd.cli.shell._deployment_key`.

_SHELL_MODE = False


def _entity_attr_name(prefix: str, entity_id: str) -> str:
    """A shell attribute name for an id: a prefixed id whole, a legacy UUID cut to 8 hex digits.

    An id that already starts with its prefix (``d_`` plus base62) is a Python
    identifier, and any cut of it may name another entity, so it stays whole. A UUID
    is not an identifier, so it takes the prefix and its first 8 hex digits.
    """
    if entity_id.startswith(prefix) and entity_id.isidentifier():
        return entity_id
    raw = entity_id.replace("-", "")
    return f"{prefix}{raw[:8]}"


def _attr_name(deployment_id: str) -> str:
    return _entity_attr_name("d_", deployment_id)


def _trace_attr_name(trace_id: str) -> str:
    return _entity_attr_name("t_", trace_id)


def _shell_method(verb_name: str) -> str:
    """Look up the REPL-side method/function name for a verb.

    Reads ``cli.verbs.VERBS`` so the hint helpers can never disagree
    with the actual shell binding — if Deployment.status is ever
    renamed, VERBS is the single edit point.
    """
    from .. import verbs

    return verbs.by_name(verb_name).method


def _hint_ps() -> str:
    return f"{_shell_method('ps')}()" if _SHELL_MODE else "cmpnd ps"


def hint_login(org: str | None = None) -> str:
    cmd = "cmpnd login" + (f" --org {org}" if org else "")
    # The shell has no login binding: a key is stored from a terminal, and the
    # shell reads the stored key only when it starts.
    return f"`{cmd}` in a terminal, then restart the shell" if _SHELL_MODE else f"`{cmd}`"


def hint_org_switch(org: str, *, mint: bool = False) -> str:
    cmd = f"cmpnd org switch {org}" + (" --mint" if mint else "")
    # Same reason as hint_login: the shell picks its key once, at startup.
    # Both are public, unlike the other hint helpers, because only org.py
    # calls them.
    return f"`{cmd}` in a terminal, then restart the shell" if _SHELL_MODE else f"`{cmd}`"


def _hint_run(deployment_id: str, body: str = '{"...": "..."}') -> str:
    short = _short_id(deployment_id)
    if _SHELL_MODE:
        return f"deps.{_attr_name(deployment_id)}.{_shell_method('run')}({body})"
    return f"cmpnd run {short} '{body}'"


def _hint_program_name(verb: str, *, source: str | None = None, name: str = "capital-qa") -> str:
    """How to name the program a deploy or optimize runs under, as this front-end spells it."""
    if verb == "optimize":
        source = source or "task.py"
        if _SHELL_MODE:
            return f'optimize("gepa", "{source}", program="{name}")'
        return f"cmpnd optimize gepa {source} {name}"
    source = source or "program.py"
    if _SHELL_MODE:
        return f'deploy("{source}", program="{name}")'
    return f"cmpnd deploy {source} {name}"


def hint_programs(verb: str, *args: str) -> str:
    """How to run a ``cmpnd programs`` verb with ARGS. The shell has no programs verb, so this is the CLI form."""
    return " ".join(("cmpnd programs", verb, *args))


def hint_evals(verb: str, *args: str) -> str:
    """How to run a ``cmpnd evals`` verb with ARGS. The shell has no evals verb, so this is the CLI form."""
    return " ".join(("cmpnd evals", verb, *args))


def hint_org_keys(verb: str, *args: str) -> str:
    """How to run a ``cmpnd org keys`` verb with ARGS. The shell has no org keys verb, so this is the CLI form."""
    return " ".join(("cmpnd org keys", verb, *args))


def hint_credentials(verb: str, *args: str) -> str:
    """How to run a ``cmpnd credentials`` verb with ARGS. The shell has no credentials verb, so this is the CLI form."""
    return " ".join(("cmpnd credentials", verb, *args))


def _hint_status(deployment_id: str, follow: bool = False) -> str:
    short = _short_id(deployment_id)
    if _SHELL_MODE:
        # `watch` is a follow-only alias for `status` — kept as a verb-table
        # convention, not in VERBS itself (VERBS is one row per CLI verb).
        method = "watch" if follow else _shell_method("status")
        return f"deps.{_attr_name(deployment_id)}.{method}()"
    return f"cmpnd status {short}{' -f' if follow else ''}"


def _hint_inspect(deployment_id: str) -> str:
    short = _short_id(deployment_id)
    if _SHELL_MODE:
        return f"deps.{_attr_name(deployment_id)}.{_shell_method('inspect')}()"
    return f"cmpnd inspect {short}"


def _hint_traces_list(deployment_id: str) -> str:
    short = _short_id(deployment_id)
    if _SHELL_MODE:
        # The traces registry on a Deployment is lazy: typing the expression
        # in the REPL fetches and prints `<Registry n=...>`; tab-completion
        # under it enumerates traces.
        return f"deps.{_attr_name(deployment_id)}.traces"
    # --all, because the count this hint sits under was itself computed over all
    # history: without it the suggested command searches only the route's
    # default window and would print a smaller number than the one above it.
    return f"cmpnd traces list --all --deployment {short}"


# --------------------------------------------------------------------------
# Deployment id resolution (client-side prefix match)
# --------------------------------------------------------------------------


def _resolve_id(client: api_client.ApiClient, partial: str) -> str:
    """Resolve a possibly-prefixed id to a full deployment_id.

    If the input looks like a full UUID (length>=32 sans dashes), pass through.
    Otherwise list deployments and match unique prefixes, following each
    next_cursor until the org's deployments are exhausted.
    Without pagination, an org with >200 deployments would silently
    return "no match" for any prefix outside the most-recent 200.
    """
    raw = partial.replace("-", "")
    if len(raw) >= 32:
        return partial

    matches: list[str] = []
    params = {"per_page": "200"}
    while True:
        page = client.get("/api/v1/deployments", params=params)
        for d in page.get("deployments", []):
            did = d["deployment_id"]
            if did.startswith(partial) or did.replace("-", "").startswith(raw):
                matches.append(did)
        cursor = page.get("next_cursor")
        if not cursor:
            break
        params = {"per_page": "200", "cursor": cursor}

    if not matches:
        raise api_client.CliError(f"No deployment matches '{partial}'. Try `{_hint_ps()}`.")
    if len(matches) > 1:
        listed = "\n  ".join(_short_id(m) for m in matches[:5])
        raise api_client.CliError(f"'{partial}' matches multiple deployments:\n  {listed}")
    return matches[0]


# --------------------------------------------------------------------------
# Subcommand: ps
# --------------------------------------------------------------------------


def render_deployments_table(deployments: list[dict[str, Any]]) -> str:
    """Return the `cmpnd ps` table as a string (no trailing newline).

    Reused by both the CLI (`cmd_ps` prints it) and the shell
    (`Registry.__repr__` for the deployments registry calls it via
    `Deployment._render_table`).
    """
    if not deployments:
        return _c("(no deployments)", "dim")

    # In shell mode, render the id column as the same Python attribute the
    # user types to address the row (e.g. `d_ab8e844f`) so the table is
    # copy-pasteable into REPL expressions. CLI mode keeps the longer
    # 12-hex short form for terminal-history compatibility.
    id_render = _attr_name if _SHELL_MODE else _short_id
    rows = [
        (
            id_render(d["deployment_id"]),
            _truncate(d.get("program_name") or d.get("program_id") or "—", 28),
            d.get("status", "—"),
            _truncate(d.get("litellm_model") or "—", 30),
            _age(d.get("created_at")),
        )
        for d in deployments
    ]

    headers = ("DEPLOYMENT", "PROGRAM", "STATUS", "MODEL", "AGE")
    widths = [max(len(h), max((len(r[i]) for r in rows), default=0)) for i, h in enumerate(headers)]

    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    lines = [_c(header_line, "bold")]
    for r in rows:
        cells = [
            r[0].ljust(widths[0]),
            r[1].ljust(widths[1]),
            _status(r[2]).ljust(widths[2] + (len(_status(r[2])) - len(r[2]))),
            r[3].ljust(widths[3]),
            r[4].ljust(widths[4]),
        ]
        lines.append("  ".join(cells))
    return "\n".join(lines)


def trace_program_cells(trace: dict[str, Any]) -> tuple[str, str]:
    """The PROGRAM and MODULE cells for one trace record.

    PROGRAM is the name the user gave the program, or a dash when it has none.
    MODULE is the root module's class, or a dash when the trace carries no
    class.
    """
    name, module = trace_render.program_and_module(trace)
    return name or "—", module or "—"


def render_traces_table(traces: list[dict[str, Any]]) -> str:
    """Return a colored TRACE / STATUS / PROGRAM / MODULE / AGE table as a string.

    Reused by the shell when typing `d.traces` at the REPL (via
    `Trace._render_table`). Mirrors `render_deployments_table` so the
    two front-ends produce byte-identical tables.
    """
    if not traces:
        return _c("(no traces)", "dim")

    id_render = _trace_attr_name if _SHELL_MODE else _short_id
    rows = [
        (
            id_render(t["trace_id"]),
            t.get("status", "—"),
            *(_truncate(cell, 28) for cell in trace_program_cells(t)),
            _age(t.get("start_time")),
        )
        for t in traces
    ]

    headers = ("TRACE", "STATUS", "PROGRAM", "MODULE", "AGE")
    widths = [max(len(h), max((len(r[i]) for r in rows), default=0)) for i, h in enumerate(headers)]

    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    lines = [_c(header_line, "bold")]
    for r in rows:
        cells = [
            r[0].ljust(widths[0]),
            _trace_status(r[1]).ljust(widths[1] + (len(_trace_status(r[1])) - len(r[1]))),
            r[2].ljust(widths[2]),
            r[3].ljust(widths[3]),
            r[4].ljust(widths[4]),
        ]
        lines.append("  ".join(cells))
    return "\n".join(lines)


# The `cmd_*` handlers below are the callable surface of the verb registry
# (`cmpnd.cli.verbs.VERBS`) — reached by both front-ends through that table,
# not by direct import in consumer modules. No leading underscore: they're
# not module-private, and `reportUnusedFunction` is file-scoped, so a private
# name + no in-file caller would trip the lint even though the registry
# wires them up.
def cmd_ps(client: api_client.ApiClient, args: Any) -> None:
    params: dict[str, str] = pagination.cursor_wire(args, size_field="per_page", as_str=True)
    if args.status:
        params["status"] = args.status
    params.update(deployment_commands.program_params(args))

    resp = client.get("/api/v1/deployments", params=params)
    deployments = resp.get("deployments", [])

    if args.json:
        print(json.dumps(resp, indent=2, default=str))
        return

    print(render_deployments_table(deployments))


# --------------------------------------------------------------------------
# Subcommand: status
# --------------------------------------------------------------------------


def _worker_status(client: api_client.ApiClient, deployment_id: str) -> dict[str, Any] | None:
    """What the worker holding the deployment reports now, or None when it did not answer.

    The deployment's own answer is serve's record. The worker's word is extra:
    a worker that does not answer leaves the record to speak.
    """
    try:
        return client.get(f"/api/v1/deployments/{deployment_id}/status")
    except api_client.CliError:
        return None


def _render_worker(worker: dict[str, Any] | None) -> None:
    if worker is None:
        print(f"  Worker:        {_c('did not answer', 'dim')}")
        return
    if not worker.get("held"):
        print(f"  Worker:        {_c('holds no copy of the program', 'dim')}")
        return
    line = f"  Worker:        {_status(worker.get('status', '—'))}"
    if worker.get("phase"):
        line += f" (phase: {worker['phase']})"
    print(line)
    if worker.get("error"):
        print(f"  Worker error:  {worker['error']}")


def _render_status(d: dict[str, Any], endpoints: Endpoints) -> None:
    did = d["deployment_id"]
    short = _short_id(did)
    age = _age(d.get("created_at"))
    print(f"{_c('Deployment', 'bold')} {short}  ({did})")
    name = d.get("program_name")
    if name:
        print(f"  Program:       {name}")
    program_id = d.get("program_id")
    if program_id:
        print(f"  Program id:    {program_id}")
    if commit := d.get("git_commit"):
        print(f"  API commit:    {commit}")
    print(f"  Status:        {_status(d.get('status', '—'))}  ({age})")
    if "worker" in d:
        _render_worker(d["worker"])
    print(f"  Created:       {d.get('created_at', '—')}")
    # The caller's deploy(metadata=…) blob, if any — the
    # checkpoint/cursor that produced this program. Omitted when empty ({}).
    metadata = d.get("metadata") or {}
    if metadata:
        print(f"  Metadata:      {json.dumps(metadata, separators=(',', ':'))}")

    status = d.get("status")
    if status == "ready":
        model = d.get("litellm_model") or "—"
        print(f"  Model:         {model}")
        print()
        print(_c("  ✓ Ready to invoke:", "green"))
        print(f"     {_hint_run(did)}")
        # The document is an API route, so its link names the API address.
        openapi = endpoints.url("GET", f"/api/v1/deployments/{did}/openapi")
        print(f"     OpenAPI: {openapi}")
    elif status == "parsing":
        print()
        print(_c(f"  ⏳ Parser is running ({age}). Usually takes 10–60s.", "yellow"))
        print(_c("     A real failure will surface as status=failed with a reason.", "dim"))
    elif status == "optimizing":
        print()
        print(_c("  ⏳ Optimizing.", "yellow"))
        progress = d.get("last_progress") or {}
        polled_at = d.get("last_status_polled_at")
        if progress:
            iteration = progress.get("iteration", 0)
            budget = progress.get("budget", 0)
            best = progress.get("best_score")
            line = f"     iteration {iteration}"
            if budget:
                line += f" / budget {budget}"
            if best is not None:
                line += f" (best_score={best})"
            if polled_at:
                line += _c(f"   (polled {_age(polled_at)} ago)", "dim")
            print(line)
        else:
            print(_c("     Awaiting first progress checkpoint from the optimizer.", "dim"))
    elif status == "pending":
        print()
        print(_c("  … Pending. Upload may not have reached S3 yet.", "dim"))
    elif status == "failed":
        print()
        reason = d.get("failure_reason")
        phase = d.get("failure_phase")
        if reason:
            label = f"  ✗ Failed: {reason}"
            if phase:
                label += f"  (phase: {phase})"
            print(_c(label, "red"))
        else:
            print(_c("  ✗ Failed.", "red"))
            print(_c(f"     Fall back to: {_hint_inspect(did)}", "dim"))


def cmd_status(client: api_client.ApiClient, args: Any) -> None:
    did = _resolve_id(client, args.id)

    def _fetch() -> dict[str, Any]:
        d = client.get(f"/api/v1/deployments/{did}")
        d["worker"] = _worker_status(client, did)
        return d

    d = _fetch()
    if args.json:
        print(json.dumps(d, indent=2, default=str))
        return

    _render_status(d, client.endpoints)
    if not args.follow:
        return

    # Bound the loop. Without it a stuck "parsing" (parser failure
    # silent before gap 2.3 lands) or a malformed response with a
    # null status would spin forever — Ctrl+C is a poor user
    # contract for "waited too long". 10 minutes covers every
    # legitimate parse-or-optimize the platform exposes today.
    terminal = {"ready", "failed"}
    raw_timeout = getattr(args, "timeout", 600)
    # Don't collapse 0 to the default — `--timeout 0` is a valid request
    # for "fail immediately if not already terminal" and the tests rely
    # on it. Only None means "use default".
    timeout_s = max(0, int(600 if raw_timeout is None else raw_timeout))
    deadline = time.monotonic() + timeout_s
    last_status = d.get("status")
    while last_status not in terminal:
        if time.monotonic() >= deadline:
            print()
            print(
                _c(
                    f"— timed out after {timeout_s}s waiting for terminal state. "
                    f"Run `{_hint_status(d['deployment_id'])}` to recheck.",
                    "yellow",
                )
            )
            return
        time.sleep(2)
        d = _fetch()
        new_status = d.get("status")
        if new_status != last_status:
            last_status = new_status
            print()
            print(_c(f"— state changed → {last_status or 'unknown'} —", "dim"))
            _render_status(d, client.endpoints)


# --------------------------------------------------------------------------
# Subcommand: logs
# --------------------------------------------------------------------------


def _print_trace_summary(client: api_client.ApiClient, deployment_id: str) -> None:
    """Render a one-line summary of traces stamped with this deployment_id.

    Uses the trace search API's deployment_id filter (gap 2.5). Falls back
    to a hint if the API errors — the call is best-effort, the deployment
    info is the primary content of `cmpnd logs`.
    """
    try:
        resp = client.post(
            # max_window: a deployment's traces are interesting however old the
            # deployment is, and the route otherwise applies a default window
            # that would report 0 for anything last run a while ago. The flag
            # widens that window rather than removing it, so a deployment
            # dormant longer than the route's widest window still reports 0.
            "/api/v1/traces/search",
            json={"deployment_id": deployment_id, "page_size": 1, "max_window": True},
        )
    except api_client.CliError as exc:
        print(_c(f"Traces: (lookup failed: {exc})", "dim"))
        return

    total = resp.get("total", 0)
    traces = resp.get("traces") or []

    # If the platform predates the deployment_id filter, the search API
    # silently drops the unknown filter key and returns traces from the
    # whole org — total + traces[0] would be misleading. Detect by
    # checking the first returned trace: if it has no deployment_id field
    # at all, the platform isn't stamping yet, and the count we got back
    # is unfiltered.
    if traces and traces[0].get("deployment_id") in (None, ""):
        print(_c("Traces: deployment_id filter not yet supported by this server.", "dim"))
        return

    if total == 0:
        print(_c("Traces: 0 produced for this deployment.", "dim"))
        print(_c(f"  {_hint_traces_list(deployment_id)}", "dim"))
        return

    last = traces[0] if traces else {}
    last_at = last.get("start_time") or "?"
    print(_c(f"Traces: {total} produced (last: {last_at}).", "dim"))
    print(_c(f"  {_hint_traces_list(deployment_id)}", "dim"))


def cmd_logs(client: api_client.ApiClient, args: Any) -> None:
    did = _resolve_id(client, args.id)
    d = client.get(f"/api/v1/deployments/{did}")

    if args.json:
        print(json.dumps(d, indent=2, default=str))
        return

    created = d.get("created_at", "—")
    status = d.get("status", "—")
    parsing_at = d.get("parsing_started_at")
    ready_at = d.get("ready_at")
    failed_at = d.get("failed_at")
    model = d.get("litellm_model") or "?"
    reason = d.get("failure_reason") or "(no structured reason)"
    phase = d.get("failure_phase")
    progress = d.get("last_progress") or {}
    if progress:
        iteration = progress.get("iteration", 0)
        budget = progress.get("budget")
        best = progress.get("best_score")
        bits = [f"iteration {iteration}"]
        if budget:
            bits.append(f"budget {budget}")
        if best is not None:
            bits.append(f"best_score={best}")
        optimizing_msg = "Optimizing — " + ", ".join(bits) + "."
    else:
        optimizing_msg = "Optimizing — awaiting first progress checkpoint."

    # Pad before colorizing — ANSI escapes inflate byte length so a
    # post-colorize ":<11" format-spec stops adding any padding once
    # the visible string is short. Pad the visible label first, then wrap.
    def _row(ts: str, label: str, color: str, msg: str) -> str:
        return f"{ts:<25}  {_c(label.ljust(11), color)}  {msg}"

    print(_row(created, "created", "dim", f"Deployment {_short_id(did)} created."))

    if status == "ready":
        if parsing_at:
            print(_row(parsing_at, "parsing", "yellow", "Upload received. Parser running."))
        # Older deployments may pre-date the transition columns.
        print(_row(ready_at or "?", "ready", "green", f"Bound model: {model}."))
    elif status == "parsing":
        print(_row(parsing_at or "?", "parsing", "yellow", "Upload received. Parser running."))
    elif status == "optimizing":
        ts = d.get("last_status_polled_at") or parsing_at or "?"
        print(_row(ts, "optimizing", "yellow", optimizing_msg))
    elif status == "failed":
        if parsing_at:
            print(_row(parsing_at, "parsing", "yellow", "Upload received. Parser running."))
        suffix = f"  (phase: {phase})" if phase else ""
        print(_row(failed_at or "?", "failed", "red", f"{reason}{suffix}"))
    elif status == "pending":
        print(_row(created, "pending", "dim", "Upload not yet received."))

    print()
    _print_trace_summary(client, did)


# --------------------------------------------------------------------------
# Subcommand: inspect
# --------------------------------------------------------------------------


def cmd_inspect(client: api_client.ApiClient, args: Any) -> None:
    did = _resolve_id(client, args.id)
    source = getattr(args, "source", None)
    if source is not None:
        if source == "":
            listing = client.get(f"/api/v1/deployments/{did}/source")
            source = listing.get("program")
            if not source:
                raise api_client.CliError("The stored bundle does not name a program source file.")
        contents = client.get_bytes(f"/api/v1/deployments/{did}/source", params={"path": source})
        sys.stdout.buffer.write(contents)
        sys.stdout.buffer.flush()
        return
    d = client.get(f"/api/v1/deployments/{did}")
    print(json.dumps(d, indent=2, default=str))


# --------------------------------------------------------------------------
# Subcommands: schema / sample — "what does this program take, and give me one
# valid input to start from". Schema reads artifact-bound persisted metadata.
# Sample reads the recorded examples of the deployment's program, by its p_ id.
# The REPL binds the `_*_data` helpers directly and the CLI verbs print.
# --------------------------------------------------------------------------


def _deployment_program(client: api_client.ApiClient, partial: str) -> tuple[str, dict[str, Any], str]:
    """Resolve a deployment and return (deployment_id, record, program_id).

    The program id is the only program identity, so a record that names none is
    refused. The CLI never falls back to the record's signature hash.
    """
    did = _resolve_id(client, partial)
    d = client.get(f"/api/v1/deployments/{did}")
    program_id = d.get("program_id")
    if not program_id:
        raise api_client.CliError(
            f"this cmpnd server sends no program id on deployment {_short_id(did)}, so its program's recorded "
            "examples cannot be read. Upgrade the server: a current one names each deployment's program."
        )
    return did, d, str(program_id)


def _schema_data(client: api_client.ApiClient, partial: str) -> dict[str, Any]:
    """The selected artifact's persisted interface and convenient name lists."""
    did = _resolve_id(client, partial)
    try:
        response = _deployments.read_signature(client, did)
    except DeploymentMetadataError as exc:
        raise api_client.CliError(f"invalid deployment signature response: {exc}") from exc
    metadata = response.metadata
    interface = metadata.interface if metadata is not None else None
    if interface is not None and interface.status == "known":
        inputs = interface.inputs or ()
        outputs = interface.outputs or ()
        interface_status = "known"
        interface_reason = None
        signature_name = interface.signature_name
        outputs_open = interface.has_open_outputs
        definitions = interface.definitions or {}
    else:
        inputs = ()
        outputs = ()
        interface_status = interface.status if interface is not None else None
        interface_reason = interface.reason if interface is not None else None
        signature_name = None
        outputs_open = False
        definitions = None
    known = interface_status == "known"
    detail = None
    if not known:
        record = client.get(f"/api/v1/deployments/{did}")
        report = record.get("interface") if isinstance(record, dict) else None
        if isinstance(report, dict):
            detail = report.get("detail")
    # Open outputs name no fields: a run returns whatever fields the program returns.
    names_outputs = known and not outputs_open
    return {
        "deployment_id": did,
        "status": response.status,
        "reason": response.reason if response.status == "unavailable" else interface_reason,
        "litellm_model": response.litellm_model,
        "program_name": (
            metadata.module.class_name
            if metadata is not None and metadata.module is not None
            else metadata.artifact.entrypoint
            if metadata is not None
            else None
        ),
        "module_class": metadata.module.class_name if metadata is not None and metadata.module is not None else None,
        "entrypoint": metadata.artifact.entrypoint if metadata is not None else None,
        "source_format": metadata.artifact.source_format if metadata is not None else None,
        "interface_status": interface_status,
        "detail": detail,
        "signature_name": signature_name,
        "input_fields": [field.name for field in inputs] if known else None,
        "optional_input_fields": [field.name for field in inputs if not field.is_required] if known else None,
        "output_fields": [field.name for field in outputs] if names_outputs else None,
        "outputs_open": outputs_open,
        "input_field_details": [field.to_dict() for field in inputs] if known else None,
        "output_field_details": [field.to_dict() for field in outputs] if names_outputs else None,
        # The named classes the field details' schemas reference as #/$defs/<name>.
        "definitions": definitions,
        "metadata": metadata.to_dict() if metadata is not None else None,
    }


def _sample_data(client: api_client.ApiClient, partial: str) -> dict[str, Any]:
    """The inputs of the program's newest successful invocation, whole, to run
    the program on. ``input`` is None when the program has none."""
    did, d, program_id = _deployment_program(client, partial)
    resp = client.get(f"/api/v1/signatures/{program_id}/sample")
    return {
        "deployment_id": did,
        "program_name": d.get("program_name"),
        "input": resp.get("inputs"),
        "source_trace_id": resp.get("trace_id"),
    }


def download_deployment(
    client: api_client.ApiClient, partial: str, directory: str | None = None, zip_path: str | None = None
) -> Path:
    """Save a deployment's download and return where it landed.

    With ``zip_path`` it writes the archive unopened, and refuses a file that exists.
    Otherwise it unpacks into ``directory``, by default a directory named for the
    deployment, which may exist only when empty. Nothing is written when serve refuses
    the download or the archive names a path outside its directory.
    """
    if directory is not None and zip_path is not None:
        raise api_client.CliError("Name a directory to unpack into, or --zip FILE, not both.")
    did = _resolve_id(client, partial)
    archive = _deployments.read_download(client, did)
    if zip_path is not None:
        target = Path(zip_path)
        try:
            with target.open("xb") as f:
                f.write(archive)
        except FileExistsError:
            raise api_client.CliError(f"{target} already exists. Name another file, or remove it first.") from None
        return target
    target = Path(directory) if directory else Path(did)
    try:
        _deployments.unpack_download(archive, target)
    except FileExistsError:
        raise api_client.CliError(
            f"{target} already exists and is not an empty directory. Name another directory, or empty it first."
        ) from None
    except _deployments.UnsafeArchiveError as exc:
        raise api_client.CliError(f"cmpnd wrote nothing: {exc}.") from None
    return target


def cmd_schema(client: api_client.ApiClient, args: Any) -> None:
    """Show a program's input/output fields — what to send to `cmpnd run`."""
    data = _schema_data(client, args.id)
    if getattr(args, "json", False):
        print(json.dumps(data, indent=2, default=str))
        return
    if data["status"] == "unavailable":
        reason = str(data.get("reason") or "unknown reason").replace("_", " ")
        detail = data.get("detail") or "Deploy the program again to record its public interface."
        raise api_client.CliError(
            f"deployment {_short_id(data['deployment_id'])} metadata is unavailable: {reason}. {detail}"
        )
    if data["interface_status"] != "known":
        reason = str(data.get("reason") or "unknown reason").replace("_", " ")
        detail = (
            data.get("detail")
            or "Deploy the program again with named forward() parameters to record its public interface."
        )
        raise api_client.CliError(
            f"deployment {_short_id(data['deployment_id'])} interface is unknown: {reason}. {detail}"
        )
    name = data.get("program_name") or _short_id(data["deployment_id"])
    sig_name = data.get("signature_name")
    header = _c(str(name), "bold")
    if sig_name:
        header += _c(f"  ({sig_name})", "dim")
    print(header)
    optional = set(data.get("optional_input_fields") or [])
    inputs = [
        f"{_typed(field)} (optional)" if field["name"] in optional else _typed(field)
        for field in data.get("input_field_details") or []
    ]
    print(f"  Inputs:   {', '.join(inputs) or '—'}")
    if data.get("outputs_open"):
        print("  Outputs:  open (the fields the program returns)")
    else:
        outputs = [_typed(field) for field in data.get("output_field_details") or []]
        print(f"  Outputs:  {', '.join(outputs) or '—'}")
    required = [name for name in data["input_fields"] or [] if name not in optional]
    if required:
        example = {f: "..." for f in required}
        print()
        print(_c("  Invoke with a JSON object of the input fields:", "dim"))
        print(f"     {_hint_run(data['deployment_id'], json.dumps(example))}")


def _typed(field: dict[str, Any]) -> str:
    """A field as ``name: annotation``, its type spelled as DSPy spells it."""
    return f"{field['name']}: {field['annotation']}"


def cmd_sample(client: api_client.ApiClient, args: Any) -> None:
    """Print one recorded example input, ready to edit and pass to `cmpnd run`.
    The input JSON is the only thing on stdout (pipeable); the source trace and
    any explanation go to stderr."""
    data = _sample_data(client, args.id)
    if data.get("input") is None:
        print(
            f"no recorded inputs for {data.get('program_name') or 'this program'} yet — "
            f"invoke it once with `{_hint_run(data['deployment_id'])}`, then try again.",
            file=sys.stderr,
        )
        if getattr(args, "json", False):
            print(json.dumps({**data}, indent=2, default=str))
        return
    if data.get("source_trace_id"):
        print(f"note: sample input taken from trace {data['source_trace_id']}.", file=sys.stderr)
    if getattr(args, "json", False):
        print(json.dumps(data, indent=2, default=str))
    else:
        print(json.dumps(data["input"], indent=2, default=str))


# --------------------------------------------------------------------------
# Subcommand: run
# --------------------------------------------------------------------------


def _parse_deploy_metadata(raw: str | None) -> dict[str, Any] | None:
    """Parse and validate the ``--metadata`` JSON, raising :class:`CliError` on
    any problem so the failure reads like the invalid-JSON-string path rather
    than a raw Python traceback.

    ``json.loads`` accepts any JSON value (arrays, scalars), and an oversized
    blob is valid JSON too — both would otherwise reach the deploy's validator
    and raise a bare ``TypeError`` / ``ValueError`` that the CLI top-level
    doesn't catch. Validating here keeps the UX consistent.
    """
    if raw is None:
        return None
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise api_client.CliError(f"--metadata JSON is invalid: {exc}")
    from ... import deployment

    try:
        return deployment._prepare_deploy_metadata(value)
    except (TypeError, ValueError) as exc:
        raise api_client.CliError(f"--metadata is invalid: {exc}")


def _program_name_arg(value: str | None) -> str | None:
    """The program name a deploy or optimize names, checked before a file is staged."""
    if value is None:
        return None
    from ... import programs

    try:
        return programs.validate_program_name(value)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc


def sdk_config(client: api_client.ApiClient) -> Any:
    """The SDK configuration a deploy or optimize sends with: the CLI's own key and endpoint.

    It is passed to each call and never stored as the global ``cmpnd.configure()``. It
    holds no program id: the CLI never runs inside a worker, so a ``CMPND_PROGRAM_ID``
    left in a user's shell neither names the program nor fails the command.
    """
    from ... import configuration

    return configuration.Config(api_key=client._api_key, endpoint=client._endpoint)


def _program_args(args: Any, verb: str, *, needs_name: bool = True) -> str | None:
    """The program name a deploy or optimize names, checked before a file is staged.

    The name follows the source file. A command with no name warns that it will need
    one, unless ``needs_name`` is false because a deployment it reuses already names
    its program.
    """
    name = _program_name_arg(getattr(args, "program_name", None))
    if name is None and needs_name:
        print(
            f"warning: this command has no program name; give one, as in `{_hint_program_name(verb)}`.",
            file=sys.stderr,
        )
    return name


class _ProviderLookup:
    """Turn a provider name a flag gave into the organization's ``cmpnd.Provider``.

    Every command that takes a provider name looks it up here, before it stages or
    sends anything. The lookup is the read ``cmpnd.Client.get_provider`` makes, on the
    account the command line resolved, so a mistyped name fails on the command line with
    the organization's names and the nearest one. It builds no ``cmpnd.Client``, because a client reads
    ``CMPND_PROGRAM_ID``, which the command line ignores when a program name is given.
    Serve checks the name again when the deploy or run names it, which catches a
    provider revoked in between. Each distinct name is read once.
    """

    def __init__(self, client: api_client.ApiClient) -> None:
        self._client = client
        self._found: dict[str, Any] = {}

    def _transport(self) -> Any:
        """A transport on the account the command line resolved."""
        from ... import _http

        return _http.ApiClient(self._client._api_key, self._client.endpoints)

    def __call__(self, flag: str, name: str) -> Any:
        """The provider ``name``. ``flag`` is how the command line spelled it, for the error."""
        from ... import credentials

        if name not in self._found:
            try:
                self._found[name] = credentials._get(name, self._transport, "cmpnd.Client.get_provider")
            except credentials.ProviderNotFound as exc:
                raise api_client.CliError(f"{flag}: {exc}") from exc
        return self._found[name]


def kernel_line_for_dspy(client: api_client.ApiClient, dspy: str | None) -> Any:
    """The kernel line ``--dspy MINOR`` names, looked up before anything is staged, or None.

    The platform lists the lines it offers, and a minor it does not offer, or offers
    only to versions already on it, fails here with the minors it does offer.
    """
    if dspy is None:
        return None
    from ... import _http, kernel_lines

    try:
        lines = kernel_lines.list_lines(_http.ApiClient(client._api_key, client.endpoints))
        return kernel_lines.for_dspy(lines, dspy)
    except (kernel_lines.KernelLineNotOffered, ValueError) as exc:
        raise api_client.CliError(f"--dspy {dspy}: {exc}") from exc


def cmd_checkout(client: api_client.ApiClient, args: Any) -> None:
    from .. import git_source

    result = git_source.checkout(client, args.program)
    if args.json:
        print(json.dumps(result))
    else:
        print(f"Checked out {result['directory']}")
        if result.get("warning"):
            print(result["warning"], file=sys.stderr)


def cmd_deploy(client: api_client.ApiClient, args: Any) -> None:
    """Stage authored Python and deploy the checked bundle.

    A fresh child imports the staged bundle to inspect the declared entrypoint.
    The CLI process does not execute the file. ``--run '{json}'`` chains into
    the new deployment as a one-shot smoke test. The name after the source names the
    program, which the platform makes the first time your organization uses the name:

        cat <<'PY' | cmpnd deploy - capital-qa --run '{"question": "2+2?"}'
        import dspy
        lm = dspy.LM("openai/gemma4:e4b", temperature=0.0, max_tokens=64)
        dspy.configure(lm=lm)
        program = dspy.Predict("question -> answer")
        PY

    ``--provider NAME`` names the provider the program's model spends, and is looked up
    before the source is staged. ``--credential`` is its deprecated spelling.
    ``--lm-override KEY=VALUE`` sets one LM setting over the program's own, and repeats.
    """
    from pathlib import Path

    from ... import authored, deployment

    if args.source and Path(args.source).is_dir():
        from .. import git_source

        if (
            any(
                getattr(args, key, None)
                for key in (
                    "run",
                    "include",
                    "source_root",
                    "metadata",
                    "provider",
                    "credential",
                    "lm_override",
                    "dspy",
                    "from_candidate",
                )
            )
            or args.entrypoint != "program"
        ):
            raise api_client.CliError("Directory deploys use the settings and files in the reviewed Git tree.")
        answer = git_source.deploy(
            client,
            Path(args.source),
            _program_args(args, "deploy", needs_name=False),
            frontend=args.frontend,
            dry_run=args.dry_run,
            yes=args.yes,
        )
        print(json.dumps(answer, indent=None if args.json else 2))
        return
    if any(getattr(args, key, False) for key in ("frontend", "dry_run", "yes")):
        raise api_client.CliError("--frontend, --dry-run and --yes require a program directory.")

    lm_overrides = _lm_overrides(getattr(args, "lm_override", None))
    program_name = _program_args(args, "deploy")
    credential_name = deprecation.renamed_value(args, "provider", "credential", new="--provider", old="--credential")
    if credential_name is not None:
        credential_name = _ProviderLookup(client)(f"--provider {credential_name}", credential_name).name
    kernel_line = kernel_line_for_dspy(client, getattr(args, "dspy", None))
    from_candidate = getattr(args, "from_candidate", None)
    if from_candidate is not None:
        try:
            deployment.from_candidate_body(from_candidate)
        except ValueError as exc:
            raise api_client.CliError(f"--from-candidate: {exc}") from exc
    try:
        if args.source == "-" or args.source is None:
            prepared = authored.prepare_stdin(
                sys.stdin.buffer.read(),
                entrypoint=args.entrypoint,
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
        else:
            prepared = authored.prepare_file(
                Path(args.source),
                source_root=Path(args.source_root) if args.source_root else None,
                includes=[Path(item) for item in args.include],
                entrypoint=args.entrypoint,
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
    except (OSError, ValueError) as exc:
        raise api_client.CliError(str(exc)) from exc

    metadata = _parse_deploy_metadata(getattr(args, "metadata", None))
    print(_c("deploying…", "dim"), file=sys.stderr)
    try:
        deployed = deployment.deploy_bundle(
            prepared.bundle,
            prepared.facts,
            metadata=metadata,
            program_name=program_name,
            config=sdk_config(client),
            credential_name=credential_name,
            kernel_line=kernel_line,
            dependency_versions=prepared.dependency_versions,
            lm_overrides=lm_overrides,
            from_candidate=from_candidate,
        )
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc

    deployment_id = deployed.deployment_id
    print(deployment_id)
    if program_name is not None:
        say_how_to_promote(client, program_name, deployment_id)

    if args.run is not None:
        try:
            inputs = json.loads(args.run)
        except json.JSONDecodeError as exc:
            raise api_client.CliError(f"--run JSON is invalid: {exc}")
        if not isinstance(inputs, dict):
            raise api_client.CliError("--run must contain a JSON object")
        print(_c(f"executing {_short_id(deployment_id)}…", "dim"), file=sys.stderr)
        cmd_run(
            client,
            Namespace(id=deployment_id, body=json.dumps(inputs), json=args.json, timeout=None, asynchronous=False),
        )


def say_how_to_promote(
    client: api_client.ApiClient, program_name: str, deployment_id: str, *, tag: str | None = None
) -> None:
    """Tell the user whether callers of a tag now run the new version, and how to promote it.

    The tag is the one the new version came from, as a redeploy of ``name:tag`` names it,
    else the program's default, which bare-name callers run. A deploy never moves a tag.
    Only a program's first version becomes its default on its own. Best-effort: a server
    without tag routes, or any failed read, says nothing.
    """
    from ... import versions

    try:
        program = versions.program_id(client, program_name)
        tags = versions.tags(client, program)
    except (api_client.CliError, KeyError, TypeError, AttributeError):
        return
    # Tag names match without case, as `versions.resolve_version` resolves them, and the
    # hint names the tag as the program stores it.
    named = next((t for t in tags if str(t.get("name", "")).lower() == tag.lower()), None) if tag else None
    if named is not None and not named.get("is_default"):
        tag = named.get("name")
        if named.get("deployment_id") == deployment_id:
            print(f"{program_name}:{tag} names this version.", file=sys.stderr)
        else:
            print(
                f"{program_name}:{tag} still names {named.get('deployment_id')}. Point it at this version with "
                f"`cmpnd programs tag {program_name} {tag} {deployment_id} --expect {named.get('deployment_id')}`.",
                file=sys.stderr,
            )
        return
    default = next((t for t in tags if t.get("is_default")), None)
    if default is None:
        print(f"Make it the default with `cmpnd programs tag {program_name} main {deployment_id}`.", file=sys.stderr)
    elif default["deployment_id"] == deployment_id:
        print(
            f"{program_name}:{default['name']} names this version, so `cmpnd run {program_name}` runs it.",
            file=sys.stderr,
        )
    else:
        print(
            f"{program_name}:{default['name']} still names {default['deployment_id']}. Promote this version with "
            f"`cmpnd programs tag {program_name} {default['name']} {deployment_id} "
            f"--expect {default['deployment_id']}`.",
            file=sys.stderr,
        )


def _optimizer_arg(value: str) -> str:
    """Accept a supported optimizer, and tell a caller who names a
    retired one what to run instead.

    Defers to ``cmpnd.optimization.check_optimizer`` rather than restating the sets, so
    the CLI and the library entry point cannot disagree about which names are retired.
    The import is deferred to keep it off the cost of every other verb's parse.
    """
    from ... import optimization

    try:
        optimization.check_optimizer(value)
    except ValueError as exc:
        raise ArgumentTypeError(str(exc)) from exc
    return value


def _lm_override_arg(value: str) -> str:
    """Check one ``--lm-override KEY=VALUE`` at parse time: a known key, and a value of its type.

    The value stays text until :func:`_lm_overrides` builds the overrides from every flag,
    which also refuses a key given twice.
    """
    from ...lm_settings import LMOverrides

    try:
        LMOverrides.from_assignments([value])
    except (TypeError, ValueError) as exc:
        raise ArgumentTypeError(str(exc)) from exc
    return value


def _lm_overrides(assignments: list[str] | None) -> Any:
    """The ``cmpnd.LMOverrides`` every ``--lm-override`` builds, or None when none was given."""
    if not assignments:
        return None
    from ...lm_settings import LMOverrides

    try:
        return LMOverrides.from_assignments(assignments)
    except (TypeError, ValueError) as exc:
        raise api_client.CliError(f"--lm-override: {exc}") from exc


def _lm_provider_arg(value: str) -> tuple[str, str]:
    """Parse ``--lm-provider BINDING=NAME`` into the binding and the provider's name.

    The program's own model is refused here, at parse time, because it spends the run's
    provider and ``--provider`` already names that.
    """
    binding, sep, name = value.partition("=")
    if not sep or not binding or not name:
        raise ArgumentTypeError(
            f"{value!r} is not BINDING=NAME. Give the name of an LM the file's `lms` binds, then a "
            "provider `cmpnd providers list` shows, as in judge=typesafe"
        )
    from ... import optimization

    if binding == optimization.DEFAULT_LM_BINDING:
        raise ArgumentTypeError(
            f"{binding} is the program's own model, which spends the run's provider. Name it with --provider"
        )
    return binding, name


def _optimize_credentials(
    client: api_client.ApiClient, args: Any
) -> tuple[Any, str | Any | None, dict[str, Any] | None]:
    """Look up every provider an optimize names, before the file is staged.

    Returns the run's provider, the reflection LM to pass (the model name, wrapped in
    ``cmpnd.HostedLM`` when ``--reflection-provider`` names its provider) and the
    provider per binding. :class:`_ProviderLookup` turns each name into a
    ``cmpnd.Provider``, so a mistyped one fails before the import and the deploy a run
    makes ahead of the optimization.
    """
    from ...lm_configuration import HostedLM

    pairs: list[tuple[str, str]] = list(
        deprecation.renamed_value(args, "lm_provider", "lm_credential", new="--lm-provider", old="--lm-credential")
        or []
    )
    seen: set[str] = set()
    for binding, _ in pairs:
        if binding in seen:
            raise api_client.CliError(
                f"--lm-provider names the binding {binding!r} more than once. Give each binding one provider."
            )
        seen.add(binding)
    reflection_model = getattr(args, "reflection_model", None)
    reflection_name = deprecation.renamed_value(
        args, "reflection_provider", "reflection_credential", new="--reflection-provider", old="--reflection-credential"
    )
    if reflection_name is not None and reflection_model is None:
        raise api_client.CliError(
            "--reflection-provider names the provider the reflection model spends, so it needs --reflection-model."
        )

    lookup = _ProviderLookup(client)
    run_name = deprecation.renamed_value(args, "provider", "credential", new="--provider", old="--credential")
    run = lookup(f"--provider {run_name}", run_name) if run_name is not None else None
    reflection_lm: str | HostedLM | None = reflection_model
    if reflection_name is not None and reflection_model is not None:
        reflection_lm = HostedLM(
            reflection_model, provider=lookup(f"--reflection-provider {reflection_name}", reflection_name)
        )
    lm_credentials = {binding: lookup(f"--lm-provider {binding}={name}", name) for binding, name in pairs}
    return run, reflection_lm, lm_credentials or None


def cmd_optimize(client: api_client.ApiClient, args: Any) -> Any:
    """Optimize the program, metric and proposer one authored file binds.

    The file is staged and imported once in a fresh child, exactly as ``cmpnd deploy``
    stages a program. The CLI never executes it here. The kernel imports the source
    bytes and scores the resulting metric, which preserves the authored metric and
    included siblings. Model bindings, adapters, and runtime configuration also shape
    prompts and scores.

    The file binds ``metric`` always, ``trainset`` and ``valset``, ``program`` unless
    ``--deployment-id`` names one, and ``proposer`` when the run brings its own::

        cat <<'PY' | cmpnd optimize gepa - capital-qa --reflection-model openai/gpt-4o --auto light
        import dspy
        dspy.configure(lm=dspy.LM("openai/gpt-4o-mini"))
        program = dspy.Predict("question -> answer")
        trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
        valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]
        def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
            ok = gold.answer == pred.answer
            return dspy.Prediction(score=float(ok),
                                   feedback="" if ok else f"expected {gold.answer}")
        PY

    The file cannot name a provider, because the kernel that imports it reaches no
    platform. ``--provider`` names the run's, ``--reflection-provider`` the
    reflection model's and ``--lm-provider BINDING=NAME`` one of the file's ``lms``.
    ``--credential``, ``--reflection-credential`` and ``--lm-credential`` are their
    deprecated spellings.
    Each name is looked up before the file is staged. ``--label KEY=VALUE`` labels
    every trace the run produces, and is checked before the file is staged too.
    """
    from pathlib import Path

    from ... import authored, optimization

    deployment_id = getattr(args, "deployment_id", None)
    program_name = _program_args(args, "optimize", needs_name=deployment_id is None)
    config = {}
    for key in ("reflection_minibatch_size", "max_questions", "check_fraction", "n_folds", "C", "class_weight"):
        value = getattr(args, key, None)
        if value is not None:
            if args.optimizer != "side_questions":
                raise api_client.CliError(f"--{key.replace('_', '-')} requires side_questions")
            config[key] = value
    labels = label_args.run_labels(getattr(args, "labels", None))
    credential, reflection_lm, lm_credentials = _optimize_credentials(client, args)
    try:
        if args.source == "-" or args.source is None:
            prepared = authored.prepare_optimize_stdin(
                sys.stdin.buffer.read(),
                optimizer=args.optimizer,
                program_allowed=deployment_id is None,
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
        else:
            prepared = authored.prepare_optimize_file(
                Path(args.source),
                optimizer=args.optimizer,
                source_root=Path(args.source_root) if args.source_root else None,
                includes=[Path(item) for item in args.include],
                program_allowed=deployment_id is None,
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
    except (OSError, ValueError) as exc:
        raise api_client.CliError(str(exc)) from exc

    print(_c(f"optimizing with {args.optimizer}…", "dim"), file=sys.stderr)
    try:
        result = optimization.optimize_authored(
            prepared,
            cfg=sdk_config(client),
            optimizer=args.optimizer,
            config=config,
            deployment_id=deployment_id,
            program_name=program_name,
            # The flag is named for what a command line can carry — a model name,
            # never an LM object — and the parameter for what the Python surface
            # accepts. Each layer's name says what that layer takes.
            reflection_lm=reflection_lm,
            credential=credential,
            lm_credentials=lm_credentials,
            max_metric_calls=getattr(args, "max_metric_calls", None),
            auto=getattr(args, "auto", None),
            max_proposals=getattr(args, "max_proposals", None),
            seed=getattr(args, "seed", 0),
            labels=labels,
        )
    except (optimization.OptimizeError, optimization.OptimizeFailed, ValueError) as exc:
        raise api_client.CliError(str(exc))

    print_optimize_result(result, as_json=getattr(args, "json", False))
    return result


def print_optimize_result(result: Any, *, as_json: bool, extra: dict[str, Any] | None = None) -> None:
    """Print a finished optimization's best program, as every command that runs one does.

    The best deployment's id goes to stdout and its score to stderr, so a script can
    capture the id alone. ``--json`` prints both, and ``extra`` adds fields a command
    knows about the run.
    """
    if as_json:
        summary = {"best_deployment_id": result.deployment_id, "best_score": result.score}
        summary.update(extra or {})
        print(json.dumps(summary, indent=2, default=str))
    else:
        print(result.deployment_id)
        score = "n/a" if result.score is None else f"{result.score}"
        print(_c(f"best score: {score}", "dim"), file=sys.stderr)


def run_target(client: api_client.ApiClient, text: str) -> Any:
    """What `cmpnd run` runs: a deployment id or prefix, or a program address.

    A `d_` id, a legacy UUID or a prefix of either resolves to the deployment. Any
    other target is an address, `name`, `name:tag` or `name@d_...`, so a program
    whose name looks like a deployment id is run as `name:tag`.
    """
    from ... import versions

    try:
        target = versions.parse_target(text)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    return _resolve_id(client, target) if isinstance(target, str) else target


def cmd_run(client: api_client.ApiClient, args: Any) -> None:
    target = run_target(client, args.id)
    did = target if isinstance(target, str) else None

    raw = args.body
    if raw == "-" or raw is None:
        raw = sys.stdin.read()
    try:
        body = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise api_client.CliError(f"Invalid JSON: {exc}")

    try:
        accepted, result = deployment_commands.submit_cli_run(
            client,
            target,
            body,
            timeout=getattr(args, "timeout", None),
            asynchronous=getattr(args, "asynchronous", False),
            labels=getattr(args, "labels", None),
        )
    except api_client.CliError as e:
        # A pre-acceptance 409 means no run exists. Keep the deployment
        # readiness hint while leaving accepted failures untouched.
        msg = str(e)
        if args.json:
            answer: dict[str, Any] = {"deployment_run_id": e._cmpnd_deployment_run_id, "error": msg}
            if e.remedy is not None:
                answer.update(error_code=e.error_code, remedy=e.remedy.as_json())
            print(json.dumps(answer))
            e._cmpnd_json_reported = True
        if e.status_code == 409 and did is not None:
            hinted = api_client.CliError(
                f"{msg}\nWait for it: {_hint_status(did, follow=True)}",
                status_code=e.status_code,
                deployment_run_id=e._cmpnd_deployment_run_id,
            )
            hinted._cmpnd_json_reported = e._cmpnd_json_reported
            raise hinted
        raise
    except (
        deployment_runs.RunSubmissionUncertain,
        deployment_runs.RunWaitTimeout,
        deployment_runs.RunResultExpired,
        deployment_runs.RunResultLost,
    ) as exc:
        if args.json:
            answer = {"deployment_run_id": getattr(exc, "_cmpnd_deployment_run_id", None), "error": str(exc)}
            if isinstance(exc, (deployment_runs.RunResultExpired, deployment_runs.RunResultLost)):
                answer["error_code"] = exc.error_code
            # A run that is still running has a trace that streams as it goes.
            if isinstance(exc, deployment_runs.RunWaitTimeout) and exc.trace_id:
                answer["trace_id"] = exc.trace_id
            if isinstance(exc, deployment_runs.RunWaitTimeout) and exc.cancel_requested_at:
                answer["cancel_requested_at"] = exc.cancel_requested_at
            print(json.dumps(answer))
        raise
    except RuntimeError as exc:
        if args.json:
            print(json.dumps({"deployment_run_id": getattr(exc, "_cmpnd_deployment_run_id", None), "error": str(exc)}))
        raise

    # The calls a provider refused or failed, which a program that caught them and went on
    # gives no other sign of. Stderr, so `--json` keeps stdout to the run itself.
    for line in provider_failures.failed_call_lines(accepted.get("result")):
        print(_c(line, "yellow"), file=sys.stderr)

    if accepted["status"] == "failed":
        # Human mode names the stored error code, message and provider status on
        # stderr; JSON mode also prints the whole settled run on stdout.
        if args.json:
            print(json.dumps(accepted, indent=2, default=str))
        raise api_client.CliError(
            deployment_runs.failure_summary(accepted),
            deployment_run_id=accepted["deployment_run_id"],
        )

    if getattr(args, "asynchronous", False):
        if args.json:
            print(json.dumps(accepted, indent=2, default=str))
        else:
            print(accepted["deployment_run_id"])
        return
    if args.json:
        print(json.dumps(result, indent=2, default=str))
        return

    if not isinstance(result, dict):
        print(json.dumps(result, default=str))
        return

    # Render fields as key:value, surfacing trace_id if present.
    for k, v in result.items():
        if k == "trace_id":
            continue
        print(f"{_c(k + ':', 'bold')} {v}")
    if "trace_id" in result:
        endpoint = client._endpoint
        tid = result["trace_id"]
        print()
        print(_c(f"trace: {endpoint}/traces/{tid}", "dim"))


# --------------------------------------------------------------------------
# Registration
# --------------------------------------------------------------------------


def _add_program_options(parser: ArgumentParser, role: str) -> None:
    """The program name, a positional after the source."""
    parser.add_argument(
        "program_name",
        nargs="?",
        metavar="PROGRAM_NAME",
        default=None,
        help=f"Program name {role}. The platform makes the program the first time "
        "your organization uses the program name",
    )
    # argparse leaves a name given after other options unplaced; cli.parse places it.
    parser.set_defaults(_late_positional="program_name")


def _add_source_options(parser: ArgumentParser) -> None:
    """The two options that decide what a bundle holds, on every verb that stages one.

    Declared once because they are one rule: the root defines every archive path, and
    only the entry file and what --include names is carried. A deploy and an optimize
    that spelled them differently would be two answers to the same question.
    """
    parser.add_argument(
        "--source-root",
        help="Root used for archive-relative paths (default: the entry file's directory)",
    )
    parser.add_argument(
        "--include",
        action="append",
        default=[],
        metavar="PATH",
        help="Add a file or directory under --source-root; repeat to add more",
    )


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:

    from .. import verbs

    raw = argparse.RawDescriptionHelpFormatter

    # Resolve handler refs through VERBS so adding a CLI subparser without
    # a corresponding entry in cmpnd.cli.verbs (or vice versa) trips
    # immediately — either at lookup here or in test_parity.
    def _handler(name: str) -> Any:
        return verbs.by_name(name).handler

    # A verb that repeats a namespaced command says so first, from its VERBS
    # row, so `cmpnd -h` tells a shortcut from a separate feature.
    def _help(name: str, text: str = "") -> str:
        shortcut_for = verbs.by_name(name).shortcut_for
        if not shortcut_for:
            return text
        prefix = f"Shortcut for `cmpnd {shortcut_for}`"
        return f"{prefix}; {text}" if text else prefix

    ps = subparsers.add_parser(
        "ps",
        help=_help("ps", "renders a table"),
        description=(
            "List deployments belonging to the calling org, newest first. Shortcut for "
            "`cmpnd deployments list` that renders a table; --json prints the same response."
        ),
        epilog="Examples:\n  cmpnd ps\n  cmpnd ps --status ready --json\n",
        formatter_class=raw,
    )
    ps.add_argument("--status", help="Filter by status: pending|parsing|optimizing|ready|failed")
    deployment_commands.add_program_arg(ps)
    pagination.add_cursor_args(ps, with_page_aliases=False, default_limit=50)
    ps.add_argument("--json", action="store_true", help="Emit raw JSON (stable shape)")
    ps.set_defaults(func=_handler("ps"))

    st = subparsers.add_parser(
        "status",
        help="Show a deployment's lifecycle status",
        description=(
            "Render a deployment's current status, and what the worker holding it reports now "
            "(its state, and a failed parse's phase and error). Use -f to block until it reaches "
            "ready or failed — the headless replacement for the SDK's blocking deploy_program()."
        ),
        epilog=(
            "Examples:\n"
            "  cmpnd status d_a1b2c3d4\n"
            "  cmpnd status d_a1b2c3d4 -f --timeout 300\n"
            "  cmpnd status d_a1b2c3d4 --json   # stable JSON for scripting\n"
        ),
        formatter_class=raw,
    )
    st.add_argument("id", help="Deployment id (full UUID or any unambiguous prefix)")
    st.add_argument("-f", "--follow", action="store_true", help="Re-poll every 2s until ready/failed")
    st.add_argument(
        "--timeout",
        type=int,
        default=600,
        help="Max seconds to wait under -f before giving up (default 600).",
    )
    st.add_argument("--json", action="store_true", help="Emit raw JSON (stable shape)")
    st.set_defaults(func=_handler("status"))

    lg = subparsers.add_parser(
        "logs",
        help="Narrative timeline for a deployment",
        description="Show transition timestamps + a per-deployment trace summary.",
        epilog="Example:\n  cmpnd logs d_a1b2c3d4\n",
        formatter_class=raw,
    )
    lg.add_argument("id")
    lg.add_argument("--json", action="store_true")
    lg.set_defaults(func=_handler("logs"))

    insp = subparsers.add_parser(
        "inspect",
        help=_help("inspect", "--source prints the stored program"),
        description=(
            "Print the full deployment record as JSON, as `cmpnd deployments show` does. "
            "--source prints the deployment's stored program file instead."
        ),
        formatter_class=raw,
    )
    insp.add_argument("id")
    insp.add_argument(
        "--source",
        nargs="?",
        const="",
        default=None,
        metavar="PATH",
        help="Print the authored program file, or one archive-relative PATH",
    )
    insp.set_defaults(func=_handler("inspect"))

    sc = subparsers.add_parser(
        "schema",
        help="Show a program's input/output fields — what to send to `cmpnd run`",
        description=(
            "Print the program's input and output field names, read from its "
            "signature, so you know what a `cmpnd run` body must contain."
        ),
        formatter_class=raw,
    )
    sc.add_argument("id", help="Deployment id (any unambiguous prefix)")
    sc.add_argument("--json", action="store_true", help="Emit the schema as JSON")
    sc.set_defaults(func=_handler("schema"))

    sm = subparsers.add_parser(
        "sample",
        help="Print one recorded example input for a program (ready for `cmpnd run`)",
        description=(
            "Print one real, recorded input for the program — a valid example to "
            "edit and pass to `cmpnd run`. The input JSON is the only thing on "
            "stdout, so it pipes cleanly; the source trace is noted on stderr."
        ),
        formatter_class=raw,
    )
    sm.add_argument("id", help="Deployment id (any unambiguous prefix)")
    sm.add_argument("--json", action="store_true", help="Emit an envelope with the input + source trace")
    sm.set_defaults(func=_handler("sample"))

    rn = subparsers.add_parser(
        "run",
        help=_help("run"),
        description=(
            "Submit one durable run to a ready deployment and wait for its result. "
            "Shortcut for `cmpnd deployments run`."
        ),
        epilog=(
            "Examples:\n"
            '  cmpnd run d_a1b2c3d4 \'{"question": "what is dspy?"}\'\n'
            '  echo \'{"question":"..."}\' | cmpnd run d_a1b2c3d4 -\n'
            "  cmpnd run capital-qa '{...}'          # the program's default tag\n"
            "  cmpnd run capital-qa:canary '{...}'   # a tag\n"
            "  cmpnd run d_a1b2c3d4 '{...}' --json\n"
            "  cmpnd run d_a1b2c3d4 '{...}' --async\n"
            '  cmpnd run d_a1b2c3d4 \'{"inputs": {"question": "..."}, "program_name": "answer"}\'\n'
            "  cmpnd run d_a1b2c3d4 '{...}' --label env=prod --label teams=a --label teams=b\n"
            "\nA flat body holds the program inputs; `program_name`, `lm`, `metadata`, `tags` and\n"
            "`labels` travel beside them. The run's traces carry its metadata, tags and labels\n"
            "as labels. Waiting uses the HTTP timeout unless --timeout is given.\n"
        ),
        formatter_class=raw,
    )
    rn.add_argument(
        "id",
        help="A deployment id or prefix, or a program address: NAME runs its default tag, "
        "NAME:TAG a tag, NAME@d_... an exact version",
    )
    rn.add_argument("body", nargs="?", help="JSON body, or '-' to read from stdin")
    rn.add_argument("--async", dest="asynchronous", action="store_true", help="Return the accepted run handle")
    rn.add_argument("--timeout", type=float, default=None, help=deployment_commands.TIMEOUT_HELP)
    deployment_commands.add_label_arg(rn)
    rn.add_argument(
        "--json",
        action="store_true",
        help="Print the program's output as JSON on stdout (stable shape). The run ID and "
        "trace ID go to stderr as `Deployment run:` and `Trace:` lines",
    )
    rn.set_defaults(func=_handler("run"))

    checkout = subparsers.add_parser("checkout", help="Check out the latest accepted program source locally")
    checkout.add_argument("program", help="Program name or ID")
    checkout.add_argument("--json", action="store_true", help="Print the checkout as JSON")
    checkout.set_defaults(func=_handler("checkout"))

    dp = subparsers.add_parser(
        "deploy",
        help="Deploy authored Python source (file or stdin)",
        description=(
            "Stage authored Python without executing it in this process, check its "
            "entrypoint in a fresh child, and upload the exact staged bundle.\n\n"
            "The platform deploys only a program a user named. PROGRAM_NAME is such a name. "
            "A program with no name, or with a name a client generated, is refused until "
            "`cmpnd programs rename <p_id> <name>` names it."
        ),
        epilog=(
            "Examples:\n"
            "  cmpnd deploy program.py capital-qa\n"
            "  cmpnd deploy program.py capital-qa --provider luna-exec\n"
            "  cmpnd deploy program.py capital-qa --dspy 3.5\n"
            "  cmpnd deploy program.py capital-qa --lm-override reasoning_effort=high --lm-override temperature=0.2\n"
            "  cmpnd deploy program.py capital-qa --from-candidate op_KPuid0d4UHWR/ca_5OYLW5LuRlGa\n"
            '  cmpnd deploy - capital-qa --run \'{"question":"2+2?"}\' < program.py\n'
        ),
        formatter_class=raw,
    )
    dp.add_argument("source", nargs="?", help="Path to a .py file, or '-' to read stdin")
    _add_program_options(dp, "of the deployment")
    dp.add_argument(
        "--entrypoint",
        default="program",
        help="Module attribute holding a DSPy module, class, or zero-argument factory (default: program)",
    )
    _add_source_options(dp)
    dp.add_argument(
        "--run",
        metavar="JSON",
        default=None,
        help="After deploying, execute with this JSON input body and print the result",
    )
    dp.add_argument(
        "--metadata",
        metavar="JSON",
        default=None,
        help="Free-form JSON object committed with the deployment record "
        "(e.g. the checkpoint/cursor that produced the program)",
    )
    dp.add_argument(
        "--provider",
        metavar="NAME",
        default=None,
        help="The provider the program's model spends, else the organization's default provider, if one "
        "is set. `cmpnd providers list` shows the names",
    )
    deprecation.renamed_flag(dp, "--credential", "--provider", dest="credential", metavar="NAME")
    dp.add_argument(
        "--dspy",
        metavar="MINOR",
        default=None,
        help="The DSPy minor the version runs, such as 3.5. Without it the platform keeps the "
        "program's current minor, else uses the bundle's DSPy, else its default. "
        "`cmpnd kernel-lines list` shows the minors offered",
    )
    dp.add_argument(
        "--lm-override",
        dest="lm_override",
        metavar="KEY=VALUE",
        type=_lm_override_arg,
        action="append",
        default=None,
        help="One LM setting the deployment runs with over the program's own, as reasoning_effort=high or "
        "temperature=0.2. KEY is model or a sampling parameter (temperature, max_tokens, top_p, stop, seed, "
        "reasoning_effort, ...), and VALUE parses as that key's type. Repeat it for each setting",
    )
    dp.add_argument(
        "--from-candidate",
        dest="from_candidate",
        metavar="op_RUN/ca_CANDIDATE",
        default=None,
        help="The optimization candidate this source runs, as `cmpnd optimizations candidates op_RUN` lists "
        "it. The deployment records the run and the candidate and reads as optimized. The platform refuses "
        "the upload when an instruction the candidate names differs from the source's",
    )
    dp.add_argument("--frontend", action="store_true", help="Publish only the frontend from a directory")
    dp.add_argument("--dry-run", action="store_true", help="Fetch main and review a directory deploy without pushing")
    dp.add_argument("--yes", action="store_true", help="Confirm the directory deploy and share all reachable history")
    dp.add_argument("--json", action="store_true", help="Emit the directory review or --run output as JSON")
    dp.set_defaults(func=_handler("deploy"))

    opt = subparsers.add_parser(
        "optimize",
        help="Optimize a DSPy program: `cmpnd optimize <optimizer> <file>`",
        description=(
            "Run the client-driven optimize loop. The optimizer is the first-class "
            "positional (mirroring the API's /optimize/{optimizer}); the file — a "
            ".py file or stdin. It binds `metric`, `trainset`, `valset`, `program` "
            "(unless --deployment-id names one), `proposer` when the run brings its "
            "own, and `lms` when the metric or proposer uses named models. Prints the "
            "best result deployment id.\n\n"
            "The file is staged with its --include siblings and imported once in a "
            "fresh child. The CLI never executes it here. The kernel imports the source "
            "bytes and scores the resulting metric, which preserves the authored metric "
            "and included siblings. Model bindings, adapters, and runtime configuration "
            "also shape prompts and scores.\n\n"
            "On DSPy 3.5, reanchor and side_questions take a scalar metric(gold, pred) and optional valset. "
            "ReAnchor takes no budget or proposer. SideQuestions needs a proposer or --reflection-model.\n\n"
            "For GEPA, `metric` takes five arguments (gold, pred, trace, pred_name, pred_trace) "
            "and returns dspy.Prediction(score=, feedback=): gepa writes each new "
            "instruction by reading that feedback. The CLI checks the metric as "
            "dspy.GEPA does before the run starts. `--reflection-model` names the "
            "model that does the writing, and is required.\n\n"
            "The platform optimizes only a program a user named. A --deployment-id whose "
            "program has no name, or a name a client generated, such as an optimization's "
            "result, is refused until `cmpnd programs rename <p_id> <name>` names it."
        ),
        epilog=(
            "Examples:\n"
            "  cmpnd optimize gepa task.py capital-qa --reflection-model openai/gpt-4o --auto light\n"
            "  cmpnd optimize gepa task.py capital-qa --include judge.py "
            "--reflection-model openai/gpt-4o --auto light\n"
            "  cmpnd optimize gepa - capital-qa --reflection-model openai/gpt-4o "
            "--max-metric-calls 60 < task.py\n"
            "  cmpnd optimize gepa task.py capital-qa --reflection-model openai/gpt-4o --auto light "
            "--provider openai --lm-provider judge=typesafe\n"
            "  cmpnd optimize gepa task.py --reflection-model openai/gpt-4o --auto light --deployment-id d_a1b2c3d4\n"
        ),
        formatter_class=raw,
    )
    opt.add_argument(
        "optimizer",
        # The converter distinguishes retired names from typos before staging the file.
        type=_optimizer_arg,
        metavar="{gepa,reanchor,side_questions}",
        help="Which optimizer to run (first-class, like the API path segment)",
    )
    opt.add_argument("source", nargs="?", help="Path to a .py file, or '-' to read stdin")
    _add_source_options(opt)
    opt.add_argument(
        "--deployment-id",
        dest="deployment_id",
        default=None,
        help="Reuse an existing ready deployment as the starting program",
    )
    _add_program_options(opt, "of the program to optimize")
    opt.add_argument(
        "--reflection-model",
        dest="reflection_model",
        default=None,
        help="Model that proposes instructions for GEPA or questions for SideQuestions",
    )
    opt.add_argument(
        "--provider",
        metavar="NAME",
        default=None,
        help="The provider the run spends: the program's model, and every model that names no provider of "
        "its own. Else the organization's default provider, if one is set. "
        "`cmpnd providers list` shows the names",
    )
    deprecation.renamed_flag(opt, "--credential", "--provider", dest="credential", metavar="NAME")
    opt.add_argument(
        "--reflection-provider",
        dest="reflection_provider",
        metavar="NAME",
        default=None,
        help="The provider the reflection model spends instead of the run's",
    )
    deprecation.renamed_flag(
        opt, "--reflection-credential", "--reflection-provider", dest="reflection_credential", metavar="NAME"
    )
    opt.add_argument(
        "--lm-provider",
        dest="lm_provider",
        metavar="BINDING=NAME",
        type=_lm_provider_arg,
        action="append",
        default=None,
        help="The provider one LM of the file's `lms` spends instead of the run's, as judge=typesafe. Repeat it "
        "for each binding",
    )
    deprecation.renamed_flag(
        opt,
        "--lm-credential",
        "--lm-provider",
        dest="lm_credential",
        metavar="BINDING=NAME",
        type=_lm_provider_arg,
        action="append",
    )
    side = opt.add_argument_group("SideQuestions settings")
    side.add_argument("--max-questions", type=int)
    side.add_argument("--reflection-minibatch-size", type=int, help="Examples per proposal (default 60)")
    side.add_argument("--check-fraction", type=float, help="Fraction for final comparison (default 0.5)")
    side.add_argument("--n-folds", type=int, help="Cross-fitting folds (default 5)")
    side.add_argument("--C", type=float, help="Fixed combiner penalty parameter")
    side.add_argument(
        "--class-weight",
        type=lambda s: s if s == "balanced" else json.loads(s),
        help="balanced or a JSON object of weights by class index",
    )
    opt.add_argument(
        "--max-metric-calls",
        dest="max_metric_calls",
        type=int,
        default=None,
        help=MAX_METRIC_CALLS_HELP,
    )
    opt.add_argument(
        "--max-proposals",
        dest="max_proposals",
        type=int,
        default=None,
        help=MAX_PROPOSALS_HELP,
    )
    opt.add_argument(
        "--auto",
        choices=["light", "medium", "heavy"],
        default=None,
        help="Budget as a t-shirt size, sized from the program and valset (alternative to --max-metric-calls)",
    )
    opt.add_argument("--seed", type=int, default=0, help="The search's random seed (default 0)")
    label_args.add_run_flag(opt, help=OPTIMIZATION_LABEL_HELP)
    opt.add_argument("--json", action="store_true", help="Emit the result summary as JSON")
    opt.set_defaults(func=_handler("optimize"))

    fb = subparsers.add_parser(
        "feedback",
        help="Send feedback about Cmpnd to the Cmpnd team",
        description=feedback_commands.FEEDBACK_DESCRIPTION,
        epilog=(
            "Examples:\n"
            '  cmpnd feedback --problem "The compare chart shows no runs after I filter by tag"\n'
            '  cmpnd feedback --idea "Let me compare two optimization runs on one chart"\n'
        ),
        formatter_class=raw,
    )
    kind = fb.add_mutually_exclusive_group(required=True)
    kind.add_argument("--problem", metavar="TEXT", help="Describe something that is wrong")
    kind.add_argument("--idea", metavar="TEXT", help="Describe something you would like Cmpnd to do")
    fb.add_argument("--json", action="store_true", help="Emit the stored submission as JSON")
    fb.set_defaults(func=_handler("feedback"))
