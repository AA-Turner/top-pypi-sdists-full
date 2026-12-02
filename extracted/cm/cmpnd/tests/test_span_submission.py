"""Self-contained span records keep their context across creation and delivery."""

from __future__ import annotations

import gc
import gzip
import json
import threading
import weakref
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import httpx
import pytest

from cmpnd import context
from cmpnd.callback import CmpndCallback
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import StartedTrace, TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, span_body, span_start_body, trace_finalize_body, trace_start_body
from tests._lifecycle import lone_span

NOW = datetime(2020, 1, 2, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def clean_context():
    context.clear_context()
    yield
    context.clear_context()


def _trace(**kwargs) -> StartedTrace:
    return TraceDraft(**kwargs).start(at=NOW)


def _exporter(handler, **kwargs):
    config = Config(api_key="test", endpoint="http://test", **kwargs)
    exporter = BatchExporter(config, transport=httpx.MockTransport(handler))
    return exporter


def _trace_labels(trace: dict) -> dict:
    """The labels a trace body's metadata facts set, applied in order."""
    labels: dict = {}
    for fact in trace.get("metadata_facts", []):
        labels.update(fact.get("labels", {}).get("set", {}))
    return labels


def _requests():
    requests = []

    def handler(request):
        if "/programs/by-name/" in request.url.path:
            return httpx.Response(200, json={"program_id": "p_0123456789Ab"})
        content = (
            gzip.decompress(request.content) if request.headers.get("Content-Encoding") == "gzip" else request.content
        )
        body = json.loads(content)
        # A /traces body is a list of traces. Each one is recorded on its own.
        for record in body if isinstance(body, list) else [body]:
            requests.append((request.url.path, record))
        return httpx.Response(200, json={"status": "ok"})

    return requests, handler


def test_a_span_carries_its_trace_context():
    draft = TraceDraft(
        program_id="p_0123456789Ab",
        deployment_id="d_0123456789Ab",
        deployment_run_id="dr_0123456789Ab",
        optimization_run_id="op_0123456789Ab",
        eval_run_id="ev_0123456789Ab",
        compiled_from_run_id="op_ABCDEFGHIJKL",
        project_tags=["before"],
        tags={"source": "trace"},
    )
    trace = draft.start(at=NOW)
    context.set_current_trace(trace)
    span = context.create_child_span("manual", SpanType.TOOL)
    assert draft.project_tags is not None
    draft.project_tags.append("later")
    draft.tags["source"] = "later"
    draft.program_id = "p_ABCDEFGHIJKL"
    body = span_body(span.close())
    assert body["schema_version"] == 1
    assert not {"project", "project_tags", "tags"} & body.keys()
    assert body["program_id"] == "p_0123456789Ab"
    for key in ("deployment_id", "deployment_run_id", "optimization_run_id", "eval_run_id", "compiled_from_run_id"):
        assert body[key] == getattr(trace.started, key)


def test_standalone_lm_has_ids_time_and_explicit_missing_usage():
    body = span_body(lone_span("direct", SpanType.LM_CALL).close())
    assert body["trace_id"] and body["start_time"]
    assert not {"project", "project_tags", "tags"} & body.keys()
    usage = body["lm_usage"]
    assert usage["schema_version"] == 1 and usage["usage_reported"] is False
    assert usage["prompt_tokens"] is None and usage["completion_tokens"] is None


def test_span_is_frozen_at_close_including_nested_content_and_usage():
    requests, handler = _requests()
    exporter = _exporter(handler)
    span = lone_span("lm", SpanType.LM_CALL, inputs={"nested": ["before"]})
    closed = span.close()
    exporter.export_span(closed)
    expected = span_body(closed)
    span.inputs["nested"].append("later")
    span.lm_usage.prompt_tokens = 100
    exporter._flush_batch(exporter._drain_pending())
    assert requests[0][1]["spans"] == [expected]


def test_span_first_resolution_survives_finalize_overtaking_detail():
    requests, handler = _requests()
    exporter = _exporter(handler)
    trace = _trace(declared_name="answer")
    context.set_current_trace(trace)
    exporter.export_span(context.create_child_span("manual", SpanType.TOOL).close())
    completed = trace.end(at=NOW)
    exporter.export_trace_finalize(completed)
    queued = exporter._drain_pending()
    exporter._flush_batch([item for item in queued if item.item_type == "trace_finalize"])
    exporter._flush_batch([item for item in queued if item.item_type == "span"])
    exporter.export_trace(completed)
    exporter._flush_batch(exporter._drain_pending())
    span_body = next(body["spans"][0] for path, body in requests if path.endswith("/spans"))
    trace_body = next(body for path, body in requests if path == "/api/v1/traces")
    assert span_body["program_id"] == trace_body["started_fact"]["program_id"] == "p_0123456789Ab"


def test_once_per_trace_resolution_failure_cannot_reattribute_late_span(monkeypatch):
    requests, handler = _requests()
    exporter = _exporter(handler)
    trace = _trace(declared_name="answer")
    context.set_current_trace(trace)
    exporter.export_span(context.create_child_span("first", SpanType.TOOL).close())

    async def unreachable(*args, **kwargs) -> None:
        return None

    with monkeypatch.context() as patch:
        patch.setattr(exporter, "_resolve_program_name_async", unreachable)
        exporter._flush_batch(exporter._drain_pending())
    exporter._program_names.settle("answer", "p_0123456789Ab")
    exporter.export_span(context.create_child_span("later", SpanType.TOOL).close())
    exporter.export_trace(trace.end(at=NOW))
    exporter._flush_batch(exporter._drain_pending())
    for _, body in requests:
        assert body.get("program_id") is None
        assert body.get("started_fact", {}).get("program_id") is None
        assert all(span.get("program_id") is None for span in body.get("spans", []))


def test_a_span_queued_and_carried_by_its_trace_is_sent_once():
    requests, handler = _requests()
    exporter = _exporter(handler)
    trace = _trace(program_id="p_0123456789Ab", tags={"a": "before"})
    context.set_current_trace(trace)
    closed = context.create_child_span("manual", SpanType.TOOL).close()
    exporter.export_span(closed)
    expected = span_body(closed)
    exporter.export_trace(trace.end([closed], at=NOW))
    exporter._flush_batch(exporter._drain_pending())
    assert len(requests) == 1
    assert requests[0][1]["spans"] == [expected]


def test_outer_version_stays_outside_the_facts():
    trace = _trace()
    start = trace_start_body(trace.start_record())
    completed = trace.end(at=NOW)
    for body in (start, completed_trace_body(completed), trace_finalize_body(completed)):
        assert body["schema_version"] == 1
        assert "schema_version" not in body.get("started_fact", {})
        assert "schema_version" not in body.get("completion_fact", {})
    assert completed_trace_body(completed)["started_fact"] == start["started_fact"]


def test_start_seals_name_decision_before_first_span_or_export():
    requests, handler = _requests()
    names = []

    def named_handler(request):
        if "/programs/by-name/" in request.url.path:
            names.append(request.url.path.rsplit("/", 1)[-1])
        return handler(request)

    exporter = _exporter(named_handler)
    draft = TraceDraft(declared_name="original")
    trace = draft.start(at=NOW)
    draft.declared_name = "later"
    draft.generated_name = "also-later"
    context.set_current_trace(trace)
    exporter.export_span(context.create_child_span("manual", SpanType.TOOL).close())
    exporter.export_trace_start(trace.start_record())
    exporter._flush_batch(exporter._drain_pending())
    assert names == ["original"]
    assert all(
        body["started_fact"].get("program_id") == "p_0123456789Ab" for path, body in requests if path.endswith("/start")
    )


def test_absent_creation_refs_stay_absent_after_the_draft_changes():
    draft = TraceDraft(program_id=None)
    trace = draft.start(at=NOW)
    draft.program_id = "p_0123456789Ab"
    draft.deployment_id = "d_0123456789Ab"
    draft.deployment_run_id = "dr_0123456789Ab"
    for body in (trace_start_body(trace.start_record()), completed_trace_body(trace.end(at=NOW))):
        for name in ("program_id", "deployment_id", "deployment_run_id"):
            assert name not in body and name not in body["started_fact"]


def test_failed_start_does_not_block_self_contained_detail():
    requests, handler = _requests()

    def failing_start(request):
        if request.url.path.endswith("/start"):
            return httpx.Response(422, json={"error": "rejected start"})
        return handler(request)

    exporter = _exporter(failing_start)
    trace = _trace(declared_name="answer", project_tags=["reports"], tags={"owner": "caller"})
    context.set_current_trace(trace)
    exporter.export_trace_start(trace.start_record())
    exporter._flush_batch(exporter._drain_pending())
    exporter.export_span(context.create_child_span("manual", SpanType.TOOL).close())
    exporter._flush_batch(exporter._drain_pending())
    span = requests[-1][1]["spans"][0]
    assert span["program_id"] == "p_0123456789Ab"
    assert not {"project", "project_tags", "tags"} & span.keys()


def test_queue_drops_release_abandoned_trace_decisions():
    _, handler = _requests()
    exporter = _exporter(handler, max_queue_size=1)
    exporter.export_span(lone_span("occupy queue").close())
    # The span carries its trace's decision as create_child_span would give it, but the
    # trace never becomes the current trace. A contextvars snapshot taken while it was
    # current, by code outside the SDK, would hold the trace and its decision for as
    # long as the snapshot lives, which is not the queue's reference this test is about.
    trace = _trace(declared_name="abandoned")
    span = trace.open_span("dropped").close()
    decision = weakref.ref(trace.export_context)
    dropped = weakref.ref(span)
    exporter.export_span(span)
    assert exporter.health().dropped == 1
    del trace, span
    gc.collect()
    assert dropped() is None
    assert decision() is None


def test_concurrent_traces_keep_distinct_context_and_resolution():
    requests, handler = _requests()

    def named_handler(request):
        if "/programs/by-name/" in request.url.path:
            name = request.url.path.rsplit("/", 1)[-1]
            return httpx.Response(200, json={"program_id": "p_" + name * 12})
        return handler(request)

    exporter = _exporter(named_handler)
    barrier = threading.Barrier(2)

    def produce(name):
        trace = _trace(declared_name=name, project_tags=[name], tags={"producer": name})
        context.set_current_trace(trace)
        barrier.wait()
        exporter.export_span(context.create_child_span(name, SpanType.TOOL).close())
        context.clear_context()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(produce, ("a", "b")))
    exporter._flush_batch(exporter._drain_pending())
    spans = [body["spans"][0] for _, body in requests]
    assert len({span["trace_id"] for span in spans}) == 2
    for span in spans:
        name = span["name"]
        assert span["program_id"] == "p_" + name * 12
        assert not {"project", "project_tags", "tags"} & span.keys()


