"""Recorded DSPy runs with lm15 typed prompts, replayed on the installed DSPy.

Each fixture in ``tests/lm15_prompts/`` holds the hooks one real run on a DSPy
with lm15 prompts called, and the prompt spans the SDK stored for it.
``tests/lm15_prompt_fixture.py`` says how they were recorded. The replay must
store the same spans, and those spans must resolve to exactly what DSPy
rendered and sent to the LM.
"""

from __future__ import annotations

import json
import typing

import pytest

dspy = pytest.importorskip("dspy")

from cmpnd import configuration, context  # noqa: E402
from cmpnd import resolve_references as _resolve_refs  # noqa: E402
from tests import lm15_prompt_fixture  # noqa: E402


@pytest.fixture(autouse=True)
def _configured():
    configuration.configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    context.clear_context()
    configuration._config = None


def _fixtures() -> list[typing.Any]:
    params = []
    for name in lm15_prompt_fixture.PROGRAMS:
        marks = []
        if name.startswith("rlm") and not hasattr(dspy, "RLM"):
            marks.append(pytest.mark.skip(reason="needs DSPy>=3.3.1 (dspy.RLM)"))
        params.append(pytest.param(name, marks=marks, id=name))
    return params


def _hook_values(fixture: dict[str, typing.Any], hook: str) -> list[typing.Any]:
    key = "inputs" if hook.endswith("_start") else "outputs"
    return [event[key] for event in fixture["hooks"] if event["hook"] == hook]


def _as_wire(spans: list[dict[str, typing.Any]]) -> list[dict[str, typing.Any]]:
    """Fixture spans in the form the test resolver reads, keyed by their labels."""
    return [{"span_id": s["span"], "inputs": s["inputs"], "outputs": s.get("outputs")} for s in spans]


def _sorted(values: list[typing.Any]) -> list[str]:
    return sorted(json.dumps(v, sort_keys=True) for v in values)


@pytest.mark.parametrize("name", _fixtures())
def test_a_replay_stores_what_the_recorded_run_stored(name):
    fixture = lm15_prompt_fixture.load(name)
    wire = lm15_prompt_fixture.replay(fixture)
    assert lm15_prompt_fixture.prompt_spans(wire) == fixture["spans"]


@pytest.mark.parametrize("name", _fixtures())
def test_the_stored_prompts_resolve_to_what_dspy_rendered_and_sent(name):
    fixture = lm15_prompt_fixture.load(name)
    resolver = _resolve_refs.Resolver(_as_wire(fixture["spans"]))
    fmts = [s for s in fixture["spans"] if s["span_type"] == "adapter_format"]
    lms = [s for s in fixture["spans"] if s["span_type"] == "lm_call"]

    rendered = [resolver.field(s["span"], "outputs") for s in fmts]
    assert _sorted(rendered) == _sorted(_hook_values(fixture, "on_adapter_format_end"))

    sent = [resolver.field(s["span"], "inputs")["prompt"] for s in lms]
    recorded = [inputs["prompt"] for inputs in _hook_values(fixture, "on_lm_start")]
    assert _sorted([[p["system"], p["messages"]] for p in sent]) == _sorted(
        [[p["system"], p["messages"]] for p in recorded]
    )


@pytest.mark.parametrize("name", _fixtures())
def test_each_lm_call_names_its_adapters_prompt(name):
    fixture = lm15_prompt_fixture.load(name)
    for span in fixture["spans"]:
        if span["span_type"] == "lm_call":
            prompt = span["inputs"]["prompt"]
            assert set(prompt["system"]) == {"_same_as"}
            assert set(prompt["messages"]) == {"_same_as"}


@pytest.mark.parametrize("name", _fixtures())
def test_a_fixture_names_the_dspy_it_was_recorded_from(name):
    provenance = lm15_prompt_fixture.load(name)["provenance"]
    assert provenance["dspy"]["commit"]
    assert provenance["sdk_commit"]
    assert provenance["recorded"]
