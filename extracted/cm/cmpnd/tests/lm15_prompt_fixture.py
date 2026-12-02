"""Recorded runs of DSPy with lm15 typed prompts, replayed on any DSPy.

DSPy main after stanfordnlp/dspy#10713 renders a typed ``Prompt`` and calls the
LM with an lm15 ``Request``. No DSPy release in the SDK's test matrix does, so
the tests cannot run that DSPy. Instead, each fixture in ``tests/lm15_prompts/``
records one real run on such a DSPy:

* ``hooks``: every callback hook DSPy called, in order, with its inputs or
  outputs serialized the way the SDK serializes them. Call ids and instances are
  replaced by stable labels.
* ``instances``: each label's class, and what a replay needs to rebuild a
  stand-in for it.
* ``spans``: the ``adapter_format`` and ``lm_call`` span bodies the SDK stored
  for the run, with span ids replaced by ``span-N`` in export order.
* ``provenance``: the DSPy commit, the SDK commit and the date of the recording.

``replay`` feeds the recorded hooks to a fresh callback on the installed DSPy.
The SDK compares and stores the serialized form of every hook value, so a replay
stores what the recorded run stored.

The suite never rewrites a fixture, because it cannot install the DSPy the
fixture came from. To record the fixtures again, run this module under a DSPy
with lm15 prompts, such as a DSPy 3.5 release::

    uv run --with "dspy @ git+https://github.com/stanfordnlp/dspy@<commit>" python -m tests.lm15_prompt_fixture

Then review the change to each fixture's ``spans`` before you commit it.
"""

from __future__ import annotations

import collections.abc
import datetime
import importlib.metadata
import json
import pathlib
import re
import subprocess
import sys
import typing
from unittest import mock

import dspy
from dspy.utils import dummies

import cmpnd.callback
from cmpnd import helpers, models
from cmpnd_ingest.bodies import span_body
from tests.load import rlm_size_report

FIXTURE_DIR = pathlib.Path(__file__).resolve().parent / "lm15_prompts"

# Instructions long enough for the system prompt to extend the previous turn's
# (references.MIN_PREFIX_CHARS), and a history that grows by more than that each
# turn, so later turns store only their new step.
LOOP_INSTRUCTIONS = "Answer the question by writing Python code, one step per turn. " * 20
LOOP_TURNS = 4
RLM_TURNS = 6


class Loop(dspy.Module):
    """One predictor called once per turn with the history so far, as an agent loop is."""

    def __init__(self) -> None:
        super().__init__()
        self.step = dspy.Predict(dspy.Signature("question, history -> code", LOOP_INSTRUCTIONS))

    def forward(self, question: str) -> typing.Any:
        history = ""
        out = None
        for i in range(LOOP_TURNS):
            out = self.step(question=question, history=history)
            history += f"=== Step {i} ===\n" + "rows = load(); print(len(rows))\n" * 40
        return out


def _run_loop(callbacks: list[typing.Any]) -> None:
    lm = dummies.DummyLM([{"code": "print(42)"}] * LOOP_TURNS)
    with dspy.context(lm=lm, callbacks=callbacks):
        Loop()(question="How many rows?")


def _run_rlm(callbacks: list[typing.Any]) -> None:
    interpreter = rlm_size_report.FakeInterpreter(lambda t: rlm_size_report.interpreter_output(t, 800))
    # DSPy main's RLM action step answers a plan and code, then its extract step the answer.
    answers = [{"plan": f"Turn {i}: inspect the next slice.", "code": f"print(rows[{i}])"} for i in range(RLM_TURNS)]
    lm = dummies.DummyLM([*answers, {"answer": "done"}])
    with dspy.context(lm=lm, callbacks=callbacks):
        dspy.RLM("question -> answer", max_iters=RLM_TURNS)(
            interpreter_factory=lambda: interpreter, question="Which rows changed?"
        )


# Each fixture: the program it records.
PROGRAMS: dict[str, collections.abc.Callable[[list[typing.Any]], None]] = {
    "four_turn_predict": _run_loop,
    "rlm_six_turns": _run_rlm,
}


def fixture_path(name: str) -> pathlib.Path:
    return FIXTURE_DIR / f"{name}.json"


def load(name: str) -> dict[str, typing.Any]:
    return json.loads(fixture_path(name).read_text())


# ---------------------------------------------------------------------------
# Spans as the SDK stored them
# ---------------------------------------------------------------------------