def test_callback_and_synthetic_tool_snapshot_at_beginning(monkeypatch):
    import dspy

    callback = CmpndCallback(
        own_config=Config(
            api_key="test",
            program_id="p_0123456789Ab",
            project_tags=["callback"],
            default_tags={"owner": "callback"},
        )
    )
    monkeypatch.setattr(callback, "_current_exporter", lambda: None)
    callback.on_module_start("root", dspy.Predict("question -> answer"), {"question": "hello"})
    trace = context.get_current_trace()
    root = context.get_current_span()
    started = span_start_body(root.content())
    assert not {"project", "project_tags", "tags"} & started.keys()
    assert started["program_id"] == "p_0123456789Ab"
    callback.on_interpreter_tool_call_start("tool", object(), {"tool_name": "llm_query", "kwargs": {}})
    callback.on_interpreter_tool_call_end("tool", "answer")
    synthetic = callback._trace_spans[str(trace.trace_id)][0]
    body = span_body(synthetic)
    assert not {"project", "project_tags", "tags"} & body.keys()
    assert body["trace_id"] == str(trace.trace_id)


def test_standalone_callback_keeps_creation_context_after_reconfiguration(monkeypatch):
    from dspy.utils.dummies import DummyLM

    requests, handler = _requests()
    exporter = _exporter(handler)
    config = Config(
        api_key="test",
        program_id="p_0123456789Ab",
        project_tags=["before"],
        default_tags={"source": "before", "optimization_phase": "caller-default"},
    )
    callback = CmpndCallback(own_config=config, optimization_phase="reflection")
    monkeypatch.setattr(callback, "_current_exporter", lambda: exporter)
    callback._active_optimization_run_id = "op_0123456789Ab"
    callback.on_lm_start("lm", DummyLM(["answer"]), {"prompt": "hello"})
    config.program_id = "p_ABCDEFGHIJKL"
    config.project_tags.append("later")
    config.default_tags["source"] = "later"
    callback._active_optimization_run_id = None
    callback.on_lm_end("lm", {"answer": "world"})
    exporter._flush_batch(exporter._drain_pending())
    trace = requests[0][1]
    span = trace["spans"][0]
    assert trace["started_fact"]["program_id"] == span["program_id"] == "p_0123456789Ab"
    # The trace keeps the labels the callback held when the call began.
    labels = _trace_labels(trace)
    assert labels["project"] == ["before"] and labels["source"] == "before"
    assert labels["cmpnd.optimization.phase"] == "reflection"
    assert span["attributes"]["optimization.role"]
    assert span["optimization_run_id"] == "op_0123456789Ab"
    assert span["lm_usage"]["usage_reported"] is False


