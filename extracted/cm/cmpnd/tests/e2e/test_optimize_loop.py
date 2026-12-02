"""E2E: the full SDK→serve/Rails→deploy optimize loop, deterministically (CMP-254).

The per-PR *twin* of ``tests/real_models/test_optimize_loop.py``. Same path —
``client.optimize_deployment(A, ...)`` driving a real optimizer step inside the
deploy stack's ``iterate_handler`` — but the source program is deployed on the
in-process fake LM (``cmpnd-fake/…``, CMP-255), so the entire loop runs with
**zero third-party LM calls**. Both Go and Rails proxy optimize to the same
deploy service, and ``iterate_handler`` registers the fake, so this one path
covers both tiers.

What this asserts: the loop **completes** and produces a **ready, executable**
child Deployment — i.e. the SDK→server→deploy→child wiring works. It does *not*
assert lift: the static fake answers every field with a fixed token, so the
metric is uniformly 0 and ``optimized > baseline`` is meaningless here. The
deterministic *lift* proof lives in ``tests/test_optimize_lift.py`` (in-process
``BootstrapFewShot`` with a footprint-conditioned responder); the real-LM
behavioral twin lives in ``tests/real_models/test_optimize_loop.py``.

``gepa`` is the only optimizer the platform runs, and it executes here: gepa
normally needs a real ``reflection_lm``, but running reflection on the in-process
fake keeps the cycle deterministic, so its producer half (the worker runs a cmpnd
OptimizationTracker) is proven per-PR in ``TestOptimizeGepaDeployDetail`` rather
than only in nightly-stress.
"""

from __future__ import annotations

import logging
import time

import dspy
import pytest

import cmpnd
from tests.e2e import committee_task, fake_lm
from tests.e2e.helpers import named_program, platform_client, poll_until, program_id_for
from tests.e2e.target_capabilities import needs_an_optimizer

log = logging.getLogger(__name__)

# GEPA's budget, which the workers REQUIRE rather than default: dspy's rule is exactly
# one of `auto`, `max_metric_calls` or `max_full_evals`, and defaulting one would run a
# budget the caller did not ask for. The retired Lambda worker defaulted instead, which
# is why these calls carried none until every worker became a wasm one.
#
# `max_metric_calls` rather than `auto` because it bounds spend predictably: a metric
# call is a rollout. 30 over this valset leaves room for the baseline eval plus a couple
# of proposal iterations — enough for a mutation to be accepted and observed.
BUDGET_METRIC_CALLS = 30

pytestmark = [
    pytest.mark.e2e,
    # A target with no optimizer cannot serve /optimize, and
    # every test here drives one.
    needs_an_optimizer,
]


@pytest.fixture(scope="module")
def program():
    """The committee program under a fresh program name."""
    return named_program("test_optimize_loop", dspy.Predict(committee_task.ExtractCommittee))


@pytest.fixture(scope="module")
def program_id(program):
    """The program `deployed_source` names; every run on it lands its traces under this id.

    Made before the deploy, which finds it by its program name.
    """
    return program_id_for(program.name)


@pytest.fixture(scope="module")
def deployed_source(program, program_id):
    """Deploy the committee program on the session fake LM, return (deployed, valset).

    The autouse session fixture (conftest) has already configured dspy with the
    deterministic fake, so ``dspy.Predict`` here deploys on ``cmpnd-fake/…`` —
    nothing talks to a real provider.
    """
    trainset, valset = committee_task.load_examples()
    deployed = platform_client().deploy_program(program, metric=committee_task.committee_scalar_metric, timeout=180)
    return program.module, trainset, valset, deployed


