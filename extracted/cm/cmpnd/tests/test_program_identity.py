"""A program id in the config rides every trace and optimization run the SDK sends.

The id is server-issued and the SDK only carries it: ``CMPND_PROGRAM_ID``, which a
worker sets for the kernel, names it, and an explicit id stands in for it in tests. The shape is
checked once at configure time, and every body that can declare a program carries
it beside the signature hash. When nothing names
one the key is absent from the wire, never ``null``, so an undeclared trace reads
exactly as it did before ids existed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest import mock

import dspy
import pytest
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import configuration, identity, models
from cmpnd.optimizers.tracker import OptimizationTracker
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, span_body, trace_finalize_body, trace_start_body
from tests import _traced_run

DECLARED = "p_0123456789Ab"
OTHER = "p_ZYXWVUTSRQ98"


def _declare(program_id: str, endpoint: str | None = None) -> configuration.Config:
    """Configure with a program id, standing in for the one a worker passes through ``CMPND_PROGRAM_ID``."""
    return configuration._configure("ck_test", endpoint, None, program_id)


@pytest.fixture(autouse=True)
def _clean_configuration(monkeypatch):
    configuration._config = None
    monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
    yield
    configuration._config = None


class TestShape:
    @pytest.mark.parametrize("value", [DECLARED, "p_000000000000", "p_zzzzzzzzzzzz"])
    def test_a_server_issued_id_is_accepted_unchanged(self, value):
        assert identity.validate_program_id(value) == value
        assert identity.is_program_id(value)

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "p_",
            "p_0123456789A",
            "p_0123456789Abc",
            "d_0123456789Ab",
            "P_0123456789Ab",
            "p_0123456789A!",
            " " + DECLARED,
        ],
    )
    def test_anything_else_is_refused(self, value):
        assert not identity.is_program_id(value)
        with pytest.raises(ValueError, match="give a program name instead"):
            identity.validate_program_id(value)

    def test_a_legacy_signature_hash_is_not_an_id(self):
        assert not identity.is_program_id("-4211322817460612345")
        assert not identity.is_program_id("c58d3b1f0a2e4d6c")


class TestConfigure:
    def test_unset_by_default(self):
        assert cmpnd.configure(api_key="ck_test").program_id is None

    def test_environment(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", DECLARED)
        assert cmpnd.configure(api_key="ck_test").program_id == DECLARED

    def test_an_explicit_id_wins_over_the_environment(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", OTHER)
        assert _declare(DECLARED).program_id == DECLARED

    def test_a_malformed_id_is_refused_at_configure(self):
        with pytest.raises(ValueError, match="program_id"):
            _declare("my-program")
        assert configuration.get_config() is None

    def test_a_malformed_environment_value_is_refused_naming_the_variable(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", "my-program")
        with pytest.raises(ValueError, match="CMPND_PROGRAM_ID"):
            cmpnd.configure(api_key="ck_test")

    def test_an_empty_environment_value_means_unset(self, monkeypatch):
        monkeypatch.setenv("CMPND_PROGRAM_ID", "")
        assert cmpnd.configure(api_key="ck_test").program_id is None

    def test_a_config_built_directly_is_checked_too(self):
        with pytest.raises(ValueError, match="program_id"):
            configuration.Config(api_key="ck_test", program_id="nope")


T0 = datetime(2026, 1, 2, tzinfo=timezone.utc)


def _draft() -> TraceDraft:
    return TraceDraft(module_class="Answer")


class TestTraceWire:
    def test_a_declared_id_rides_start_and_batch_with_no_hash(self):
        _declare(DECLARED)
        trace = _draft().start(at=T0)

        start = trace_start_body(trace.start_record())
        full = completed_trace_body(trace.end(at=T0))
        for body in (start, full):
            # The started fact carries it, so a retry or a finalize after a
            # reconfigure sends the id the trace started with.
            assert body["started_fact"]["program_id"] == DECLARED
            assert "program_id" not in body
            assert "program_signature_hash" not in body
            assert "program_signature_hash" not in body["started_fact"]

    def test_an_undeclared_trace_omits_the_key_everywhere(self):
        cmpnd.configure(api_key="ck_test")
        trace = _draft().start(at=T0)

        for body in (trace_start_body(trace.start_record()), completed_trace_body(trace.end(at=T0))):
            assert "program_id" not in body
            assert "program_id" not in body["started_fact"]

    def test_finalize_does_not_restate_creation(self):
        _declare(DECLARED)
        trace = _draft().start(at=T0)
        assert "program_id" not in trace_finalize_body(trace.end(at=datetime(2026, 1, 2, 0, 0, 1, tzinfo=timezone.utc)))

    def test_the_draft_takes_the_id_when_it_is_made(self):
        _declare(DECLARED)
        draft = _draft()
        _declare(OTHER)
        assert trace_start_body(draft.start(at=T0).start_record())["started_fact"]["program_id"] == DECLARED

    def test_spans_carry_the_declared_program_id(self):
        _declare(DECLARED)
        span = _draft().start(at=T0).open_span("Predict", models.SpanType.MODULE)
        assert span_body(span.close())["program_id"] == DECLARED


UNREACHABLE = "http://127.0.0.1:9"


class TestCallbackStamping:
    def _run(self):
        lm = DummyLM([{"answer": "4"}])
        _, exported = _traced_run.run(dspy.Predict("question -> answer"), lm, dspy.ChatAdapter(), question="2+2?")
        assert exported.traces
        return exported.traces[0]

    def test_a_traced_program_carries_the_configured_id(self):
        _declare(DECLARED, UNREACHABLE)
        trace = self._run()
        assert trace.started.program_id == DECLARED
        assert completed_trace_body(trace)["started_fact"]["program_id"] == DECLARED

    def test_a_traced_program_without_an_id_sends_none(self):
        cmpnd.configure(api_key="ck_test", endpoint=UNREACHABLE)
        trace = self._run()
        assert "program_id" not in completed_trace_body(trace)["started_fact"]

    def test_a_scoped_callback_stamps_its_own_id_not_the_global_one(self):
        _declare(OTHER, UNREACHABLE)
        own = configuration.Config(api_key="ck_client", endpoint=UNREACHABLE, program_id=DECLARED)
        capture = _traced_run.CaptureExporter()
        # A client's callback publishes through the pool keyed by its own config.
        with mock.patch("cmpnd._exporter_pool.ensure_exporter_started", autospec=True, return_value=capture):
            callback = _traced_run.make_callback(own_config=own)
            with dspy.context(lm=DummyLM([{"answer": "4"}]), adapter=dspy.ChatAdapter(), callbacks=[callback]):
                dspy.Predict("question -> answer")(question="2+2?")
        assert capture.traces
        assert capture.traces[0].started.program_id == DECLARED


class TestOptimizationRunWire:
    def test_a_declared_id_rides_the_run_upsert(self):
        _declare(DECLARED)
        tracker = OptimizationTracker(optimizer_type="gepa", program_name="Answer")
        body = tracker.to_api_dict()
        assert body["program_id"] == DECLARED
        assert "program_signature_hash" not in body

    def test_an_undeclared_run_omits_the_key(self):
        cmpnd.configure(api_key="ck_test")
        assert "program_id" not in OptimizationTracker(optimizer_type="gepa", program_name="Answer").to_api_dict()

    def test_the_tracker_snapshots_the_id_at_construction(self):
        _declare(DECLARED)
        tracker = OptimizationTracker(optimizer_type="gepa", program_name="Answer")
        _declare(OTHER)
        assert tracker.to_api_dict()["program_id"] == DECLARED
