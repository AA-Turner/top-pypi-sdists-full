"""Tests for cmpnd.optimization — one optimization run per call.

Mirrors tests/test_deploy.py: mock httpx + an autouse configure fixture, no
live network. Covers the bundle shape, the initiate→upload→poll call sequence,
client-side arity checks, metric-source recovery, and the failure-surfacing
paths (failed / 409 / 422).
"""

import io
import json
import logging
import types
import zipfile
from contextlib import contextmanager
from typing import Any, cast
from unittest import mock

import httpx
import pytest

from cmpnd_ingest.endpoints import Endpoints
from tests._fake_clock import FakeClock

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import _http, deployment, execution, optimization, retry  # noqa: E402

# --- module-level metrics (module-level so their source is recoverable) ---


def _bonus(value: float) -> float:
    """A local helper the scalar metric calls — exercises transitive recovery."""
    return value + 0.0


def scalar_metric(example, pred):
    """A 2-arg scalar metric, which dspy.GEPA refuses."""
    return _bonus(1.0 if example == pred else 0.0)


_SCALAR_METRIC_LINE = scalar_metric.__code__.co_firstlineno


def feedback_metric(gold, pred, trace, pred_name, pred_trace):
    """A 5-arg feedback metric, the shape dspy.GEPA documents."""
    return 1.0


#: DSPy 3.5's own refusal, ``dspy/teleprompt/gepa/gepa.py``, ``GEPA.__init__``.
_DSPY_GEPA_REFUSAL = (
    "GEPA metric must accept five arguments: (gold, pred, trace, pred_name, pred_trace). "
    "See https://dspy.ai/api/optimizers/GEPA for details."
)


@pytest.fixture(autouse=True)
def _configure_sdk():
    cmpnd.configuration._configure("ct_test_key", "http://localhost:3000", None, "p_0123456789Ab")
    yield
    cmpnd.configuration._config = None


@pytest.fixture(autouse=True)
def _no_deployment_signature(monkeypatch):
    """The deployment's signature names the run's ``default-lm``. These tests read none."""
    monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda *args: None)


def _sdk() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000")


@pytest.fixture
def mock_httpx():
    """Stand in for the clients ``cmpnd.optimization`` builds. ``mock_httpx.Client`` is
    its ``_http.new_client``, the one factory those clients come from; the rest of
    ``_http``, and every other module's clients, stay real."""
    new_client = mock.create_autospec(_http.new_client)
    stand_in = types.SimpleNamespace(**{**vars(_http), "new_client": new_client})
    with mock.patch.object(optimization, "_http", stand_in):
        yield mock.NonCallableMagicMock(Client=new_client)


# Every optimize() call here needs a budget, because a run with none is refused
# before any network call (tests/test_optimize_budget.py pins that rule). The value
# is arbitrary: nothing in this file asserts on it, and the mocked server never
# spends it — it is here so these tests exercise the loop rather than the refusal.
_BUDGET = 60


def _examples():
    train = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
    val = [dspy.Example(question="3+3", answer="6").with_inputs("question")]
    return train, val


def _resp(json_body=None, *, is_success=True, status_code=200, text="", headers=None):
    r = mock.MagicMock()
    r.is_success = is_success
    r.status_code = status_code
    r.text = text
    # A real dict, not a MagicMock: the retry policy reads Retry-After off the
    # headers and must see a genuine miss when the answer carries no hint.
    r.headers = dict(headers or {})
    r.json.return_value = json_body if json_body is not None else {}
    return r


def _spec_client() -> Any:
    """An httpx.Client double built from the real signature, so a call the real client
    would reject fails the test."""
    return mock.create_autospec(httpx.Client, instance=True)


def _transient(status_code=503, *, retry_after=None, retryable=True):
    """A transient answer in the server's shape: 503 + Retry-After + the body
    field, which is emitted only when true."""
    body = {"error": "insert failed"}
    if retryable:
        body["retryable"] = True
        if retry_after is not None:
            body["retry_after"] = retry_after
    headers = {"Retry-After": str(retry_after)} if retry_after is not None else {}
    return _resp(body, is_success=False, status_code=status_code, headers=headers)


def _client(mock_httpx):
    client = mock.MagicMock()
    mock_httpx.Client.return_value.__enter__ = mock.MagicMock(return_value=client)
    mock_httpx.Client.return_value.__exit__ = mock.MagicMock(return_value=False)
    return client


def _one_completed_step(mock_httpx):
    """A client wired for exactly one successful optimize step: initiate then upload.

    Extracted because the metric-contract tests below each need a run that actually
    RUNS — a metric that is accepted is only interesting if the loop then proceeds — and
    three copies of this block would say nothing three times.
    """
    client = _client(mock_httpx)
    client.post.side_effect = [
        _resp(
            {
                "optimization_id": "opt-0",
                "status": "awaiting_data",
                "upload_url": "https://serve.example/api/v1/optimizations/opt-0/bundle",
                "upload_method": "PUT",
            },
            status_code=201,
        ),
    ]
    client.put.side_effect = [_resp(status_code=204)]
    client.get.side_effect = [
        _resp({"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"}),
    ]
    return client


def _no_sleep():
    """Patch the module's time so polls don't actually sleep or time out."""
    mock_time = mock.MagicMock()
    mock_time.monotonic.return_value = 0.0
    mock_time.sleep = mock.MagicMock()
    return mock.patch.object(optimization, "time", mock_time)


def _phases(timeout: object) -> httpx.Timeout:
    """Read a request's timeout as the per-phase budget it has to be.

    A bare number would be accepted by httpx and silently applied to each phase
    independently, so asserting on one requires knowing it is not a scalar.
    """
    assert isinstance(timeout, httpx.Timeout), f"expected a per-phase budget, got {timeout!r}"
    return timeout


@contextmanager
def _fake_clock():
    """Patch the module's time with a virtual clock: backoff sleeps advance it
    instead of blocking, so a budget spanning a minute of wall clock costs
    nothing to run while its elapsed-seconds bounds are exercised for real."""
    clock = FakeClock()
    with mock.patch.object(optimization, "time", clock):
        yield clock


# --- bundle shape + metric-source recovery ---


class TestBundle:
    def test_bundle_has_required_members_and_rows(self):
        train, val = _examples()
        blob = optimization._build_optimization_bundle(
            optimization._split_rows(train, "trainset", None),
            optimization._split_rows(val, "valset", None),
            scalar_metric,
        )

        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            names = set(zf.namelist())
            assert names == {"trainset.ndjson", "valset.ndjson", "metric.py"}

            train_lines = zf.read("trainset.ndjson").decode().strip().splitlines()
            assert len(train_lines) == 1
            import json

            row = json.loads(train_lines[0])
            # Each row carries the split its with_inputs states.
            assert row == {"inputs": {"question": "2+2"}, "labels": {"answer": "4"}}

            metric_src = zf.read("metric.py").decode()
            # Metric source + its transitive helper are both recovered.
            assert "def scalar_metric(" in metric_src
            assert "def _bonus(" in metric_src

    def test_bundle_rejects_unrecoverable_metric(self):
        train, val = _examples()
        # A builtin has no recoverable Python source (no __code__ / getsource).
        with pytest.raises(ValueError, match="could not recover source"):
            optimization._build_optimization_bundle(train, val, len)


# --- which metrics gepa takes (before any network) ---


