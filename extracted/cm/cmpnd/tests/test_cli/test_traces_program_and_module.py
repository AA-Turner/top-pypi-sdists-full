"""A trace's program name and its root module's class, on the wire and on screen.

A trace read names what ran twice: ``program_name`` is the name the user gave
the program (empty when it has none), and the ``dspy.module_class`` label is the
class of the root DSPy module. The CLI shows each under its own heading, and
``--module`` filters by that label.
"""

from __future__ import annotations

import argparse
import json
from unittest import mock

import httpx
import pytest

from cmpnd import _traces
from cmpnd.cli import api_client, shell, trace_render
from cmpnd.cli.commands import top, traces
from cmpnd.cli.shell import Trace

TRACE_ID = "abc12345-1111-aaaa-aaaa-aaaaaaaaaaaa"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cmpnd")
    sub = parser.add_subparsers(dest="resource")
    traces.register(sub)
    return parser


def _over_the_wire(answer: dict):
    """A real ``httpx.Client`` over a captured transport; ``sent`` collects requests."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json=answer)

    real = httpx.Client
    return sent, mock.patch("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))


def _list_body(*argv: str) -> dict:
    client = api_client.ApiClient("k", "https://example.test")
    args = _parser().parse_args(["traces", "list", *argv])
    sent, transport = _over_the_wire({"traces": [], "total": 0})
    with transport:
        args.func(client, args)
    assert len(sent) == 1
    assert sent[0].url.path == "/api/v1/traces/search"
    return json.loads(sent[0].content)


CLASS = {"dspy.module_class": "ReActV2", "env": "prod"}
NAMED = {"program_name": "support-triage", "labels": CLASS, "program_id": "p_0123456789Ab"}
UNNAMED = {"program_name": "", "labels": CLASS, "program_id": "p_0123456789Ab"}
NO_PROGRAM = {"program_name": "", "labels": CLASS, "program_id": ""}


def _row(shape: dict, **over: object) -> dict:
    row = {"trace_id": TRACE_ID, "status": "ok", "start_time": "2026-05-19T12:00:00Z", **shape}
    row.update(over)
    return row


@pytest.fixture
def plain(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(top, "_USE_COLOR", False)
    monkeypatch.setattr(shell, "_USE_COLOR", False)


class TestFilters:
    def test_program_sends_the_programs_name(self):
        body = _list_body("--program", "support-triage")
        assert body["program_name"] == "support-triage"
        assert "labels" not in body

    def test_module_sends_the_class_label(self):
        body = _list_body("--module", "ReActV2")
        assert body["labels"] == {"dspy.module_class": "ReActV2"}
        assert "program_name" not in body

    def test_program_and_module_combine(self):
        body = _list_body("--program", "support-triage", "--module", "ReActV2")
        assert body["program_name"] == "support-triage"
        assert body["labels"] == {"dspy.module_class": "ReActV2"}

    def test_module_and_label_join_one_filter(self):
        body = _list_body("--module", "ReActV2", "--label", "env=prod")
        assert body["labels"] == {"env": "prod", "dspy.module_class": "ReActV2"}

    def test_module_and_a_class_label_are_refused(self):
        with pytest.raises(SystemExit, match="'dspy.module_class' is filtered twice"):
            _list_body("--module", "ReActV2", "--label", "dspy.module_class=Predict")

    def test_help_says_what_each_flag_matches(self, capsys):
        with pytest.raises(SystemExit):
            _parser().parse_args(["traces", "list", "--help"])
        out = " ".join(capsys.readouterr().out.split())
        assert "--program NAME-OR-ID" in out and "p_ id" in out
        assert "--module CLASS" in out and "root module's class" in out

    def test_help_says_a_label_has_no_index(self, capsys):
        with pytest.raises(SystemExit):
            _parser().parse_args(["traces", "list", "--help"])
        out = " ".join(capsys.readouterr().out.split())
        assert "No index serves a label" in out
        assert "reads every trace in the time range" in out
        assert "--program or --since" in out

    def test_the_sdk_search_sends_the_class_label(self):
        sent, transport = _over_the_wire({"traces": [], "total": 0})
        with transport:
            _traces.list(program="support-triage", module="ReActV2", api_key="k", endpoint="https://example.test")
        assert len(sent) == 1
        assert sent[0].url.path == "/api/v1/traces/search"
        body = json.loads(sent[0].content)
        assert body["program_name"] == "support-triage"
        assert body["labels"] == {"dspy.module_class": "ReActV2"}


class _Clock:
    """A fake monotonic clock: each read advances by ``step`` seconds."""

    def __init__(self, step: float) -> None:
        self.now = 0.0
        self.step = step

    def __call__(self) -> float:
        self.now += self.step
        return self.now


class TestSlowLabelSearchHint:
    """A label search with no program filter says what narrows it once it is slow."""

    def _run(self, monkeypatch, capsys, step: float, *argv: str) -> tuple[str, str]:
        monkeypatch.setattr(traces, "_monotonic", _Clock(step))
        client = api_client.ApiClient("k", "https://example.test")
        args = _parser().parse_args(["traces", "list", *argv])
        sent, transport = _over_the_wire({"traces": [], "total": 0})
        with transport:
            resp = args.func(client, args)
        assert len(sent) == 1
        assert resp == {"traces": [], "total": 0}
        captured = capsys.readouterr()
        return captured.out, captured.err

    @pytest.mark.parametrize("argv", [["--module", "ReAct"], ["--label", "env=prod"], ["--tag", "prod"]])
    def test_a_slow_label_search_hints_on_stderr_only(self, monkeypatch, capsys, argv):
        out, err = self._run(monkeypatch, capsys, 6.0, *argv)
        assert "(--program)" in err and "--since" in err
        assert "shorter range" in err and "faster results" in err
        assert out == ""

    def test_a_fast_label_search_is_quiet(self, monkeypatch, capsys):
        _, err = self._run(monkeypatch, capsys, 4.0, "--module", "ReAct")
        assert "faster results" not in err

    @pytest.mark.parametrize(
        "extra",
        [
            ["--program", "support-triage"],
            ["--program", "p_0123456789Ab"],
        ],
    )
    def test_a_program_filter_silences_the_hint(self, monkeypatch, capsys, extra):
        _, err = self._run(monkeypatch, capsys, 6.0, "--module", "ReAct", *extra)
        assert "faster results" not in err

    def test_a_slow_search_without_a_label_is_quiet(self, monkeypatch, capsys):
        _, err = self._run(monkeypatch, capsys, 6.0, "--status", "ok")
        assert "faster results" not in err


class TestProgramAndModule:
    @pytest.mark.parametrize(
        ("shape", "expected"),
        [
            (NAMED, ("support-triage", "ReActV2")),
            (UNNAMED, (None, "ReActV2")),
            (NO_PROGRAM, (None, "ReActV2")),
            ({"program_name": "support-triage", "labels": {"env": "prod"}}, ("support-triage", None)),
            ({"labels": {"dspy.module_class": ""}}, (None, None)),
            ({}, (None, None)),
        ],
    )
    def test_reads_the_name_and_the_class_label(self, shape, expected):
        assert trace_render.program_and_module(shape) == expected

    @pytest.mark.parametrize(
        ("shape", "expected"),
        [
            (NAMED, "support-triage"),
            (UNNAMED, "p_0123456789Ab"),
            (NO_PROGRAM, "ReActV2"),
            ({"signature_name": "QA"}, "QA"),
            ({}, "trace"),
        ],
    )
    def test_one_label_prefers_the_name_then_the_id_then_the_class_then_the_signature(self, shape, expected):
        assert trace_render.trace_label(shape) == expected


def _table_row(rendered: str) -> tuple[list[str], list[str]]:
    header, row = rendered.splitlines()
    return header.split(), row.split()


class TestTracesTable:
    def test_shows_the_name_and_the_class_under_their_own_headings(self, plain):
        header, row = _table_row(top.render_traces_table([_row(NAMED)]))
        assert header == ["TRACE", "STATUS", "PROGRAM", "MODULE", "AGE"]
        assert row[2] == "support-triage"
        assert row[3] == "ReActV2"

    def test_an_unnamed_program_shows_a_placeholder_name(self, plain):
        _, row = _table_row(top.render_traces_table([_row(UNNAMED)]))
        assert row[2] == "—"
        assert row[3] == "ReActV2"

    def test_no_class_shows_a_placeholder_not_the_signature_hash(self, plain):
        _, row = _table_row(top.render_traces_table([_row({}, program_signature_hash="-42")]))
        assert row[3] == "—"


class TestShowHeader:
    def _header(self, shape: dict) -> str:
        return trace_render.render_tree(_row(shape), [], color=False).splitlines()[0]

    def test_names_the_program_and_its_class(self):
        line = self._header(NAMED)
        assert line.startswith("support-triage")
        assert "ReActV2" in line and TRACE_ID in line
        # The name identifies the program, so its id stays off the header.
        assert "p_0123456789Ab" not in line

    def test_an_unnamed_program_is_headed_by_its_id_and_class(self):
        line = self._header(UNNAMED)
        assert line.startswith("p_0123456789Ab")
        assert "ReActV2" in line and line.count("ReActV2") == 1

    def test_a_trace_with_no_program_is_headed_by_its_class(self):
        line = self._header(NO_PROGRAM)
        assert line.startswith("ReActV2") and line.count("ReActV2") == 1


class TestShellTrace:
    def _trace(self, shape: dict) -> Trace:
        return Trace(api_client.ApiClient("k", "https://example.test"), _row(shape))

    def test_exposes_the_name_and_the_class(self):
        t = self._trace(NAMED)
        assert t.program_name == "support-triage"
        assert t.module_class == "ReActV2"
        assert "program='support-triage'" in repr(t) and "module='ReActV2'" in repr(t)

    def test_an_unnamed_program_renders(self):
        t = self._trace(UNNAMED)
        assert t.program_name is None
        assert "module='ReActV2'" in repr(t)