class _Capture:
    """An exporter double that keeps every span, streamed or batched, in export order."""

    def __init__(self) -> None:
        self.spans: list[typing.Any] = []

    def export_span(self, span: typing.Any) -> None:
        self.spans.append(span)

    def export_trace(self, trace: typing.Any) -> None:
        self.spans.extend(trace.spans)

    def export_trace_start(self, trace: typing.Any) -> None:
        del trace

    def export_trace_finalize(self, trace: typing.Any) -> None:
        del trace


def _new_callback() -> typing.Any:
    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        return cmpnd.callback.CmpndCallback()


def prompt_spans(wire: list[dict[str, typing.Any]]) -> list[dict[str, typing.Any]]:
    """The ``adapter_format`` and ``lm_call`` bodies of ``wire``, with span ids as ``span-N``.

    N counts every span in export order, so a reference names the same label in
    a recording and in its replay.
    """
    labels = {span["span_id"]: f"span-{i}" for i, span in enumerate(wire)}
    pattern = re.compile("|".join(re.escape(span_id) for span_id in labels))
    kept = []
    for span in wire:
        if span["span_type"] not in ("adapter_format", "lm_call"):
            continue
        body = {
            "span": labels[span["span_id"]],
            "parent": labels.get(span["parent_span_id"]),
            "span_type": span["span_type"],
            "name": span["name"],
            "inputs": span["inputs"],
        }
        if span["span_type"] == "adapter_format":
            body["outputs"] = span["outputs"]
        kept.append(json.loads(pattern.sub(lambda m: labels[m.group(0)], json.dumps(body))))
    return kept


def _wire(capture: _Capture) -> list[dict[str, typing.Any]]:
    return [span_body(span) for span in capture.spans]


# ---------------------------------------------------------------------------
# Recording
# ---------------------------------------------------------------------------


def _hook_names() -> list[str]:
    return sorted(name for name in dir(cmpnd.callback.CmpndCallback) if name.startswith("on_"))


class _Recorder:
    """A callback that records each hook DSPy calls, with labels for call ids and instances."""

    def __init__(self) -> None:
        self.hooks: list[dict[str, typing.Any]] = []
        self.instances: dict[str, dict[str, typing.Any]] = {}
        self._call_labels: dict[str, str] = {}
        self._instance_labels: dict[int, str] = {}
        self._keep_alive: list[typing.Any] = []
        for name in _hook_names():
            setattr(self, name, self._recorder(name))

    def _call(self, call_id: str) -> str:
        return self._call_labels.setdefault(call_id, f"call-{len(self._call_labels)}")

    def _instance(self, instance: typing.Any) -> str:
        label = self._instance_labels.get(id(instance))
        if label is None:
            label = f"{type(instance).__name__}-{len(self._instance_labels)}"
            self._instance_labels[id(instance)] = label
            self._keep_alive.append(instance)
            self.instances[label] = _describe(instance)
        return label

    def _recorder(self, hook: str) -> collections.abc.Callable[..., None]:
        def record(call_id: str, instance: typing.Any = None, inputs: typing.Any = None, **end: typing.Any) -> None:
            event: dict[str, typing.Any] = {"hook": hook, "call_id": self._call(call_id)}
            if hook.endswith("_start"):
                event["instance"] = self._instance(instance)
                event["inputs"] = models._safe_serialize(_labelled(inputs))
            else:
                event["outputs"] = models._safe_serialize(end.get("outputs"))
                exception = end.get("exception")
                event["exception"] = None if exception is None else repr(exception)
            self.hooks.append(event)

        return record


def _labelled(inputs: typing.Any) -> typing.Any:
    """Hook inputs with each signature class as the label the SDK stores for it.

    A replay hands the SDK a string, which it stores as it is, so the recording
    keeps what the SDK made of the class rather than the class's repr.
    """
    if not isinstance(inputs, dict):
        return inputs
    labelled = {key: helpers._input_value(value, dspy) for key, value in inputs.items()}
    # DSPy main's RLM passes its sandbox a random token on every run, so a
    # fixed placeholder keeps a new recording from changing for that alone.
    variables = labelled.get("variables")
    if isinstance(variables, dict) and "__dspy_host_token" in variables:
        labelled["variables"] = {**variables, "__dspy_host_token": "<random per run>"}
    return labelled