class TestMetricContract:
    """The SDK checks a gepa metric exactly as ``dspy.GEPA`` does, before any network call.

    DSPy binds five ``None`` arguments to the metric's signature and raises its own
    ``TypeError`` when they do not bind. Hosted gepa refuses nothing a local
    ``dspy.GEPA`` accepts, so a ``*args`` metric passes silently, and a metric that
    returns a bare score runs with the feedback DSPy derives from that score.
    """

    def test_a_two_argument_metric_raises_dspys_refusal(self, mock_httpx):
        train, val = _examples()
        with pytest.raises(TypeError) as raised:
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=scalar_metric,
                max_metric_calls=_BUDGET,
            )
        # DSPy's own words first, then the user's metric by name, signature, file and line,
        # so the author finds the function to fix without reading the SDK's frames.
        message = str(raised.value)
        assert message.startswith(_DSPY_GEPA_REFUSAL)
        assert f"tests.test_optimize.scalar_metric(example, pred) at {__file__}:{_SCALAR_METRIC_LINE}" in message
        assert "cmpnd/optimization.py" not in message and "Signature.bind" not in message
        assert isinstance(raised.value.__cause__, TypeError)
        mock_httpx.Client.assert_not_called()

    def test_a_refused_callable_object_is_named_by_its_class(self, mock_httpx):
        class Judge:
            def __call__(self, gold, pred):
                return 1.0

        train, val = _examples()
        with pytest.raises(TypeError) as raised:
            _sdk().optimize_deployment(
                "d_depA", optimizer="gepa", trainset=train, valset=val, metric=Judge(), max_metric_calls=_BUDGET
            )
        message = str(raised.value)
        assert message.startswith(_DSPY_GEPA_REFUSAL)
        assert "TestMetricContract.test_a_refused_callable_object_is_named_by_its_class.<locals>.Judge" in message
        assert f"{__file__}:" in message

    def test_a_five_argument_metric_runs_without_a_warning(self, mock_httpx, recwarn):
        train, val = _examples()
        _one_completed_step(mock_httpx)
        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )
        assert result.deployment_id == "dep-B"
        assert [str(w.message) for w in recwarn.list if "metric" in str(w.message)] == []

    def test_acceptance_names_the_run_and_the_command_that_watches_it(self, mock_httpx, capsys):
        """The run's id and the watch command reach the caller once serve accepts the run,
        not when the call returns, so proposals can be watched while the run is live."""
        train, val = _examples()
        client = _one_completed_step(mock_httpx)
        seen_while_polling: list[str] = []
        answers = list(client.get.side_effect)

        def poll(*args, **kwargs):
            seen_while_polling.append(capsys.readouterr().err)
            return answers.pop(0)

        client.get.side_effect = poll
        with _no_sleep():
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )
        assert seen_while_polling, "the run was never polled"
        assert "optimization opt-0 accepted" in seen_while_polling[0]
        assert "cmpnd optimizations iterations opt-0 --full" in seen_while_polling[0]

    def test_a_varargs_metric_runs_without_a_warning(self, mock_httpx, recwarn):
        """``dspy.GEPA`` binds five arguments to ``*args`` and accepts it silently."""

        def varargs_metric(*args):
            return 1.0

        train, val = _examples()
        client = _one_completed_step(mock_httpx)
        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=varargs_metric,
                max_metric_calls=_BUDGET,
            )
        assert result.deployment_id == "dep-B"
        assert client.post.call_args_list, "the varargs run never initiated a step"
        assert [str(w.message) for w in recwarn.list if "metric" in str(w.message)] == []

    def test_a_non_callable_metric_raises_dspys_refusal(self, mock_httpx):
        train, val = _examples()
        with pytest.raises(TypeError, match=r"GEPA metric must accept five arguments"):
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=cast("Any", "not a callable at all"),
            )
        mock_httpx.Client.assert_not_called()

    def test_a_metric_whose_lms_sits_among_the_five_is_refused_before_the_run(self, mock_httpx):
        """``dspy.GEPA``'s check passes ``(gold, pred, trace, lms=None, pred_name=None,
        pred_trace=None)``, but the kernel fills ``lms`` positionally and then passes it by
        keyword, so every rollout would raise. The SDK refuses it before any network call."""
        train, val = _examples()

        def judging(gold, pred, trace, lms=None, pred_name=None, pred_trace=None):
            return 1.0

        with pytest.raises(ValueError, match="cannot be called by the kernel"):
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=judging,
                max_metric_calls=_BUDGET,
            )
        mock_httpx.Client.assert_not_called()

    @pytest.mark.parametrize(
        "metric",
        [
            lambda gold, pred: 1.0,
            lambda gold, pred, trace=None: 1.0,
            lambda *args: 1.0,
            lambda gold, pred, trace, pred_name, pred_trace: 1.0,
            lambda gold, pred, trace, pred_name, pred_trace, lms=None: 1.0,
            lambda gold, pred, trace, pred_name, pred_trace, lms: 1.0,
            lambda gold, pred, trace, *, pred_name=None, pred_trace=None: 1.0,
            "not a callable at all",
        ],
    )
    def test_the_sdk_accepts_and_refuses_what_dspy_gepa_does(self, metric):
        """Run the same metric through ``dspy.GEPA`` and through the SDK's check."""

        def outcome(check):
            try:
                check()
            except TypeError as refused:
                return str(refused)
            return None

        dspy_says = outcome(lambda: dspy.GEPA(metric=metric, max_metric_calls=1, reflection_lm=dspy.LM("openai/x")))
        assert outcome(lambda: optimization._check_metric_arity(metric)) == dspy_says

    def test_retired_optimizer_names_what_to_run_instead(self, mock_httpx):
        """A name the platform used to accept gets an answer, not a correction — and gets
        it before a bundle is built, let alone uploaded.

        Driven from the module's own retired set rather than a list restated here, so a
        name added to the retirement is covered by this the moment it is added.
        """
        train, val = _examples()
        assert optimization._RETIRED_OPTIMIZERS, "a retirement with no names is not one"
        for retired in sorted(optimization._RETIRED_OPTIMIZERS):
            with pytest.raises(ValueError, match="retired.*gepa"):
                _sdk().optimize_deployment(
                    "d_depA",
                    optimizer=retired,
                    trainset=train,
                    valset=val,
                    metric=feedback_metric,
                )
        mock_httpx.Client.assert_not_called()

    def test_unknown_optimizer(self, mock_httpx):
        train, val = _examples()
        with pytest.raises(ValueError, match="unknown optimizer"):
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="nope",
                trainset=train,
                valset=val,
                metric=scalar_metric,
            )
        mock_httpx.Client.assert_not_called()


# --- the core loop ---


class TestLoop:
    def test_one_call_runs_one_optimization(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": "https://serve.example/api/v1/optimizations/opt-0/bundle",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=204)]
        client.get.side_effect = [
            _resp({"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"}),
        ]

        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
                seed=7,
            )

        # One initiate, an UPLOAD on the starting deployment with the caller's seed.
        (init,) = client.post.call_args_list
        assert "/deployments/d_depA/optimize/gepa" in init.args[0]
        assert init.kwargs["json"]["data"] == "upload"
        assert init.kwargs["json"]["config"]["seed"] == 7

        # The bundle is PUT exactly once, raw, to the slot serve answered.
        (upload,) = client.put.call_args_list
        assert upload.args[0] == "https://serve.example/api/v1/optimizations/opt-0/bundle"
        assert upload.kwargs["content"]

        # One poll, and the call returns the run's result deployment with its score.
        assert client.get.call_count == 1
        assert isinstance(result, execution.DeployedProgram)
        assert result.deployment_id == "dep-B"
        assert result.score == 0.5

    def test_a_run_with_no_result_returns_the_starting_deployment(self, mock_httpx):
        """A completed run that produced no result deployment leaves the caller's own."""
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": "https://serve.example/api/v1/optimizations/opt-0/bundle",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=204)]
        client.get.side_effect = [_resp({"status": "completed", "best_score": 0.4})]

        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )

        assert result.deployment_id == "d_depA"
        assert result.score == 0.4

    def test_upload_is_a_raw_put_to_the_slot(self, mock_httpx):
        """Serve answers awaiting_data with one PUT slot. The bundle goes out
        as the raw PUT body to that URL, never as a multipart form."""
        client = _client(mock_httpx)
        train, val = _examples()

        # The initiate goes through client.post; the bundle upload is a PUT, so
        # it lands on client.put and must not consume a post.
        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": "http://worker:8082/uploads/opt-0",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(is_success=True, status_code=202)]
        client.get.side_effect = [
            _resp({"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"}),
        ]

        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )

        # The bundle was PUT (raw bytes) to the worker's slot, never POSTed.
        put = client.put.call_args
        assert put.args == ("http://worker:8082/uploads/opt-0",)
        assert put.kwargs["content"]  # raw zip bytes, not a multipart `files=`
        assert put.kwargs["headers"]["Content-Type"] == "application/zip"
        # The one client.post call is the initiate (no upload among them).
        assert len(client.post.call_args_list) == 1
        assert result.deployment_id == "dep-B"

    def test_the_loop_arguments_are_gone(self, mock_httpx):
        """One call is one run, so the arguments that bounded a loop of runs are refused."""
        train, val = _examples()
        for retired in ({"max_steps": 1}, {"patience": 2}):
            with pytest.raises(TypeError):
                _sdk().optimize_deployment(
                    "d_depA",
                    optimizer="gepa",
                    trainset=train,
                    valset=val,
                    metric=feedback_metric,
                    max_metric_calls=_BUDGET,
                    **retired,
                )

    def test_optimizes_the_given_deployment_and_never_deploys(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": "https://serve.example/api/v1/optimizations/opt-0/bundle",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=204)]
        client.get.side_effect = [
            _resp({"status": "completed", "best_score": 0.7, "result_deployment_id": "dep-B"}),
        ]

        with (
            _no_sleep(),
            mock.patch.object(optimization.deployment, "deploy_module_under", autospec=True) as m_deploy,
            mock.patch.object(optimization.deployment, "deploy_program_under", autospec=True) as m_deploy_program,
        ):
            result = _sdk().optimize_deployment(
                execution.DeployedProgram("d_depA"),
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )

        m_deploy.assert_not_called()
        m_deploy_program.assert_not_called()
        # Step 0 targets the caller's deployment, and the optimizer defaults to gepa.
        init0 = client.post.call_args_list[0]
        assert "/deployments/d_depA/optimize/gepa" in init0.args[0]
        assert result.deployment_id == "dep-B"


# --- failure surfacing ---


class TestFailures:
    def test_failed_status_raises_optimize_failed(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": "https://serve.example/api/v1/optimizations/opt-0/bundle",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=204)]
        client.get.side_effect = [
            _resp({"status": "failed", "error": "trainset row 1 missing label field(s): ['answer']"}),
        ]

        with _no_sleep(), pytest.raises(cmpnd.OptimizeFailed, match="missing label field"):
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )

    def test_initiate_409_raises_optimize_error(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp({"error": "the deployment has no program"}, is_success=False, status_code=409),
        ]

        with _no_sleep(), pytest.raises(cmpnd.OptimizeError, match="the deployment has no program") as exc:
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )
        assert exc.value.status_code == 409

    def test_initiate_422_raises_optimize_error(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()

        client.post.side_effect = [
            _resp({"error": "No API key for provider 'Groq' (groq)"}, is_success=False, status_code=422),
        ]

        with _no_sleep(), pytest.raises(cmpnd.OptimizeError) as exc:
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )
        assert exc.value.status_code == 422


