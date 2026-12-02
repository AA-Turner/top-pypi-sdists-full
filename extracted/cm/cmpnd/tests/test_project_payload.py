"""Unit tests verifying every outgoing payload shape reports its projects."""

from __future__ import annotations

import uuid

import pytest

import cmpnd
from cmpnd import context
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import OpenSpan, TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, span_body, trace_finalize_body, trace_start_body


@pytest.fixture(autouse=True)
def reset_config():
    """Reset SDK config between tests so module-global state doesn't leak."""
    yield
    import cmpnd.configuration

    cmpnd.configuration._config = None


def _project_label(draft: TraceDraft) -> object:
    """The ``project`` label the start's metadata fact carries, or None."""
    body = trace_start_body(draft.start().start_record())
    for legacy in ("project", "project_tags"):
        assert legacy not in body
    return body["metadata_facts"][0]["labels"]["set"].get("project")


def _untraced_span() -> OpenSpan:
    """A span opened outside any trace, which takes the configured context."""
    context.clear_context()
    return context.create_child_span("n", SpanType.PREDICT)


class TestTraceProjectLabel:
    """A trace reports its projects only as the ``project`` label."""

    def test_the_label_holds_the_configured_projects(self):
        cmpnd.configure(api_key="ct_test", project_tags=["dspy-docs", "react-test"])
        assert _project_label(TraceDraft(module_class="p")) == ["dspy-docs", "react-test"]

    def test_a_single_project(self):
        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        assert _project_label(TraceDraft(module_class="p")) == ["rag-v1"]

    def test_no_label_when_unset(self):
        cmpnd.configure(api_key="ct_test")
        assert _project_label(TraceDraft(module_class="p")) is None

    def test_no_label_when_config_is_absent(self):
        import cmpnd.configuration

        cmpnd.configuration._config = None
        assert _project_label(TraceDraft(module_class="p")) is None

    def test_no_body_carries_the_legacy_fields(self):
        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        trace = TraceDraft(module_class="p").start()
        completed = trace.end()
        bodies = (
            trace_start_body(trace.start_record()),
            completed_trace_body(completed),
            trace_finalize_body(completed),
        )
        for body in bodies:
            assert "project" not in body
            assert "project_tags" not in body


class TestSpanCarriesNoProject:
    def test_a_span_body_carries_no_labels(self):
        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        d = span_body(_untraced_span().close())
        for key in ("project", "project_tags", "tags"):
            assert key not in d


class TestEvalProjectStamping:
    def test_eval_run_has_project_tags(self):
        from cmpnd.models import EvalRunBuilder

        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        run = EvalRunBuilder(eval_run_id=uuid.uuid4())
        d = run.to_api_dict()
        assert d["project"] == "rag-v1"
        assert d["project_tags"] == ["rag-v1"]

    def test_eval_run_has_none_when_unset(self):
        from cmpnd.models import EvalRunBuilder

        cmpnd.configure(api_key="ct_test")
        run = EvalRunBuilder(eval_run_id=uuid.uuid4())
        d = run.to_api_dict()
        assert d["project"] is None
        assert d["project_tags"] == []


class TestOptimizationProjectStamping:
    def test_run_to_api_dict_has_project_tags(self):
        from cmpnd.optimizers.tracker import OptimizationTracker

        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        tracker = OptimizationTracker(
            optimizer_type="GEPA",
            program_name="p",
        )
        d = tracker.to_api_dict()
        assert d["project"] == "rag-v1"
        assert d["project_tags"] == ["rag-v1"]

    def test_run_has_none_when_unset(self):
        from cmpnd.optimizers.tracker import OptimizationTracker

        cmpnd.configure(api_key="ct_test")
        tracker = OptimizationTracker(
            optimizer_type="GEPA",
            program_name="p",
        )
        d = tracker.to_api_dict()
        assert d["project"] is None
        assert d["project_tags"] == []


class TestProjectSnapshotSemantic:
    """Regression test: project_tags should be snapshotted when a draft or run is
    made, not read lazily when its body is built. A reconfigure between construction
    and serialization must NOT relabel queued work."""

    def test_trace_project_tags_is_snapshot_at_construction(self):
        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        trace = TraceDraft(module_class="p")

        # Reconfigure AFTER construction
        cmpnd.configure(api_key="ct_test", project_tags="rag-v2")

        # The trace should still report rag-v1 — snapshotted at construction
        assert _project_label(trace) == ["rag-v1"]

    def test_eval_run_project_tags_is_snapshot_at_construction(self):
        from cmpnd.models import EvalRunBuilder

        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        run = EvalRunBuilder(eval_run_id=uuid.uuid4())
        cmpnd.configure(api_key="ct_test", project_tags="rag-v2")
        assert run.to_api_dict()["project"] == "rag-v1"
        assert run.to_api_dict()["project_tags"] == ["rag-v1"]

    def test_optimization_run_project_tags_is_snapshot_at_construction(self):
        from cmpnd.optimizers.tracker import OptimizationTracker

        cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="p")
        cmpnd.configure(api_key="ct_test", project_tags="rag-v2")
        assert tracker.to_api_dict()["project"] == "rag-v1"
        assert tracker.to_api_dict()["project_tags"] == ["rag-v1"]
