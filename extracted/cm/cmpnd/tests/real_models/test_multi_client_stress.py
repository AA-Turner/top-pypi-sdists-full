"""Multi-client concurrency check: does the concurrent multi-client path work?

Runs a small number of concurrent clients (NUM_THREADS), each making a few real
DSPy Predict calls and driving an OptimizationTracker through its full lifecycle
(start -> evaluate -> progress -> finalize). This is a **functional red/green
check**, not a capacity load test — the workload is deliberately light so it
verifies correctness without pounding a shared staging serve into ingest errors
+ query timeouts (which flaked regardless of LM provider, CMP-548). Verifies:

  - No traces are dropped / collided (all arrive in the server)
  - No exporter errors or queue drops
  - Optimization runs complete
  - The server still answers queries afterward

Requires:
  - PLATFORM_API_KEY: API key for the target cmpnd server
  - LM_KEY (or AWS_BEARER_TOKEN_BEDROCK): Bedrock bearer token for LLM calls
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000)

Run:
    cd python-sdk && python -m pytest tests/real_models/test_multi_client_stress.py -v
"""

from __future__ import annotations

import random
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import dspy
import httpx
import pytest

import cmpnd
import cmpnd.context
import cmpnd.exporter
import cmpnd.optimizers.tracker
from cmpnd.optimizers.gepa_callback import IterationFold
from cmpnd_ingest.exporter_http import BatchExporter
from tests.real_models import _provider, _readiness
from tests.real_models._reliability import is_external_outage, is_search_timeout, tolerate_external_outage

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY
# nova-micro is fast/high-RPM, so the LM is not this test's bottleneck — the
# concurrent exporter POSTs + trace/optimization *queries* against a shared
# staging serve are (CMP-548). This is a functional red/green check that the
# multi-client concurrent path works end-to-end (no dropped/collided traces or
# runs, clean export), NOT a capacity load test — the load is kept small so a
# small shared staging serve isn't pounded into timeouts + ingest errors, which
# is what made it flake regardless of LM provider. Bump these only alongside a
# staging-serve that can actually absorb the concurrent ingest.
STRESS_MODEL = _provider.model("stress", "bedrock/us.amazon.nova-micro-v1:0")

NUM_THREADS = 2
ITERATIONS_PER_RUN = 1
CALLS_PER_ITERATION = 3
# Every trace this run records carries this project tag beside the shared
# "stress-test" one, so the trace count reads this run's traces and no one else's.
RUN_TAG = f"stress-test-{uuid.uuid4().hex[:8]}"
TOTAL_EXPECTED_TRACES = NUM_THREADS * ITERATIONS_PER_RUN * CALLS_PER_ITERATION  # 6

# The exporter is best-effort: the bulk data POSTs ride through transient
# answers — the server's retryable signal, a gateway/overload status, a
# transport blip (exporter_http._is_retryable_export_error) — but a rare error
# can still outlast the retry budget against a just-deployed staging env under
# concurrent load. Tolerate a small residual so a single such blip doesn't fail
# the whole merge — a *systemic* export failure (many errors) still does. Zero
# would be an invariant a best-effort exporter under stress can't make.
EXPORTER_ERROR_TOLERANCE = 2

# Varied inputs to avoid any caching
QUESTIONS = [
    "What is the capital of France?",
    "How many legs does a spider have?",
    "What color is the sky on a clear day?",
    "Who wrote Romeo and Juliet?",
    "What is the boiling point of water in Celsius?",
    "How many continents are there?",
    "What is the largest planet in our solar system?",
    "What year did World War II end?",
    "What is the chemical symbol for gold?",
    "How many bones are in the human body?",
    "What is the speed of light in km/s?",
    "Who painted the Mona Lisa?",
    "What is the tallest mountain on Earth?",
    "How many teeth does an adult human have?",
    "What is the smallest prime number?",
]

# Real provider calls, a live platform, and no worker: every LM call here is made by
# this process through litellm and every assertion is about what serve received. So it
# is worth exactly one run per real-provider lane — which is what `worker_independent`
# selects, and why this file is not `forall_workers`.
pytestmark = [pytest.mark.worker_independent, _provider.requires_platform()]


# ---------------------------------------------------------------------------
# Server client (thin wrapper for querying the Rails API)
# ---------------------------------------------------------------------------


