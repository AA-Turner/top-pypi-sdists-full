"""Stress: the full SDK→serve→worker optimize loop on real LM calls.

gepa is the only optimizer the platform runs and a feedback metric is the only shape it
takes, so each test here is one whole run of that one configuration, differing in what it
asserts about the result. Each is one optimization (one whole GEPA
run on the worker): deploy the committee program
(program A), score the baseline through deployment runs, run
``client.optimize_deployment(A, ...)``, then assert the loop *completed* and produced a **ready,
executable** child Deployment, and execute the result to prove it runs. Scores are
**logged, not asserted**.

Why no lift/non-regression assertion: a small run on a weak student over a tiny
(~5-example) valset is dominated by LM nondeterminism — `optimized > baseline` (and
even `>= baseline`) flake (observed `0.4 == 0.4`). Lift numbers are benchmarked at
full scale (60/50, many iterations) elsewhere; this is a *wiring smoke test*: prove
the SDK→serve→worker loop runs end-to-end and the result is usable.

Lives under tests/real_models/ (not tests/e2e/) because it makes real, billable,
variance-prone LM calls — so only the nightly ci-stress lane runs it, never the
per-PR review-apps lane (which runs tests/e2e/). Mirrors the self-contained
shape of ``test_optimize_stress.py``: each stress file defines its own
``_ServerClient`` + session fixture (there is no tests/real_models/conftest.py).

Requires:
  - PLATFORM_API_KEY: API key for the target cmpnd server
  - LM_KEY: Bedrock API key (bearer token) for all models
    (student + reflection); also read as AWS_BEARER_TOKEN_BEDROCK
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000)

Every test here additionally needs the test org to hold a credential for the student
and the reflection model. The module seals one from the same LM_KEY through the
credentials route, or skips when there is no key.

Run:
    cd python-sdk && python -m pytest tests/real_models/test_optimize_loop.py -v
"""

from __future__ import annotations

import logging
import time
from typing import Any

import pytest

import cmpnd
import cmpnd.exporter
from tests.e2e import committee_task
from tests.e2e.helpers import named_program, platform_client
from tests.real_models import _provider
from tests.real_models._reliability import tolerate_external_outage
from tests.real_models._result import assert_optimization_scored

log = logging.getLogger(__name__)

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY

pytestmark = [pytest.mark.forall_workers, _provider.requires_platform()]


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

    def search_optimizations(self, **filters) -> dict[str, Any]:
        resp = self._client.post("/api/v1/optimizations/search", json=filters)
        resp.raise_for_status()
        return resp.json()

    def get_optimization_candidates(self, opt_id: str) -> dict[str, Any]:
        resp = self._client.get(f"/api/v1/optimizations/{opt_id}/candidates")
        resp.raise_for_status()
        return resp.json()


@pytest.fixture(scope="module")
def server_client():
    client = _ServerClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def stress_session():
    """Configure cmpnd + dspy (Bedrock student) for the module."""
    if not PLATFORM_API_KEY or not LM_KEY:
        yield None
        return

    cmpnd.configure(
        api_key=PLATFORM_API_KEY, endpoint=PLATFORM_ENDPOINT, project="optimize-loop", flush_interval_seconds=1
    )
    cmpnd.auto_instrument()
    cmpnd.exporter.ensure_exporter_started()
    yield True
    cmpnd.exporter.shutdown_exporter()


@pytest.fixture(scope="module")
def credential_sealed(stress_session) -> bool:
    """Seal the test org's credential for the student and the gepa reflector from the
    LM_KEY secret, before anything deploys. Returns False when no key is configured, so
    the gepa tests skip cleanly."""
    if not stress_session:
        return False
    return committee_task.seal_provider_credential()


