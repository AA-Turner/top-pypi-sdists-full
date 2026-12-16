"""Unit tests for ``cmpnd.Client`` — scoped, membership-based tracing.

These model the acceptance cases stated on the client's tracking issue: a
``Client`` traces only what runs through ``run_program`` / ``optimize_program``,
carries its own config independent of the process-global one that
``auto_instrument`` reads, and never disturbs that global path. Each case's
assertion is the trailing comment in the issue: a program "traces context-X"
(one recorded trace carrying ``project_tags == ['context-X']``) or "traces
nothing" (no new program-rooted trace recorded).

The harness is hermetic — a real ``dspy.Predict`` under the deterministic fake
LM, exporting into an in-memory ``RecordingExporter`` — so membership and tag
attribution are observed end to end with no server. The optimization cases drive
a stub optimizer whose ``compile`` runs real rollouts through the student, which
is what carries the client's scope into the eval work; the GEPA-rooted summary
trace that needs serve is covered by the e2e suite, not here.
"""

from __future__ import annotations

import inspect
import json
import threading
from typing import Any
from unittest import mock
from uuid import uuid4

import dspy
import httpx
import litellm
import pytest

import cmpnd
from cmpnd import configuration, context
from cmpnd_ingest.endpoints import Endpoints
from tests._lifecycle import module_class, projects
from tests.e2e import fake_lm

pytest.importorskip("dspy")

# The addresses of a client made with endpoint="http://x", which the client passes on.
_X = Endpoints("http://x")


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class RecordingExporter:
    """Captures every trace the callbacks export, newest last."""

    def __init__(self) -> None:
        self.traces: list[Any] = []
        self.spans: list[Any] = []
        self.trace_starts: list[Any] = []
        self.flushes: int = 0

    def start(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    def export_trace(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_trace_start(self, trace: Any) -> None:
        self.trace_starts.append(trace)

    def export_span(self, span: Any) -> None:
        self.spans.append(span)

    def flush(self, timeout: float = 5.0) -> bool:
        self.flushes += 1
        return True


def _metric(gold: Any, pred: Any, trace: Any = None, pred_name: Any = None, pred_trace: Any = None) -> float:
    # GEPA requires a five-argument metric.
    return 1.0


def _fake_lm() -> dspy.LM:
    return dspy.LM(fake_lm.FAKE_MODEL, cache=False)


@pytest.fixture(autouse=True)
def _provider():
    """Register the deterministic fake LM; restore litellm afterwards."""
    saved = list(litellm.custom_provider_map)
    fake_lm.register()
    try:
        yield
    finally:
        litellm.custom_provider_map = saved


@pytest.fixture(autouse=True)
def _clean_slate():
    """No ambient config, no global instrumentation, a known LM, in and out."""
    configuration._config = None
    saved_callbacks = list(dspy.settings.callbacks or [])
    dspy.settings.configure(callbacks=[], lm=_fake_lm())
    try:
        yield
    finally:
        if hasattr(cmpnd, "de_instrument"):
            cmpnd.de_instrument()
        context.clear_context()
        configuration._config = None
        dspy.settings.configure(callbacks=saved_callbacks)
        from cmpnd import _exporter_pool, exporter

        exporter.shutdown_exporter()
        _exporter_pool._reset_for_tests()


@pytest.fixture
def recorder():
    """Route every callback's export into one in-memory recorder for the test.

    Patches both the global path (get_exporter / ensure_exporter_started) and the
    credential-keyed pool (BatchExporter) so a client resolves to the recorder
    whichever transport it selects — this fixture asserts tags, not destinations.
    """
    rec = RecordingExporter()
    with (
        mock.patch("cmpnd.exporter.get_exporter", return_value=rec),
        mock.patch("cmpnd.exporter.ensure_exporter_started", return_value=rec),
        mock.patch("cmpnd.exporter_http.BatchExporter", lambda config, transport=None: rec),
    ):
        yield rec


# --- observation helpers -------------------------------------------------


def _program_traces(rec: RecordingExporter) -> list[Any]:
    """The program-rooted traces, excluding any optimizer-rooted summary."""
    return [t for t in rec.traces if module_class(t) not in ("GEPA", "FakeOptimizer")]


def tags_seen(rec: RecordingExporter) -> list[tuple[str, ...]]:
    """The project-tag tuple of each program-rooted trace, in export order."""
    return [projects(t) for t in _program_traces(rec)]


def bare_predict(question: str = "What is the capital of France?") -> Any:
    """A DSPy call that does NOT pass through a client — bare instrumentation only."""
    return dspy.Predict(CapitalQA)(question=question)


class FakeOptimizer:
    """A stand-in optimizer whose ``compile`` runs real student rollouts.

    ``optimize_program`` must carry the client's scope into the compile, so the
    rollouts a real optimizer would run get traced on the client's account. This
    stub makes that observable without serve: each ``student(...)`` call is an
    ordinary DSPy module call the client callback records.
    """

    def __init__(self, rollouts: int = 1) -> None:
        self._rollouts = rollouts
        # The GEPA class patch injects tracking here; a scoped optimizer reads it.
        self.gepa_kwargs: dict[str, Any] = {}

    def compile(self, student: Any, *, trainset: list[Any], valset: list[Any] | None = None, **_: Any) -> Any:
        for example in trainset[: self._rollouts]:
            student(question=example.question)
        return student


def _trainset(n: int = 1) -> list[dspy.Example]:
    example = dspy.Example(question="What is the capital of France?", answer="Paris").with_inputs("question")
    return [example for _ in range(n)]


def a_program(name: str = "capital-qa") -> cmpnd.Program:
    """A named program, which is what a client runs."""
    return cmpnd.Program(name, module=dspy.Predict(CapitalQA), lm=_fake_lm())


# --- Case 1: global auto_instrument lifecycle (baseline, unchanged) -------


class TestGlobalLifecycle:
    def test_configure_then_instrument_then_reconfigure_live(self, recorder):
        cmpnd.configure(project_tags=["context-A"], api_key="k", endpoint="http://x")
        bare_predict()
        assert tags_seen(recorder) == [], "no trace should be recorded yet"

        cmpnd.auto_instrument()
        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-A",), "the last trace should be tagged context-A"

        cmpnd.configure(project_tags=["context-B"], api_key="k", endpoint="http://x")
        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-B",), (
            "the last trace should be tagged context-B after a live reconfigure"
        )

        before = len(_program_traces(recorder))
        cmpnd.de_instrument()
        bare_predict()
        assert len(_program_traces(recorder)) == before, "no new program trace should be recorded after de_instrument"

        cmpnd.auto_instrument()
        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-B",), (
            "the last trace should be tagged context-B (the last configured value)"
        )


