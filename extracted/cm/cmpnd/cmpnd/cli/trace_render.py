"""Render a trace's span forest as a tree or an ASCII timeline.

Consumed by ``cmpnd traces show <id>``. The raw
``GET /api/v1/traces/{id}`` document — ``{"schema_version": 3, "trace": {...},
"spans": [...]}`` with flat, raw-column-named spans, every page merged by
``cmpnd._traces.read_document`` — is turned into something readable when the
caller opts into ``--tree`` / ``--timeline`` (``show`` is JSON by default, like
``traces list``).

The span-type labels and duration strings mirror serve's trace views verbatim
— ``spanLabel`` and ``DurationClock`` in
``serve/internal/web/views/traces.templ`` /
``serve/internal/platform/displayfmt`` — so the CLI and the web UI print the
same words for the same span. Structure is carried by indentation +
box-drawing glyphs (UTF-8 output is assumed).

Color: the **tree** view tints for readability, gated on a TTY without
``NO_COLOR`` (the CLI convention shared with ``cli/commands/top.py``) so a
pipe/file/CI gets clean plain text. The timeline is always plain — its bars
already carry the signal.
"""

from __future__ import annotations

import datetime
import os
import re
import sys
from typing import Any, TextIO

from .. import labels as trace_labels

# --- color (tree only; TTY + no NO_COLOR) --------------------------------

_ANSI = {
    "reset": "\x1b[0m",
    "bold": "\x1b[1m",
    "dim": "\x1b[2m",
    "red": "\x1b[31m",
    "green": "\x1b[32m",
    "yellow": "\x1b[33m",
    "grey": "\x1b[90m",
}


def use_color(stream: TextIO | None = None) -> bool:
    """Color only when writing to a TTY and NO_COLOR is unset
    (https://no-color.org) — same gate as cli/commands/top.py."""
    stream = stream or sys.stdout
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty()) and os.environ.get("NO_COLOR") is None


def _paint(text: str, color: str, enabled: bool) -> str:
    if not enabled or not color:
        return text
    return f"{_ANSI[color]}{text}{_ANSI['reset']}"


def _status_color(status: Any) -> str:
    s = str(status or "").lower()
    if s == "error":
        return "red"
    if s in ("incomplete", "in_progress"):
        return "yellow"
    return "green"


# --- serve string parity -------------------------------------------------

# Span-type → display label, verbatim from serve's spanLabel
# (serve/internal/web/views/traces.templ). An unmapped type (e.g. "rlm")
# falls through to itself, matching serve.
_SPAN_LABELS = {
    "predict": "Predict",
    "lm_call": "LM Call",
    "adapter_format": "Format",
    "adapter_parse": "Parse",
    "module": "Module",
    "retrieve": "Retrieve",
    "tool": "Tool",
    "interpreter_execute": "Interpreter",
    "chain_of_thought": "Chain of Thought",
    "react": "ReAct",
    "program_of_thought": "Program of Thought",
    "subcall": "Subcall",
}


def span_label(span_type: Any) -> str:
    st = str(span_type or "")
    return _SPAN_LABELS.get(st, st)