# --- network errors conform to the documented exception contract ---


class TestNetworkErrorsWrapped:
    """A network-level failure (httpx.RequestError: timeout, connect error, …)
    must surface as cmpnd.OptimizeError, not escape as a raw httpx exception — so
    optimize_deployment()'s documented contract (ValueError / cmpnd.OptimizeError / cmpnd.OptimizeFailed)
    holds even when the connection is flaky or a Lambda cold start exceeds the
    per-request timeout. These exercise the helpers directly with a real
    httpx.RequestError (the module isn't mocked here, so the class is real)."""

    def test_initiate_step_wraps_network_error(self):
        client = mock.MagicMock()
        client.post.side_effect = httpx.ConnectError("connection refused")
        with pytest.raises(cmpnd.OptimizeError, match="network error"):
            optimization._initiate_step(client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {})

    def test_upload_bundle_wraps_network_error(self):
        client = mock.MagicMock()
        client.put.side_effect = httpx.WriteTimeout("slow upload")
        initiated = {"upload_url": "http://x/api/v1/optimizations/opt-0/bundle", "upload_method": "PUT"}
        # The upload re-sends the same bytes to the same pinned slot, so a
        # transport blip is retried; the wrapped error surfaces once the budget
        # is spent.
        with _fake_clock(), pytest.raises(cmpnd.OptimizeError, match="network error"):
            optimization._upload_bundle(client, initiated, b"zip-bytes", endpoints=Endpoints("http://x"), api_key="k")

    def test_poll_wraps_network_error(self):
        client = mock.MagicMock()
        client.get.side_effect = httpx.ReadTimeout("lambda cold start")
        with _no_sleep(), pytest.raises(cmpnd.OptimizeError, match="network error"):
            optimization._poll_until_terminal(
                client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", "op-1", 1.0, 60.0
            )


# --- transient tolerance: the client half of the retryable-error contract ---


def _poll(client, *, timeout=600.0, poll_interval=3.0):
    return optimization._poll_until_terminal(
        client,
        Endpoints("http://x"),
        {"X-API-Key": "k"},
        "dep-1",
        "gepa",
        "op-1",
        poll_interval,
        timeout,
    )


_DONE = {"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"}


class TestPollSaysWhyARunWaits:
    """A run serve holds because its org is at its concurrency cap waits on the org's
    own runs, so the caller is told once which limit it hit and how to free a place."""

    _HELD = {
        "status": "queued",
        "queued_reason": "org_concurrency_limit",
        "concurrency_limit": 1,
        "running_optimizations": 1,
    }

    def test_a_run_held_for_its_orgs_cap_warns_once(self, caplog):
        client = mock.create_autospec(httpx.Client, instance=True)
        client.get.side_effect = [_resp(self._HELD), _resp(self._HELD), _resp(_DONE)]

        with _fake_clock(), caplog.at_level(logging.WARNING, logger="cmpnd.optimize"):
            _poll(client)

        warnings = [r.getMessage() for r in caplog.records if "cmpnd optimizations cancel" in r.getMessage()]
        assert len(warnings) == 1
        assert "op-1" in warnings[0]
        assert "1 hosted optimization" in warnings[0]

    def test_a_run_queued_for_the_optimizers_capacity_warns_nothing(self, caplog):
        client = mock.create_autospec(httpx.Client, instance=True)
        client.get.side_effect = [_resp({"status": "queued"}), _resp(_DONE)]

        with _fake_clock(), caplog.at_level(logging.WARNING, logger="cmpnd.optimize"):
            _poll(client)

        assert not [r for r in caplog.records if "cmpnd optimizations cancel" in r.getMessage()]


class TestPollTransientTolerance:
    """The poll is what a caller blocks on for the length of a run, so one
    transient answer or one reset connection must not destroy a healthy run."""

    def test_rides_through_transient_responses_then_completes(self):
        client = mock.MagicMock()
        client.get.side_effect = [_transient(), _transient(), _resp(_DONE)]

        with _fake_clock() as clock:
            status = _poll(client)

        assert status["result_deployment_id"] == "dep-B"
        assert client.get.call_count == 3
        assert len(clock.sleeps) == 2  # one backoff per transient answer

    def test_waits_out_a_long_outage_until_the_run_completes(self):
        """Serve answers 503 through a release while the run goes on, so the poll waits
        past the bounded budget a single request gets, until serve answers again."""
        client = _spec_client()
        outage = retry.MAX_ATTEMPTS * 3
        client.get.side_effect = [_transient() for _ in range(outage)] + [_resp(_DONE)]

        with _fake_clock() as clock:
            status = _poll(client, timeout=3600.0)

        assert status["result_deployment_id"] == "dep-B"
        assert client.get.call_count == outage + 1
        assert clock.slept > retry.BUDGET_SECONDS, clock.sleeps

    def test_an_outage_that_outlasts_the_timeout_ends_as_a_timeout_naming_the_run(self):
        client = _spec_client()
        client.get.return_value = _transient()

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError) as exc:
            _poll(client, timeout=300.0)

        assert "did not finish within 300.0s" in str(exc.value)
        assert exc.value.optimization_id == "op-1"
        assert clock.now <= 300.0
        assert client.get.call_count > retry.MAX_ATTEMPTS

    def test_says_once_that_it_is_waiting_and_once_that_it_rode_through(self, caplog):
        client = _spec_client()
        client.get.side_effect = [_transient(), _transient(), _transient(), _resp(_DONE)]

        with _fake_clock(), caplog.at_level(logging.WARNING, logger="cmpnd.optimize"):
            _poll(client)

        waiting = [r for r in caplog.records if "waits until serve answers again" in r.getMessage()]
        assert len(waiting) == 1
        assert "503" in waiting[0].getMessage()
        assert "3 transient responses" in caplog.text

    def test_a_non_retryable_500_still_fails_fast(self):
        client = mock.MagicMock()
        client.get.return_value = _resp({"error": "boom"}, is_success=False, status_code=500)

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError, match="HTTP 500"):
            _poll(client)

        assert client.get.call_count == 1  # no budget burned
        assert clock.sleeps == []

    def test_retryable_true_is_honoured_on_an_unexpected_status(self):
        # The body field, not the status list, is the primary signal.
        client = mock.MagicMock()
        client.get.side_effect = [_transient(status_code=500), _resp(_DONE)]

        with _fake_clock():
            assert _poll(client)["status"] == "completed"

        assert client.get.call_count == 2

    def test_honours_retry_after_and_caps_what_it_will_honour(self):
        client = mock.MagicMock()
        client.get.side_effect = [_transient(retry_after=5), _resp(_DONE)]
        with _fake_clock() as clock:
            _poll(client)
        assert clock.sleeps == [5.0]

        client = mock.MagicMock()
        client.get.side_effect = [_transient(retry_after=3600), _resp(_DONE)]
        with _fake_clock() as clock:
            _poll(client)
        assert clock.sleeps == [retry.MAX_DELAY_SECONDS]

    def test_retry_never_sleeps_past_the_caller_timeout(self):
        client = mock.MagicMock()
        client.get.return_value = _transient()

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError):
            _poll(client, timeout=5.0)

        assert clock.slept <= 5.0, clock.sleeps
        assert clock.now <= 5.0

    def test_no_request_is_issued_at_or_after_the_caller_timeout(self):
        # Clipping the *sleep* to the deadline is not enough: waking exactly on
        # it and sending anyway starts a fresh request carrying its own HTTP
        # timeout, which is how the call overruns the bound it documents. Timing
        # the sends, not the sleeps, is what catches that.
        client = mock.MagicMock()
        started: list[float] = []

        with _fake_clock() as clock:

            def _send(*_args, **_kwargs):
                started.append(clock.now)
                return _transient()

            client.get.side_effect = _send
            with pytest.raises(cmpnd.OptimizeError):
                _poll(client, timeout=5.0)

        assert started, "the poll never sent anything"
        assert max(started) < 5.0, f"a request began at or past the deadline: {started}"

    def test_each_request_is_bounded_by_what_is_left_of_the_deadline(self):
        # Not starting a request AT the deadline is only half of it: one started
        # just before it would run a full HTTP timeout past it, so the call
        # overruns by the width of a request. The deadline bounds the whole
        # call, so it has to bound each request too.
        client = mock.MagicMock()
        budgets: list[float] = []

        with _fake_clock():

            def _send(*_args, **kwargs):
                budgets.append(_phases(kwargs["timeout"]).read)
                return _transient()

            client.get.side_effect = _send
            with pytest.raises(cmpnd.OptimizeError):
                _poll(client, timeout=5.0)

            assert budgets, "the poll never sent anything"
            for i, budget in enumerate(budgets):
                assert budget is not None and budget <= 5.0, f"request {i} could outlive the whole deadline: {budgets}"
        # The last one is squeezed against the deadline rather than given a full
        # HTTP timeout beyond it.
        assert budgets[-1] < optimization._HTTP_TIMEOUT_SECONDS, budgets

    def test_a_stalled_connect_cannot_stretch_the_deadline_by_a_whole_budget(self):
        # httpx applies a scalar timeout to each request phase *independently*,
        # not cumulatively, so handing every phase what is left of the deadline
        # lets connect and read sum to twice it. Connect is the phase that can
        # burn a full budget while achieving nothing, so it is capped short: the
        # overrun is then bounded by that cap rather than by the budget. httpx
        # has no cumulative deadline to ask for, which is why this is a cap and
        # not a fix.
        client = mock.MagicMock()
        client.get.return_value = _resp({"status": "running"})

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError):
            _poll(client, timeout=60.0, poll_interval=1.0)

        assert client.get.call_args_list, "the poll never sent anything"
        for call in client.get.call_args_list:
            phases = _phases(call.kwargs["timeout"])
            assert phases.connect is not None and phases.read is not None
            assert phases.connect <= optimization._CONNECT_TIMEOUT_SECONDS, phases
            # A budget shorter than the cap shortens connect too, so no phase can
            # outlast what is left of the deadline.
            assert phases.connect <= phases.read, phases

    def test_running_out_of_time_reads_as_a_timeout_not_a_transient_failure(self):
        # A run that simply did not finish must say so. Sleeping a whole poll
        # interval past the deadline and then sending anyway turns the honest
        # timeout into a network-style retry failure, which sends the reader
        # looking for an outage that never happened.
        client = mock.MagicMock()
        client.get.return_value = _resp({"status": "running"})

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError) as excinfo:
            _poll(client, timeout=5.0, poll_interval=3.0)

        assert "did not finish within" in str(excinfo.value)
        assert "transient" not in str(excinfo.value)
        for call in client.get.call_args_list:
            read = _phases(call.kwargs["timeout"]).read
            assert read is not None and read > 0, "a request was sent with no time left"

    def test_the_deadline_is_enforced_at_the_wire_not_before_it(self):
        # Every check outside the send answers "is there time left?" some instant
        # before the request actually happens, and the clock can cross the
        # deadline in between. A clock that advances on every reading forces that
        # window open deterministically instead of leaving it to chance.
        client = mock.MagicMock()
        client.get.return_value = _resp({"status": "running"})

        class DriftingClock(FakeClock):
            def monotonic(self) -> float:
                self.now += 1.0  # every reading is later than the last
                return self.now

        clock = DriftingClock()
        with mock.patch.object(optimization, "time", clock), pytest.raises(cmpnd.OptimizeError) as excinfo:
            _poll(client, timeout=5.0, poll_interval=3.0)

        assert "did not finish within" in str(excinfo.value)
        for call in client.get.call_args_list:
            read = _phases(call.kwargs["timeout"]).read
            assert read is not None and read > 0, "a request went to the wire with no time left"

    def test_a_brief_not_found_is_tolerated(self):
        # The client is polling an id the server itself minted, so an
        # immediately-fatal 404 loses a healthy run to a read that raced a write.
        client = mock.MagicMock()
        client.get.side_effect = [_resp({"error": "not found"}, is_success=False, status_code=404), _resp(_DONE)]

        with _fake_clock():
            assert _poll(client)["status"] == "completed"

    def test_the_not_found_grace_is_bounded_in_elapsed_seconds(self):
        client = mock.MagicMock()
        client.get.return_value = _resp({"error": "not found"}, is_success=False, status_code=404)

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError, match="404"):
            _poll(client)

        # A 404 that persists is real: it gives up on the grace window, well
        # inside the budget a genuinely transient answer would get.
        assert clock.slept <= optimization._MISSING_GRACE_SECONDS + retry.MAX_DELAY_SECONDS
        assert client.get.call_count < retry.MAX_ATTEMPTS

    def test_rides_through_a_transport_blip(self):
        client = mock.MagicMock()
        client.get.side_effect = [httpx.ConnectError("reset by peer"), _resp(_DONE)]

        with _fake_clock():
            assert _poll(client)["status"] == "completed"

    def test_a_survived_blip_is_logged(self, caplog):
        client = mock.MagicMock()
        client.get.side_effect = [_transient(), _transient(), _resp(_DONE)]

        with _fake_clock(), caplog.at_level("WARNING", logger="cmpnd.optimize"):
            _poll(client)

        assert "2 transient responses" in caplog.text

    def test_a_failed_status_still_wins_over_tolerance(self):
        client = mock.MagicMock()
        client.get.side_effect = [_transient(), _resp({"status": "failed", "error": "bad bundle"})]

        with _fake_clock(), pytest.raises(cmpnd.OptimizeFailed, match="bad bundle"):
            _poll(client)