def _run_loop(
    model: str,
    metric,
    *,
    reflection_lm,
    server_client,
    assert_platform_score: bool = False,
):
    """Deploy program A, baseline it, run one optimize step, then assert the loop
    completed with a ready, executable child Deployment.

    One step is one whole GEPA run on the worker, not one generation of a search this
    loop drives — the loop's job is to hand the run over and read the result back.

    Asserts the wiring (completion + a ready child + the result executes); the
    baseline/optimized scores are logged, not asserted (see module docstring).

    ``assert_platform_score`` adds the regression check for metrics that reference
    module-level constants: when the *local* baseline is > 0 (the program really does
    score points, measured in-process by the self-contained scorer) but the *platform*
    ``result.score`` is 0, the packaged ``metric.py`` broke server-side. That
    ``baseline>0 / platform 0`` split is unambiguous breakage — not the lift-magnitude
    noise the loop otherwise avoids asserting.
    """
    program = committee_task.build_program(model)
    trainset, valset = committee_task.load_examples()
    # The vendored committee subset was expanded to 30/20 for the client-side
    # lift tests; this deploy-driven loop doesn't need that volume (scores are
    # logged, not asserted), so keep it small to bound merge-gate wall-clock.
    trainset, valset = trainset[:8], valset[:5]

    # The whole deploy → optimize → execute body is dominated by real-LM calls
    # (Bedrock, server-side). A read timeout / 504 there is upstream latency —
    # not a cmpnd regression a PR author can fix — so it skips the merge gate,
    # not fails it (CMP-548-adjacent gate-reliability, same policy as the other
    # stress lanes). The platform-correctness assertions below stay hard: an
    # AssertionError is not an external error, so it still bounces the queue.
    with tolerate_external_outage("committee gepa optimize loop (real LM)"):
        deployed = platform_client().deploy_program(
            named_program("test_optimize_loop", program), metric=metric, timeout=180
        )
        baseline = committee_task.score_baseline(deployed, valset)

        result = platform_client().optimize_deployment(
            deployed,
            optimizer="gepa",
            trainset=trainset,
            valset=valset,
            metric=metric,
            reflection_lm=reflection_lm,
            poll_interval=5.0,
            timeout=900.0,
            # A budget where the worker demands one, and nothing where it defaults its
            # own — see _provider.gepa_config, which owns that difference.
            config=_provider.gepa_config(),
        )

        # One generation ran and produced a result deployment: optimize_deployment() returns
        # the best deployment directly, as a cmpnd.DeployedProgram.
        assert result.deployment_id
        assert isinstance(result, cmpnd.DeployedProgram)

        # The result is a ready child Deployment routable through serve/Rails,
        # and it actually executes (score_baseline runs it over the valset).
        record = server_client.get_deployment(result.deployment_id)
        assert record["status"] == "ready"
        optimized = committee_task.score_baseline(result, valset)

        # Scores are informational — lift magnitude is benchmarked by
        # deploy/test-optimizer.py at full scale, not asserted on a 5-example valset.
        log.info(
            "optimize[gepa/%s]: baseline=%.3f optimized=%.3f platform_score=%s",
            getattr(metric, "__name__", metric),
            baseline,
            optimized,
            result.score,
        )

        # The score the platform reported for its own result, which is the one
        # claim this lane makes about the OUTCOME rather than about the plumbing.
        # `assert_optimization_scored` separates a score that is absent from one
        # that is zero, because they are different faults with different owners.
        if assert_platform_score:
            assert_optimization_scored(result, baseline)