def _describe(instance: typing.Any) -> dict[str, typing.Any]:
    """What a replay needs to rebuild a stand-in for ``instance``."""
    described: dict[str, typing.Any] = {"class": type(instance).__name__}
    if isinstance(instance, dspy.Predict):
        described["signature"] = instance.signature.signature
        described["instructions"] = instance.signature.instructions
    if isinstance(instance, dspy.RLM):
        described["signature"] = instance.signature.signature
        described["max_iters"] = instance.max_iters
    for attr in ("name", "model"):
        value = getattr(instance, attr, None)
        if isinstance(value, str):
            described[attr] = value
    return described


def _git_head() -> str:
    repo = pathlib.Path(__file__).resolve().parents[2]
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


def _dspy_source() -> dict[str, typing.Any]:
    """Where the installed DSPy came from: its version, and its git commit when installed from one."""
    dist = importlib.metadata.distribution("dspy")
    source: dict[str, typing.Any] = {"reported_version": dspy.__version__}
    direct = dist.read_text("direct_url.json")
    if direct:
        url = json.loads(direct)
        source["url"] = url.get("url")
        vcs = url.get("vcs_info") or {}
        source["commit"] = vcs.get("commit_id")
        source["requested_revision"] = vcs.get("requested_revision")
    return source


def record(name: str) -> dict[str, typing.Any]:
    """Run program ``name`` under the installed DSPy and return its fixture."""
    from dspy.adapters import base

    if not hasattr(base, "Prompt"):
        raise SystemExit("record lm15 prompt fixtures under a DSPy whose adapters render lm15 Prompts")
    recorder = _Recorder()
    capture = _Capture()
    callback = _new_callback()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=capture):
        PROGRAMS[name]([recorder, callback])
    return {
        "provenance": {
            "dspy": _dspy_source(),
            "sdk_commit": _git_head(),
            "recorded": datetime.date.today().isoformat(),
            "program": f"tests/lm15_prompt_fixture.py PROGRAMS[{name!r}] with DummyLM",
            "note": (
                "Recorded from an unreleased DSPy that stands in for future releases with lm15 prompts. "
                "Never regenerated by the test suite; record again from a DSPy release and review the change."
            ),
        },
        "instances": recorder.instances,
        "hooks": recorder.hooks,
        "spans": prompt_spans(_wire(capture)),
    }


# ---------------------------------------------------------------------------
# Replay
# ---------------------------------------------------------------------------


def _stand_in(described: dict[str, typing.Any]) -> typing.Any:
    """An instance of the installed DSPy that the callback reads as it read the recorded one."""
    cls = described["class"]
    if cls == "Predict":
        return dspy.Predict(dspy.Signature(described["signature"], described["instructions"]))
    if cls == "RLM":
        return dspy.RLM(described["signature"], max_iters=described["max_iters"])
    if cls == "DummyLM":
        return dummies.DummyLM([])
    if cls == "FakeInterpreter":
        return rlm_size_report.FakeInterpreter(lambda t: "")
    adapter = getattr(dspy, cls, None)
    if isinstance(adapter, type) and issubclass(adapter, dspy.Adapter):
        return adapter()
    if cls == "Loop":
        return dspy.Module()
    stand_in = type(cls, (), {})()
    for attr in ("name", "model"):
        if attr in described:
            setattr(stand_in, attr, described[attr])
    return stand_in


def replay(fixture: dict[str, typing.Any], callback: typing.Any = None) -> list[dict[str, typing.Any]]:
    """Feed a fixture's hooks to ``callback`` on the installed DSPy and return the spans it stored."""
    callback = callback or _new_callback()
    instances = {label: _stand_in(described) for label, described in fixture["instances"].items()}
    capture = _Capture()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=capture):
        for event in fixture["hooks"]:
            hook = getattr(callback, event["hook"])
            if event["hook"].endswith("_start"):
                hook(call_id=event["call_id"], instance=instances[event["instance"]], inputs=event["inputs"])
            else:
                exception = None if event["exception"] is None else RuntimeError(event["exception"])
                hook(call_id=event["call_id"], outputs=event["outputs"], exception=exception)
    return _wire(capture)


def main(argv: list[str] | None = None) -> None:
    names = (argv if argv is not None else sys.argv[1:]) or list(PROGRAMS)
    FIXTURE_DIR.mkdir(exist_ok=True)
    for name in names:
        fixture = record(name)
        fixture_path(name).write_text(json.dumps(fixture, indent=1, ensure_ascii=False) + "\n")
        print(f"{fixture_path(name)}: {len(fixture['hooks'])} hooks, {len(fixture['spans'])} prompt spans")


if __name__ == "__main__":
    main()