class TestPollOfAPausedRun:
    """A paused run waits for its user, so the poll says why and stops, rather than
    polling until the timeout."""

    def test_a_paused_run_raises_with_its_reason_and_how_to_resume(self):
        client = _spec_client()
        client.get.side_effect = [
            _resp({"status": "running"}),
            _resp(
                {
                    "status": "paused",
                    "pause_reason": "provider_refused",
                    "pause_detail": {"error": "401 invalid api key"},
                }
            ),
        ]

        with _fake_clock(), pytest.raises(cmpnd.OptimizationPaused) as exc:
            _poll(client)

        paused = exc.value
        assert isinstance(paused, cmpnd.OptimizeError)
        assert paused.optimization_id == "op-1"
        assert paused.pause_reason == "provider_refused"
        assert paused.pause_detail == {"error": "401 invalid api key"}
        assert "401 invalid api key" in str(paused)
        assert "cmpnd optimizations resume op-1" in str(paused)
        assert client.get.call_count == 2

    def test_a_refused_poll_names_the_run(self):
        client = _spec_client()
        client.get.return_value = _resp({"error": "boom"}, is_success=False, status_code=500)

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError) as exc:
            _poll(client)

        assert exc.value.optimization_id == "op-1"


class TestInitiateAndUploadTolerance:
    def test_initiate_retries_a_retryable_response(self):
        # A 503 from the contract is the server stating the write did not land,
        # so re-sending cannot duplicate the step it was about to create.
        client = mock.MagicMock()
        client.post.side_effect = [_transient(), _resp({"optimization_id": "opt-0"}, status_code=201)]

        with _fake_clock():
            initiated = optimization._initiate_step(
                client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {}
            )

        assert initiated["optimization_id"] == "opt-0"
        assert client.post.call_count == 2

    def test_initiate_does_not_retry_a_bare_gateway_status(self):
        # A 504 comes from a hop between us and the server, which cannot know
        # whether the server minted the step. Re-sending on that guess is how one
        # step becomes two optimizations, so only the server's own `retryable`
        # earns a re-send here — unlike the poll, where a re-read is free.
        client = mock.MagicMock()
        client.post.side_effect = [
            _transient(status_code=504, retryable=False),
            _resp({"optimization_id": "opt-0"}, status_code=201),
        ]

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError, match="HTTP 504"):
            optimization._initiate_step(client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {})

        assert client.post.call_count == 1
        assert clock.sleeps == []

    def test_initiate_does_not_retry_a_transport_error(self):
        # No answer at all leaves it unknowable whether the step was created;
        # re-sending could mint a second one, so this one call fails loud.
        client = mock.MagicMock()
        client.post.side_effect = httpx.ConnectError("reset by peer")

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError, match="network error"):
            optimization._initiate_step(client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {})

        assert client.post.call_count == 1
        assert clock.sleeps == []

    def test_initiate_retries_serves_busy_worker_answer(self):
        # Serve answers a busy worker in the envelope and keeps the worker's wait.
        busy = httpx.Response(
            503,
            json={
                "error": "Cmpnd is busy right now. Try again after the wait this answer names.",
                "error_code": "worker_busy",
                "retryable": True,
                "retry_after": 3,
            },
            headers={"Retry-After": "3"},
        )
        client = _spec_client()
        client.post.side_effect = [busy, httpx.Response(201, json={"optimization_id": "opt-0"})]

        with _fake_clock() as clock:
            initiated = optimization._initiate_step(
                client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {}
            )

        assert initiated["optimization_id"] == "opt-0"
        assert client.post.call_count == 2
        assert clock.sleeps and clock.sleeps[0] >= 3

    def test_initiate_shows_the_workers_message_for_a_refusal_of_the_request(self):
        # A refusal about the request keeps the worker's message beside serve's code.
        client = _spec_client()
        client.post.return_value = httpx.Response(
            409, json={"error": "no dataset was uploaded", "error_code": "optimize_data_missing"}
        )

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError, match="no dataset was uploaded") as exc:
            optimization._initiate_step(client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {})

        assert exc.value.error_code == "optimize_data_missing"
        assert client.post.call_count == 1

    def test_initiate_still_fails_fast_on_a_client_error(self):
        client = mock.MagicMock()
        client.post.return_value = _resp({"error": "the deployment has no program"}, is_success=False, status_code=409)

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError, match="the deployment has no program"):
            optimization._initiate_step(client, Endpoints("http://x"), {"X-API-Key": "k"}, "dep-1", "gepa", {})

        assert client.post.call_count == 1

    def test_upload_retries_a_retryable_response(self):
        client = mock.MagicMock()
        client.put.side_effect = [_transient(), _resp(status_code=204)]
        initiated = {"upload_url": "http://worker:8082/uploads/opt-0"}

        with _fake_clock():
            optimization._upload_bundle(client, initiated, b"zip-bytes", endpoints=Endpoints("http://x"), api_key="k")

        assert client.put.call_count == 2