# --- Case 2: nested clients, membership is per instance, not lexical ------


class TestNestedClients:
    def test_inner_block_does_not_retag_outer_client_calls(self, recorder):
        bare_predict()
        assert tags_seen(recorder) == [], "no trace should be recorded yet"

        with cmpnd.Client(project_tags=["context-C"], api_key="k", endpoint="http://x") as sdk1:
            bare_predict()  # still nothing
            sdk1.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-C",), "the outer client's call should trace context-C"

            with cmpnd.Client(project_tags=["context-D"], api_key="k", endpoint="http://x") as sdk2:
                sdk2.run_program(a_program(), question="What is the capital of France?")
                assert tags_seen(recorder)[-1] == ("context-D",), "the inner client's call should trace context-D"

                # an outer-client call made from inside the inner block keeps the OUTER tag
                sdk1.run_program(a_program(), question="What is the capital of France?")
                assert tags_seen(recorder)[-1] == ("context-C",), (
                    "an outer-client call from inside the inner block should still trace context-C"
                )

            sdk1.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-C",), "the outer client's call should trace context-C again"

        n = len(_program_traces(recorder))
        bare_predict()
        assert len(_program_traces(recorder)) == n, "bare dspy should record no new trace"


# --- Case 3: client first, then auto_instrument inside it (mixed) ---------


class TestClientThenAutoInstrument:
    def test_client_config_wins_for_its_calls_global_for_bare(self, recorder):
        with cmpnd.Client(project_tags=["context-E"], api_key="k", endpoint="http://x") as sdk3:
            sdk3.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-E",), "the client's call should trace context-E"

            n = len(_program_traces(recorder))
            bare_predict()
            assert len(_program_traces(recorder)) == n, "bare dspy should record no new trace yet"

            cmpnd.configure(project_tags=["context-F"], api_key="k", endpoint="http://x")
            cmpnd.auto_instrument()
            bare_predict()
            assert tags_seen(recorder)[-1] == ("context-F",), "bare dspy should trace the global tag context-F"

            sdk3.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-E",), "the client's call should still trace context-E"

        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-F",), (
            "bare dspy should still trace context-F after the client block"
        )


# --- Case 4: auto_instrument first, then a client (mixed) -----------------


class TestAutoInstrumentThenClient:
    def test_client_entry_and_exit_do_not_touch_global(self, recorder):
        cmpnd.configure(project_tags=["context-H"], api_key="k", endpoint="http://x")
        cmpnd.auto_instrument()
        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-H",), "bare dspy should trace the global tag context-H"

        with cmpnd.Client(project_tags=["context-I"], api_key="k", endpoint="http://x") as sdk4:
            bare_predict()
            assert tags_seen(recorder)[-1] == ("context-H",), (
                "bare dspy should still trace context-H inside the client block"
            )
            sdk4.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-I",), "the client's call should trace context-I"
            bare_predict()
            assert tags_seen(recorder)[-1] == ("context-H",), "bare dspy should trace context-H"

        bare_predict()
        assert tags_seen(recorder)[-1] == ("context-H",), (
            "bare dspy should still trace context-H after the client block"
        )


# --- Case 5: object-assignment form (no ``with``) -------------------------


class TestObjectForm:
    def test_active_from_construction_no_close_required(self, recorder):
        sdk = cmpnd.Client(project_tags=["context-J"], api_key="k", endpoint="http://x")
        n = len(_program_traces(recorder))
        bare_predict()
        assert len(_program_traces(recorder)) == n, "bare dspy should record no new trace"
        sdk.run_program(a_program(), question="What is the capital of France?")
        assert tags_seen(recorder)[-1] == ("context-J",), "the client's call should trace context-J"
        del sdk  # holds no OS resource; nothing leaks

    def test_close_is_optional_alias_and_trips_the_guard(self, recorder):
        sdk = cmpnd.Client(project_tags=["context-J2"], api_key="k", endpoint="http://x")
        sdk.run_program(a_program(), question="What is the capital of France?")
        assert tags_seen(recorder)[-1] == ("context-J2",), "the client's call should trace context-J2"
        sdk.close()
        with pytest.raises(RuntimeError):
            sdk.run_program(a_program(), question="What is the capital of France?")


# --- Case 6: misuse — client used outside its context --------------------


class TestMisuseGuard:
    def test_use_after_with_block_raises(self, recorder):
        with cmpnd.Client(project_tags=["context-K"], api_key="k", endpoint="http://x") as sdk5:
            sdk5.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-K",), "the client's call should trace context-K"
        with pytest.raises(RuntimeError):
            sdk5.run_program(a_program(), question="What is the capital of France?")


