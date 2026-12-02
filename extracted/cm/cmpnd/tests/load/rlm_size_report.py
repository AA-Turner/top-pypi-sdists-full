"""Bytes per span type, and copies of each turn's output, for a real RLM trace.

``rlm_shape`` builds synthetic spans to load the ingest path. This report instead
runs a real ``dspy.RLM`` under the real callback, with ``DummyLM`` and an
interpreter that runs no Deno, and measures what the SDK puts on the wire: the
JSON bytes of every span's wire body, grouped by span type, and how many
full copies of each turn's interpreter output the spans carry. The second number
says where a trace's size comes from. One copy is the interpreter span's own
output; every other copy repeats it.

It imports nothing from the rest of the test suite, so it can measure any build
of ``cmpnd``. ``--at <rev>`` extracts ``python-sdk/cmpnd`` and
``python-sdk/cmpnd_ingest`` at that git revision and runs the report against
them, which is how a change's before and after are measured::

    just loadtest-size-report --turns 8 30
    just loadtest-size-report --at origin/main HEAD --adapter json

The copy count finds a turn's output by a line only that turn prints, so a copy
cut short by truncation before that line, or stored as a reference to an earlier
span, is not counted.
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest import mock

import dspy
from dspy.utils.callback import with_callbacks
from dspy.utils.dummies import DummyLM

ADAPTERS = {"chat": dspy.ChatAdapter, "json": dspy.JSONAdapter, "xml": dspy.XMLAdapter}

# The variables that mark RLM's sandboxed-dspy setup run: `__dspy_host_token` on DSPy
# 3.4.x and `__dspy_spec` from DSPy 3.5. Spelled out rather than imported from
# `cmpnd.callback`, because `--at` measures revisions of cmpnd that predate them.
SANDBOX_SETUP_VARIABLES = frozenset({"__dspy_host_token", "__dspy_spec"})


def interpreter_output(turn: int, size: int) -> str:
    """About ``size`` characters of interpreter output only ``turn`` produces.

    Every line names the turn, so no turn's output is a substring of another's
    and a later turn's prompt cannot share it by accident.
    """
    line = f"turn {turn}: row {{}} value {turn * 31 % 97} status ok\n"
    out, total, i = [], 0, 0
    while total < size:
        out.append(line.format(i))
        total += len(out[-1])
        i += 1
    return "".join(out)


def turn_marker(turn: int) -> str:
    """A line that appears once in ``turn``'s output and in no other turn's."""
    return f"turn {turn}: row 0 value {turn * 31 % 97} status ok"


class FakeInterpreter:
    """A ``CodeInterpreter`` that runs no Deno and answers each cell with ``output(turn)``.

    ``execute`` is decorated as ``PythonInterpreter.execute`` is, so a real
    ``dspy.RLM`` drives the interpreter hooks through DSPy's own dispatch.
    """

    def __init__(self, output: Any) -> None:
        self._tools: dict[str, Any] = {}
        self._output = output
        self.turn = 0

    @property
    def tools(self) -> dict[str, Any]:
        return self._tools

    @with_callbacks
    def start(self) -> None:
        pass

    @with_callbacks
    def shutdown(self) -> None:
        pass

    @with_callbacks
    def execute(self, code: str, variables: Any = None) -> str:
        del code  # the answer depends on the turn alone
        # RLM runs its sandboxed-dspy setup as the session's first cell. That is no
        # turn of the program's, so it takes no turn's output.
        if isinstance(variables, dict) and not SANDBOX_SETUP_VARIABLES.isdisjoint(variables):
            return ""
        self.turn += 1
        return self._output(self.turn)


def rlm_thought_field() -> str:
    """The output field an RLM action step writes its thinking to, for an LM with no native reasoning.

    DSPy 3.5 types RLM's ``reasoning`` as ``dspy.Reasoning`` and asks an LM that cannot
    reason natively for a ``plan`` field instead. Earlier DSPy asks for ``reasoning``.
    """
    predictors = dict(dspy.RLM("question -> answer").named_predictors())
    field = predictors["generate_action"].signature.output_fields["reasoning"]
    return (field.json_schema_extra or {}).get("__dspy_reasoning_fallback", "reasoning")


def rlm_answers(turns: int) -> list[dict[str, str]]:
    """``DummyLM`` answers for ``turns`` action steps and the extract fallback after them."""
    thought = rlm_thought_field()
    answers = [{thought: f"Turn {i}: inspect the next slice.", "code": f"print(rows[{i}])"} for i in range(turns)]
    answers.append({"answer": "done"})
    return answers


class _Capture:
    """An exporter double that keeps every span, streamed or batched."""

    def __init__(self) -> None:
        self.spans: list[Any] = []

    def export_span(self, span: Any) -> None:
        self.spans.append(span)

    def export_trace(self, trace: Any) -> None:
        self.spans.extend(trace.spans)

    def export_trace_start(self, trace: Any) -> None:
        del trace  # the trace record carries no span bodies

    def export_trace_finalize(self, trace: Any) -> None:
        del trace


def run_rlm(turns: int, output_size: int, adapter: str = "chat") -> list[dict[str, Any]]:
    """The wire form of every span of a ``turns``-turn RLM run, in export order.

    The run ends in RLM's extract fallback: ``max_iters`` is spent without a
    ``SUBMIT``, so a second predictor renders the whole trajectory once more.
    """
    from cmpnd.configuration import configure

    configure(api_key="size-report", endpoint="http://localhost:8000")
    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        from cmpnd.callback import CmpndCallback

        callback = CmpndCallback()

    rlm = dspy.RLM("question -> answer", max_iters=turns)
    adapter_instance = ADAPTERS[adapter]()
    lm = DummyLM(rlm_answers(turns), adapter=adapter_instance)

    def output(turn: int) -> str:
        return interpreter_output(turn, output_size)

    interpreter = FakeInterpreter(output)
    capture = _Capture()
    # DSPy 3.4 takes a factory instead of the positional interpreter.
    new_rlm_api = "interpreter_factory" in inspect.signature(getattr(rlm, "forward")).parameters
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=capture):
        with dspy.context(lm=lm, adapter=adapter_instance, callbacks=[callback]):
            if new_rlm_api:
                rlm(interpreter_factory=lambda: interpreter, question="Which rows changed?")
            else:
                rlm(interpreter, question="Which rows changed?")
    return [_wire(s) for s in capture.spans]


def _wire(span: Any) -> dict[str, Any]:
    """A span's wire body, from a build that serializes its spans either way."""
    to_api_dict = getattr(span, "to_api_dict", None)
    if to_api_dict is not None:  # a build before the trace lifecycle
        return to_api_dict()
    from cmpnd_ingest.bodies import span_body

    return span_body(span)