class TestUploadErrorsNameTheRun:
    """Serve accepted the run before the upload, so every upload error carries its
    ``op_`` id, and the caller can still watch, resume or cancel the run by it."""

    _SLOT = "http://x/api/v1/optimizations/op_run/bundle"

    @staticmethod
    def _upload(initiated: dict[str, Any], answer) -> None:
        with httpx.Client(transport=httpx.MockTransport(answer)) as client:
            optimization._upload_bundle(client, initiated, b"zip-bytes", endpoints=Endpoints("http://x"), api_key="k")

    def test_a_refused_upload_names_the_run(self):
        with pytest.raises(cmpnd.OptimizeError, match="HTTP 413") as caught:
            self._upload(
                {"optimization_id": "op_run", "upload_url": self._SLOT},
                lambda request: httpx.Response(413, text="bundle too large"),
            )
        assert caught.value.optimization_id == "op_run"

    def test_a_network_error_names_the_run(self):
        def unreachable(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("connection refused", request=request)

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError, match="network error") as caught:
            self._upload({"optimization_id": "op_run", "upload_url": self._SLOT}, unreachable)
        assert caught.value.optimization_id == "op_run"

    def test_transient_answers_past_the_budget_name_the_run(self):
        with _fake_clock(), pytest.raises(cmpnd.OptimizeError, match="gave up") as caught:
            self._upload(
                {"optimization_id": "op_run", "upload_url": self._SLOT},
                lambda request: httpx.Response(503, text="unavailable"),
            )
        assert caught.value.optimization_id == "op_run"

    def test_a_missing_slot_names_the_run(self):
        with pytest.raises(cmpnd.OptimizeError, match="upload_url") as caught:
            self._upload({"optimization_id": "op_run"}, lambda request: httpx.Response(200))
        assert caught.value.optimization_id == "op_run"


class TestUploadAuthentication:
    """Serve authenticates its bundle upload route with the API key, and
    the SDK sends the key on the upload only to the configured endpoint's origin."""

    _OWN_SLOT = "http://localhost:3000/api/v1/optimizations/opt-0/bundle"

    @staticmethod
    def _upload(initiated: dict[str, Any]) -> list[httpx.Request]:
        sent: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            request.read()
            sent.append(request)
            return httpx.Response(200)

        with httpx.Client(transport=httpx.MockTransport(answer)) as client:
            optimization._upload_bundle(
                client,
                initiated,
                b"zip-bytes",
                endpoints=Endpoints("http://localhost:3000"),
                api_key="ct_test_key",
            )
        return sent

    def test_upload_to_the_endpoint_carries_the_api_key(self):
        (upload,) = self._upload({"upload_url": self._OWN_SLOT, "upload_method": "PUT"})

        assert upload.method == "PUT"
        assert str(upload.url) == self._OWN_SLOT
        assert upload.headers["X-API-Key"] == "ct_test_key"
        assert upload.headers["Content-Type"] == "application/zip"
        assert upload.content == b"zip-bytes"

    def test_upload_to_another_origin_carries_no_api_key(self):
        (upload,) = self._upload({"upload_url": "http://worker:8082/uploads/opt-0", "upload_method": "PUT"})

        assert "X-API-Key" not in upload.headers
        assert upload.headers["Content-Type"] == "application/zip"

    def test_upload_is_a_raw_put_whatever_form_the_answer_names(self):
        (upload,) = self._upload(
            {"upload_url": self._OWN_SLOT, "upload_method": "POST", "upload_fields": {"key": "programs/x/data.zip"}}
        )

        assert upload.method == "PUT"
        assert upload.headers["Content-Type"] == "application/zip"
        assert upload.content == b"zip-bytes"

    def test_optimize_hands_the_configured_endpoint_and_key_to_the_upload(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()
        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "opt-0",
                    "status": "awaiting_data",
                    "upload_url": self._OWN_SLOT,
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=200)]
        client.get.side_effect = [_resp({"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"})]

        with _no_sleep():
            _sdk().optimize_deployment(
                "d_depA",
                optimizer="gepa",
                trainset=train,
                valset=val,
                metric=feedback_metric,
                max_metric_calls=_BUDGET,
            )

        put = client.put.call_args
        assert put.args == (self._OWN_SLOT,)
        assert put.kwargs["headers"]["X-API-Key"] == "ct_test_key"
        assert put.kwargs["headers"]["Content-Type"] == "application/zip"


# --- the deployment, not a local program, names the run's model and account ---


class TestOptimizeDeployment:
    def _run(self, monkeypatch, facts):
        monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda cfg, deployment_id: facts)
        captured = {}

        def bundle(trainset, valset, metric, proposer, declarations):
            captured["declarations"] = declarations
            return b"bundle"

        def steps(cfg, bundle, deployment_id, **kwargs):
            captured["cfg"] = cfg
            captured["deployment_id"] = deployment_id
            return ("dep-B", 0.5, "op_run")

        monkeypatch.setattr(optimization, "_build_optimization_bundle", bundle)
        monkeypatch.setattr(optimization, "_run_optimization", steps)
        monkeypatch.setattr(
            optimization,
            "_deployed_program",
            lambda deployment_id, cfg, score, optimization_run_id: (deployment_id, score),
        )
        cmpnd.configuration._configure("ct_global", "http://global.test", None, None)
        result = cmpnd.Client(api_key="ct_client", endpoint="http://client.test").optimize_deployment(
            "d_depA",
            trainset=[],
            valset=[],
            metric=feedback_metric,
            reflection_lm="openai/gpt-4o",
            max_metric_calls=_BUDGET,
        )
        return result, captured

    def test_the_deployments_model_carries_a_default_lm_declaration(self, monkeypatch):
        from cmpnd import authored, lm_configuration

        lm_configuration.begin_authored()
        try:
            lm_configuration.configure_lm("default-lm", supported_params=["response_format"])
            facts = authored.ProgramFacts(lm={"model": "openai/gpt-4o-mini"})
            _, captured = self._run(monkeypatch, facts)
        finally:
            lm_configuration.reset()
        assert captured["declarations"]["default-lm"]["model"] == "openai/gpt-4o-mini"

    def test_a_deployment_with_no_signature_declares_no_default_lm(self, monkeypatch):
        _, captured = self._run(monkeypatch, None)
        assert "default-lm" not in captured["declarations"]

    def test_the_run_uses_the_clients_account_and_not_the_global_one(self, monkeypatch):
        result, captured = self._run(monkeypatch, None)
        assert (captured["cfg"].api_key, captured["cfg"].endpoint) == ("ct_client", "http://client.test")
        assert captured["deployment_id"] == "d_depA"
        assert result == ("dep-B", 0.5)

    def test_a_closed_client_is_refused(self):
        client = _sdk()
        client.close()
        with pytest.raises(RuntimeError, match="closed"):
            client.optimize_deployment("d_depA", trainset=[], valset=[], metric=feedback_metric)


class _Wire:
    """A real ``httpx.Client`` for ``cmpnd.optimization``, over an ``httpx.MockTransport``.

    Each request takes the next answer queued for its method, and every request is
    recorded as it went on the wire. A request with no answer queued fails the test.
    """

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.answers: dict[str, list[httpx.Response]] = {}

    def answer(self, method: str, status_code: int, body: dict[str, Any]) -> None:
        self.answers.setdefault(method, []).append(httpx.Response(status_code, json=body))

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        queued = self.answers.get(request.method)
        assert queued, f"no answer queued for {request.method} {request.url}"
        return queued.pop(0)

    def sent(self, method: str) -> list[httpx.Request]:
        return [request for request in self.requests if request.method == method]


@pytest.fixture
def wire():
    """Replace ``cmpnd.optimization``'s client factory with the real one over a ``_Wire``."""
    recorder = _Wire()

    def new_client(**kwargs: Any) -> httpx.Client:
        return _http.new_client(transport=httpx.MockTransport(recorder.handle), **kwargs)

    stand_in = types.SimpleNamespace(**{**vars(_http), "new_client": new_client})
    with mock.patch.object(optimization, "_http", stand_in):
        yield recorder


def questions(original, current, weights, examples, max_questions, *, task_context, lms=None):
    return [{"name": "hint", "instructions": "Is there a hint?"}]


