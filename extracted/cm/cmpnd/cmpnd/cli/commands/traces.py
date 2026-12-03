"""Traces commands."""

from __future__ import annotations

import json
import sys
import time
from argparse import ArgumentParser, ArgumentTypeError, _SubParsersAction
from typing import Any

from cmpnd_ingest.bodies import metadata_fact_json
from cmpnd_ingest.trace_facts import LabelsChange, MetadataFact

from ... import _timespec, _traces
from ... import labels as trace_labels
from .. import api_client, deprecation, label_args, pagination, trace_render
from . import programs

_HEX_DIGITS = frozenset("0123456789abcdef")


def resolve_trace_id(client: api_client.ApiClient, text: str) -> str:
    """The trace id ``text`` names: a whole id as given, or the one trace a prefix matches.

    Serve resolves a prefix of 1 to 31 hex digits (dashes ignored) over the org's traces,
    as only it can: an org holds far more traces than a client could list. A prefix
    several traces share, or none does, stops the command with the matches it found.
    Serve checks a bounded number of candidates, so ``has_more`` can also mean it
    stopped before it could tell. A match list that ``has_more`` follows is therefore
    a lower bound, and an empty one says nothing about the prefix but its length.
    Anything else goes to the route as typed, so serve answers it as it answers any id.
    """
    digits = text.replace("-", "").lower()
    if not digits or len(digits) >= 32 or not set(digits) <= _HEX_DIGITS:
        return text
    answer = client.get("/api/v1/trace-ids", params={"prefix": text, "limit": "5"})
    matches = [str(m) for m in (answer.get("trace_ids") or [])] if isinstance(answer, dict) else []
    more = bool(isinstance(answer, dict) and answer.get("has_more"))
    if len(matches) == 1 and not more:
        return matches[0]
    if not matches and more:
        raise api_client.CliError(f"{text!r} is too short to resolve to one trace; give more of the id")
    if not matches:
        raise api_client.CliError(f"no trace id in this organization starts with {text!r}")
    count = f"at least {len(matches)}" if more else str(len(matches))
    noun = "trace" if len(matches) == 1 else "traces"
    listed = "\n  ".join(matches)
    raise api_client.CliError(f"{text!r} matches {count} {noun}; give more of the id:\n  {listed}")


def _removal(value: str) -> str:
    """Parse one ``--remove KEY``: a key that cannot name a label is refused with its rule."""
    problem = trace_labels.key_problem(value)
    if problem is not None:
        raise ArgumentTypeError(problem)
    return value


def label_filter(
    pairs: list[tuple[str, str]],
    *,
    module: str | None = None,
    projects: list[str] | None = None,
) -> dict[str, str | list[str]]:
    """Fold repeated ``--label`` pairs, ``--module`` and ``--tag`` into the search body's ``labels``.

    A key given once posts its value, and a key given again posts its values as a
    list, any of which matches. ``--module`` is the label ``dspy.module_class`` and
    ``--tag`` the label ``project``. The SDK's ``label_filter`` then holds the filter
    to the caps serve's search refuses past, and a filter past one, or a key named
    both by ``--label`` and by its own flag, exits with its reason.
    """
    try:
        return _traces.label_filter(label_args.fold(pairs), module=module, projects=projects)
    except ValueError as e:
        raise SystemExit(f"--label: {e}") from None


# The wait after which a label search with no program filter gets a hint.
LABEL_SLOW_HINT_SECONDS = 5.0

# The search-body keys that name a program, whichever spelling the flag took.
_PROGRAM_FILTER_KEYS = ("program_name", "program_id")

# The clock the hint measures with, a seam for tests.
_monotonic = time.monotonic


