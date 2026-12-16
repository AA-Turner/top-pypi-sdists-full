"""E2E: server-owned optimization completion survives the SDK abandoning its poll (CMP-312).

The behavior under test: completion work — result-deployment materialization,
trace ingest, and the run-summary header — is owned by a *server-side* watcher
(serve's ``optimization_watch`` scheduler sweep / observe's self-re-enqueuing
``OptimizationCompletionJob``) kicked off at optimize *initiate*. It no longer
rides the SDK's status poll, so a client that initiates a run and then walks away
must still see the run land in the DB.

These tests prove exactly that by **abandoning the poll**: they drive the real
SDK initiate + bundle-upload steps (``cmpnd.optimization``'s own
``_initiate_step`` / ``_upload_bundle``) and then *stop* — they never call the
status endpoint that used to do the completion work. Completion is then confirmed
through *other* server surfaces:

  * traces appear via ``/api/v1/traces/search`` — and trace ingest is now done
    ONLY by the watcher (the poll handler stopped ingesting in CMP-312), so their
    presence is proof the watcher polled the run to terminal and ingested.
  * the run shows up ``completed`` via ``/api/v1/optimizations/search`` — and the
    run-summary header is written ONLY by the watcher (the deploy-driven flow
    persisted no ``optimization_runs`` row before CMP-312), so it's proof the
    watcher finalized the run.

Why search and not ``GET /api/v1/optimizations/{id}``: the read surface differs
by tier. serve now mints an ``op_`` id at initiate and returns it (CMP-316), so
its get-by-id would accept the id this test holds; observe (Rails) still surfaces
the deploy stack's bare UUID, which serve's get-by-id would 400 on its ``op_``
shape check. Search has no id-shape check, so it's the one read that's portable
across both tiers — which keeps this e2e shared rather than tier-specific.

Deterministic, like the rest of the e2e tree: the source program runs on the
in-process fake LM — no third-party LM calls (real-lift behavior is a nightly
stress concern).
"""

from __future__ import annotations

import logging
import time

import dspy
import httpx
import pytest

import cmpnd
import cmpnd.optimization
import tests.e2e.committee_task
import tests.e2e.fake_lm
import tests.e2e.helpers
from tests.e2e.target_capabilities import needs_an_optimizer

log = logging.getLogger(__name__)

pytestmark = [
    pytest.mark.e2e,
    # A target with no optimizer cannot serve /optimize, and both tests here
    # drive one.
    needs_an_optimizer,
]

# gepa is the only optimizer the platform runs. It stays in the deterministic fake-LM
# lane because its reflector is named per-run: pointed at the in-process fake, the whole
# proposal cycle is as deterministic and provider-free as the student's own rollouts.
OPTIMIZER = "gepa"
# Named on every initiate below: the server refuses a gepa run that names no reflector
# rather than substituting the deployment's own model, so this is not decoration.
REFLECTION_MODEL = tests.e2e.fake_lm.FAKE_MODEL
# GEPA's budget, which the optimizer requires rather than defaults: a run that names none
# is refused. Small, because these tests wait for the run to finish.
BUDGET_METRIC_CALLS = 12


@pytest.fixture(scope="module")
def deployed_source():
    """Deploy the committee program on the session fake LM; return (program, trainset, valset, deployed, program_id)."""
    program = dspy.Predict(tests.e2e.committee_task.ExtractCommittee)
    trainset, valset = tests.e2e.committee_task.load_examples()
    # Made per module before the deploy, which finds it by its program name, so the
    # test knows the id the run's traces land under.
    named = tests.e2e.helpers.named_program("test_optimize_server_owned_completion", program)
    program_id = tests.e2e.helpers.program_id_for(named.name)
    deployed = tests.e2e.helpers.platform_client().deploy_program(
        named, metric=tests.e2e.committee_task.committee_scalar_metric, timeout=180
    )
    return program, trainset, valset, deployed, program_id