class TestOptimizeLoop:
    @pytest.mark.flaky(reruns=2, reruns_delay=5)
    def test_gepa_loop_completes(self, stress_session, server_client, credential_sealed):
        # gepa on the 3b student, reflecting with the strong model.
        if not credential_sealed:
            pytest.skip("no provider key (LM_KEY) to seal the org's credential with")
        before = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        _run_loop(
            committee_task.STUDENT_3B,
            committee_task.committee_feedback_metric,
            reflection_lm=committee_task.REFLECTION_MODEL,
            server_client=server_client,
        )

        # CMP-323: a deploy-driven GEPA run now lands its RICH detail — not just a
        # summary header — through the in-band channel. GEPA is the only optimizer
        # that populates iterations/candidates/Pareto, so this is the real
        # end-to-end proof the worker's to_api_dict() survived the cursor → poll →
        # full-detail-writer path. Find the run (optimize_deployment() doesn't return its id)
        # via search since `before`, then read its candidates back.
        deadline = time.time() + 60
        run = None
        while time.time() < deadline:
            res = server_client.search_optimizations(
                optimizer_type="GEPA", status="completed", start_time_from=before, per_page=50
            )
            rows = res.get("optimization_runs", [])
            run = next((r for r in rows if (r.get("total_candidates") or r.get("TotalCandidates") or 0) > 0), None)
            if run:
                break
            time.sleep(5)

        assert run, "no completed GEPA run with candidate detail landed after the deploy-driven loop (CMP-323)"
        opt_id = run.get("run_id") or run.get("OptID")
        candidates = server_client.get_optimization_candidates(opt_id).get("candidates", [])
        assert candidates, f"GEPA run {opt_id} landed a header but no candidate detail (CMP-323)"
        log.info("optimize[gepa]: run %s landed %d candidates of detail", opt_id, len(candidates))

    # --- a module-level-constant metric must score on the platform --------------------
    # Uses the *modular* metric variant (helpers + lookup tables at module scope) and adds
    # the guarded platform-score assertion. Before the packager learned to serialize those
    # names, it scored 0 on the platform while the local baseline was > 0.
    #
    # One shape, because there is one shape: gepa takes a feedback (5-arg) metric, and the
    # worker calls it with the predictor name and its trace. The scalar (<=3-arg) contract
    # had a real-LM test here for as long as an optimizer took a scalar metric; both are
    # retired, so what a scalar metric packages into is no longer a property this platform
    # has.

    @pytest.mark.flaky(reruns=2, reruns_delay=5)
    def test_gepa_feedback_modular_metric_scores_on_platform(self, stress_session, server_client, credential_sealed):
        if not credential_sealed:
            pytest.skip("no provider key (LM_KEY) to seal the org's credential with")
        _run_loop(
            committee_task.STUDENT_3B,
            committee_task.committee_feedback_metric_modular,
            reflection_lm=committee_task.REFLECTION_MODEL,
            server_client=server_client,
            assert_platform_score=True,
        )

    # --- the reflection LM as an OBJECT, which is how a caller actually writes it -----
    # Every lane above hands `optimize_deployment()` a model NAME, so none of them exercises the
    # path a real caller takes: they build the `dspy.LM` — because upstream GEPA takes
    # one, and because this SDK's own TrackedGEPA takes one — and hand that over. That
    # object used to be discarded wholesale, which is the defect this lane covers.
    #
    # The sampling is the point. A run that reflects with the tier's default 16384 and
    # one that reflects with the caller's number are indistinguishable from the outside
    # unless the caller names a number the default is not, so this names one and the
    # run has to survive it — the object path reaching a real provider is what a unit
    # test cannot claim.
    @pytest.mark.flaky(reruns=2, reruns_delay=5)
    def test_gepa_reflects_with_the_lm_the_caller_built(self, stress_session, server_client, credential_sealed):
        if not credential_sealed:
            pytest.skip("no provider key (LM_KEY) to seal the org's credential with")
        import dspy

        # No api_key and no api_base on it, deliberately: the platform resolves this
        # run's credential and its endpoint, and `optimize_deployment()` refuses an LM carrying
        # either rather than dropping it silently. Passing one here would fail the run
        # before any network call — which is itself the behaviour asserted in
        # `tests/test_optimize_reflection_lm.py`, cheaply, where it belongs.
        #
        # 8192 rather than a larger number because llama3-3-70b's real output ceiling is
        # 8192 and it REJECTS a larger ask rather than clamping; the point is that the
        # caller's value travels, not that it is big.
        reflection_lm = dspy.LM(committee_task.REFLECTION_MODEL, max_tokens=8192, temperature=0.9)

        _run_loop(
            committee_task.STUDENT_3B,
            committee_task.committee_feedback_metric,
            reflection_lm=reflection_lm,
            server_client=server_client,
            assert_platform_score=True,
        )