def _add_list_args(p: ArgumentParser) -> None:
    p.add_argument("--status", help="Filter by status (ok, error, incomplete, in_progress)")
    p.add_argument(
        "-q",
        "--query",
        dest="q",
        help="Search the indexed text of one program's traces and their spans — prompts, "
        "completions, tool calls and errors. Needs --program. Matches whole words; several "
        "words must all appear. Spans are indexed as they are stored, so this reaches "
        "everything recorded since the index existed, and not older spans until they are "
        "backfilled",
    )
    p.add_argument("--model", dest="model", help="Filter by model name (exact, e.g. openai/gpt-4o)")
    p.add_argument(
        "--program",
        dest="program_name",
        metavar="NAME-OR-ID",
        type=programs.program_slot,
        help="Filter by program: its name, the one given with cmpnd.Program or `cmpnd programs create`, or its p_ id",
    )
    p.add_argument(
        "--module",
        dest="module_class",
        metavar="CLASS",
        help="Filter by the root module's class (exact, e.g. ReAct): the label dspy.module_class=CLASS",
    )
    p.add_argument("--deployment", dest="deployment_id", help="Filter by deployment id (d_...)")
    p.add_argument(
        "--tag",
        dest="tags",
        action="append",
        help="Filter by project (the sidebar 'Tags' filter): the label project=TAG; repeat for any-of",
    )
    p.add_argument(
        "--label",
        dest="labels",
        action="append",
        type=label_args.pair,
        metavar="KEY=VALUE",
        help="Filter by a trace label, such as env=prod or an id your program set. Repeat a key "
        "for any of its values, and name several keys for all of them. No index serves a "
        "label: without --program a label filter reads every trace in the time range, so it "
        "gets slower as the range grows. Narrow it with --program or --since",
    )
    p.add_argument(
        "--since",
        dest="start_time_from",
        help="Earliest start time: ISO 8601, a date (YYYY-MM-DD), or a duration back from now "
        "(30d, 2w, 12h, 90m). Without it the server applies its own default window",
    )
    p.add_argument(
        "--until",
        dest="start_time_to",
        help="Latest start time: ISO 8601, a date (YYYY-MM-DD), or a duration back from now "
        "(30d, 2w, 12h, 90m). Requires --since (or --all): the server refuses an upper bound on its own",
    )
    # Deprecated spellings of --since / --until, kept working so existing
    # scripts don't break. DeprecatedFlag warns naming the replacement.
    p.add_argument(
        "--from",
        dest="start_time_from",
        action=deprecation.DeprecatedFlag,
        replacement="--since",
        help="deprecated; use --since",
    )
    p.add_argument(
        "--to",
        dest="start_time_to",
        action=deprecation.DeprecatedFlag,
        replacement="--until",
        help="deprecated; use --until",
    )
    p.add_argument(
        "--all",
        dest="max_window",
        action="store_true",
        help="Widen the search to the longest window this route offers, instead of the "
        "default one. It is a wider window, not an unbounded one — the response's "
        "start_time_from says which window you got. Cannot be combined with --since/--until; "
        "for anything older, name the range with --since",
    )
    pagination.add_args(p, with_page_aliases=True, default_limit=50)


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("traces", help="Browse traces")
    sub = parser.add_subparsers(dest="action")

    lst = sub.add_parser("list", help="List traces, newest first")
    _add_list_args(lst)
    lst.set_defaults(func=handle_list)

    deprecation.alias(sub, "search", "list", func=handle_list, configure=_add_list_args)

    show = sub.add_parser("show", help="Show a trace (raw JSON by default; --tree / --timeline for human views)")
    show.add_argument("id", help="Trace ID: the whole UUID, or a prefix only one trace has")
    view = show.add_mutually_exclusive_group()
    view.add_argument("--tree", action="store_true", help="Colorized span tree (Tree view)")
    view.add_argument("--timeline", action="store_true", help="Gantt-style timeline (mirrors the web Timeline view)")
    view.add_argument(
        "--notebook", action="store_true", help="Emit the RLM trace's Jupyter .ipynb to stdout (errors if not RLM)"
    )
    # Outside the view group on purpose: it modifies a view rather than being
    # one. No effect on the default JSON, which always carries created_at.
    show.add_argument(
        "--arrivals",
        action="store_true",
        help="In --tree/--timeline, show when the server stored each record and how far that is "
        "from the start time it claims — how you tell a late flush, a skewed clock or a replay "
        "from work that really ran then. The default JSON always carries it as created_at",
    )
    show.set_defaults(func=handle_show)

    update = sub.add_parser(
        "update",
        help="Set or remove labels on a finished trace — stamp an id you only learned afterwards",
    )
    update.add_argument("id", help="Trace ID: the whole UUID, or a prefix only one trace has")
    update.add_argument(
        "--label",
        dest="labels",
        action="append",
        type=label_args.pair,
        metavar="KEY=VALUE",
        help="A label to set; repeat for several. Repeat a key to set it to the list of its values "
        "(--label teams=search --label teams=support). A key you name replaces its whole value; "
        "keys you do not name are left alone",
    )
    update.add_argument(
        "--remove",
        dest="removals",
        action="append",
        type=_removal,
        metavar="KEY",
        help="A label key to remove; repeat for several",
    )
    update.set_defaults(func=handle_update)

    delete = sub.add_parser("delete", help="Permanently delete a trace and its spans")
    delete.add_argument("id", help="Trace ID: the whole UUID, or a prefix only one trace has")
    delete.set_defaults(func=handle_delete)

    follow = sub.add_parser("follow", help="Tail a trace's spans live as they land, until it finishes")
    follow.add_argument("id", help="Trace ID: the whole UUID, or a prefix only one trace has")
    # JSON-first, like the rest of `traces`: the default is NDJSON (one compact
    # span per line, flushed as it lands); --tree opts into the human view.
    follow.add_argument("--tree", action="store_true", help="Human view: one span line as it lands, then the full tree")
    follow.add_argument("--interval", type=float, default=1.0, help="Poll interval in seconds (default 1.0)")
    follow.add_argument(
        "--timeout",
        type=float,
        default=0.0,
        help="Stop after N seconds if the trace hasn't finished. Default 0 = follow until it finishes (or Ctrl-C)",
    )
    follow.set_defaults(func=handle_follow)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    max_window = bool(getattr(args, "max_window", False))
    if max_window and (getattr(args, "start_time_from", None) or getattr(args, "start_time_to", None)):
        raise api_client.CliError("--all searches all history; drop --since/--until, or drop --all")
    # An upper bound needs a lower one. The route refuses the pair (only a lower
    # bound lets it read a bounded slice of history), so say so here in the
    # flags the user typed rather than relaying a message about JSON fields.
    if getattr(args, "start_time_to", None) and not getattr(args, "start_time_from", None):
        raise api_client.CliError(
            "--until needs a lower bound too: add --since (e.g. --since 30d), or --all for everything"
        )
    # The server runs a search only inside one program, so say so in the flags
    # the user typed before anything is sent.
    if getattr(args, "q", None) and getattr(args, "program_name", None) is None:
        raise api_client.CliError(
            "-q searches inside one program: add --program NAME-OR-ID, or drop -q and filter "
            "with --status, --model, --label, --deployment or --since"
        )

    # This route paginates by page/page_size; the shared helper maps the
    # user-facing --limit/--offset (and the deprecated --page/--per-page) onto
    # that pair. --limit N is "the most recent N": offset 0 → page 1, page_size N.
    body: dict[str, Any] = pagination.wire(args, "page_size")
    if max_window:
        body["max_window"] = True
    for attr, key in [
        ("status", "status"),
        ("q", "q"),
        ("model", "model"),
        ("deployment_id", "deployment_id"),
        ("start_time_from", "start_time_from"),
        ("start_time_to", "start_time_to"),
    ]:
        val = getattr(args, attr, None)
        if val is not None:
            body[key] = val
    # `--program` takes a program name or a p_ id; each has its own body key.
    if (program := getattr(args, "program_name", None)) is not None:
        body.update(_traces.program_filter(program))
    # argparse collected the --label pairs as (key, value) tuples so a value
    # containing `=` survives; fold them, --module and --tag here. An empty
    # filter filters nothing, so it stays off the wire.
    if filters := label_filter(
        getattr(args, "labels", None) or [],
        module=getattr(args, "module_class", None),
        projects=getattr(args, "tags", None),
    ):
        body["labels"] = filters
    # The lower bound resolves to the start of a bare date, the upper bound to
    # the end of it, so `--until 2026-07-15` includes all of the 15th.
    if "start_time_from" in body:
        body["start_time_from"] = _timespec.resolve_search_time(str(body["start_time_from"]))
    if "start_time_to" in body:
        body["start_time_to"] = _timespec.resolve_search_time(str(body["start_time_to"]), end_of_day=True)
    started = _monotonic()

    def say_we_wait(attempt: int, seconds: float) -> None:
        # One line for the whole wait, on stderr so stdout stays the response.
        if attempt == 0:
            print(
                f"note: the server is busy with other label searches; retrying in {seconds:g}s "
                f"(up to {_traces.BUSY_SEARCH_ATTEMPTS - 1} more tries).",
                file=sys.stderr,
            )

    # `search` waits out serve's busy answer.
    resp = _traces.search(client, body, on_wait=say_we_wait)
    # No index serves a label, so a label search with no program filter reads
    # every trace in the range. Say what narrows it once the wait is long enough
    # to notice, on stderr so stdout stays the response.
    if (
        "labels" in body
        and not any(key in body for key in _PROGRAM_FILTER_KEYS)
        and _monotonic() - started > LABEL_SLOW_HINT_SECONDS
    ):
        print(
            "note: a label filter (--label, --module, --tag) reads every trace in the time range "
            "when no program is given. "
            "Consider filtering by program (--program) or a shorter range (--since) "
            "for faster results.",
            file=sys.stderr,
        )

    # A window the caller did not ask for has to be visible: read as an org
    # figure, a windowed total is simply wrong, and nothing in the numbers says
    # so. The bound comes from the response, so this reports the window actually
    # applied rather than restating a default this side only assumes.
    if resp.get("default_window_applied") and (lower := resp.get("start_time_from")):
        print(
            f"note: no time filter given, so results cover traces since {lower} only "
            f"(total and total_cost are for that window). Widen with --since 30d, or --all for everything.",
            file=sys.stderr,
        )

    # The server names the body keys it did not understand. Left unreported they
    # look exactly like a filter that worked: a plausible result set that
    # answered a different question.
    if ignored := resp.get("ignored_fields"):
        print(
            f"warning: this server ignored request fields {', '.join(ignored)} — "
            "those filters had no effect. Check the CLI and server versions match.",
            file=sys.stderr,
        )

    # A content search that matches nothing has two causes a caller cannot tell
    # apart from an empty list: nothing matched, or the spans that would have
    # matched were never indexed. Spans are indexed as they are stored, so this
    # only reaches data recorded before the index existed — which is exactly the
    # data someone searching their history is most likely to be looking for.
    if getattr(args, "q", None) and not resp.get("traces"):
        print(
            "note: no trace matched. Search covers the text indexed on each span as it "
            "was stored, so spans recorded before the index existed stay unmatched until "
            "they are backfilled. Other filters (--program, --model, --since) do not "
            "depend on it.",
            file=sys.stderr,
        )

    # Servers that predate the deployment_id filter silently drop the
    # unknown key and return whole-org traces. If the user asked for a
    # deployment filter and we got back traces with no deployment_id
    # field, warn — otherwise the count looks legitimate but isn't.
    if getattr(args, "deployment_id", None) and resp.get("traces"):
        first = resp["traces"][0]
        if first.get("deployment_id") in (None, ""):
            print(
                "warning: server does not support the deployment_id filter; results are unfiltered",
                file=sys.stderr,
            )

    return resp


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    if getattr(args, "notebook", False):
        # Reconstructed .ipynb straight to stdout (the framework pretty-prints
        # the returned dict as JSON — a valid notebook file). A non-RLM or
        # missing trace 404s, which ApiClient raises → non-zero exit; a valid
        # RLM trace returns the notebook → exit 0.
        return client.get(f"/api/v1/traces/{resolve_trace_id(client, args.id)}/notebook.ipynb")
    resp = client.get(f"/api/v1/traces/{resolve_trace_id(client, args.id)}")
    trace = resp.get("trace") or {}
    spans = resp.get("spans") or []
    # --arrivals never reaches the wire: the route returns created_at on the
    # trace and on every span whether or not it is asked to, so the flag only
    # decides whether the human views spend a column on it.
    arrivals = bool(getattr(args, "arrivals", False))
    if getattr(args, "tree", False):
        # Color for readability, but only on a TTY (a pipe/file/CI gets plain).
        print(trace_render.render_tree(trace, spans, color=trace_render.use_color(sys.stdout), arrivals=arrivals))
        return None
    if getattr(args, "timeline", False):
        print(trace_render.render_timeline(trace, spans, color=trace_render.use_color(sys.stdout), arrivals=arrivals))
        return None
    # Default: raw trace+spans JSON — the CLI framework pretty-prints the dict,
    # matching `traces list` (JSON-first). Human views are opt-in above.
    return resp


