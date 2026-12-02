"""A DSPy ``TypeSafe`` decision call is an LM call.

``dspy.clients.typesafe.TypeSafe`` asks a System One model questions about a state. It
spends tokens and records an LM-shaped history entry, but it is not a ``dspy.BaseLM``, so
DSPy's ``with_callbacks`` hands its calls to ``on_module_start``. The callback recognizes
the client and records an LM span with a usage observation, as it does for a chat call.
Called outside any program, as these cases call it, the decision call roots a one-span
trace of its own, as any LM call with no trace in its context does, and the span reaches
serve in that trace's body.

Each case runs DSPy's own ``TypeSafe.__call__`` under DSPy's own callback dispatch. Only
the network step is a stand-in: a ``typesafe_sdk`` module whose client answers from a
fixture.
"""

from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest import mock

import pytest

from cmpnd import models
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd_ingest.bodies import completed_trace_body
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace

dspy = pytest.importorskip("dspy")
typesafe = pytest.importorskip("dspy.clients.typesafe", reason="this DSPy has no TypeSafe decision client")


class _RecordingExporter:
    def __init__(self) -> None:
        self.spans: list[ClosedSpan] = []
        self.traces: list[CompletedTrace] = []

    def export_span(self, span: ClosedSpan) -> None:
        self.spans.append(span)

    def export_trace(self, trace: CompletedTrace) -> None:
        self.traces.append(trace)


class _Client:
    """`typesafe_sdk.TypeSafeClient`, answering every turn with one decision.

    The test environment does not install `typesafe-sdk`, so this copies the
    signatures of 0.7.5's constructor and `system_one` by hand. Neither takes
    `**kwargs`, so a call the real client would reject raises here too.
    """

    constructed: list[dict[str, Any]] = []

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        retry: Any = None,
        timeout: Any = None,
        headers: Any = None,
        transport: Any = None,
        http_client: Any = None,
        base_url: str | None = None,
        compression: Any = None,
    ) -> None:
        _Client.constructed.append({"api_key": api_key, "model": model, "timeout": timeout, "base_url": base_url})

    def __enter__(self) -> _Client:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def system_one(
        self,
        state: Any,
        questions: Any,
        *,
        model: str | None = None,
        assets: Any = None,
        retry: Any = None,
        timeout: Any = None,
        extra_headers: Any = None,
        extra_body: Any = None,
        response_model: Any = None,
    ) -> Any:
        return SimpleNamespace(
            model="jev-1.14.0",
            usage=SimpleNamespace(input_tokens=31, output_tokens=2),
            answers={"grounded": SimpleNamespace(noul="yes", confidence=0.9)},
        )


@pytest.fixture(autouse=True)
def _sdk_configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    _Client.constructed.clear()
    stand_in = ModuleType("typesafe_sdk")
    stand_in.TypeSafeClient = _Client  # pyright: ignore[reportAttributeAccessIssue]
    with mock.patch.dict(sys.modules, {"typesafe_sdk": stand_in}):
        yield
    clear_context()


def _spans_of(client: Any) -> list[dict[str, Any]]:
    """The spans the decision call sends, as they go on the wire."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = _RecordingExporter()
    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        dspy.context(callbacks=[callback]),
    ):
        answers = client(state="the reply cites its source", questions={"grounded": "Is it grounded?"})
    assert answers == {"grounded": {"noul": "yes", "confidence": 0.9}}
    assert recorder.spans == [], "a span outside any trace was sent on its own"
    (trace,) = recorder.traces
    body: dict[str, Any] = completed_trace_body(trace)
    assert all(span["trace_id"] == body["trace_id"] for span in body["spans"])
    return body["spans"]


def test_a_decision_call_records_an_lm_span_with_its_usage():
    spans = _spans_of(typesafe.TypeSafe("jev-latest", cache=False))

    assert [span["span_type"] for span in spans] == [models.SpanType.LM_CALL.value]
    assert spans[0]["parent_span_id"] is None
    assert [kwargs["model"] for kwargs in _Client.constructed] == ["jev-latest"]
    observation = spans[0]["lm_usage"]
    assert observation["usage_reported"] is True
    assert observation["prompt_tokens"] == 31
    assert observation["completion_tokens"] == 2
    assert observation["model_reported"] == "jev-1.14.0"
    # The protocol it spoke, which the token field names alone would call chat.
    assert observation["usage_dialect"] == "system_one"
    # System One serves nothing from a cache, so the whole prompt is fresh input, as
    # credentialed egress records the same call.
    assert observation["prompt_inclusion"] == "excludes_cache_reads"
    assert observation["fresh_input_tokens"] == 31


def test_a_decision_call_keeps_the_brokers_join_key():
    """A brokered client puts the broker's `egress_call_id` on its response, and the
    observation carries it, so serve joins the span to egress's record of the call."""

    class Brokered(typesafe.TypeSafe):
        @staticmethod
        def _response(response: Any) -> dict[str, Any]:
            return {**typesafe.TypeSafe._response(response), "egress_call_id": "egc_judge"}

    spans = _spans_of(Brokered("jev-latest", cache=False))

    assert spans[0]["lm_usage"]["egress_call_id"] == "egc_judge"
