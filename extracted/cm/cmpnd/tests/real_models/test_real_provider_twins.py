"""Nightly real-provider twins (CMP-255).

The deterministic e2e tests verify SDK *wiring* with an in-process fake LM.
These twins verify the *emergent* real-provider behavior the fake can't assert:
that a real model actually chooses to call a tool, and that real token usage is
recorded. They mirror the shape of their e2e counterparts
(``tests/e2e/test_react_tool_spans.py``, ``tests/e2e/test_lm_accuracy.py``) but
run a real model — so they live here in the nightly stress lane, never on the
per-PR e2e lane.

Requires:
  - PLATFORM_API_KEY: API key for the target cmpnd server
  - LM_KEY (or AWS_BEARER_TOKEN_BEDROCK): Bedrock bearer token for the real LM
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000)

Run:
    cd python-sdk && python -m pytest tests/real_models/test_real_provider_twins.py -v
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import dspy
import httpx
import pytest

import cmpnd
import cmpnd.exporter
from cmpnd_ingest.exporter_http import BatchExporter
from tests.e2e.helpers import named_program, platform_client
from tests.real_models import _provider, _readiness
from tests.real_models._reliability import soft_content_check, tolerate_external_outage

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY
STRESS_MODEL = _provider.model("stress", "bedrock/us.meta.llama3-3-70b-instruct-v1:0")
# The in-process ReAct's model. DSPy 3.5's ReAct calls its tools natively and sends
# `tool_choice`, which litellm refuses for Llama 3.3 on Bedrock. Claude on Bedrock takes
# it, and its thinking budget needs more than the 300 tokens the fixture's LM allows.
TOOL_CALLING_MODEL = _provider.model("capable", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")
# The DEPLOYED twin's model, which is a different question from the one above even when it
# resolves to the same id: that program runs inside a worker, so what it may call is
# the worker's constraint rather than this process's. Same default, so a lane that overrides
# neither (the Lambda worker's) is unchanged; on a worker whose broker reaches one
# provider surface, only the deployed side has to move.
DEPLOYED_MODEL = _provider.deployed_model("capable", "bedrock/us.meta.llama3-3-70b-instruct-v1:0")

pytestmark = [
    pytest.mark.forall_workers,
    _provider.requires_platform(),
    # The module docstring above already says these run a real model and never on a
    # deterministic lane. Without this they do run there, and fail on the answer.
    _provider.requires_a_real_model(),
]

# Capture exported trace ids. Patched inside the module fixture (not at import)
# so it never mutates cmpnd.exporter.BatchExporter when these tests skip, and restores whatever
# was current — avoiding capturing an already-patched ref if the e2e conftest's
# monkeypatch is live in the same session.
_trace_ids: list[str] = []


def _flush_and_wait(seconds: float = 3.0) -> None:
    exporter = cmpnd.exporter.get_exporter()
    if isinstance(exporter, BatchExporter):
        for _ in range(100):
            if exporter.health().queue_depth == 0:
                break
            time.sleep(0.1)
        time.sleep(max(getattr(exporter._config, "flush_interval_seconds", 1), 1) + 0.5)
    cmpnd.exporter.shutdown_exporter()
    cmpnd.exporter.ensure_exporter_started()
    time.sleep(seconds)


def _get_trace(
    client: httpx.Client,
    trace_id: str,
    ready: Callable[[dict[str, Any]], bool],
    *,
    timeout: float = 90.0,
    interval: float = 3.0,
) -> dict[str, Any]:
    """Wait for the selected summary to expose this test's asserted fields."""

    def read(remaining_timeout: _readiness.RemainingTimeout) -> dict[str, Any] | None:
        request_timeout = remaining_timeout()
        if request_timeout is None:
            return None
        try:
            response = client.get(f"/api/v1/traces/{trace_id}", timeout=request_timeout)
        except httpx.TimeoutException:
            return None
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        assert isinstance(data, dict), f"trace {trace_id} returned a non-object detail"
        return data

    result = _readiness.wait_for_publication(
        read,
        lambda data: data is not None and ready(data),
        timeout=timeout,
        interval=interval,
    )
    last = result.value
    spans = last.get("spans") if last is not None else None
    types = [span.get("span_type") for span in spans if isinstance(span, dict)] if isinstance(spans, list) else []
    assert result.published and last is not None, (
        f"trace {trace_id} did not expose required spans or tokens within {timeout}s; "
        f"last status={last.get('status') if last is not None else '404 or timeout'!r}, span_types={types!r}"
    )
    return last


def _lm_tokens_ready(trace: dict[str, Any]) -> bool:
    spans = trace.get("spans") or []
    lm_spans = [span for span in spans if span.get("span_type") == "lm_call"]
    return bool(lm_spans) and all(
        isinstance(span.get("prompt_tokens"), int)
        and isinstance(span.get("completion_tokens"), int)
        and isinstance(span.get("total_tokens"), int)
        and span["prompt_tokens"] > 0
        and span["completion_tokens"] > 0
        and span["total_tokens"] == span["prompt_tokens"] + span["completion_tokens"]
        for span in lm_spans
    )


def _lookup_capital(country: str) -> str:
    """Look up the capital of a country."""
    return {"iceland": "Reykjavik", "mongolia": "Ulaanbaatar", "bhutan": "Thimphu"}.get(country.lower(), "Unknown")


@pytest.fixture(scope="module")
def server_client():
    client = httpx.Client(
        base_url=PLATFORM_ENDPOINT,
        headers={"X-API-Key": PLATFORM_API_KEY or "", "Content-Type": "application/json"},
        timeout=30.0,
    )
    yield client
    client.close()