def handle_update(client: api_client.ApiClient, args: Any) -> Any:
    """Set or remove labels on a trace that has already finished.

    A merge rather than a replace, which is what makes it usable for the case
    it exists for: stamping a correlation id that only became known after the
    run, without disturbing whatever the program recorded at the time. The
    labels are user labels, so a reserved key or one past a cap is refused here,
    with the rule it breaks. Serve names under ``dropped_labels`` every key a
    section cap dropped from the request, which is repeated on stderr; the trace
    then shows ``cmpnd.labels.dropped``. Serve appends the change without reading
    the trace, so it cannot say which keys a trace that is already full will
    leave out; the trace shows ``cmpnd.labels.dropped`` for those too.
    """
    pairs = getattr(args, "labels", None) or []
    removals = getattr(args, "removals", None) or []
    if not pairs and not removals:
        raise SystemExit("traces update: name a label to set with --label KEY=VALUE or one to remove with --remove KEY")
    try:
        labels = trace_labels.validate(label_args.fold(pairs), argument="--label")
        remove = sorted({trace_labels.check_key(key, argument="--remove") for key in removals})
    except ValueError as e:
        raise SystemExit(str(e)) from None
    if both := sorted(labels.keys() & set(remove)):
        raise SystemExit(f"traces update: {', '.join(map(repr, both))} is both set and removed; name each key once")
    if len(labels) + len(remove) > trace_labels.MAX_KEYS:
        raise SystemExit(
            f"traces update: one update sets and removes at most {trace_labels.MAX_KEYS} keys, "
            f"not {len(labels) + len(remove)}; split it into several"
        )
    fact = MetadataFact(LabelsChange(set_items=tuple(sorted(labels.items())), remove=tuple(remove)))
    answer = client.patch(f"/api/v1/traces/{resolve_trace_id(client, args.id)}/labels", json=metadata_fact_json(fact))
    if isinstance(answer, dict) and (dropped := answer.get("dropped_labels")):
        print(
            f"warning: serve dropped {len(dropped)} label(s) it cannot store: {', '.join(map(str, dropped))}.",
            file=sys.stderr,
        )
    return answer


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    """Delete a trace and its spans.

    The route answers 204, so the confirmation is synthesized here — the same
    shape every other write on this surface returns, which is what lets a
    caller check one field rather than one field per command.
    """
    trace_id = resolve_trace_id(client, args.id)
    client.delete(f"/api/v1/traces/{trace_id}")
    return {"deleted": trace_id}


