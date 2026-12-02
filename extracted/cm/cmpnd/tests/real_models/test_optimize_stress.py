"""Concurrent-optimize stress test: N hosted GEPA runs at once.

The suite's only worker-crossing concurrency test. It fires N ``optimize_deployment`` calls
through a ThreadPoolExecutor, mirroring ``test_multi_client_stress.py``, and asserts
every one completes with a ready, **distinct** result Deployment, that no result is
dropped, that each run's traces land, and that the server answered every poll.

**One optimize call is one whole GEPA run**, not one step of a search this process
drives: the worker owns the search loop and reports the outcome, so what is under test
here is N independent searches running at once on one platform — deploy, initiate,
bundle upload, the run itself, result materialization and trace ingest, all interleaved.

**The fan-out is bounded by the provider, not by the platform.** Concurrent runs on a
real provider share one throttle bucket, so a wider fan-out does not exercise more
concurrency — it starves the quota and the runs time out together, which reads as a
platform fault and is not one. Two runs prove independence; more only proves the
provider's rate limit.

**Spend is bounded twice over**, because a GEPA run pays per metric call and this file
pays for N of them:

  per run     ``_provider.gepa_config`` — a metric-call ceiling where the worker demands
              a budget, and the worker's own default where it defaults one. A metric
              call is a rollout, so that ceiling is also the ceiling on the LM calls one
              run can make.
  per test    NUM_CONCURRENT times the above, and nothing else: one deploy per run, one
              optimize step per run, no retry of a whole run.

Requires:
  - PLATFORM_API_KEY: API key for the target cmpnd server
  - LM_KEY: Bedrock API key (bearer token) for the student LM
    (also read as AWS_BEARER_TOKEN_BEDROCK)
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000)
  - a credential in the target org for the student and the reflector, which the module
    fixture seals from LM_KEY through the credentials route (GEPA needs a reflector, and
    the server refuses a run that names none).

Run:
    cd python-sdk && python -m pytest tests/real_models/test_optimize_stress.py -v
"""

from __future__ import annotations

import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import dspy
import pytest

import cmpnd
import cmpnd.exporter
from tests.e2e import committee_task
from tests.e2e.helpers import platform_client, program_id_for
from tests.real_models import _provider
from tests.real_models._reliability import is_external_outage

log = logging.getLogger(__name__)

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY

# 2 concurrent runs, not 4: the student and reflection models are low-RPM cross-region
# Bedrock profiles, so a wider fan-out starves the shared quota and the runs time out en
# masse rather than exercising real concurrency. Two still proves independent concurrent
# runs without swamping the upstream — and it is what the spend ceiling above multiplies.
NUM_CONCURRENT = 2