@pytest.mark.parametrize("name", ["reanchor", "side_questions"])
def test_decision_optimizer_wire(wire, name):
    wire.answer(
        "POST",
        201,
        {
            "optimization_id": "op_1",
            "status": "awaiting_data",
            "upload_url": "http://localhost:3000/api/v1/optimizations/op_1/bundle",
            "upload_method": "PUT",
        },
    )
    wire.answer("PUT", 204, {})
    wire.answer("GET", 200, {"status": "completed", "result_deployment_id": "dep-B", "best_score": 0.5})
    side = name == "side_questions"
    _sdk().optimize_deployment(
        "d_0123456789ab",
        optimizer=name,
        trainset=_examples()[0],
        metric=scalar_metric,
        proposer=questions if side else None,
        poll_interval=0,
    )
    post, upload, poll = wire.requests
    assert post.url.path.endswith(f"/optimize/{name}")
    assert poll.url.path.endswith(f"/optimize/{name}/op_1")
    assert json.loads(post.content)["config"] == (
        {"max_proposals": 3, "reflection_minibatch_size": 60, "check_fraction": 0.5, "n_folds": 5, "seed": 0}
        if side
        else {}
    )
    with zipfile.ZipFile(io.BytesIO(upload.content)) as bundle:
        assert not bundle.read("valset.ndjson").strip()
        assert ("proposer.py" in bundle.namelist()) == side


def test_side_questions_carries_a_reflection_lms_model_type(wire):
    """side_questions reflects through the same `reflection-lm` binding as GEPA, so a
    reflection_lm that states a model_type other than DSPy's default reaches the run."""
    import inspect

    import dspy

    default = inspect.signature(dspy.LM.__init__).parameters["model_type"].default
    stated = "chat" if default != "chat" else "responses"
    wire.answer(
        "POST",
        201,
        {
            "optimization_id": "op_1",
            "status": "awaiting_data",
            "upload_url": "http://localhost:3000/api/v1/optimizations/op_1/bundle",
            "upload_method": "PUT",
        },
    )
    wire.answer("PUT", 204, {})
    wire.answer("GET", 200, {"status": "completed", "result_deployment_id": "dep-B", "best_score": 0.5})
    _sdk().optimize_deployment(
        "d_0123456789ab",
        optimizer="side_questions",
        trainset=_examples()[0],
        metric=scalar_metric,
        reflection_lm=dspy.LM("openai/deepseek-4.1-flash", model_type=stated),
        poll_interval=0,
    )
    config = json.loads(wire.requests[0].content)["config"]
    assert config["reflection_model"] == "openai/deepseek-4.1-flash"
    assert config["reflection_model_type"] == stated


@pytest.mark.parametrize(
    "name,kwargs,key",
    [
        ("reanchor", {"proposer": questions}, "proposer"),
        ("reanchor", {"reflection_lm": "openai/gpt-4o"}, "reflection"),
        ("reanchor", {"max_proposals": 1}, "max_proposals"),
        ("side_questions", {}, "proposer"),
        ("side_questions", {"config": {"dataset_metric": True}}, "dataset_metric"),
        ("side_questions", {"config": {"checkset": []}}, "checkset"),
        ("side_questions", {"config": {"class_weight": {0: -1}}, "proposer": questions}, "class_weight"),
        ("side_questions", {"auto": "light"}, "auto"),
    ],
)
def test_decision_optimizer_refuses_unsupported_settings(wire, name, kwargs, key):
    with pytest.raises(ValueError, match=key):
        _sdk().optimize_deployment(
            "d_0123456789ab", optimizer=name, trainset=_examples()[0], metric=scalar_metric, **kwargs
        )
    assert not wire.requests