def duration_clock(ns: Any) -> str:
    """Nanoseconds → serve's DurationClock string: ``3.0s`` / ``0.0s`` /
    ``1:05.8s`` / ``1:02:03.4s``. Ported byte-for-byte from
    serve/internal/platform/displayfmt/displayfmt.go so the CLI matches the
    web timeline exactly (including ``0.0s`` for a zero-duration span)."""
    try:
        n = int(ns)
    except (TypeError, ValueError):
        n = 0
    if n < 0:
        n = 0
    ns_per_tenth = 100_000_000  # 100ms
    total_tenths = (n + ns_per_tenth // 2) // ns_per_tenth
    tenth = total_tenths % 10
    total_sec = total_tenths // 10
    sec = total_sec % 60
    total_min = total_sec // 60
    minute = total_min % 60
    hr = total_min // 60
    if hr > 0:
        return f"{hr}:{minute:02d}:{sec:02d}.{tenth}s"
    if minute > 0:
        return f"{minute}:{sec:02d}.{tenth}s"
    return f"{sec}.{tenth}s"


# --- span forest ---------------------------------------------------------


class Node:
    """A span plus its ordered children in the reconstructed forest."""

    __slots__ = ("span", "children")

    def __init__(self, span: dict[str, Any]) -> None:
        self.span = span
        self.children: list[Node] = []


def build_forest(spans: list[dict[str, Any]]) -> list[Node]:
    """Group flat spans into a parent→child forest, children ordered by
    start_time (span_id as a stable tiebreak).

    A span whose parent_span_id is null/missing, or points at a span not in
    this set (an orphan — e.g. a mid-run RLM trace whose parent lands last),
    is treated as a root, so no span is ever dropped. A parent cycle can't
    wedge the walk: each span is attached at most once.
    """
    nodes: dict[str, Node] = {}
    for s in spans:
        sid = str(s.get("span_id") or "")
        if sid:
            nodes[sid] = Node(s)

    def _would_cycle(node: Node, parent: Node) -> bool:
        # Attaching node under parent would close a cycle if node is already an
        # ancestor of parent (walking parent's parent_span_id chain), or that
        # chain itself already loops. Keep node a root in either case so the
        # children graph stays acyclic — otherwise a mutual/reachable cycle
        # yields an empty tree or unbounded _sort/walk recursion (Greptile P1).
        seen: set[str] = set()
        cur: Node | None = parent
        while cur is not None:
            if cur is node:
                return True
            csid = str(cur.span.get("span_id") or "")
            if csid in seen:
                return True
            seen.add(csid)
            pid = cur.span.get("parent_span_id")
            cur = nodes.get(str(pid)) if pid else None
        return False

    roots: list[Node] = []
    for s in spans:
        sid = str(s.get("span_id") or "")
        node = nodes.get(sid)
        if node is None:
            continue
        parent_id = s.get("parent_span_id")
        parent = nodes.get(str(parent_id)) if parent_id else None
        if parent is not None and parent is not node and not _would_cycle(node, parent):
            parent.children.append(node)
        else:
            roots.append(node)

    def _sort_key(n: Node) -> tuple[str, str]:
        return (str(n.span.get("start_time") or ""), str(n.span.get("span_id") or ""))

    def _sort(node_list: list[Node]) -> None:
        node_list.sort(key=_sort_key)
        for n in node_list:
            _sort(n.children)

    _sort(roots)
    return roots


# --- helpers -------------------------------------------------------------

_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(\.\d+)?(Z|[+-]\d{2}:?\d{2})?$")


def _parse_ts(value: Any) -> datetime.datetime | None:
    """Parse an RFC3339 timestamp tolerantly. Server emits nanosecond (9-digit)
    fractions, so truncate the fraction to microseconds, the precision datetime
    holds, and normalize a trailing Z. Returns None on anything unparsable
    — the caller degrades (offset 0) rather than crashing."""
    if not isinstance(value, str):
        return None
    m = _TS_RE.match(value.strip())
    if not m:
        return None
    base, frac, tz = m.group(1), m.group(2), m.group(3)
    micros = ""
    if frac:
        micros = "." + frac[1:7].ljust(6, "0")
    if tz in (None, "Z"):
        tz = "+00:00"
    elif len(tz) == 5:  # +0000 → +00:00
        tz = tz[:3] + ":" + tz[3:]
    try:
        return datetime.datetime.fromisoformat(f"{base}{micros}{tz}")
    except ValueError:
        return None


def arrival_lag(record: Any) -> str | None:
    """The signed gap between when the server stored a trace or span and when
    the client says the work started: ``+3.5s`` for a record that landed late,
    ``-2.0s`` for one that landed before the start time it carries.

    ``start_time`` is the client's claim about when the work ran; ``created_at``
    is when the record was actually written. They agree on a healthy live
    export and diverge on a buffered exporter flushing after the fact, a
    backfill, a replayed batch, or a client clock that disagrees with the
    server's — none of which is visible from ``start_time`` alone.

    Returns None when either timestamp is missing or unreadable, which is what a
    server predating the field answers. A zero would read as "landed instantly"
    and would be a claim we cannot make.
    """
    if not isinstance(record, dict):
        return None
    arrived = _parse_ts(record.get("created_at"))
    started = _parse_ts(record.get("start_time"))
    if arrived is None or started is None:
        return None
    delta = (arrived - started).total_seconds()
    return ("-" if delta < 0 else "+") + _lag_magnitude(abs(delta))


def _lag_magnitude(seconds: float) -> str:
    """A lag at the scale it happens to be: ``3.5s``, ``2m30s``, ``1h30m``.

    Deliberately not :func:`duration_clock`. That one is a byte-for-byte port of
    serve's DurationClock so a span's duration reads identically in the CLI and
    the web timeline — a reason that does not reach this, which has no web
    counterpart to match. Its clock form also turns a signed value into
    something that scans as a malformed timestamp (``+1:30:00.0s``), and the
    only thing a reader wants from a lag is its order of magnitude: sub-second
    is a healthy live export, seconds are ordinary buffering, and anything
    beyond that is a backfill or a clock that disagrees.
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    if seconds < 3600:
        return f"{int(seconds // 60)}m{int(seconds % 60):02d}s"
    return f"{int(seconds // 3600)}h{int(seconds % 3600 // 60):02d}m"


def _int(v: Any) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def program_and_module(trace: dict[str, Any]) -> tuple[str | None, str | None]:
    """The program's name and the root module's class a trace record carries.

    ``program_name`` is the program's own name, empty when it has none, and the
    class is the trace's ``dspy.module_class`` label.
    """
    labels = trace.get("labels")
    module = labels.get(trace_labels.MODULE_CLASS) if isinstance(labels, dict) else None
    return trace.get("program_name") or None, module if isinstance(module, str) and module else None


def trace_label(trace: dict[str, Any]) -> str:
    """One label for a trace: the program's name, else its id, else its class, else its signature.

    The id shows only for a program with no name: a name already identifies it.
    """
    name, module = program_and_module(trace)
    return name or trace.get("program_id") or module or trace.get("signature_name") or "trace"


def _header(trace: dict[str, Any], span_total: int, color: bool, arrivals: bool = False) -> str:
    _, module = program_and_module(trace)
    label = trace_label(trace)
    program = _paint(label, "bold", color)
    if module and label != module:
        # The label names the program; the class beside it says what ran.
        program += "  " + _paint(module, "dim", color)
    tid = str(trace.get("trace_id") or "")
    status = trace.get("status")
    meta = [
        _paint(str(status or "—"), _status_color(status), color),
        duration_clock(trace.get("duration_ns")),
        f"{span_total} spans",
    ]
    if trace.get("lifecycle") == "open":
        first = _parse_ts(trace.get("canonical_arrived_at"))
        span = _parse_ts(trace.get("last_span_arrived_at"))
        if first is not None:
            activity = max(first, span) if span is not None else first
            stale = activity < datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=15)
            meta.append("Stale" if stale else "In progress")
        else:
            meta.append("Open")
    elif trace.get("lifecycle") == "closed":
        meta.append("Finished")
    if _int(trace.get("total_tokens")) > 0:
        meta.append(f"{_int(trace.get('total_tokens'))} tokens")
    line1 = (program + "  " + _paint(tid, "grey", color)).rstrip()
    out = line1 + "\n" + " · ".join(meta)
    if arrivals:
        # Absolute landing time on the header (the one place there is room for
        # it), signed lag beside it; the span rows carry lag only.
        landed = trace.get("created_at")
        if landed:
            text = f"arrived {landed}"
            lag = arrival_lag(trace)
            if lag:
                text += f" · {lag}"
            out += "\n" + _paint(text, "dim", color)
    return out


def span_line(span: dict[str, Any], *, color: bool, arrivals: bool = False) -> str:
    """One span rendered as a single line: '<type label>  <name> · <duration> ·
    <tokens> · <model>', mirroring serve's span-badge + span-name, then the same
    duration string. Used both as a tree node body and as `traces follow`'s
    per-span line."""
    # Two visually distinct segments: the span-type label carries the status
    # hue (green/red/yellow), the span name is bold default-foreground. Bold on
    # the terminal's own fg reads on any background; the two never share a color.
    label = span_label(span.get("span_type"))
    name = str(span.get("name") or "")
    label_c = _paint(label, _status_color(span.get("status")), color)
    if label and name and name != label:
        head = label_c + "  " + _paint(name, "bold", color)
    elif label:
        head = label_c
    elif name:
        head = _paint(name, "bold", color)
    else:
        head = "span"

    meta = [duration_clock(span.get("duration_ns"))]
    if _int(span.get("total_tokens")) > 0:
        meta.append(f"{_int(span.get('total_tokens'))} tokens")
    model = span.get("model_name")
    if model:
        meta.append(str(model))
    if arrivals:
        lag = arrival_lag(span)
        if lag:
            meta.append(f"arrived {lag}")
    line = head + "  " + _paint("· " + " · ".join(meta), "dim", color)
    err = span.get("error_message")
    if err:
        line += "  " + _paint(f"! {err}", "red", color)
    return line


# --- tree ----------------------------------------------------------------


def render_tree(trace: dict[str, Any], spans: list[dict[str, Any]], *, color: bool, arrivals: bool = False) -> str:
    """Header + an indented span tree; box-drawing glyphs carry the structure,
    color (when enabled) tints for readability only. ``arrivals`` adds when each
    record was stored, beside when its work ran (see ``arrival_lag``)."""
    roots = build_forest(spans)
    lines = [_header(trace, len(spans), color, arrivals)]
    if not spans:
        lines.append("(no spans yet)")
        return "\n".join(lines)

    def walk(node: Node, prefix: str, is_last: bool, is_root: bool) -> None:
        connector = "" if is_root else ("└─ " if is_last else "├─ ")
        child_prefix = "" if is_root else prefix + ("   " if is_last else "│  ")
        lines.append(prefix + _paint(connector, "grey", color) + span_line(node.span, color=color, arrivals=arrivals))
        for i, child in enumerate(node.children):
            walk(child, child_prefix, i == len(node.children) - 1, False)

    for i, root in enumerate(roots):
        walk(root, "", i == len(roots) - 1, True)
    return "\n".join(lines)


# --- timeline (always plain) ---------------------------------------------

_BAR_WIDTH = 40


def render_timeline(trace: dict[str, Any], spans: list[dict[str, Any]], *, color: bool, arrivals: bool = False) -> str:
    """A gantt-style timeline mirroring serve's Timeline view: each span a row
    with a right-aligned type label, a bar offset + scaled to the trace window,
    and the DurationClock duration right-aligned in its own column (like the UI).
    Uses the tree's color choices for the label (status hue) and duration
    (dimmed); the bars stay the terminal's default foreground (neutral — reads
    black on a light theme, white on a dark one — status-green on every bar
    looked bad). Spans are flattened and ordered by start time so the time axis
    reads top-to-bottom."""
    lines = [_header(trace, len(spans), color, arrivals)]
    if not spans:
        lines.append("(no spans yet)")
        return "\n".join(lines)

    parsed = [(_parse_ts(s.get("start_time")), s) for s in spans]
    parsed_ok = [(t, s) for t, s in parsed if t is not None]
    # Timestamped spans first (in time order), then any with a missing/malformed
    # start_time appended at offset 0 — degrade, never drop a span (Greptile P1).
    ordered = [s for _, s in sorted(parsed_ok, key=lambda p: p[0])]
    ordered.extend(s for t, s in parsed if t is None)
    t0 = min((t for t, _ in parsed_ok), default=None)

    def _end_offset_s(span: dict[str, Any]) -> float:
        start = _parse_ts(span.get("start_time"))
        if start is None or t0 is None:
            return _int(span.get("duration_ns")) / 1e9
        return (start - t0).total_seconds() + _int(span.get("duration_ns")) / 1e9

    window = max((_end_offset_s(s) for s in spans), default=0.0)
    if window <= 0:
        window = 1.0  # avoid divide-by-zero; every bar renders at column 0

    label_w = min(18, max((len(span_label(s.get("span_type"))) for s in ordered), default=0))
    # Right-align the duration column (UI parity): pad every value to the widest.
    durs = {id(s): duration_clock(s.get("duration_ns")) for s in ordered}
    dur_w = max((len(v) for v in durs.values()), default=0)
    # One more right-aligned column, on the same rule as the duration one. A
    # span whose arrival we can't compute gets blanks, so the rows stay in
    # step rather than one shifting left.
    lags = {id(s): (arrival_lag(s) or "") for s in ordered} if arrivals else {}
    lag_w = max((len(v) for v in lags.values()), default=0)

    for s in ordered:
        start = _parse_ts(s.get("start_time"))
        dur_s = _int(s.get("duration_ns")) / 1e9
        offset_s = (start - t0).total_seconds() if (start is not None and t0 is not None) else 0.0
        start_col = min(int((offset_s / window) * _BAR_WIDTH), _BAR_WIDTH - 1)
        bar_len = min(max(1, int((dur_s / window) * _BAR_WIDTH)), _BAR_WIDTH - start_col)
        hue = _status_color(s.get("status"))
        # rjust/ljust on the plain text FIRST, then paint — escape codes must
        # not count toward column width. The bar is left unpainted (neutral fg).
        label = _paint(span_label(s.get("span_type"))[:label_w].rjust(label_w), hue, color)
        track = (" " * start_col + "█" * bar_len).ljust(_BAR_WIDTH)
        dur = _paint(durs[id(s)].rjust(dur_w), "dim", color)
        row = f"{label}   │ {track} │   {dur}"
        if lag_w:
            row += "   " + _paint(lags[id(s)].rjust(lag_w), "dim", color)
        lines.append(row)
    return "\n".join(lines)