def test_scoped_standalone_callback_does_not_adopt_global_program(monkeypatch):
    from cmpnd import configuration

    monkeypatch.setattr(configuration, "_config", Config(api_key="global", program_id="p_ABCDEFGHIJKL"))
    callback = CmpndCallback(own_config=Config(api_key="scoped"))
    span = callback._new_span("standalone", SpanType.LM_CALL)
    assert "program_id" not in span_body(span.close())


def test_callback_snapshots_hosted_context_before_execution(monkeypatch):
    import dspy

    producer = {
        "program_id": "p_0123456789Ab",
        "deployment_id": "d_0123456789Ab",
        "deployment_run_id": "dr_0123456789Ab",
        "optimization_run_id": "op_0123456789Ab",
        "eval_run_id": "ev_0123456789Ab",
        "compiled_from_run_id": "op_ABCDEFGHIJKL",
        "project_tags": [],
        "tags": {"source": "caller", "caller_only": "default"},
        "metadata": {"request": "accepted"},
    }
    callback = CmpndCallback(
        own_config=Config(api_key="test", project_tags=["authored"], default_tags={"source": "authored"}),
        producer_context=producer,
    )
    producer["program_id"] = "p_ABCDEFGHIJKL"
    producer["tags"]["source"] = "later"
    producer["metadata"]["request"] = "later"
    monkeypatch.setattr(callback, "_current_exporter", lambda: None)
    monkeypatch.setattr(
        "cmpnd.program_naming.generated_program_name", lambda *_: pytest.fail("known producer program generated a name")
    )
    callback.on_module_start("root", dspy.Predict("question -> answer"), {"question": "hello"})
    trace = context.get_current_trace()
    span = context.get_current_span()
    assert trace.label_map()["request"] == "accepted"
    body = span_start_body(span.content())
    assert not {"project", "project_tags", "tags"} & body.keys()
    # The trace reports its tags as labels.
    labels = trace.label_map()
    assert (labels["source"], labels["caller_only"]) == ("caller", "default")
    for name in (
        "program_id",
        "deployment_id",
        "deployment_run_id",
        "optimization_run_id",
        "eval_run_id",
        "compiled_from_run_id",
    ):
        assert body[name] == getattr(trace.started, name)
    assert body["program_id"] == "p_0123456789Ab"