# The student a deployed program gets, and the reflector GEPA proposes with. Both are
# resolved on the DEPLOYED side: every model named here is handed to `deploy_program()`/
# `optimize_deployment()` and resolved by the worker, never by a `dspy.LM` in this process.
STUDENT = _provider.deployed_model("stress", committee_task.STUDENT_1B)
# NOT the committee task's default reflector on a worker whose provider clamps nothing:
# a reflection turn asks for a large output ceiling and part of the Bedrock catalogue
# refuses such a call outright rather than clamping it, which surfaces as GEPA having
# nothing to propose. The lane's env names one that can answer; this default is a
# reflector whose ceiling fits.
REFLECTION = _provider.deployed_model("reflection", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")

pytestmark = [
    pytest.mark.forall_workers,
    _provider.requires_platform(),
]


class _ServerClient:
    def __init__(self):
        import httpx

        self._client = httpx.Client(
            base_url=PLATFORM_ENDPOINT,
            headers={"X-API-Key": PLATFORM_API_KEY or "", "Content-Type": "application/json"},
            timeout=30.0,
        )

    def close(self):
        self._client.close()

    def get_deployment(self, deployment_id: str) -> dict[str, Any]:
        resp = self._client.get(f"/api/v1/deployments/{deployment_id}")
        resp.raise_for_status()
        return resp.json()

    def search_traces(self, **filters) -> dict[str, Any]:
        resp = self._client.post("/api/v1/traces/search", json=filters)
        resp.raise_for_status()
        return resp.json()


def _poll_for_traces(server_client, program_id: str, start_time: str, expected: int, timeout: float = 120.0) -> int:
    """Poll the trace store until at least `expected` traces for `program_id` appear
    since `start_time`. A server-side watcher ingests a run's traces as it finalizes,
    so they trail the optimize call rather than arriving with it; poll to a deadline."""
    deadline = time.time() + timeout
    total = 0
    while time.time() < deadline:
        result = server_client.search_traces(program_id=program_id, start_time_from=start_time, per_page=1)
        total = result.get("total", len(result.get("traces", [])))
        if total >= expected:
            return total
        time.sleep(2)
    return total


@pytest.fixture(scope="module")
def server_client():
    client = _ServerClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def stress_session():
    """Configure cmpnd + the exporter for the module."""
    if not PLATFORM_API_KEY or not LM_KEY:
        yield None
        return

    cmpnd.configure(
        api_key=PLATFORM_API_KEY, endpoint=PLATFORM_ENDPOINT, project="stress-test", flush_interval_seconds=1
    )
    cmpnd.auto_instrument()
    # Each worker thread sets its own student LM via dspy.context() in
    # _run_one(); just make sure the exporter is running before threads spin up.
    cmpnd.exporter.ensure_exporter_started()
    yield True
    cmpnd.exporter.shutdown_exporter()


@pytest.fixture(scope="module")
def credential_sealed(stress_session) -> bool:
    """Seal the org's credential for the student and the reflector, before the pool exists.

    Every run in the fan-out spends it, and GEPA needs a reflector, so the server refuses
    a run whose reflector has no credential. Sealed once here rather than per run, because
    the runs share one key and one base.
    """
    if not stress_session:
        return False
    _provider.seal_deployed_credential(STUDENT, REFLECTION)
    return True


def _run_one(run_index: int, program_name: str):
    """One independent hosted GEPA run. Returns the best DeployedProgram.

    Runs inside a ThreadPoolExecutor worker, so it must NOT call ``dspy.configure()``
    (what ``committee_task.build_program()`` does) — dspy 3.x raises "dspy.settings can
    only be changed by the thread that initially configured it" off the owner thread. Use
    ``dspy.context(lm=...)`` instead: a thread-local override that ``deploy_program``
    (which reads ``dspy.settings.lm``) picks up within this thread, keeping each
    concurrent run independent.

    The LM carries no key and no ``api_base``: `deploy` reads the model off the current
    LM, and the credential that model's prefix names, sealed by `credential_sealed`,
    decides where the worker sends the program's inference.

    ``seed`` is what makes the runs different searches rather than N copies of one.
    ``program_name`` names this run's program, made per run so each run's traces are
    attributable to it alone.
    """
    lm = dspy.LM(
        STUDENT,
        temperature=0.0,
        max_tokens=400,
        cache=False,
    )
    program = dspy.Predict(committee_task.ExtractCommittee)
    trainset, valset = committee_task.load_examples()
    # Cap to the pre-expansion size: this concurrency stress asserts on run
    # structure (distinct ready deployments), not dataset volume, so the extra
    # rows would only slow the merge gate and widen the spend.
    trainset, valset = trainset[:8], valset[:5]
    client = platform_client()
    with dspy.context(lm=lm):
        # A deployment names its program, so the program deploys under its name first.
        deployed = client.deploy_program(cmpnd.Program(program_name, module=program, lm=lm), timeout=300)
        return client.optimize_deployment(
            deployed,
            optimizer="gepa",
            trainset=trainset,
            valset=valset,
            metric=committee_task.committee_feedback_metric,
            reflection_lm=REFLECTION,
            # One optimize step is one whole GEPA run on the worker, so the budget below
            # is this run's entire spend.
            seed=run_index,
            config=_provider.gepa_config(),
            poll_interval=10.0,
            # A whole GEPA run, and N of them competing for one provider bucket, so the
            # wait is the single-run lane's rather than a step's.
            timeout=1800.0,
        )


class TestOptimizeStress:
    def test_concurrent_optimize_runs_all_complete(self, stress_session, server_client, credential_sealed):
        assert stress_session is not None
        if not credential_sealed:
            pytest.skip("no provider key (LM_KEY) to seal the org's credential with")

        start_time = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        # One program per run, minted here on the owner thread, so each run's traces are
        # searched under the program its own deployment names.
        run_tag = uuid.uuid4().hex[:8]
        program_names = {i: f"test_optimize_stress-{run_tag}-{i}" for i in range(NUM_CONCURRENT)}
        program_ids = {i: program_id_for(program_names[i]) for i in range(NUM_CONCURRENT)}
        results = {}
        errors = {}
        with ThreadPoolExecutor(max_workers=NUM_CONCURRENT) as pool:
            futures = {pool.submit(_run_one, i, program_names[i]): i for i in range(NUM_CONCURRENT)}
            for fut in as_completed(futures):
                run_index = futures[fut]
                try:
                    results[run_index] = fut.result()
                except Exception as exc:  # noqa: BLE001 — record, assert after join
                    errors[run_index] = exc

        # When every failing run hit an external timeout, the shared provider quota
        # starved the fan-out — upstream latency, not a cmpnd regression — so skip rather
        # than gate the merge queue (same policy as the other stress lanes). A genuine
        # (non-timeout) error still falls through to the hard assert and bounces the queue.
        if errors and all(is_external_outage(e) for e in errors.values()):
            pytest.skip(
                f"concurrent optimize runs hit external timeouts under shared load: "
                f"{errors} (external dependency, not a cmpnd regression)"
            )
        assert not errors, f"optimize runs raised: {errors}"
        assert len(results) == NUM_CONCURRENT

        # Every run produced a ready, distinct result Deployment (no dropped /
        # collided results under concurrency), and the server answered every poll.
        deployment_ids = set()
        for run_index, result in results.items():
            assert result.deployment_id, f"run {run_index} produced no result deployment"
            record = server_client.get_deployment(result.deployment_id)
            assert record["status"] == "ready"
            deployment_ids.add(result.deployment_id)
        assert len(deployment_ids) == NUM_CONCURRENT, "result deployments collided across concurrent runs"

        log.info(
            "concurrent gepa: %d runs completed, scores=%s",
            len(results),
            {i: r.score for i, r in sorted(results.items())},
        )

        # Each run really evaluated the committee program server-side, producing real
        # traces that a server-side watcher ingests as the run finalizes. Assert they
        # landed — the real-LM counterpart to the deterministic fake-LM check in
        # tests/e2e/test_optimize_loop.py, and the one assertion here that would catch a
        # fan-out whose runs completed while their telemetry was dropped or attributed to
        # one another. Conservative bound: >= one trace per run under that run's own
        # program (a real GEPA run emits many).
        for run_index, program_id in sorted(program_ids.items()):
            total = _poll_for_traces(server_client, program_id, start_time, expected=1)
            assert total >= 1, (
                f"expected >= 1 ingested optimization trace for run {run_index} "
                f"(program_id={program_id}) since {start_time}, got {total}"
            )