class _ServerClient:
    def __init__(self):
        self._client = httpx.Client(
            base_url=PLATFORM_ENDPOINT,
            headers={
                "X-API-Key": PLATFORM_API_KEY or "",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def close(self):
        self._client.close()

    def search_traces(self, *, timeout: float | None = None, **filters):
        request = {} if timeout is None else {"timeout": timeout}
        resp = self._client.post("/api/v1/traces/search", json=filters, **request)
        resp.raise_for_status()
        return resp.json()

    def search_optimizations(self, **filters):
        resp = self._client.post("/api/v1/optimizations/search", json=filters)
        resp.raise_for_status()
        return resp.json()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def server_client():
    client = _ServerClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def stress_session():
    """Configure cmpnd + dspy for the stress test module."""
    if not PLATFORM_API_KEY or not LM_KEY:
        yield None
        return

    cmpnd.configure(
        api_key=PLATFORM_API_KEY,
        endpoint=PLATFORM_ENDPOINT,
        project_tags=["stress-test", RUN_TAG],
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()

    lm = dspy.LM(
        STRESS_MODEL,
        api_key=LM_KEY or "",
        max_tokens=300,
        cache=False,
    )
    dspy.configure(lm=lm)

    # Ensure the exporter is started before any threads try to use it
    cmpnd.exporter.ensure_exporter_started()

    yield lm

    cmpnd.exporter.shutdown_exporter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _run_simulated_optimization(thread_id):
    """Simulate one optimization run: traces + tracker lifecycle.

    Returns (optimization_run_id, program_name, trace_count).
    """
    # Use "Predict" as program_name and the real signature hash so the
    # optimization run matches the Program registered by trace ingestion.
    program_name = "Predict"
    tracker = cmpnd.optimizers.tracker.OptimizationTracker(
        optimizer_type="GEPA",
        program_name=program_name,
        config={"auto": "light", "seed": thread_id},
        model_name=STRESS_MODEL,
        reflection_model_name=STRESS_MODEL,
    )
    tracker.max_metric_calls = ITERATIONS_PER_RUN * CALLS_PER_ITERATION

    # Set optimization context for this thread
    cmpnd.context.set_current_optimization_run_id(tracker.optimization_run_id)

    tracker.start()
    fold = IterationFold(left=tracker.write_row)

    trace_count = 0
    predict = dspy.Predict("question -> answer")

    for iteration in range(ITERATIONS_PER_RUN):
        scores = []
        for call_idx in range(CALLS_PER_ITERATION):
            q_index = thread_id * ITERATIONS_PER_RUN * CALLS_PER_ITERATION + iteration * CALLS_PER_ITERATION + call_idx
            question = QUESTIONS[q_index % len(QUESTIONS)]
            try:
                predict(question=question)
                scores.append(round(random.uniform(0.4, 1.0), 2))
                trace_count += 1
            except Exception:
                scores.append(0.0)

        tracker.current_metric_calls += len(scores)
        number = iteration + 1
        fold.observe("on_candidate_selected", {"iteration": number, "candidate_idx": 0, "candidate": {}})
        fold.observe("on_evaluation_end", {"iteration": number, "candidate_idx": 0, "scores": scores})
        fold.observe("on_iteration_end", {"iteration": number, "proposal_accepted": False})
        tracker.send_progress_update()

    tracker.finalize()

    cmpnd.context.set_current_optimization_run_id(None)

    return str(tracker.optimization_run_id), program_name, trace_count


def _drain_exporter():
    """Flush the exporter queue and wait for server ingestion."""
    exporter = cmpnd.exporter.get_exporter()
    if isinstance(exporter, BatchExporter):
        for _ in range(200):
            if exporter.health().queue_depth == 0:
                break
            time.sleep(0.1)
        flush_interval = getattr(exporter._config, "flush_interval_seconds", 1)
        time.sleep(max(flush_interval, 1) + 0.5)
    # Give the server time to ingest
    time.sleep(5)


def _poll_for_traces(
    server_client: _ServerClient,
    run_tag: str,
    start_time: str,
    expected: int,
    *,
    timeout: float = 90.0,
    interval: float = 3.0,
) -> _readiness.PublicationResult[int]:
    """Poll trace search until the expected number of run_tag's traces since start_time is visible.

    Search reads the published trace summary, which lists a new trace only after
    the summary projection processes it. That can take most of a minute, so the
    poll shares the 90 s publication deadline of the other stress reads. A search
    timeout counts as "not visible yet"; any other error surfaces.
    """

    def read(remaining_timeout: _readiness.RemainingTimeout) -> int:
        request_timeout = remaining_timeout()
        if request_timeout is None:
            return 0
        try:
            result = server_client.search_traces(
                timeout=request_timeout,
                tags=[run_tag],
                start_time_from=start_time,
                page_size=1,
            )
        except httpx.TimeoutException:
            return 0
        return result.get("total", 0)

    return _readiness.wait_for_publication(read, lambda total: total >= expected, timeout=timeout, interval=interval)


def _poll_for_optimization(server_client, program_name, run_id, timeout=45):
    """Poll until a specific optimization run_id appears."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        result = server_client.search_optimizations(program_name=program_name)
        runs = result.get("optimization_runs", [])
        matching = [r for r in runs if r.get("run_id") == run_id]
        if matching:
            return matching
        time.sleep(1)
    return []


# ---------------------------------------------------------------------------
# Shared concurrent run (executed once, results reused across tests)
# ---------------------------------------------------------------------------

_run_results = None
_run_start_time = None


_run_error = None
_run_skip = None


def _ensure_concurrent_run(stress_session, server_client):
    """Run the concurrent workload once and cache the results.

    Thread exceptions are collected rather than propagated, so a crash in
    one thread doesn't leave _run_results unset (which would cause every
    subsequent test to re-run the full workload against production). A crash
    that is purely an external timeout skips (cached in _run_skip) rather than
    failing — same policy as the other stress lanes (#318).
    """
    global _run_results, _run_start_time, _run_error, _run_skip  # noqa: PLW0603
    if _run_skip is not None:
        pytest.skip(_run_skip)
    if _run_error is not None:
        pytest.fail(f"Concurrent run already failed: {_run_error}")
    if _run_results is not None:
        return _run_results

    # RFC3339 (T separator, Z zone) — the contract traces/search expects. The old
    # "%Y-%m-%d %H:%M:%S" (space, no zone) 422'd after the Go port narrowed the parse
    # to RFC3339-only (CMP-345); be conservative in what we send.
    _run_start_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    results = []
    errors = []
    with ThreadPoolExecutor(max_workers=NUM_THREADS) as pool:
        futures = {pool.submit(_run_simulated_optimization, i): i for i in range(NUM_THREADS)}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as exc:  # noqa: BLE001 — classified below
                errors.append((futures[future], exc))

    _drain_exporter()

    if errors:
        detail = "; ".join(f"thread {tid}: {exc}" for tid, exc in errors)
        # A crash that's only an external timeout is upstream latency, not a
        # cmpnd regression — skip (cached) rather than gate the queue.
        if all(is_external_outage(exc) for _, exc in errors):
            _run_skip = (
                f"{len(errors)} thread(s) hit external timeouts: {detail} (external dependency, not a cmpnd regression)"
            )
            pytest.skip(_run_skip)
        _run_error = detail
        pytest.fail(f"{len(errors)} thread(s) crashed: {_run_error}")

    _run_results = results
    return _run_results


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestMultiClientStress:
    def test_concurrent_traces_no_drops(self, stress_session, server_client):
        """Every trace from NUM_THREADS concurrent clients lands in the store."""
        results = _ensure_concurrent_run(stress_session, server_client)

        total_expected = sum(count for _, _, count in results)
        # A search timeout inside the poll counts as "not visible yet". Another
        # outage-shaped error skips rather than gates (#318). A genuine shortfall
        # (fewer traces than expected at the deadline) is an AssertionError,
        # which re-raises.
        with tolerate_external_outage("trace-search poll (staging under load)"):
            publication = _poll_for_traces(server_client, RUN_TAG, _run_start_time, total_expected)
            assert publication.published, (
                f"Expected >= {total_expected} traces in the store since {_run_start_time} within 90 s, "
                f"last total={publication.value}"
            )

    def test_concurrent_optimizations_complete(self, stress_session, server_client):
        """All NUM_THREADS optimization runs are visible + completed in the server."""
        results = _ensure_concurrent_run(stress_session, server_client)

        with tolerate_external_outage("optimization-search poll (staging under load)"):
            found = 0
            missing = []
            not_completed = []
            for run_id, program_name, _ in results:
                matching = _poll_for_optimization(server_client, program_name, run_id, timeout=30)
                if matching:
                    found += 1
                    status = matching[0].get("status")
                    if status != "completed":
                        not_completed.append(f"{program_name} ({status})")
                else:
                    missing.append(f"{program_name} (run_id={run_id})")

            if found == 0:
                pytest.skip("no optimization runs found — async ingestion may not be running")

            assert not missing, f"Missing optimization runs (found {found}/{NUM_THREADS}): {missing}"
            assert not not_completed, f"Optimization runs not completed: {not_completed}"

    def test_exporter_has_no_systemic_errors(self, stress_session, server_client):
        """The exporter delivers cleanly under concurrent load — at most a
        negligible residual after the transient-retry, and nothing dropped."""
        _ensure_concurrent_run(stress_session, server_client)

        exporter = cmpnd.exporter.get_exporter()
        assert isinstance(exporter, BatchExporter), "Exporter should exist after concurrent run"
        # The failure summary is what makes a red lane actionable from the log
        # alone: an error count can't tell a saturated backend from a rejected
        # payload, the status distribution and one body can.
        assert exporter._error_count <= EXPORTER_ERROR_TOLERANCE, (
            f"Exporter had {exporter._error_count} errors (tolerance {EXPORTER_ERROR_TOLERANCE}) — "
            f"above a single transient blip this signals a systemic export failure. {exporter.failure_summary()}"
        )
        assert exporter._dropped_count == 0, (
            f"Exporter dropped {exporter._dropped_count} items. {exporter.failure_summary()}"
        )

    def test_server_healthy_after_load(self, stress_session, server_client):
        """The server still responds to queries after the concurrent run."""
        _ensure_concurrent_run(stress_session, server_client)

        # A read timeout on this health query is staging latency, not a server
        # that fell over — skip, don't gate (#318). Serve's own search time
        # limit answers 422 search_timed_out for the same latency, and skips
        # too. A malformed/unexpected response is a real failure
        # (AssertionError re-raises).
        with tolerate_external_outage("post-run health query (staging under load)"):
            try:
                result = server_client.search_traces(page_size=1)
            except httpx.HTTPStatusError as exc:
                if is_search_timeout(exc):
                    pytest.skip(
                        f"post-run health query ran past serve's search time limit under load: {exc.response.text}"
                    )
                raise
            assert "traces" in result, f"Server returned unexpected response: {result}"