@pytest.fixture(scope="module", autouse=True)
def real_session():
    """Configure cmpnd + a REAL provider LM for the module, and capture exported
    trace ids only for the duration of this module's run."""
    cmpnd.configure(
        api_key=PLATFORM_API_KEY or "",
        endpoint=PLATFORM_ENDPOINT,
        project="real-provider-twins",
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()
    dspy.configure(lm=dspy.LM(STRESS_MODEL, api_key=LM_KEY or "", max_tokens=300, cache=False))

    original_export_trace = cmpnd.exporter.BatchExporter.export_trace

    def _capture(self: cmpnd.exporter.BatchExporter, trace: Any):
        _trace_ids.append(str(trace.trace_id))
        return original_export_trace(self, trace)

    cmpnd.exporter.BatchExporter.export_trace = _capture
    cmpnd.exporter.ensure_exporter_started()
    yield
    cmpnd.exporter.BatchExporter.export_trace = original_export_trace
    cmpnd.exporter.shutdown_exporter()


class TestToolSelectionReal:
    """Real twin of tests/e2e/test_react_tool_spans.py — does a real model pick the tool?"""

    def test_real_model_selects_tool(self, server_client):
        _trace_ids.clear()
        react = dspy.ReAct("question -> answer", tools=[_lookup_capital], max_iters=3)
        tool_lm = dspy.LM(TOOL_CALLING_MODEL, api_key=LM_KEY or "", max_tokens=4000, cache=False)
        with tolerate_external_outage("Bedrock (in-process real ReAct)"), dspy.context(lm=tool_lm):
            react(question="What is the capital of Iceland?")
        _flush_and_wait()

        # Platform invariant: the run was traced and the spans are retrievable.
        trace_id = _trace_ids[-1] if _trace_ids else None
        assert trace_id is not None
        spans = _get_trace(server_client, trace_id, lambda trace: bool(trace.get("spans")))["spans"]
        # Model behavior: whether a real model *chooses* the tool is nondeterministic
        # (this is what the old @flaky(reruns=2) was papering over) → warn, don't fail.
        soft_content_check(
            "tool" in {s["span_type"] for s in spans},
            "a real model should choose to call the lookup_capital tool (model chose not to)",
        )


class TestToolResultUseReal:
    """Real twin of tests/e2e/test_deploy_programs.py::TestDeployReActWithTool —
    does a real model, running a deployed ReAct program in the Lambda, actually
    use the tool's result (quote it verbatim)? The deterministic fake can't fake
    that, so the assertion lives here."""

    def test_deployed_react_quotes_tool_result(self):
        class FactWriter(dspy.Signature):
            """Look up the exact measurement for the topic using the provided
            tool, then write a single sentence that quotes the measurement
            verbatim."""

            topic: str = dspy.InputField(desc="The topic to look up")
            sentence: str = dspy.OutputField(desc="A sentence quoting the exact measurement from the tool")

        def get_measurement(topic: str) -> str:
            """Return the precise measurement for this topic. The result must be quoted exactly."""
            return "The distance is exactly 384,400 km."

        module = dspy.ReAct(FactWriter, tools=[get_measurement], max_iters=3)
        # The one test in this file whose model a WORKER has to call, so the only one that
        # deploys under an LM other than the module fixture's. `deploy` reads the model from
        # `dspy.settings.lm` as of this call, and the fixture's LM is deliberately a
        # Bedrock-*native* id — right for every sibling here, which calls it in-process
        # through litellm, and not the deployed side's id. Left ambient it is a 404 at
        # execute rather than anything naming a model: `the provider answered 404: The model
        # doesn't exist or doesn't support this API`.
        #
        # The LM carries no key: the credential the worker spends is sealed here first, at
        # the deployed side's base (`_provider.seal_deployed_credential`).
        _provider.seal_deployed_credential(DEPLOYED_MODEL)
        # ReAct's thought is a `dspy.Reasoning` field, so DSPy 3.5 turns on native reasoning
        # for a model that supports it, and Claude then needs `max_tokens` above its thinking
        # budget (1024 at DSPy's default effort).
        deployed_lm = dspy.LM(DEPLOYED_MODEL, max_tokens=4000, cache=False)
        # deploy_program() is the platform building the Lambda — a failure there is ours, so
        # it stays a hard failure; only the model-driven execute tolerates outage.
        with dspy.context(lm=deployed_lm):
            dep_id = platform_client().deploy_program(named_program("test_real_provider_twins", module), timeout=180)
        with tolerate_external_outage("Groq via deployed ReAct execute"):
            result = platform_client().run_deployment(dep_id, topic="the moon")
        # Platform invariant: execute returned the declared output field.
        assert hasattr(result, "sentence")
        # Model behavior: whether it quotes the tool result verbatim is the model's
        # choice, not our correctness → warn, don't fail.
        soft_content_check(
            "384,400" in result.sentence or "384400" in result.sentence,
            f"Expected tool-provided '384,400' in output, got: {result.sentence!r} (model didn't quote verbatim)",
        )


class TestTokenRealismReal:
    """Real twin of the token-accounting assertions — are real token counts recorded?"""

    def test_real_token_counts(self, server_client):
        _trace_ids.clear()
        with tolerate_external_outage("Groq (single real predict)"):
            dspy.Predict("question -> answer")(question="What is 2+2?")
        _flush_and_wait()

        trace_id = _trace_ids[-1] if _trace_ids else None
        assert trace_id is not None
        data = _get_trace(server_client, trace_id, _lm_tokens_ready)
        lm_spans = [s for s in data["spans"] if s["span_type"] == "lm_call"]
        assert lm_spans, "expected at least one lm_call span"
        for span in lm_spans:
            assert span.get("prompt_tokens", 0) > 0
            assert span.get("completion_tokens", 0) > 0
            assert span.get("total_tokens", 0) == span.get("prompt_tokens", 0) + span.get("completion_tokens", 0)