class TestContinueOptimization:
    """``continue_optimization`` starts a run from one candidate of a completed run.

    Serve answers the continue request with the new run, its deployment and its
    optimizer, and the evaluation data is the parent's, so the client uploads nothing.
    The tests about the request drive a real client and read what went on the wire.
    """

    _ANSWER = {
        "optimization_id": "op_child",
        "status": "queued",
        "deployment_id": "d_candidate",
        "optimizer": "gepa",
        "continued_from_run_id": "op_parent",
        "continued_from_candidate_id": "ca_candidate01",
        "candidate_score": 1.0,
        "candidate_instructions": {"self": "Answer with the word `correct`."},
    }

    _DONE = {"status": "completed", "best_score": 1.0, "result_deployment_id": "d_result"}

    def test_a_continuation_posts_its_candidate_and_budget_and_waits_for_the_result(self, wire):
        wire.answer("POST", 201, self._ANSWER)
        wire.answer("GET", 200, self._DONE)

        with _no_sleep():
            result = _sdk().continue_optimization("op_parent", candidate="ca_candidate01", max_metric_calls=30)

        (request,) = wire.sent("POST")
        assert str(request.url) == "http://localhost:3000/api/v1/optimizations/op_parent/continue"
        assert json.loads(request.content) == {"candidate_id": "ca_candidate01", "max_metric_calls": 30}
        assert request.headers["X-API-Key"] == "ct_test_key"
        assert wire.sent("PUT") == [], "a continuation uploads nothing"
        (poll,) = wire.sent("GET")
        assert poll.url.path == "/api/v1/deployments/d_candidate/optimize/gepa/op_child"
        assert isinstance(result, execution.DeployedProgram)
        assert result.deployment_id == "d_result"
        assert result.score == 1.0
        assert result.optimization_run_id == "op_child"

    def test_starting_a_continuation_returns_serves_answer_without_waiting(self, wire):
        """The CLI's `--async` and its receipt read this answer before any poll."""
        wire.answer("POST", 201, self._ANSWER)

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        assert optimization.start_continuation("op_parent", cfg=cfg, auto="light") == self._ANSWER
        (request,) = wire.sent("POST")
        assert str(request.url) == "http://client.test/api/v1/optimizations/op_parent/continue"
        assert json.loads(request.content) == {"auto": "light"}
        assert wire.sent("GET") == []

    def test_a_continuation_posts_its_proposal_budget(self, wire):
        """`max_proposals` counts the new run's proposals from zero, and may ride beside
        `max_metric_calls`."""
        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        for budget in ({"max_proposals": 5}, {"max_proposals": 5, "max_metric_calls": 300}):
            wire.answer("POST", 201, self._ANSWER)
            optimization.start_continuation("op_parent", cfg=cfg, **budget)
            assert json.loads(wire.sent("POST")[-1].content) == budget

    def test_it_continues_from_an_optimization_result(self, wire):
        wire.answer("POST", 201, self._ANSWER)
        wire.answer("GET", 200, self._DONE)
        result = execution.DeployedProgram("d_result", optimization_run_id="op_parent")

        with _no_sleep():
            assert _sdk().continue_optimization(result, max_metric_calls=10).optimization_run_id == "op_child"
        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_parent/continue"

    @pytest.mark.parametrize(
        "budget",
        [{}, {"max_metric_calls": 10, "auto": "light"}],
        ids=["no budget", "two budgets"],
    )
    def test_it_needs_exactly_one_budget_before_any_request(self, mock_httpx, budget):
        """A continuation takes no config, so its refusal names only its parameters."""
        client = _client(mock_httpx)
        with pytest.raises(ValueError, match="budget") as refused:
            _sdk().continue_optimization("op_parent", **budget)
        message = str(refused.value)
        assert "max_metric_calls" in message and "auto" in message and "max_proposals" in message
        assert "config" not in message and "max_full_evals" not in message
        assert client.post.call_count == 0

    def test_a_deployment_that_is_no_result_names_no_run(self, mock_httpx):
        client = _client(mock_httpx)
        with pytest.raises(ValueError, match="optimization"):
            _sdk().continue_optimization(execution.DeployedProgram("d_plain"), max_metric_calls=10)
        assert client.post.call_count == 0

    def test_a_refusal_raises_with_serves_reason_and_code(self, wire):
        wire.answer("POST", 409, {"error": "optimization op_parent has not completed", "error_code": "not_completed"})

        with pytest.raises(optimization.OptimizeError, match="has not completed") as raised:
            _sdk().continue_optimization("op_parent", max_metric_calls=10)
        assert raised.value.error_code == "not_completed"
        assert raised.value.status_code == 409
        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_parent/continue"

    def test_a_sweep_posts_its_model_and_credential(self, wire):
        """A sweep is a continuation that names the student model and the credential it spends."""
        wire.answer(
            "POST", 201, {**self._ANSWER, "model": "bedrock/us.amazon.nova-micro-v1:0", "credential_name": "bedrock"}
        )
        wire.answer("GET", 200, self._DONE)
        bedrock = cmpnd.credentials._mint("bedrock", ("converse",), "https://bedrock-runtime.us-east-1.amazonaws.com")

        with _no_sleep():
            _sdk().continue_optimization(
                "op_parent", model="bedrock/us.amazon.nova-micro-v1:0", provider=bedrock, max_metric_calls=30
            )
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {
            "max_metric_calls": 30,
            "model": "bedrock/us.amazon.nova-micro-v1:0",
            "credential_name": "bedrock",
        }

    def test_a_sweep_with_a_model_alone_sends_no_credential(self, wire):
        wire.answer("POST", 201, self._ANSWER)

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        optimization.start_continuation("op_parent", cfg=cfg, model="openai/gpt-4o-mini", auto="light")
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {"auto": "light", "model": "openai/gpt-4o-mini"}

    def test_a_sweep_refuses_a_credential_named_by_a_string(self, mock_httpx):
        client = _client(mock_httpx)
        with pytest.raises(TypeError, match=r"client\.get_provider"):
            _sdk().continue_optimization(
                "op_parent", model="openai/gpt-4o-mini", provider="openai", max_metric_calls=10
            )  # type: ignore[arg-type]
        assert client.post.call_count == 0

    def test_a_continuation_posts_its_reflection_model_and_provider(self, wire):
        """The reflection model and its provider travel apart from the student's."""
        wire.answer(
            "POST",
            201,
            {**self._ANSWER, "reflection_model": "anthropic/claude-opus-4", "reflection_credential_name": "anthropic"},
        )
        wire.answer("GET", 200, self._DONE)
        anthropic = cmpnd.credentials._mint("anthropic", ("chat_completions",), "https://api.anthropic.com")

        with _no_sleep():
            _sdk().continue_optimization(
                "op_parent", reflection_model="anthropic/claude-opus-4", reflection_provider=anthropic, auto="light"
            )
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {
            "auto": "light",
            "reflection_model": "anthropic/claude-opus-4",
            "reflection_credential_name": "anthropic",
        }

    def test_a_reflection_model_alone_sends_no_provider(self, wire):
        wire.answer(
            "POST", 201, {**self._ANSWER, "reflection_model": "openai/gpt-5", "reflection_credential_name": None}
        )

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        optimization.start_continuation("op_parent", cfg=cfg, reflection_model="openai/gpt-5", auto="light")
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {"auto": "light", "reflection_model": "openai/gpt-5"}

    @pytest.mark.parametrize(
        "choice",
        [{"reflection_model": "openai/gpt-5"}, {"reflection_credential_name": "openai"}],
        ids=["a reflection model", "a reflection provider"],
    )
    def test_a_platform_that_ignores_the_reflection_fields_names_the_run_it_started(self, wire, choice):
        """An older serve ignores the fields, and its answer names no reflection model."""
        wire.answer("POST", 201, self._ANSWER)

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        with pytest.raises(optimization.OptimizeError, match="predates") as raised:
            optimization.start_continuation("op_parent", cfg=cfg, auto="light", **choice)
        assert raised.value.error_code == "reflection_model_unsupported"
        assert raised.value.optimization_id == "op_child"
        assert "started op_child" in str(raised.value)
        assert "cmpnd optimizations cancel op_child" in str(raised.value)
        assert len(wire.sent("POST")) == 1, "the SDK cancels nothing on its own"

    def test_a_continuation_without_a_reflection_choice_reads_no_reflection_answer(self, wire):
        """A continuation that names no reflection model works against an older serve as before."""
        wire.answer("POST", 201, self._ANSWER)

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        assert optimization.start_continuation("op_parent", cfg=cfg, auto="light") == self._ANSWER

    def test_a_continuation_posts_its_student_lm_overrides(self, wire):
        """The overrides travel as the deploy body's `lm_overrides`, and serve's answer echoes them."""
        overrides = {"reasoning_effort": "high", "max_tokens": 2000}
        wire.answer("POST", 201, {**self._ANSWER, "lm_overrides": overrides})
        wire.answer("GET", 200, self._DONE)

        with _no_sleep():
            _sdk().continue_optimization(
                "op_parent",
                lm_overrides=cmpnd.LMOverrides(reasoning_effort="high", max_tokens=2000),
                auto="light",
            )
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {"auto": "light", "lm_overrides": overrides}

    def test_empty_lm_overrides_send_none(self, wire):
        wire.answer("POST", 201, self._ANSWER)
        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        optimization.start_continuation("op_parent", cfg=cfg, lm_overrides=cmpnd.LMOverrides(), auto="light")
        assert json.loads(wire.sent("POST")[0].content) == {"auto": "light"}

    def test_a_model_in_lm_overrides_is_refused_before_the_request(self, wire):
        """A continuation names its student model in `model`, so serve would refuse it in the overrides."""
        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        with pytest.raises(ValueError, match=r"model=.*openai/gpt-5"):
            optimization.start_continuation(
                "op_parent", cfg=cfg, lm_overrides=cmpnd.LMOverrides(model="openai/gpt-5"), auto="light"
            )
        assert wire.sent("POST") == []

    def test_a_platform_that_ignores_lm_overrides_names_the_run_it_started(self, wire):
        """An older serve ignores the field and starts the run on the parent's settings."""
        wire.answer("POST", 201, self._ANSWER)

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://client.test")
        with pytest.raises(optimization.OptimizeError, match="predates") as raised:
            optimization.start_continuation(
                "op_parent", cfg=cfg, lm_overrides=cmpnd.LMOverrides(reasoning_effort="high"), auto="light"
            )
        assert raised.value.error_code == "lm_overrides_unsupported"
        assert raised.value.optimization_id == "op_child"
        assert "cmpnd optimizations cancel op_child" in str(raised.value)

    def test_a_reflection_provider_named_by_a_string_is_refused(self, mock_httpx):
        client = _client(mock_httpx)
        with pytest.raises(TypeError, match=r"reflection_provider=.*client\.get_provider"):
            _sdk().continue_optimization(
                "op_parent", reflection_model="openai/gpt-5", reflection_provider="openai", max_metric_calls=10
            )  # type: ignore[arg-type]
        assert client.post.call_count == 0

    def test_a_listed_candidate_is_named_by_its_id(self, wire):
        wire.answer("GET", 200, self._CANDIDATES)
        wire.answer("POST", 201, self._ANSWER)
        wire.answer("GET", 200, self._DONE)

        sdk = _sdk()
        chosen = max(sdk.list_candidates("op_parent"), key=lambda c: c["aggregate_score"])
        with _no_sleep():
            sdk.continue_optimization("op_parent", candidate=chosen["candidate_id"], auto="light")
        (request,) = wire.sent("POST")
        assert json.loads(request.content) == {"auto": "light", "candidate_id": "ca_candidate01"}

    _CANDIDATES = {
        "candidates": [
            {
                "candidate_id": "ca_candidate00",
                "parent_candidate_id": "",
                "idx": 0,
                "score": "0.000",
                "aggregate_score": 0.0,
                "instructions": {"self": "Answer the question."},
            },
            {
                "candidate_id": "ca_candidate01",
                "parent_candidate_id": "ca_candidate00",
                "idx": 1,
                "score": "1.000",
                "aggregate_score": 1.0,
                "instructions": {"self": "Answer with the word `correct`."},
            },
        ],
        "total": 2,
    }

    def test_list_candidates_returns_the_routes_rows_with_their_instructions(self, wire):
        wire.answer("GET", 200, self._CANDIDATES)

        assert _sdk().list_candidates("op_parent") == self._CANDIDATES["candidates"]

        (request,) = wire.sent("GET")
        assert request.url.path == "/api/v1/optimizations/op_parent/candidates"
        assert dict(request.url.params) == {"include": "instructions"}
        assert request.headers["X-API-Key"] == "ct_test_key"

    def test_list_candidates_raises_on_a_refusal(self, wire):
        wire.answer("GET", 400, {"error": "invalid run id (must be an op_ id)"})
        with pytest.raises(optimization.OptimizeError, match="op_ id"):
            _sdk().list_candidates("nope")
        (request,) = wire.sent("GET")
        assert request.url.path == "/api/v1/optimizations/nope/candidates"

    def test_an_optimization_result_names_its_run(self, mock_httpx):
        client = _client(mock_httpx)
        train, val = _examples()
        client.post.side_effect = [
            _resp(
                {
                    "optimization_id": "op_run",
                    "status": "awaiting_data",
                    "upload_url": "https://serve.example/api/v1/optimizations/op_run/bundle",
                    "upload_method": "PUT",
                },
                status_code=201,
            ),
        ]
        client.put.side_effect = [_resp(status_code=204)]
        client.get.side_effect = [_resp({"status": "completed", "best_score": 0.5, "result_deployment_id": "dep-B"})]

        with _no_sleep():
            result = _sdk().optimize_deployment(
                "d_depA", optimizer="gepa", trainset=train, valset=val, metric=feedback_metric, max_metric_calls=_BUDGET
            )
        assert result.optimization_run_id == "op_run"