@dataclass
class SpanTypeSize:
    spans: int = 0
    bytes: int = 0
    # Full copies of turn outputs this span type carries, summed over turns.
    copies: int = 0


@dataclass
class SizeReport:
    turns: int
    total_bytes: int
    by_type: dict[str, SpanTypeSize] = field(default_factory=dict)

    @property
    def copies_per_turn(self) -> float:
        return sum(t.copies for t in self.by_type.values()) / self.turns


def size_report(wire: list[dict[str, Any]], turns: int) -> SizeReport:
    """Tally ``wire`` by span type: span count, JSON bytes, and turn-output copies."""
    by_type: dict[str, SpanTypeSize] = defaultdict(SpanTypeSize)
    markers = [turn_marker(t) for t in range(1, turns + 1)]
    total = 0
    for span in wire:
        text = json.dumps(span)
        row = by_type[span["span_type"]]
        row.spans += 1
        row.bytes += len(text)
        total += len(text)
        # A marker is plain ASCII with no character JSON escapes, so it appears in
        # the JSON text exactly as in the value, however deep the string sits.
        row.copies += sum(text.count(m) for m in markers)
    return SizeReport(turns=turns, total_bytes=total, by_type=dict(by_type))


def format_report(report: SizeReport) -> str:
    rows = sorted(report.by_type.items(), key=lambda kv: -kv[1].bytes)
    lines = [
        f"{report.turns} turns: {report.total_bytes / 1024:,.1f} KiB, "
        f"{report.copies_per_turn:.1f} copies of each turn's output",
        f"  {'span type':<22}{'spans':>7}{'KiB':>11}{'copies/turn':>13}",
    ]
    for name, row in rows:
        lines.append(f"  {name:<22}{row.spans:>7}{row.bytes / 1024:>11,.1f}{row.copies / report.turns:>13.1f}")
    return "\n".join(lines)


def _report_at(rev: str, argv: list[str]) -> None:
    """Rerun this report in a child process against ``cmpnd`` as of git ``rev``."""
    sdk = Path(__file__).resolve().parents[2]
    archive = subprocess.run(
        ["git", "-C", str(sdk), "archive", rev, "--", "cmpnd", "cmpnd_ingest"], check=True, capture_output=True
    ).stdout
    subject = subprocess.run(
        ["git", "-C", str(sdk), "log", "-1", "--format=%h %s", rev], check=True, capture_output=True, text=True
    ).stdout.strip()
    with tempfile.TemporaryDirectory(prefix="cmpnd-size-report-") as tmp:
        with tarfile.open(fileobj=BytesIO(archive)) as tar:
            tar.extractall(tmp, filter="data")
        print(f"=== {subject}", flush=True)
        env = {**os.environ, "PYTHONPATH": tmp}
        subprocess.run([sys.executable, __file__, *argv], check=True, env=env)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("--turns", type=int, nargs="+", default=[8, 30])
    parser.add_argument(
        "--output-size",
        type=int,
        default=7_000,
        help="characters of interpreter output per turn (default 7000, the measured slope)",
    )
    parser.add_argument("--adapter", choices=sorted(ADAPTERS), default="chat")
    parser.add_argument(
        "--at", nargs="+", metavar="REV", help="measure cmpnd as of each git revision instead of the working tree"
    )
    args = parser.parse_args(argv)
    if args.at:
        rest = ["--turns", *map(str, args.turns), "--output-size", str(args.output_size), "--adapter", args.adapter]
        for rev in args.at:
            _report_at(rev, rest)
        return

    import cmpnd

    print(f"cmpnd from {Path(cmpnd.__file__).parent}, {args.adapter} adapter")
    for turns in args.turns:
        print(format_report(size_report(run_rlm(turns, args.output_size, args.adapter), turns)))


if __name__ == "__main__":
    main()