def _initiate_and_abandon(deployment_id: str, trainset, valset, metric) -> str:
    """Drive the optimize initiate + bundle-upload, then walk away (no poll).

    This is ``cmpnd.optimization`` minus its ``_poll_until_terminal`` step — the exact
    "client stops polling" scenario. The upload triggers the deploy stack's async
    iterate, so the run proceeds with no further client involvement; whether it
    *lands* is now entirely the server watcher's job.

    The bundle's serialization is non-trivial SDK logic, so reuse it from
    ``cmpnd.optimization`` rather than reimplement, splitting each row as
    ``optimize_deployment`` does before it builds the bundle. A plain ``import cmpnd.optimization``
    reaches it, with no dynamic lookup.
    Initiate + upload are plain HTTP, done here directly.
    """
    cfg = cmpnd.require_config()
    headers = {"X-API-Key": cfg.api_key, "Content-Type": "application/json"}
    bundle = cmpnd.optimization._build_optimization_bundle(
        cmpnd.optimization._split_rows(trainset, "trainset", None),
        cmpnd.optimization._split_rows(valset, "valset", None),
        metric,
    )

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            cfg.endpoints.url("POST", f"/api/v1/deployments/{deployment_id}/optimize/{OPTIMIZER}"),
            json={
                "data": "upload",
                "config": {"reflection_model": REFLECTION_MODEL, "max_metric_calls": BUDGET_METRIC_CALLS},
            },
            headers=headers,
        )
        resp.raise_for_status()
        initiated = resp.json()

        # The slot is serve's bundle route, which takes the raw bundle as a PUT
        # and authenticates it with the API key.
        up = client.put(
            initiated["upload_url"],
            content=bundle,
            headers={"X-API-Key": cfg.api_key, "Content-Type": "application/zip"},
        )
        up.raise_for_status()

    # Deliberately NO status poll — the server-owned watcher must finish it.
    return initiated["optimization_id"]


def _wait_until(predicate, *, timeout: float = 180.0, interval: float = 5.0):
    """Poll ``predicate`` until it returns truthy or the timeout elapses; return its last value.

    This polls a *read* surface (search), not the optimize-status endpoint — it
    observes the watcher's effect, it doesn't drive completion.
    """
    deadline = time.time() + timeout
    result = None
    while time.time() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(interval)
    return result


def _utc_floor(seconds_ago: float = 5.0) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - seconds_ago))


def _row_run_id(row: dict) -> str | None:
    # observe serializes run_id (snake); serve's OptimizationSummary serializes
    # OptID (Go field name). Accept either so the test is tier-agnostic.
    return row.get("run_id") or row.get("OptID")


def _row_status(row: dict) -> str | None:
    return row.get("status") or row.get("Status")


class TestServerOwnedCompletionSurvivesAbandonedPoll:
    def test_traces_land_without_sdk_polling(self, deployed_source, server_client):
        """Abandon the optimize poll → the run's traces still land in the trace store.

        Trace ingest is watcher-only post-CMP-312, so traces appearing for this
        program after we stopped polling proves the watcher drove the run to
        terminal and ingested them.
        """
        program, trainset, valset, deployed, program_id = deployed_source
        before = _utc_floor()

        opt_id = _initiate_and_abandon(
            str(deployed), trainset, valset, tests.e2e.committee_task.committee_feedback_metric
        )
        log.info("abandoned optimize poll for %s; waiting on the server watcher to ingest traces", opt_id)

        def traces_present():
            res = server_client.search_traces(program_id=program_id, start_time_from=before)
            return res.get("traces") or None

        traces = _wait_until(traces_present)
        assert traces, (
            f"no traces for program_id={program_id} after abandoning the SDK poll for {opt_id} — "
            "the server-owned completion watcher did not ingest them"
        )

    def test_run_finalizes_without_sdk_polling(self, deployed_source, server_client):
        """Abandon the optimize poll → the run shows up completed via search.

        The run-summary header is watcher-only post-CMP-312 (the deploy-driven
        flow wrote no optimization_runs row before), so finding this run
        ``completed`` proves the watcher finalized it without any client poll.
        """
        _program, trainset, valset, deployed, _program_id = deployed_source
        before = _utc_floor()

        opt_id = _initiate_and_abandon(
            str(deployed), trainset, valset, tests.e2e.committee_task.committee_feedback_metric
        )
        log.info("abandoned optimize poll for %s; waiting on the server watcher to finalize the run", opt_id)

        def completed_run():
            res = server_client.search_optimizations(status="completed", start_time_from=before, per_page=100)
            for row in res.get("optimization_runs", []):
                if _row_run_id(row) == opt_id and _row_status(row) == "completed":
                    return row
            return None

        run = _wait_until(completed_run)
        assert run, (
            f"optimization {opt_id} not found completed via search after abandoning the SDK poll — "
            "the server-owned completion watcher did not finalize the run header"
        )

    # NOTE: these two assert the watcher's *header* and *trace ingest*, not the
    # iteration/candidate detail a GEPA run also produces. The full-detail path is
    # covered deterministically by TestOptimizeGepaDeployDetail (the polling path) and
    # the serve consumer unit tests; the watcher path by serve's own completion specs.