class TestDeployCandidate:
    """``deploy_candidate`` asks the platform for the version that runs one candidate of a
    run, and returns its answer. Nothing is uploaded, and a lost answer is not re-sent."""

    _ANSWER = {
        "deployment_id": "d_version",
        "status": "pending",
        "program_id": "p_program",
        "compiled_from_run_id": "op_parent",
        "compiled_from_candidate_id": "ca_candidate01",
        "optimized_from_deployment_id": "d_start",
        "created": True,
    }

    def test_it_posts_the_route_and_returns_the_answer(self, wire):
        wire.answer("POST", 201, self._ANSWER)

        assert _sdk().deploy_candidate("op_parent", "ca_candidate01") == self._ANSWER

        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_parent/candidates/ca_candidate01/deploy"
        assert request.content == b""
        assert request.headers["X-API-Key"] == "ct_test_key"

    def test_the_post_waits_out_serves_kernel_load_wait(self, wire):
        # Serve answers only after it ingests the version's source, which waits up to
        # 3 minutes for a worker to load its kernel (deploymentsapi.kernelLoadWaitMax),
        # so the POST reads as long as a deployment's source upload does.
        wire.answer("POST", 201, self._ANSWER)

        _sdk().deploy_candidate("op_parent", "ca_candidate01")

        (request,) = wire.sent("POST")
        timeout = request.extensions["timeout"]
        assert timeout["read"] == deployment._UPLOAD_TIMEOUT_SECONDS
        assert timeout["read"] > 180
        assert timeout["connect"] == deployment._CONNECT_TIMEOUT_SECONDS

    def test_an_existing_version_comes_back_with_created_false(self, wire):
        wire.answer("POST", 200, {**self._ANSWER, "created": False})
        assert _sdk().deploy_candidate("op_parent", "ca_candidate01")["created"] is False

    def test_a_refusal_raises_with_its_code(self, wire):
        wire.answer(
            "POST",
            409,
            {"error": "optimization op_parent did not start from a deployment", "error_code": "no_deployment"},
        )
        with pytest.raises(optimization.OptimizeError, match="did not start from a deployment") as refused:
            _sdk().deploy_candidate("op_parent", "ca_candidate01")
        assert refused.value.error_code == "no_deployment"

    def test_a_lost_answer_is_not_resent(self, monkeypatch):
        sent: list[httpx.Request] = []

        def drop(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            raise httpx.ReadTimeout("no answer", request=request)

        stand_in = types.SimpleNamespace(
            **{**vars(_http), "new_client": lambda **kw: _http.new_client(transport=httpx.MockTransport(drop), **kw)}
        )
        monkeypatch.setattr(optimization, "_http", stand_in)
        with pytest.raises(optimization.OptimizeError):
            _sdk().deploy_candidate("op_parent", "ca_candidate01")
        assert len(sent) == 1


class TestPauseResumeAndCancel:
    """A user's pause, resume and cancel each POST to the run's own route, and a resume
    waits for the run on the status route serve's answer names."""

    def test_pause_posts_to_the_runs_route(self, wire):
        wire.answer("POST", 202, {"optimization_id": "op_run", "status": "pausing"})

        answer = _sdk().pause_optimization("op_run")

        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_run/pause"
        assert request.headers["X-API-Key"] == "ct_test_key"
        assert answer["status"] == "pausing"

    def test_a_resume_waits_on_the_status_route_serve_names(self, wire):
        wire.answer(
            "POST",
            202,
            {"optimization_id": "op_run", "status": "queued", "deployment_id": "d_run", "optimizer": "gepa"},
        )
        wire.answer("GET", 200, {"status": "queued"})
        wire.answer("GET", 200, {"status": "completed", "best_score": 0.8, "result_deployment_id": "d_result"})

        with _fake_clock():
            result = _sdk().resume_optimization(cmpnd.OptimizeError("timed out", optimization_id="op_run"))

        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_run/resume"
        assert {poll.url.path for poll in wire.sent("GET")} == {"/api/v1/deployments/d_run/optimize/gepa/op_run"}
        assert isinstance(result, execution.DeployedProgram)
        assert result.deployment_id == "d_result"
        assert result.optimization_run_id == "op_run"

    def test_a_refused_resume_keeps_serves_code_values_and_the_run(self, wire):
        wire.answer(
            "POST",
            409,
            {
                "optimization_id": "op_run",
                "status": "completed",
                "code": "ended",
                "error_code": "ended",
                "error": "already completed",
            },
        )

        with pytest.raises(cmpnd.OptimizeError) as exc:
            _sdk().resume_optimization("op_run")

        assert exc.value.error_code == "ended"
        assert exc.value.optimization_id == "op_run"
        assert exc.value.status_code == 409
        assert exc.value.values == {"optimization_id": "op_run", "status": "completed", "code": "ended"}

    def test_a_refused_status_poll_keeps_serves_values(self, wire):
        wire.answer(
            "POST",
            202,
            {"optimization_id": "op_run", "status": "queued", "deployment_id": "d_run", "optimizer": "gepa"},
        )
        wire.answer(
            "GET",
            403,
            {
                "error": "missing scope",
                "error_code": "optimizations_read_required",
                "required_scope": "optimizations:read",
            },
        )

        with _fake_clock(), pytest.raises(cmpnd.OptimizeError) as exc:
            _sdk().resume_optimization("op_run")

        assert exc.value.status_code == 403
        assert exc.value.values == {"required_scope": "optimizations:read"}

    def test_cancel_returns_what_the_run_kept(self, wire):
        kept = {"optimization_id": "op_run", "status": "cancelled", "best_score": 0.7, "continuable": False}
        wire.answer("POST", 200, kept)

        assert _sdk().cancel_optimization("op_run") == kept
        (request,) = wire.sent("POST")
        assert request.url.path == "/api/v1/optimizations/op_run/cancel"


class TestDeleteOptimization:
    """A user's delete sends DELETE to the run's route, and a refusal keeps serve's
    message, code and values."""

    def test_delete_sends_the_runs_route(self, wire):
        wire.answers.setdefault("DELETE", []).append(httpx.Response(204))

        assert _sdk().delete_optimization(cmpnd.OptimizeError("failed", optimization_id="op_run")) is None

        (request,) = wire.sent("DELETE")
        assert request.url.path == "/api/v1/optimizations/op_run"
        assert request.headers["X-API-Key"] == "ct_test_key"
        assert request.content == b""

    def test_a_bare_gateway_status_is_not_resent(self, wire):
        # A 504 comes from a hop between us and serve, which may have committed the
        # delete. A second delete of that run answers not found, so only serve's own
        # `retryable` earns a re-send.
        wire.answers.setdefault("DELETE", []).extend([httpx.Response(504, text="gateway timeout"), httpx.Response(204)])

        with _fake_clock() as clock, pytest.raises(cmpnd.OptimizeError, match="504"):
            _sdk().delete_optimization("op_run")

        assert len(wire.sent("DELETE")) == 1
        assert clock.sleeps == []

    def test_a_run_in_progress_raises_serves_message_and_code(self, wire):
        wire.answer(
            "DELETE",
            409,
            {
                "error": "optimization run is running; cancel it before you delete it",
                "error_code": "optimization_in_progress",
                "code": "optimization_in_progress",
                "status": "running",
                "optimization_id": "op_run",
            },
        )

        with pytest.raises(cmpnd.OptimizeError, match="cancel it before you delete it") as exc:
            _sdk().delete_optimization("op_run")

        assert exc.value.status_code == 409
        assert exc.value.error_code == "optimization_in_progress"
        assert exc.value.optimization_id == "op_run"
        assert exc.value.values["status"] == "running"

    def test_an_unknown_run_raises_not_found(self, wire):
        wire.answer(
            "DELETE",
            404,
            {
                "error": "optimization run not found",
                "error_code": "optimization_not_found",
                "optimization_id": "op_gone",
            },
        )

        with pytest.raises(cmpnd.OptimizeError, match="optimization run not found") as exc:
            _sdk().delete_optimization("op_gone")

        assert exc.value.status_code == 404
        assert exc.value.error_code == "optimization_not_found"

    def test_a_lost_answer_is_not_resent(self, monkeypatch):
        sent: list[httpx.Request] = []

        def drop(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            raise httpx.ReadTimeout("no answer", request=request)

        stand_in = types.SimpleNamespace(
            **{**vars(_http), "new_client": lambda **kw: _http.new_client(transport=httpx.MockTransport(drop), **kw)}
        )
        monkeypatch.setattr(optimization, "_http", stand_in)
        with pytest.raises(optimization.OptimizeError):
            _sdk().delete_optimization("op_run")
        assert len(sent) == 1


class TestTheOptimizeBindingLine:
    """``optimize`` prints one line per binding of serve's initiate answer, before it uploads."""

    def test_the_line_names_the_wire_the_runs_rollouts_call(self, wire, capsys):
        """A program LM that DSPy runs over Responses prints ``responses``, the wire serve
        answers from the deployment's kernel, and not the ``chat_completions`` the binding
        declared. A line that named the declared protocol would misstate what the run speaks."""
        wire.answer(
            "POST",
            201,
            {
                "optimization_id": "op_run",
                "status": "awaiting_data",
                "upload_url": "http://localhost:3000/api/v1/optimizations/op_run/bundle",
                "bindings": [
                    {
                        "role": "student",
                        "binding": "default-lm",
                        "protocol": "chat_completions",
                        "wire": "responses",
                        "model": "openai/gpt-5.6-sol",
                        "credential": "openai",
                        "api_base": "https://api.openai.com",
                    }
                ],
            },
        )
        wire.answer("PUT", 200, {})
        wire.answer("GET", 200, {"status": "completed", "best_score": 1.0, "result_deployment_id": "d_result"})

        cfg = cmpnd.configuration.Config(api_key="ct_client", endpoint="http://localhost:3000")
        with _no_sleep():
            optimization._run_optimization(
                cfg,
                b"bundle",
                "d_run",
                optimizer="gepa",
                config={"max_metric_calls": 4},
                may_author_code=None,
                seed=0,
                poll_interval=0.0,
                timeout=60.0,
            )

        lines = [line for line in capsys.readouterr().err.splitlines() if "default-lm" in line]
        assert lines == ["optimize: default-lm: responses openai/gpt-5.6-sol → openai (https://api.openai.com)"]