class TestAssessmentsAndValsetsNeedNoFlag:
    """The client's assessment and valset calls need no environment flag. A closed
    client still refuses each one, as it refuses every other call."""

    CALLS = {
        "create_assessment": ("t_1",),
        "list_assessments": ("p_0123456789Ab",),
        "get_assessment": ("a_1",),
        "delete_assessment": ("a_1",),
        "create_valset": ("p_0123456789Ab",),
        "list_valsets": ("p_0123456789Ab",),
        "get_valset": ("v_1",),
        "list_valset_entries": ("v_1",),
        "create_valset_entry": ("v_1",),
        "delete_valset_entry": ("e_1",),
    }

    @pytest.mark.parametrize("method", sorted(CALLS))
    def test_a_closed_client_refuses_an_assessment_or_valset_call(self, method, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.delenv("CMPND_CLI_DEV", raising=False)
        sdk = cmpnd.Client(api_key="k", endpoint="http://x")
        sdk.close()
        kwargs = {"expected_outputs": {}} if method == "create_valset_entry" else {}
        with pytest.raises(RuntimeError, match=r"client is closed"):
            getattr(sdk, method)(*self.CALLS[method], **kwargs)

    def test_every_assessment_and_valset_method_is_listed(self):
        public = {name for name in dir(cmpnd.Client) if not name.startswith("_")}
        data = {name for name in public if "assessment" in name or "valset" in name}
        assert data == set(self.CALLS)


# --- Case 7: exceptions and cleanup --------------------------------------


class TestExceptionsAndCleanup:
    def test_run_program_raise_restores_callback_list(self, recorder):
        before = list(dspy.settings.callbacks or [])

        class Boom(dspy.Module):
            def forward(self, **_: Any) -> Any:
                raise ValueError("boom")

        with cmpnd.Client(project_tags=["context-L"], api_key="k", endpoint="http://x") as sdk6:
            with pytest.raises(ValueError):
                sdk6.run_program(cmpnd.Program("boom", module=Boom(), lm=_fake_lm()))
            assert list(dspy.settings.callbacks or []) == before, (
                "the callback list should be restored after the call raised"
            )

    def test_exception_in_body_still_flushes_and_deactivates(self, recorder):
        try:
            with cmpnd.Client(project_tags=["context-M"], api_key="k", endpoint="http://x") as sdk7:
                sdk7.run_program(a_program(), question="What is the capital of France?")
                assert tags_seen(recorder)[-1] == ("context-M",), "the client's call should trace context-M"
                raise ValueError()
        except ValueError:
            pass
        # __exit__ ran the deactivation path even though the body raised
        with pytest.raises(RuntimeError):
            sdk7.run_program(a_program(), question="What is the capital of France?")

    def test_optimization_exception_clears_scope_owner(self, recorder):
        class Failing(FakeOptimizer):
            def compile(self, student, *, trainset, valset=None, **_):
                raise RuntimeError("optimizer failed")

        with cmpnd.Client(project_tags=["context-N"], api_key="k", endpoint="http://x") as sdk8:
            stale_trace_id = uuid4()
            sdk8._callback._active_optimization_run_id = "op_failed"
            sdk8._callback._last_eval_trace_ids = [stale_trace_id]
            sdk8._callback._unclaimed_eval_trace_ids = [[stale_trace_id]]
            with pytest.raises(RuntimeError):
                sdk8.optimize_program(a_program(), Failing(), trainset=_trainset(), valset=_trainset())
            # the owner contextvar is cleared, not left set from the failed run
            assert context.get_current_optimization_run_id() is None, (
                "no optimization run id should be left set after the failed run"
            )
            assert sdk8._callback._active_optimization_run_id is None
            assert sdk8._callback._last_eval_trace_ids == []
            assert sdk8._callback._unclaimed_eval_trace_ids == []


# --- Case 8: concurrency --------------------------------------------------


class TestConcurrency:
    def test_two_clients_on_two_threads_do_not_cross_tags(self, recorder):
        errors: list[BaseException] = []

        def worker(tag: str) -> None:
            try:
                with dspy.context(lm=_fake_lm()):
                    with cmpnd.Client(project_tags=[tag], api_key="k", endpoint="http://x") as sdk:
                        sdk.run_program(a_program(), question="What is the capital of France?")
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        t1 = threading.Thread(target=worker, args=("context-O",))
        t2 = threading.Thread(target=worker, args=("context-P",))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert not errors, f"no client thread should raise; got {errors}"
        seen = tags_seen(recorder)
        assert ("context-O",) in seen, "thread 1's trace should be tagged context-O"
        assert ("context-P",) in seen, "thread 2's trace should be tagged context-P"
        # no trace carries the other client's tag
        for t in seen:
            assert t in (("context-O",), ("context-P",)), "each trace should carry exactly one thread's tag"

    def test_optimization_eval_pool_carries_client_tag(self, recorder):
        """Rollouts the optimizer spawns across threads still trace the client tag."""

        class Threaded(FakeOptimizer):
            def compile(self, student, *, trainset, valset=None, **_):
                evaluate = dspy.Evaluate(
                    devset=trainset,
                    metric=lambda ex, pred, trace=None: 1.0,
                    num_threads=2,
                    display_progress=False,
                    display_table=False,
                )
                evaluate(student)
                return student

        with cmpnd.Client(project_tags=["context-Q"], api_key="k", endpoint="http://x") as sdk9:
            sdk9.optimize_program(a_program(), Threaded(), trainset=_trainset(2), valset=_trainset(1))

        seen = tags_seen(recorder)
        assert seen, "eval-pool rollouts should be recorded"
        assert all(t == ("context-Q",) for t in seen), "every eval-pool rollout should trace context-Q"


# --- Case 9: idempotency and degenerate calls ----------------------------


class TestIdempotency:
    def test_de_instrument_and_auto_instrument_are_idempotent(self, recorder):
        cmpnd.de_instrument()  # no-op, no raise
        cmpnd.configure(project_tags=["x"], api_key="k", endpoint="http://x")
        cmpnd.auto_instrument()
        cmpnd.auto_instrument()  # still exactly one callback
        installed = [cb for cb in (dspy.settings.callbacks or []) if type(cb).__name__ == "CmpndCallback"]
        assert len(installed) == 1, "exactly one CmpndCallback should be installed after repeated auto_instrument"
        cmpnd.de_instrument()
        cmpnd.de_instrument()  # no-op, no raise

    def test_de_instrument_in_client_block_removes_global_only(self, recorder):
        with cmpnd.Client(project_tags=["context-R"], api_key="k", endpoint="http://x") as sdk10:
            cmpnd.configure(project_tags=["global"], api_key="k", endpoint="http://x")
            cmpnd.auto_instrument()
            cmpnd.de_instrument()
            sdk10.run_program(a_program(), question="What is the capital of France?")
            assert tags_seen(recorder)[-1] == ("context-R",), (
                "the client should still trace context-R after de_instrument removed the global"
            )

    def test_de_instrument_leaves_a_manually_installed_callback(self, recorder):
        # An application may install the public CmpndCallback itself, without
        # auto_instrument. de_instrument removes only the callback auto_instrument
        # owns, so the manual one keeps tracing.
        from cmpnd import callback

        cmpnd.configure(project_tags=["manual"], api_key="k", endpoint="http://x")
        manual = callback.CmpndCallback()
        dspy.settings.configure(callbacks=[manual])
        cmpnd.de_instrument()
        assert manual in (dspy.settings.callbacks or []), "a manually installed callback should survive de_instrument"


# --- Case 10: config independence edges ----------------------------------


class TestConfigIndependence:
    def test_client_works_with_no_global_configure(self, recorder):
        assert configuration.get_config() is None, "precondition: no global config should be set"
        sdk11 = cmpnd.Client(project_tags=["context-S"], api_key="k", endpoint="http://x")
        sdk11.run_program(a_program(), question="What is the capital of France?")
        assert tags_seen(recorder)[-1] == ("context-S",), "the client should trace context-S with no global configure()"
        sdk11.close()

    def test_auto_instrument_without_configure_still_raises(self, recorder):
        cmpnd.de_instrument()
        assert configuration.get_config() is None, "precondition: no global config should be set"
        with pytest.raises(RuntimeError):
            cmpnd.auto_instrument()


# --- Case 11: callback composition — the caller's own callbacks survive ---


class TestCallbackComposition:
    def test_user_callback_survives_and_fires(self, recorder):
        import dspy.utils.callback

        fired: list[str] = []

        class UserCallback(dspy.utils.callback.BaseCallback):
            def on_module_start(self, call_id, instance, inputs):
                fired.append(call_id)

        user = UserCallback()
        dspy.settings.configure(callbacks=[user])

        with cmpnd.Client(project_tags=["context-T"], api_key="k", endpoint="http://x") as sdk12:
            sdk12.run_program(a_program(), question="What is the capital of France?")

        assert fired, "the caller's own callback should fire during the client call"
        assert tags_seen(recorder)[-1] == ("context-T",), "cmpnd should also trace context-T"
        assert list(dspy.settings.callbacks or []) == [user], (
            "the caller's callback list should be unchanged after the client block"
        )


# --- Case 12: nesting optimize_program inside run_program -----------------


class TestNestedOptimizationInProgram:
    def test_innermost_owner_resolves_tags(self, recorder):
        client = None

        class Optimizing(dspy.Module):
            def forward(self, **_: Any) -> Any:
                client.optimize_program(a_program(), FakeOptimizer(), trainset=_trainset(), valset=_trainset())
                return dspy.Prediction(answer="ok")

        with cmpnd.Client(project_tags=["context-U"], api_key="k", endpoint="http://x") as sdk13:
            client = sdk13
            sdk13.run_program(cmpnd.Program("optimizing", module=Optimizing(), lm=_fake_lm()))

        seen = tags_seen(recorder)
        assert seen, "the nested optimization should record traces"
        assert all(t == ("context-U",) for t in seen), "every span and the run should trace context-U"


# --- Case 13: read-after-write ordering -----------------------------------


class TestReadAfterWrite:
    def test_get_trace_flushes_client_exporter_before_read(self, recorder):
        with cmpnd.Client(project_tags=["context-V"], api_key="k", endpoint="http://x") as sdk14:
            sdk14.run_program(a_program(), question="What is the capital of France?")
            before = recorder.flushes
            # The transport GET is stubbed; the read must still drain the client's
            # exporter first, so the just-written trace is visible server-side.
            with mock.patch("cmpnd._http.ApiClient.get", return_value={"trace": {}, "spans": []}):
                result = sdk14.get_trace("t-1")
            assert recorder.flushes > before, "get_trace should flush the client exporter before reading"
            assert result == {"trace": {}, "spans": []}, "get_trace should return the fetched payload"


# --- Traces and run records must reach the endpoint that matches their tag ---
#
# Tags ride on the builders, not the transport, so a tag-only assertion passes
# even when a trace is shipped to the wrong endpoint with the wrong key. These
# tests make the destination observable: a fake transport keyed by
# (endpoint, api_key) records what each endpoint received. Each subdomain mirrors
# its tag so the expectation reads plainly: an "alpha" client points at
# alpha.example.com, an "omega" auto_instrument config points at
# omega.example.com, and a trace tagged alpha should land at alpha.example.com —
# never at omega.example.com.
#
# CMP-1024 requires optimize_program to record the whole optimization on the
# client's account — case 12 is "all spans AND the run trace". Today the rollouts
# carry the alpha tag, but under auto_instrument the alpha client publishes
# through the omega transport (right tag, wrong endpoint), and a standalone alpha
# client never produces the run record at all. These fail until the client owns
# its transport and its run record.

ALPHA_ENDPOINT = "https://alpha.example.com"
OMEGA_ENDPOINT = "https://omega.example.com"


class _Deliveries:
    """What each destination endpoint received."""

    def __init__(self) -> None:
        self.traces_by_endpoint: dict[str, list[Any]] = {}
        self.runs_by_endpoint: dict[str, list[Any]] = {}


class _FakeTransport:
    """A stand-in BatchExporter that records deliveries under its own endpoint.

    Built by the real code from a Config, so its endpoint is whichever the caller
    (the client's pool or the auto_instrument path) constructed it with — which is
    the whole point: a trace is captured under the endpoint it was really shipped
    to, so a misroute shows up as a delivery to the wrong subdomain.
    """

    def __init__(self, config: Any, transport: Any = None, *, _deliveries: "_Deliveries") -> None:
        self._endpoint = config.endpoint
        self._deliveries = _deliveries

    def start(self) -> None:
        pass

    def shutdown(self) -> None:
        pass

    def flush(self, timeout: float = 5.0) -> bool:
        return True

    def _trace(self, t: Any) -> None:
        self._deliveries.traces_by_endpoint.setdefault(self._endpoint, []).append(t)

    def export_trace(self, t: Any) -> None:
        self._trace(t)

    def export_trace_finalize(self, t: Any) -> None:
        self._trace(t)

    def export_trace_start(self, t: Any) -> None:
        pass

    def export_span(self, s: Any) -> None:
        pass

    def export_optimization_start(self, trk: Any) -> str:
        self._deliveries.runs_by_endpoint.setdefault(self._endpoint, []).append(trk)
        return "op_test"

    def export_optimization_progress(self, trk: Any) -> None:
        pass

    def export_optimization_complete(self, trk: Any) -> None:
        self._deliveries.runs_by_endpoint.setdefault(self._endpoint, []).append(trk)


@pytest.fixture
def deliveries():
    """Capture deliveries per destination: BatchExporter -> a fake keyed by endpoint."""
    d = _Deliveries()

    def _factory(config: Any, transport: Any = None) -> _FakeTransport:
        return _FakeTransport(config, transport, _deliveries=d)

    with mock.patch("cmpnd.exporter_http.BatchExporter", _factory):
        yield d


def _program_traces_at(d: _Deliveries, endpoint: str) -> list[Any]:
    return [t for t in d.traces_by_endpoint.get(endpoint, []) if module_class(t) not in ("GEPA", "FakeOptimizer")]


def _gepa() -> dspy.GEPA:
    # reflection_lm is never called — the real search (_cmpnd_original_compile /
    # .compile) is stubbed in each test — it only has to satisfy the constructor.
    return dspy.GEPA(metric=_metric, auto="light", reflection_lm=dspy.LM(model="openai/gpt-4o-mini", api_key="unused"))


def _alpha_client() -> cmpnd.Client:
    return cmpnd.Client(project_tags=["alpha"], api_key="ct_alpha", endpoint=ALPHA_ENDPOINT)


class TestTracesReachTheEndpointMatchingTheirTag:
    def test_standalone_alpha_program_trace_reaches_alpha_example_com(self, deliveries):
        with _alpha_client() as sdk:
            sdk.run_program(a_program(), question="What is the capital of France?")

        at_alpha = _program_traces_at(deliveries, ALPHA_ENDPOINT)
        assert at_alpha, "the alpha program trace should be delivered to alpha.example.com"
        assert all(projects(t) == ("alpha",) for t in at_alpha), (
            "the delivered trace should be tagged alpha, matching its endpoint"
        )

    def test_alpha_program_trace_reaches_alpha_example_com_under_auto_instrument(self, deliveries):
        cmpnd.configure(project_tags=["omega"], api_key="ct_omega", endpoint=OMEGA_ENDPOINT)
        cmpnd.auto_instrument()
        with _alpha_client() as sdk:
            sdk.run_program(a_program(), question="What is the capital of France?")

        assert _program_traces_at(deliveries, ALPHA_ENDPOINT), (
            "the alpha program trace should reach alpha.example.com, not omega.example.com"
        )
        assert not _program_traces_at(deliveries, OMEGA_ENDPOINT), (
            "no alpha program trace should reach omega.example.com"
        )

    def test_standalone_alpha_client_records_the_run_at_alpha_example_com(self, deliveries):
        gepa = _gepa()
        with mock.patch.object(gepa, "compile", lambda student, *, trainset=None, valset=None, **kw: student):
            with _alpha_client() as sdk:
                sdk.optimize_program(a_program(), gepa, trainset=_trainset(), valset=_trainset())

        at_alpha = deliveries.runs_by_endpoint.get(ALPHA_ENDPOINT, [])
        assert at_alpha, "optimize_program should record the run at alpha.example.com"
        assert all(tuple(r.project_tags or ()) == ("alpha",) for r in at_alpha), (
            "the run record should be tagged alpha, matching its endpoint"
        )

    def test_run_record_reaches_alpha_example_com_under_auto_instrument(self, deliveries):
        cmpnd.configure(project_tags=["omega"], api_key="ct_omega", endpoint=OMEGA_ENDPOINT)
        cmpnd.auto_instrument()
        gepa = _gepa()
        with mock.patch.object(
            type(gepa),
            "_cmpnd_original_compile",
            lambda self, student, *, trainset=None, teacher=None, valset=None, **kw: student,
            create=True,
        ):
            with _alpha_client() as sdk:
                sdk.optimize_program(a_program(), gepa, trainset=_trainset(), valset=_trainset())

        at_alpha = deliveries.runs_by_endpoint.get(ALPHA_ENDPOINT, [])
        assert at_alpha, "the run record should be delivered to alpha.example.com, not omega.example.com"
        assert all(tuple(r.project_tags or ()) == ("alpha",) for r in at_alpha), (
            "the run record should be tagged alpha, matching its endpoint"
        )
        assert not deliveries.runs_by_endpoint.get(OMEGA_ENDPOINT, []), "no run record should reach omega.example.com"


GLOBAL_PROGRAM_ID = "p_GLOBAL00000A"
CLIENT_PROGRAM_ID = "p_CLIENT00000B"


class TestClientRunDeclaresOnlyItsOwnProgram:
    """A client-owned run declares its program's name, and never an id from elsewhere.

    The global config's id belongs to the global account; a client may publish
    under another key and org, so inheriting it would attribute the run to a
    program the client never named. Every program a client runs has a name, and the
    name wins over the client's own program id too.
    """

    def _run_under_global_program(self, deliveries, monkeypatch, client: cmpnd.Client) -> list[Any]:
        cmpnd.configuration._configure("ct_omega", OMEGA_ENDPOINT, None, GLOBAL_PROGRAM_ID)
        gepa = _gepa()
        with mock.patch.object(gepa, "compile", lambda student, *, trainset=None, valset=None, **kw: student):
            with client as sdk:
                sdk.optimize_program(a_program(), gepa, trainset=_trainset(), valset=_trainset())
        runs = deliveries.runs_by_endpoint.get(ALPHA_ENDPOINT, [])
        assert runs, "the client should record its run at its own endpoint"
        return runs

    def test_client_without_a_program_id_declares_none(self, deliveries, monkeypatch):
        monkeypatch.delenv("CMPND_PROGRAM_ID", raising=False)
        runs = self._run_under_global_program(
            deliveries, monkeypatch, cmpnd.Client(api_key="ct_alpha", endpoint=ALPHA_ENDPOINT)
        )
        for run in runs:
            assert run.program_id is None
            assert "program_id" not in run.to_api_dict()

    def test_the_program_name_wins_over_the_clients_program_id(self, deliveries, monkeypatch):
        # A client reads CMPND_PROGRAM_ID, the id a worker passes, as configure() does.
        monkeypatch.setenv("CMPND_PROGRAM_ID", CLIENT_PROGRAM_ID)
        client = cmpnd.Client(api_key="ct_alpha", endpoint=ALPHA_ENDPOINT)
        assert client._config.program_id == CLIENT_PROGRAM_ID
        runs = self._run_under_global_program(deliveries, monkeypatch, client)
        for run in runs:
            assert run.to_api_dict().get("program_id") not in (CLIENT_PROGRAM_ID, GLOBAL_PROGRAM_ID)


class TestClientDataSurface:
    """The flat verb-object data methods delegate to the domain modules with the
    client's own credentials, list_* unwrap to lists, and client.traces warns."""

    def _client(self, monkeypatch):
        monkeypatch.delenv("CMPND_CLI_DEV", raising=False)
        monkeypatch.setattr(cmpnd.client._exporter_pool, "flush", lambda cfg: None)
        return cmpnd.Client(api_key="k", endpoint="http://x")

    def test_create_assessment_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}

        def fake(trace_id, **kw):
            seen.update(trace_id=trace_id, **kw)
            return {"id": "as_1"}

        monkeypatch.setattr(cmpnd._assessments, "create", fake)
        out = self._client(monkeypatch).create_assessment("t-1", conclusion="down", body="x")
        assert out == {"id": "as_1"}
        assert seen["trace_id"] == "t-1" and seen["conclusion"] == "down"
        assert seen["api_key"] == "k" and seen["endpoint"] == _X

    @pytest.mark.parametrize(
        ("method", "module", "function", "ref"),
        [
            ("get_assessment", "_assessments", "get", "as_1"),
            ("get_valset", "_valsets", "get", "v_1"),
            ("delete_valset_entry", "_valsets", "delete_entry", "e_1"),
        ],
    )
    def test_a_one_id_call_delegates_with_client_creds(self, method, module, function, ref, monkeypatch):
        fake = mock.create_autospec(getattr(getattr(cmpnd, module), function), return_value={"id": ref})
        monkeypatch.setattr(getattr(cmpnd, module), function, fake)

        assert getattr(self._client(monkeypatch), method)(ref) == {"id": ref}
        fake.assert_called_once_with(ref, api_key="k", endpoint=_X)

    def test_get_deployment_signature_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}
        answer = object()

        def fake(deployment_id, **kw):
            seen.update(deployment_id=deployment_id, **kw)
            return answer

        monkeypatch.setattr(cmpnd._deployments, "get_signature", fake)

        assert self._client(monkeypatch).get_deployment_signature("d_1") is answer
        assert seen == {"deployment_id": "d_1", "api_key": "k", "endpoint": _X}

    def test_list_deployments_returns_list_not_envelope(self, monkeypatch):
        seen: dict = {}

        def fake(**kw):
            seen.update(kw)
            return {"deployments": [{"deployment_id": "d_1"}], "has_more": True, "next_cursor": "after-d_1"}

        monkeypatch.setattr(cmpnd._deployments, "list_deployments", fake)

        page = self._client(monkeypatch).list_deployments(status="ready", limit=10, cursor="c")
        assert page == [{"deployment_id": "d_1"}]
        assert page.next_cursor == "after-d_1"
        assert seen == {
            "status": "ready",
            "since": None,
            "limit": 10,
            "offset": 0,
            "cursor": "c",
            "api_key": "k",
            "endpoint": _X,
        }

    def test_list_deployments_offset_is_deprecated_toward_the_cursor(self, monkeypatch):
        with pytest.warns(DeprecationWarning, match="offset is deprecated") as caught:
            with pytest.raises(cmpnd._http.ApiError):
                self._client(monkeypatch).list_deployments(limit=10, offset=15)
        # The warning names the caller's line, not the SDK's.
        assert caught[0].filename == __file__

    def test_iter_deployments_follows_each_next_cursor_to_the_last_page(self, monkeypatch):
        answers = iter(
            [
                {"deployments": [{"deployment_id": "d_1"}, {"deployment_id": "d_2"}], "next_cursor": "after-d_2"},
                {"deployments": [{"deployment_id": "d_3"}], "next_cursor": None},
            ]
        )
        sent: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json=next(answers))

        real_new_client = cmpnd._http.new_client
        monkeypatch.setattr(
            cmpnd._http,
            "new_client",
            lambda **kwargs: real_new_client(**{**kwargs, "transport": httpx.MockTransport(answer)}),
        )
        walked = self._client(monkeypatch).iter_deployments(status="ready", page_size=2)
        assert [d["deployment_id"] for d in walked] == ["d_1", "d_2", "d_3"]
        assert [(r.method, r.url.path) for r in sent] == [("GET", "/api/v1/deployments")] * 2
        assert [dict(r.url.params) for r in sent] == [
            {"per_page": "2", "status": "ready"},
            {"per_page": "2", "cursor": "after-d_2", "status": "ready"},
        ]

    def test_iter_deployments_takes_every_filter_list_deployments_takes(self):
        walk = set(inspect.signature(cmpnd.Client.iter_deployments).parameters) - {"self", "page_size"}
        listed = set(inspect.signature(cmpnd.Client.list_deployments).parameters) - {
            "self",
            "limit",
            "offset",
            "cursor",
        }
        assert walk == listed

    def test_get_deployment_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}

        def fake(deployment_id, **kw):
            seen.update(deployment_id=deployment_id, **kw)
            return {"deployment_id": deployment_id, "status": "ready"}

        monkeypatch.setattr(cmpnd._deployments, "get_deployment", fake)

        assert self._client(monkeypatch).get_deployment("d_1") == {"deployment_id": "d_1", "status": "ready"}
        assert seen == {"deployment_id": "d_1", "api_key": "k", "endpoint": _X}

    def test_get_deployment_source_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}

        def fake(deployment_id, **kw):
            seen.update(deployment_id=deployment_id, **kw)
            return "import dspy\n"

        monkeypatch.setattr(cmpnd._deployments, "get_source", fake)

        sdk = self._client(monkeypatch)
        assert sdk.get_deployment_source("d_1") == "import dspy\n"
        assert seen == {"deployment_id": "d_1", "path": None, "api_key": "k", "endpoint": _X}
        sdk.get_deployment_source("d_1", path="lib/helper.py")
        assert seen["path"] == "lib/helper.py"

    def test_get_deployment_lineage_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}
        answer = {"deployment_id": "d_1", "lineage": [{"deployment_id": "d_1", "made_by": "upload"}]}

        def fake(deployment_id, **kw):
            seen.update(deployment_id=deployment_id, **kw)
            return answer

        monkeypatch.setattr(cmpnd._deployments, "get_lineage", fake)

        assert self._client(monkeypatch).get_deployment_lineage("d_1") is answer
        assert seen == {"deployment_id": "d_1", "api_key": "k", "endpoint": _X}

    def test_deployment_reads_refuse_a_closed_client(self, monkeypatch):
        sdk = self._client(monkeypatch)
        sdk.close()
        for call in (
            sdk.list_deployments,
            lambda: sdk.get_deployment("d_1"),
            lambda: sdk.get_deployment_source("d_1"),
            lambda: sdk.get_deployment_lineage("d_1"),
        ):
            with pytest.raises(RuntimeError):
                call()

    def test_create_assessment_defaults_neutral(self, monkeypatch):
        seen: dict = {}
        monkeypatch.setattr(cmpnd._assessments, "create", lambda trace_id, **kw: seen.update(kw) or {"id": "a"})
        self._client(monkeypatch).create_assessment("t-1")
        assert seen["conclusion"] == "neutral"

    def test_list_traces_returns_list_not_envelope(self, monkeypatch):
        monkeypatch.setattr(cmpnd._traces, "list", lambda **kw: {"traces": [{"trace_id": "t1"}], "total": 1})
        assert self._client(monkeypatch).list_traces(status="error") == [{"trace_id": "t1"}]

    def test_list_traces_carries_the_next_pages_cursor(self, monkeypatch):
        monkeypatch.setattr(
            cmpnd._traces, "list", lambda **kw: {"traces": [{"trace_id": "t1"}], "next_cursor": "after-t1"}
        )
        page = self._client(monkeypatch).list_traces()
        assert page == [{"trace_id": "t1"}]
        assert page.next_cursor == "after-t1"

    def test_list_traces_offset_is_deprecated_toward_the_cursor(self, monkeypatch):
        bodies: list[dict] = []
        monkeypatch.setattr(cmpnd._traces, "search", lambda client, body: bodies.append(body) or {"traces": []})
        with pytest.warns(DeprecationWarning, match="offset is deprecated") as caught:
            self._client(monkeypatch).list_traces(limit=10, offset=20)
        # The warning names the caller's line, not the SDK's.
        assert caught[0].filename == __file__
        assert bodies == [{"page": 3, "page_size": 10}]

    def test_iter_traces_follows_each_next_cursor_to_the_last_page(self, monkeypatch):
        answers = iter(
            [
                {"traces": [{"trace_id": "t1"}, {"trace_id": "t2"}], "next_cursor": "after-t2"},
                {"traces": [{"trace_id": "t3"}], "next_cursor": None},
            ]
        )
        sent: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json=next(answers))

        real_new_client = cmpnd._http.new_client
        monkeypatch.setattr(
            cmpnd._http,
            "new_client",
            lambda **kwargs: real_new_client(**{**kwargs, "transport": httpx.MockTransport(answer)}),
        )
        traces = self._client(monkeypatch).iter_traces(labels={"env": "prod"}, page_size=2)
        assert [t["trace_id"] for t in traces] == ["t1", "t2", "t3"]
        assert [(r.method, r.url.path) for r in sent] == [("POST", "/api/v1/traces/search")] * 2
        assert [json.loads(r.content) for r in sent] == [
            {"page_size": 2, "labels": {"env": "prod"}},
            {"page_size": 2, "cursor": "after-t2", "labels": {"env": "prod"}},
        ]

    def _walk(self, monkeypatch, answers, **filters):
        """Walk iter_traces over a MockTransport that answers each search in turn,
        and return the search bodies it sent."""
        answers = iter(answers)
        sent: list[dict] = []

        def answer(request: httpx.Request) -> httpx.Response:
            sent.append(json.loads(request.content))
            return httpx.Response(200, json=next(answers))

        real_new_client = cmpnd._http.new_client
        monkeypatch.setattr(
            cmpnd._http,
            "new_client",
            lambda **kwargs: real_new_client(**{**kwargs, "transport": httpx.MockTransport(answer)}),
        )
        list(self._client(monkeypatch).iter_traces(**filters))
        return sent

    def test_iter_traces_keeps_the_window_the_first_page_read(self, monkeypatch):
        # Serve picks a default window relative to now, and the SDK resolves a
        # relative since relative to now. A walk that read them again on each page
        # would move its lower bound and drop older traces that matched at the start.
        sent = self._walk(
            monkeypatch,
            [
                {
                    "traces": [{"trace_id": "t1"}],
                    "next_cursor": "after-t1",
                    "start_time_from": "2026-12-08T00:00:00Z",
                    "default_window_applied": True,
                },
                {"traces": [{"trace_id": "t2"}], "next_cursor": None, "start_time_from": "2026-12-08T00:05:00Z"},
            ],
            page_size=1,
        )
        assert sent == [
            {"page_size": 1},
            {"page_size": 1, "cursor": "after-t1", "start_time_from": "2026-12-08T00:00:00Z"},
        ]

    def test_iter_traces_resolves_a_relative_window_once(self, monkeypatch):
        # The walk resolves since and until once, before its first page, and sends
        # the same bounds on every page.
        resolved: list[str] = []
        stamps = {"2d": "2026-12-13T00:00:00.123456Z", "1d": "2026-12-14T23:59:59.900000Z"}

        def resolve(value: str, end_of_day: bool = False) -> str:
            # A resolved bound passes through, as the real function passes it.
            if value in stamps:
                resolved.append(value)
            return stamps.get(value, value)

        monkeypatch.setattr(cmpnd._timespec, "resolve_search_time", resolve)
        sent = self._walk(
            monkeypatch,
            [
                {"traces": [{"trace_id": "t1"}], "next_cursor": "after-t1", "start_time_from": "2026-12-13T00:00:00Z"},
                {"traces": [], "next_cursor": None},
            ],
            since="2d",
            until="1d",
            page_size=1,
        )
        bounds = {"start_time_from": "2026-12-13T00:00:00.123456Z", "start_time_to": "2026-12-14T23:59:59.900000Z"}
        assert sent == [
            {"page_size": 1, **bounds},
            {"page_size": 1, "cursor": "after-t1", **bounds},
        ]
        assert resolved == ["2d", "1d"]

    def test_iter_traces_keeps_a_precise_bound_the_answer_rounds(self, monkeypatch):
        # Serve echoes its window in whole seconds. A caller's own bound keeps its
        # fraction, so a page that ends inside that second drops no trace.
        sent = self._walk(
            monkeypatch,
            [
                {
                    "traces": [{"trace_id": "t1"}],
                    "next_cursor": "after-t1",
                    "start_time_from": "2026-12-14T11:00:00Z",
                    "start_time_to": "2026-12-14T12:00:00Z",
                },
                {"traces": [], "next_cursor": None},
            ],
            since="2026-12-14T11:00:00.250Z",
            until="2026-12-14T12:00:00.900Z",
            page_size=1,
        )
        assert sent[1]["start_time_from"] == "2026-12-14T11:00:00.250Z"
        assert sent[1]["start_time_to"] == "2026-12-14T12:00:00.900Z"

    def test_iter_traces_over_all_history_keeps_the_widest_window(self, monkeypatch):
        # Serve refuses explicit bounds beside max_window, so an all-history walk
        # asks for the widest window on every page.
        sent = self._walk(
            monkeypatch,
            [
                {"traces": [{"trace_id": "t1"}], "next_cursor": "after-t1", "start_time_from": "2025-12-15T00:00:00Z"},
                {"traces": [], "next_cursor": None},
            ],
            all_history=True,
            page_size=1,
        )
        assert sent == [
            {"page_size": 1, "max_window": True},
            {"page_size": 1, "cursor": "after-t1", "max_window": True},
        ]

    def test_iter_traces_takes_every_filter_list_traces_takes(self):
        walk = set(inspect.signature(cmpnd.Client.iter_traces).parameters) - {"self", "page_size"}
        listed = set(inspect.signature(cmpnd.Client.list_traces).parameters) - {"self", "limit", "offset", "cursor"}
        assert walk == listed

    def test_list_traces_forwards_every_filter(self, monkeypatch):
        seen: dict = {}
        filters = set(inspect.signature(cmpnd._traces.list).parameters) - {"api_key", "endpoint"}
        monkeypatch.setattr(cmpnd._traces, "list", lambda **kw: seen.update(kw) or {"traces": []})
        self._client(monkeypatch).list_traces(labels={"env": "prod"}, program="p_1", since="1d", limit=10, cursor="c")
        assert seen["labels"] == {"env": "prod"}
        assert (seen["program"], seen["since"], seen["limit"], seen["cursor"]) == ("p_1", "1d", 10, "c")
        assert seen["api_key"] == "k" and seen["endpoint"] == _X
        # Every filter _traces.list takes is a parameter of the public method.
        public = set(inspect.signature(cmpnd.Client.list_traces).parameters) - {"self"}
        assert public == filters
        assert public | {"api_key", "endpoint"} == set(inspect.signature(cmpnd.traces.list).parameters)

    def test_list_traces_names_itself_for_an_unknown_keyword(self, monkeypatch):
        with pytest.raises(TypeError, match=r"list_traces\(\) got an unexpected keyword argument 'metadata'"):
            self._client(monkeypatch).list_traces(metadata={"env": "prod"})  # pyright: ignore[reportCallIssue]

    def test_client_has_no_traces_namespace(self, monkeypatch):
        # The namespaced client.traces surface was removed; list_traces/get_trace replace it.
        assert not hasattr(self._client(monkeypatch), "traces")

    def test_list_valset_entries_returns_list(self, monkeypatch):
        monkeypatch.setattr(cmpnd._valsets, "list_entries", lambda vid, **kw: {"entries": [{"id": "ve1"}], "total": 1})
        assert self._client(monkeypatch).list_valset_entries("vs_1") == [{"id": "ve1"}]

    def test_create_valset_entry_delegates(self, monkeypatch):
        seen: dict = {}

        def fake(valset_id, **kw):
            seen.update(valset_id=valset_id, **kw)
            return {"id": "ve"}

        monkeypatch.setattr(cmpnd._valsets, "create_entry", fake)
        self._client(monkeypatch).create_valset_entry("vs_1", expected_outputs={"a": 1}, from_assessment="as_1")
        assert seen["valset_id"] == "vs_1" and seen["from_assessment"] == "as_1"
        assert seen["api_key"] == "k" and seen["endpoint"] == _X

    def test_list_methods_pass_limit_and_offset(self, monkeypatch):
        seen: dict = {}

        def fake(program, **kw):
            seen.update(program=program, **kw)
            return {"assessments": []}

        monkeypatch.setattr(cmpnd._assessments, "list", fake)
        self._client(monkeypatch).list_assessments("p_0123456789Ab", limit=5, offset=10)
        assert seen["program"] == "p_0123456789Ab"
        assert seen["limit"] == 5 and seen["offset"] == 10

    def test_list_assessments_by_trace_passes_trace_id(self, monkeypatch):
        seen: dict = {}

        def fake(program, **kw):
            seen.update(program=program, **kw)
            return {"assessments": [{"id": "as_1"}]}

        monkeypatch.setattr(cmpnd._assessments, "list", fake)
        out = self._client(monkeypatch).list_assessments(trace_id="t-42")
        assert out == [{"id": "as_1"}]
        assert seen["program"] is None and seen["trace_id"] == "t-42"

    def test_list_assessments_refuses_a_program_and_a_trace_before_any_lookup(self, monkeypatch):
        monkeypatch.setattr(
            cmpnd.programs,
            "program_id_for",
            mock.create_autospec(cmpnd.programs.program_id_for, side_effect=AssertionError("no lookup")),
        )
        with pytest.raises(ValueError, match="exactly one"):
            self._client(monkeypatch).list_assessments("capital-qa", trace_id="t-42")

    def test_delete_assessment_delegates_with_client_creds(self, monkeypatch):
        seen: dict = {}

        def fake(assessment_id, **kw):
            seen.update(assessment_id=assessment_id, **kw)

        monkeypatch.setattr(cmpnd._assessments, "delete", fake)
        assert self._client(monkeypatch).delete_assessment("as_9") is None
        assert seen["assessment_id"] == "as_9"
        assert seen["api_key"] == "k" and seen["endpoint"] == _X