def _run_loop(deployed_source, server_client) -> None:
    program, trainset, valset, deployed = deployed_source

    result = platform_client().optimize_deployment(
        str(deployed),
        optimizer="gepa",
        trainset=trainset,
        valset=valset,
        # The feedback (5-arg) metric, which gepa requires: the proposer writes the next
        # instruction by reading the text the metric returns, so a scalar one is refused
        # client-side. Reflection is on the fake, so the whole cycle stays deterministic
        # and provider-free.
        metric=committee_task.committee_feedback_metric,
        reflection_lm=fake_lm.FAKE_MODEL,
        max_metric_calls=BUDGET_METRIC_CALLS,
        poll_interval=2.0,
        timeout=300.0,
    )

    # One generation ran and produced a result deployment: optimize_deployment() returns
    # the best deployment directly, as a cmpnd.DeployedProgram.
    assert result.deployment_id
    assert isinstance(result, cmpnd.DeployedProgram)

    # The result is a ready child Deployment routable through serve/Rails, and
    # it actually executes over the valset (proves the child is usable). Scores
    # are not asserted — the static fake makes them uniformly 0; lift is proven
    # in tests/test_optimize_lift.py.
    record = server_client.get_deployment(result.deployment_id)
    assert record["status"] == "ready"
    optimized = committee_task.score_baseline(result, valset)
    log.info("optimize[gepa]: child=%s optimized=%.3f", result.deployment_id, optimized)


class TestOptimizeLoopDeterministic:
    def test_gepa_loop_completes(self, deployed_source, server_client):
        _run_loop(deployed_source, server_client)


class TestOptimizeTracesIngested:
    """CMP-251: an optimization's traces are ingested server-side and queryable
    through the trace API — the same surface execute traces land on.

    The deploy stack writes the optimization trace cursor; serve/observe pull it
    from the completed poll and ingest into their trace store (stripping it from
    the client body), so by the time ``optimize_deployment()`` returns the traces are
    queryable via ``/api/v1/traces/search``. This is the end-to-end proof of the
    consumer wiring — the SDK never sees inline traces, it browses the stored
    copy like any UI client. No third-party LM: the source runs on the fake.
    """

    def test_optimization_traces_land_in_the_trace_store(self, deployed_source, program_id, server_client):
        program, trainset, valset, deployed = deployed_source
        before = time.time()

        platform_client().optimize_deployment(
            str(deployed),
            optimizer="gepa",
            trainset=trainset,
            valset=valset,
            metric=committee_task.committee_feedback_metric,
            reflection_lm=fake_lm.FAKE_MODEL,
            max_metric_calls=BUDGET_METRIC_CALLS,
            poll_interval=2.0,
            timeout=300.0,
        )

        # serve/observe ingest while proxying the completed poll, so the traces
        # are usually queryable the moment optimize_deployment() returns — but "usually" is
        # not "by then": store visibility trails the response by however long the
        # backend takes, and a loaded review app can take longer than any margin
        # worth hardcoding. Poll to a deadline (CMP-843).
        start_from = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(before))

        def _find_traces():
            return server_client.search_traces(
                program_id=program_id,
                start_time_from=start_from,
            ).get("traces", [])

        traces = poll_until(_find_traces, timeout=60.0, interval=3.0)
        assert traces, f"expected optimization traces ingested for program_id={program_id} within 60s, got 0"
        # This asserts INGEST alone — that a run's traces reach the store the UI reads,
        # keyed by the program its deployment names. What is stamped ON them (the run id) and
        # the run's own iteration/candidate detail are asserted in
        # TestOptimizeGepaDeployDetail below, which correlates through the optimization
        # index rather than the trace stream.


