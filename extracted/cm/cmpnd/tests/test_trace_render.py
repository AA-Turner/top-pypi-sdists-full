"""Tests for the CLI trace tree/timeline renderer (CMP-260) + follow (CMP-258)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from cmpnd.cli import trace_render


def _span(span_id, parent=None, name=None, start="2026-07-22T14:30:00.000000Z", **kw):
    s = {
        "span_id": span_id,
        "parent_span_id": parent,
        "name": name or span_id,
        "span_type": kw.pop("span_type", "predict"),
        "start_time": start,
        "duration_ns": kw.pop("duration_ns", 1_000_000),
        "status": kw.pop("status", "ok"),
    }
    s.update(kw)
    return s


# --- span_label + duration_clock: verbatim parity with serve --------------


def test_span_label_matches_serve_mapping():
    assert trace_render.span_label("lm_call") == "LM Call"
    assert trace_render.span_label("predict") == "Predict"
    assert trace_render.span_label("adapter_format") == "Format"
    assert trace_render.span_label("adapter_parse") == "Parse"
    assert trace_render.span_label("tool") == "Tool"
    assert trace_render.span_label("interpreter_execute") == "Interpreter"
    assert trace_render.span_label("chain_of_thought") == "Chain of Thought"
    # Unmapped type falls through verbatim (serve does the same) — e.g. "rlm".
    assert trace_render.span_label("rlm") == "rlm"
    assert trace_render.span_label("") == ""


def test_duration_clock_matches_serve_strings():
    # DurationClock: sec.tenth / min:sec.tenth / hr:min:sec.tenth, zero → 0.0s.
    assert trace_render.duration_clock(0) == "0.0s"
    assert trace_render.duration_clock(3_000_000_000) == "3.0s"
    assert trace_render.duration_clock(21_600_000_000) == "21.6s"
    # 65.8s → 1:05.8s (the screenshot's root row).
    assert trace_render.duration_clock(65_800_000_000) == "1:05.8s"
    assert trace_render.duration_clock(3_723_400_000_000) == "1:02:03.4s"


# --- build_forest --------------------------------------------------------


def test_forest_nests_and_orders_children_by_start():
    spans = [
        _span("root", None, start="2026-07-22T14:30:00.000000Z"),
        _span("b", "root", start="2026-07-22T14:30:02.000000Z"),
        _span("a", "root", start="2026-07-22T14:30:01.000000Z"),
        _span("a1", "a", start="2026-07-22T14:30:01.500000Z"),
    ]
    roots = trace_render.build_forest(spans)
    assert [n.span["span_id"] for n in roots] == ["root"]
    assert [n.span["span_id"] for n in roots[0].children] == ["a", "b"]
    assert [n.span["span_id"] for n in roots[0].children[0].children] == ["a1"]


def test_forest_treats_orphan_and_null_parent_as_roots():
    spans = [_span("root", None), _span("orphan", "missing-parent")]
    roots = trace_render.build_forest(spans)
    assert {n.span["span_id"] for n in roots} == {"root", "orphan"}


def test_forest_self_parent_does_not_wedge():
    roots = trace_render.build_forest([_span("s", "s")])
    assert [n.span["span_id"] for n in roots] == ["s"]
    assert roots[0].children == []


def test_forest_empty():
    assert trace_render.build_forest([]) == []


def test_forest_mutual_cycle_promotes_both_and_does_not_recurse():
    # a←→b reference each other as parents. Neither should be dropped (empty
    # tree) nor cause unbounded recursion (Greptile P1): both become roots.
    spans = [_span("a", "b"), _span("b", "a")]
    roots = trace_render.build_forest(spans)
    assert {n.span["span_id"] for n in roots} == {"a", "b"}
    # render_tree must not raise / hang; both spans appear.
    out = trace_render.render_tree(_trace(), spans, color=False)
    assert "a" in out and "b" in out


def test_forest_root_reachable_cycle_terminates():
    # root → a → b → a (b re-parents to a). The cycle must not recurse forever.
    spans = [_span("root", None), _span("a", "root"), _span("b", "a"), _span("a", "b")]
    roots = trace_render.build_forest(spans)  # must return, not hang
    assert any(n.span["span_id"] == "root" for n in roots)
    trace_render.render_tree(_trace(), spans, color=False)  # no RecursionError


# --- timestamp parsing ---------------------------------------------------


def test_parse_ts_truncates_nanoseconds_and_handles_z():
    t = trace_render._parse_ts("2026-07-22T14:30:55.484408123Z")
    assert t is not None
    assert t.microsecond == 484408
    assert t.utcoffset().total_seconds() == 0


def test_parse_ts_bad_input_returns_none():
    assert trace_render._parse_ts("not-a-time") is None
    assert trace_render._parse_ts(None) is None


# --- rendering (plain text, no color ever) --------------------------------


def _trace(**kw):
    base = {
        "trace_id": "7f631378-91ac-4ffd-9716-73c9cfce3d63",
        "program_name": "triage",
        "module_class": "Classifier",
        "status": "ok",
        "duration_ns": 4_000_000_000,
        "total_tokens": 120,
    }
    base.update(kw)
    return base


def test_tree_uses_serve_strings_and_full_tokens_word():
    spans = [
        _span("root", None, name="Classifier.forward", span_type="react", duration_ns=4_000_000_000),
        _span("lm", "root", name="gpt call", span_type="lm_call", duration_ns=3_000_000_000, total_tokens=210),
    ]
    out = trace_render.render_tree(_trace(), spans, color=False)
    assert "LM Call" in out  # serve span label
    assert "3.0s" in out  # serve DurationClock string
    assert "210 tokens" in out and "tok " not in out  # spelled out, not "tok"
    assert "└─" in out or "├─" in out  # structure via glyphs


def test_tree_color_off_has_no_escapes_on_off_but_does_on():
    spans = [_span("root", None, status="error", error_message="boom")]
    plain = trace_render.render_tree(_trace(status="error"), spans, color=False)
    assert "\x1b" not in plain  # piped/file/CI: clean text
    assert "! boom" in plain
    colored = trace_render.render_tree(_trace(status="error"), spans, color=True)
    assert trace_render._ANSI["red"] in colored  # tinted for readability on a TTY


def test_tree_label_and_name_get_distinct_styles():
    """The span-type label and the span name are two differently-styled
    segments (label = status hue, name = bold), not one color."""
    spans = [_span("t", None, name="Tool.page_table", span_type="tool", status="ok")]
    out = trace_render.render_tree(_trace(), spans, color=True)
    # label "Tool" carries the ok/status color; name "Tool.page_table" is bold.
    assert f"{trace_render._ANSI['green']}Tool{trace_render._ANSI['reset']}" in out
    assert f"{trace_render._ANSI['bold']}Tool.page_table{trace_render._ANSI['reset']}" in out
    # Plain output keeps both words, no codes.
    plain = trace_render.render_tree(_trace(), spans, color=False)
    assert "Tool  Tool.page_table" in plain and "\x1b" not in plain


def test_tree_no_spans_shows_placeholder():
    out = trace_render.render_tree(_trace(status="in_progress"), [], color=False)
    assert "no spans" in out.lower()


def test_timeline_matches_ui_shape():
    spans = [
        _span("root", None, span_type="rlm", start="2026-07-22T14:30:00.000000Z", duration_ns=65_800_000_000),
        _span("late", "root", span_type="tool", start="2026-07-22T14:30:02.000000Z", duration_ns=1_000_000_000),
    ]
    out = trace_render.render_timeline(_trace(), spans, color=False)
    assert "\x1b" not in out
    assert "█" in out  # bars
    assert "rlm" in out and "Tool" in out  # verbatim + mapped labels
    bar_lines = [ln for ln in out.splitlines() if "█" in ln]
    # later span's bar starts further right than the root's
    assert bar_lines[0].index("█") < bar_lines[1].index("█")
    # durations right-aligned in a fixed column → every bar line is the same
    # width (rjust pads the shorter "1.0s" to match "1:05.8s").
    assert len({len(ln) for ln in bar_lines}) == 1


def test_timeline_keeps_span_with_missing_timestamp():
    # A valid-timestamp span must not cause a sibling with no/bad start_time to
    # be dropped from the timeline (Greptile P1) — degrade, don't discard.
    good = _span("good", None, span_type="predict", start="2026-07-22T14:30:00Z", duration_ns=1_000_000_000)
    bad = _span("bad", None, span_type="tool", start="not-a-time", duration_ns=1_000_000_000)
    out = trace_render.render_timeline(_trace(), [good, bad], color=False)
    bar_lines = [ln for ln in out.splitlines() if "█" in ln]
    assert len(bar_lines) == 2  # both spans rendered
    assert "Predict" in out and "Tool" in out


def test_timeline_color_hues_label_dims_duration_leaves_bar_neutral():
    spans = [_span("t", None, span_type="tool", status="error", duration_ns=1_000_000_000)]
    colored = trace_render.render_timeline(_trace(status="error"), spans, color=True)
    assert trace_render._ANSI["red"] in colored  # label tinted by status
    assert trace_render._ANSI["dim"] in colored  # duration dimmed
    # The bar block is NOT wrapped in a color (neutral default fg): the run of
    # █ has no escape immediately before it.
    assert "\x1b[" not in colored[colored.index("█") - 6 : colored.index("█")]
    plain = trace_render.render_timeline(_trace(), spans, color=False)
    assert "\x1b" not in plain


# --- command wiring ------------------------------------------------------


class _FakeClient:
    def __init__(self, resp):
        self._resp = resp

    def get(self, path):
        return self._resp


def test_handle_show_default_prints_the_document(capsys):
    """No view flag → the trace's JSON document, which the command prints a
    page at a time itself so it holds one page, and so returns None."""
    from cmpnd.cli.commands import traces

    resp = {"trace": _trace(), "spans": [_span("root", None)]}
    args = SimpleNamespace(id="x", tree=False, timeline=False)
    assert traces.handle_show(_FakeClient(resp), args) is None
    printed = json.loads(capsys.readouterr().out)
    assert printed["trace"] == resp["trace"]
    assert printed["spans"] == resp["spans"]


def test_handle_show_tree_prints_and_returns_none(capsys):
    from cmpnd.cli.commands import traces

    resp = {"trace": _trace(), "spans": [_span("root", None, name="Classifier.forward")]}
    args = SimpleNamespace(id="x", tree=True, timeline=False)
    result = traces.handle_show(_FakeClient(resp), args)
    assert result is None  # printed itself; framework must not JSON-dump
    assert "Classifier.forward" in capsys.readouterr().out


def test_handle_show_timeline_prints_bars(capsys):
    from cmpnd.cli.commands import traces

    resp = {"trace": _trace(), "spans": [_span("root", None, span_type="lm_call")]}
    args = SimpleNamespace(id="x", tree=False, timeline=False, notebook=False)
    args.timeline = True
    assert traces.handle_show(_FakeClient(resp), args) is None
    assert "█" in capsys.readouterr().out


def test_handle_show_notebook_fetches_ipynb_endpoint():
    """--notebook hits the .ipynb endpoint and returns its dict (the CLI
    framework prints it as JSON to stdout, exit 0). A non-RLM trace 404s at the
    server → ApiClient raises → non-zero exit, so the CLI never emits a bogus
    notebook."""
    from cmpnd.cli.commands import traces

    ipynb = {"cells": [], "nbformat": 4, "nbformat_minor": 5}

    class Recorder:
        def __init__(self):
            self.path = None

        def get(self, path):
            self.path = path
            return ipynb

    rec = Recorder()
    # A whole id goes to the route as typed. A shorter one is a prefix the CLI
    # resolves first, which test_cli/test_traces.py covers.
    trace_id = "0b6c5d2e-1f3a-4c5b-8d7e-9f0a1b2c3d4e"
    args = SimpleNamespace(id=trace_id, tree=False, timeline=False, notebook=True)
    assert traces.handle_show(rec, args) is ipynb
    assert rec.path == f"/api/v1/traces/{trace_id}/notebook.ipynb"


# --- arrivals ------------------------------------------------------------

_STARTED = "2026-07-22T14:30:00.000000Z"
_ARRIVED = "2026-07-22T14:30:03.500000Z"


def test_arrival_lag_signs_the_gap_and_gives_up_cleanly():
    # Stored 3.5s after the work started: a late flush.
    assert trace_render.arrival_lag({"start_time": _STARTED, "created_at": _ARRIVED}) == "+3.5s"
    # Stored BEFORE the client says the work began — only a clock can do that,
    # and it is exactly the case the field exists to expose.
    assert trace_render.arrival_lag({"start_time": _STARTED, "created_at": "2026-07-22T14:29:58Z"}) == "-2.0s"
    # A server that predates the field, or an unreadable value: no answer
    # rather than a guessed zero.
    assert trace_render.arrival_lag({"start_time": _STARTED}) is None
    assert trace_render.arrival_lag({"start_time": "not-a-time", "created_at": _ARRIVED}) is None


def test_arrival_lag_stays_legible_at_backfill_scale():
    """The lags worth noticing are the big ones, so they have to read at a
    glance. serve's clock format renders 90 minutes as `1:30:00.0s`, which
    signed becomes `+1:30:00.0s` and scans as a malformed timestamp — hence a
    magnitude form here rather than a reuse of `duration_clock`."""
    cases = {
        "2026-07-22T14:30:00.400000Z": "+0.4s",  # sub-second: a healthy live export
        "2026-07-22T14:32:30.000000Z": "+2m30s",  # minutes: a buffered flush
        "2026-07-22T16:00:00.000000Z": "+1h30m",  # hours: a backfill or a bad clock
    }
    for arrived, want in cases.items():
        got = trace_render.arrival_lag({"start_time": _STARTED, "created_at": arrived})
        assert got == want, f"arrived {arrived}: got {got}, want {want}"


def test_tree_hides_arrivals_unless_asked():
    spans = [_span("root", None, start=_STARTED, created_at=_ARRIVED)]
    trace = _trace(start_time=_STARTED, created_at=_ARRIVED)
    plain = trace_render.render_tree(trace, spans, color=False)
    assert "arrived" not in plain and "+3.5s" not in plain

    out = trace_render.render_tree(trace, spans, color=False, arrivals=True)
    assert _ARRIVED in out  # the absolute landing time, on the header
    assert out.count("+3.5s") == 2  # the header's lag and the span's own


def test_tree_arrivals_degrade_when_the_server_omits_created_at():
    # Mixed versions are always live: an older serve answers without
    # created_at, and --arrivals must still render the tree.
    spans = [_span("root", None, start=_STARTED)]
    out = trace_render.render_tree(_trace(start_time=_STARTED), spans, color=False, arrivals=True)
    assert "arrived" not in out
    assert "Predict" in out


def test_timeline_adds_an_arrival_column_only_when_asked():
    spans = [_span("root", None, start=_STARTED, created_at=_ARRIVED)]
    trace = _trace(start_time=_STARTED, created_at=_ARRIVED)
    assert "+3.5s" not in trace_render.render_timeline(trace, spans, color=False)

    out = trace_render.render_timeline(trace, spans, color=False, arrivals=True)
    assert "+3.5s" in out
    assert "█" in out  # the bars are still there


def test_handle_show_arrivals_is_a_rendering_choice_not_a_request_change(capsys):
    """The route returns created_at unconditionally, so --arrivals must not
    reach the wire — it only changes what the human views print."""
    from cmpnd.cli.commands import traces

    class _Recording:
        def __init__(self, resp):
            self.resp = resp
            self.calls = []

        def get(self, path, **kw):
            self.calls.append((path, kw))
            return self.resp

    client = _Recording(
        {
            "trace": _trace(start_time=_STARTED, created_at=_ARRIVED),
            "spans": [_span("root", None, start=_STARTED, created_at=_ARRIVED)],
        }
    )
    args = SimpleNamespace(id="x", tree=True, timeline=False, notebook=False, arrivals=True)
    assert traces.handle_show(client, args) is None
    assert client.calls == [("/api/v1/traces/x", {})]
    assert "+3.5s" in capsys.readouterr().out


# --- follow (CMP-258) ----------------------------------------------------


class _SeqClient:
    """Returns each queued response once, then repeats the last forever."""

    def __init__(self, responses):
        self._responses = list(responses)

    def get(self, _path):
        if len(self._responses) > 1:
            return self._responses.pop(0)
        return self._responses[0]


def _follow_args(**kw):
    base = {"id": "t", "tree": False, "interval": 0.0, "timeout": 0.0}
    base.update(kw)
    return SimpleNamespace(**base)


def _resp(status, *span_ids):
    spans = [_span(sid, None, span_type="lm_call", start=f"2026-07-22T14:30:0{i}Z") for i, sid in enumerate(span_ids)]
    # One whole page that caught up: every span its header reflects is on it.
    return {"trace": {**_trace(status=status)}, "spans": spans, "caught_up": True}


def test_follow_ndjson_emits_each_new_span_once_as_one_line(capsys):
    from cmpnd.cli.commands import traces

    client = _SeqClient(
        [
            _resp("in_progress", "a"),
            _resp("in_progress", "a", "b"),
            _resp("ok", "a", "b", "c"),
        ]
    )
    assert traces.handle_follow(client, _follow_args()) is None
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 3  # a, b, c — each exactly once, no dupes across polls
    ids = []
    for line in out:
        obj = json.loads(line)  # every line is one complete JSON object
        assert "\n" not in line
        ids.append(obj["span_id"])
    assert ids == ["a", "b", "c"]  # arrival (start-time) order


def test_follow_tree_streams_span_lines_then_final_tree(capsys):
    from cmpnd.cli.commands import traces

    client = _SeqClient([_resp("in_progress", "a"), _resp("ok", "a", "b")])
    assert traces.handle_follow(client, _follow_args(tree=True)) is None
    out = capsys.readouterr().out
    assert "LM Call" in out  # human span lines (serve label)
    # closing tree present once settled (header line with the program name)
    assert "triage" in out


def test_follow_terminal_first_emits_once_and_exits(capsys):
    from cmpnd.cli.commands import traces

    client = _SeqClient([_resp("ok", "a", "b")])
    assert traces.handle_follow(client, _follow_args()) is None
    assert len(capsys.readouterr().out.splitlines()) == 2


def test_follow_timeout_raises_nonzero():
    from cmpnd.cli import api_client
    from cmpnd.cli.commands import traces

    client = _SeqClient([_resp("in_progress", "a")])  # never settles
    with pytest.raises(api_client.CliError):
        traces.handle_follow(client, _follow_args(timeout=0.02))