def handle_follow(client: api_client.ApiClient, args: Any) -> Any:
    """Tail a trace's spans as they land, exiting when it reaches a terminal
    status. Polls GET /api/v1/traces/{id}, emits only spans not seen before
    (ordered by start time), and owns its output — NDJSON by default (one
    compact span per line, flushed), or a human span-line stream + closing tree
    under --tree. `tail -f` semantics: no timeout unless --timeout asks for one,
    and Ctrl-C is a clean stop."""
    trace_id = resolve_trace_id(client, args.id)
    interval = max(0.0, getattr(args, "interval", 1.0))
    timeout = getattr(args, "timeout", 0.0) or 0.0
    as_human = getattr(args, "tree", False)
    color = trace_render.use_color(sys.stdout) if as_human else False

    seen: set[str] = set()
    started = time.monotonic()
    trace: dict[str, Any] = {}
    spans: list[dict[str, Any]] = []
    settled = False
    try:
        while True:
            resp = client.get(f"/api/v1/traces/{trace_id}")
            trace = resp.get("trace") or {}
            spans = resp.get("spans") or []
            # Emit spans not seen yet, in arrival (start-time) order.
            for s in sorted(spans, key=lambda x: (str(x.get("start_time") or ""), str(x.get("span_id") or ""))):
                sid = str(s.get("span_id") or "")
                if not sid or sid in seen:
                    continue
                seen.add(sid)
                if as_human:
                    print(trace_render.span_line(s, color=color), flush=True)
                else:
                    print(json.dumps(s, separators=(",", ":")), flush=True)
            status = str(trace.get("status") or "")
            if status and status != "in_progress":
                settled = True  # terminal: ok / error / incomplete
                break
            if timeout > 0 and (time.monotonic() - started) >= timeout:
                raise api_client.CliError(f"traces follow: {trace_id} still in progress after {timeout:g}s")
            time.sleep(interval)
    except KeyboardInterrupt:
        # tail -f semantics: Ctrl-C is a normal stop, not an error.
        return None
    # Human view closes with the full tree once the trace settles.
    if as_human and settled:
        print(trace_render.render_tree(trace, spans, color=color))
    return None