class TestOptimizeGepaDeployDetail:
    """CMP-323: a deploy-driven GEPA run lands its full iteration/candidate detail
    and stamps the run id onto its traces — the producer half (the Lambda runs a
    cmpnd OptimizationTracker) end-to-end through serve/observe.

    GEPA is the only optimizer that produces this detail, and the deterministic
    lane normally excludes it because gepa needs a reflection LM. But that
    exclusion is about *real* reflection models being nondeterministic — running
    reflection on the in-process fake (`cmpnd-fake`, the same provider the student
    deploys on) keeps the whole cycle deterministic (seeded RNG, temp 0, no cache;
    GEPA proposes a degenerate instruction, rejects it, the seed candidate stands),
    so it belongs in the per-PR lane, not just nightly-stress.
    """

    def test_gepa_deploy_run_stamps_traces_and_lands_detail(self, deployed_source, program_id, server_client):
        program, trainset, valset, deployed = deployed_source
        before = time.time()

        platform_client().optimize_deployment(
            str(deployed),
            optimizer="gepa",
            trainset=trainset,
            valset=valset,
            # The feedback metric, for the same reason as above; reflection on the fake.
            metric=committee_task.committee_feedback_metric,
            reflection_lm=fake_lm.FAKE_MODEL,
            max_metric_calls=BUDGET_METRIC_CALLS,
            poll_interval=2.0,
            timeout=300.0,
        )

        start_from = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(before))

        # Correlate to THIS run through the optimization index, not by scanning
        # the trace stream: `deployed_source` is module-scoped, so every other test
        # in this file emits traces under the SAME program. This run is the only
        # one of this optimizer + program started after `before`. A run serve
        # starts names its deployment's program_id. The optimization search does
        # not filter by program, so match it on the returned row, which carries it.
        #
        # Poll, don't sleep-once: on serve the deploy run's detail + traces land
        # via a background completion watcher (5s poll cadence) AFTER optimize_deployment()
        # returns — they aren't written on the client's status-poll path. A fixed
        # short sleep races that watcher. (observe finalizes on the poll itself, so
        # this just returns on the first iteration there.)
        def _find_run():
            runs = server_client.search_optimizations(
                optimizer_type="GEPA",
                start_time_from=start_from,
                order_by="started_at",
                order_direction="desc",
                per_page=50,
            ).get("optimization_runs", [])
            return [r for r in runs if r.get("program_id") == program_id]

        mine = poll_until(_find_run, timeout=60.0, interval=3.0)
        assert mine, (
            f"no GEPA optimization run for program_id={program_id} after {start_from} "
            "(serve completion watcher didn't land it within 60s)"
        )
        run_id = mine[0]["run_id"]

        # The producer ran a cmpnd OptimizationTracker: the run lands full detail
        # (>= the seed candidate), not just a summary header. Asserted first so a
        # producer/tracker failure is distinguished from a trace-stamping one.
        #
        # Polled, because a run is addressable BEFORE it has any detail: serve
        # writes the header at initiate with status "running" so the run is listed
        # and its detail URL resolves for its whole duration (CMP-412), and the
        # candidates arrive later, when the completion watcher settles it. The
        # search above therefore returns the run while the candidate set is still
        # legitimately empty, and a single read here races the watcher.
        def _find_candidates():
            return server_client.get_optimization_candidates(run_id).get("candidates", [])

        candidates = poll_until(_find_candidates, timeout=60.0, interval=3.0)
        assert candidates, f"GEPA deploy run {run_id} landed a header but no candidate detail (CMP-323)"

        # The worker's tracker stamps the run id onto the run's traces (the collector
        # stamps only deployment_id), and the traces land under the deployment's program.
        # Page wide (page_size=500, the API max) so this run's few traces aren't crowded
        # out of the default window by the other tests' runs — module-scoped
        # `deployed_source` means they all share this program —
        # and match the exact run id. Poll for store visibility (ingest is the same
        # async watcher pass).
        seen = {}  # last-seen trace view, for a diagnostic on failure

        def _find_stamped():
            traces = server_client.search_traces(
                program_id=program_id,
                start_time_from=start_from,
                page_size=500,
            ).get("traces", [])
            seen["n"] = len(traces)
            seen["run_ids"] = sorted({(t.get("optimization_run_id") or "") for t in traces})
            return [t for t in traces if t.get("optimization_run_id") == run_id]

        stamped = poll_until(_find_stamped, timeout=30.0, interval=3.0)
        # Diagnostic distinguishes the failure modes: empty ids => producer didn't
        # stamp; a UUID => rekey miss (deploy id never mapped to op_); only OTHER
        # runs' ids => this run's traces aren't under this program.
        assert stamped, (
            f"expected GEPA deploy traces stamped with optimization_run_id={run_id} (CMP-323); none matched after 30s. "
            f"under program {program_id}: {seen.get('n')} traces, distinct optimization_run_ids={seen.get('run_ids')}"
        )