def test_direct_manual_span_reads_scoped_producer_context_without_config_mutation(monkeypatch):
    from cmpnd import configuration

    config = Config(
        api_key="test", program_id="p_ABCDEFGHIJKL", project_tags=["default"], default_tags={"source": "default"}
    )
    monkeypatch.setattr(configuration, "_config", config)
    encoded = json.dumps(
        {
            "program_id": "p_0123456789Ab",
            "deployment_run_id": "dr_0123456789Ab",
            "project_tags": [],
            "tags": {"source": "caller", "override": "caller"},
        }
    )
    with context.producer_context(encoded):
        span = context.create_child_span("manual", SpanType.UNKNOWN)
    body = span_body(span.close())
    assert body["program_id"] == "p_0123456789Ab" and body["deployment_run_id"] == "dr_0123456789Ab"
    assert not {"project", "project_tags", "tags"} & body.keys()
    assert config.program_id == "p_ABCDEFGHIJKL" and config.project_tags == ["default"]


def test_manual_span_without_trace_carries_current_optimization_reference():
    context.set_current_optimization_run_id("op_0123456789Ab")
    span = context.create_child_span("manual", SpanType.TOOL)
    context.set_current_optimization_run_id(None)
    assert span_body(span.close())["optimization_run_id"] == "op_0123456789Ab"


def test_run_labels_override_process_defaults_and_phase_overrides_both(monkeypatch):
    import dspy

    callback = CmpndCallback(
        own_config=Config(api_key="test", default_tags={"source": "authored", "default_only": "kept"}),
        optimization_phase="reflection",
        producer_context={
            "tags": {"source": "caller", "optimization_phase": "caller", "caller_only": "default"},
            "metadata": {"source": "caller", "caller_only": "default"},
        },
    )
    monkeypatch.setattr(callback, "_current_exporter", lambda: None)
    callback.on_module_start("root", dspy.Predict("question -> answer"), {"question": "hello"})
    labels = context.get_current_trace().label_map()
    assert {key: labels[key] for key in ("source", "default_only", "caller_only")} == {
        "source": "caller",
        "default_only": "kept",
        "caller_only": "default",
    }
    # The callback's phase is the trace's phase label, and the run's legacy phase tag
    # never becomes a label.
    assert labels["cmpnd.optimization.phase"] == "reflection"
    assert "optimization_phase" not in labels
    context.clear_context()


def test_deployment_run_tag_overrides_process_default_tag_on_the_trace(monkeypatch):
    import dspy

    from cmpnd import configuration

    config = Config(api_key="test", default_tags={"env": "prod", "team": "search"})
    monkeypatch.setattr(configuration, "_config", config)
    producer = {"deployment_run_id": "dr_0123456789Ab", "tags": {"env": "canary"}}
    want = {"env": "canary", "team": "search"}

    callback = CmpndCallback(own_config=config, producer_context=producer)
    monkeypatch.setattr(callback, "_current_exporter", lambda: None)
    callback.on_module_start("root", dspy.Predict("question -> answer"), {"question": "hello"})
    labels = context.get_current_trace().label_map()
    assert {key: labels[key] for key in want} == want
    assert "tags" not in span_start_body(context.get_current_span().content())
    context.clear_context()

    with context.producer_context(json.dumps(producer)):
        manual = context.create_child_span("manual", SpanType.UNKNOWN)
    assert "tags" not in span_body(manual.close())
