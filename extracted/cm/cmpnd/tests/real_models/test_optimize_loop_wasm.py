"""Stress: the hosted GEPA loop with every rollout inside a wasm sandbox (CMP-171).

The wasm-worker sibling of ``test_optimize_loop.py``. Same loop — deploy, baseline,
one ``optimize_deployment`` generation, execute the result — but pointed at an org whose
new deployments are provisioned onto the wasm worker (``worker-wasm``), and carrying
the assertions that make it a *sandbox* test rather than a worker-agnostic one:

  in the sandbox   the program asserts ``CMPND_SANDBOX == "1"`` from inside its own
                   ``forward``. Only the wasm guest sets it, so a rollout that ran
                   anywhere else fails the run rather than passing quietly.
  fresh guests     the completed run reports ``sandbox.guest_instances`` alongside
                   ``sandbox.rollouts``, counted by the host at the one place an
                   instance is born. Equal counts is the whole isolation claim, as
                   arithmetic — if a rollout had been served anywhere else, or a
                   guest reused, the two would differ.
  a real model     no ``cmpnd-fake/`` model appears on any trace the run produced.
                   Only a fake broker answers a ``cmpnd-fake/`` model, so its
                   absence is what separates "scored by a model" from "scored by
                   a fixture".

Two things about the shape, each of which cost time to find out:

**The models are the committee task's own**, which they were not until the broker learned
Bedrock's native Converse shape (CMP-628). Before that this worker could reach only
``openai.gpt-oss-*`` on Bedrock's ``/openai/v1`` surface, so it ran different models from
``test_optimize_loop.py`` and a failure was ambiguous between the worker and the model.
The student is now identical, which is what the lane's premise needs.

The REFLECTOR is the one deliberate difference, and it is not about the worker: the
reflection turn asks for ``max_tokens=16384`` and most of the Bedrock catalogue rejects
that outright rather than clamping (``us.meta.llama3-3-70b-instruct-v1:0`` caps at 8192,
nova at 10000), which CMP-629 tracks across all three optimizer implementations. So this
lane names a reflector whose ceiling fits, and stops being red for a reason that has
nothing to do with wasm. Any OpenAI-compatible provider works too; see the model
constants for the env vars that point this run at one.

**The credential carries the ``api_base``, sealed before anything deploys.** The wasm
broker refuses to infer a destination from a model name (a kernel naming a model must not
choose where the call goes), so the credential a run resolves must carry one.
``_provider.seal_deployed_credential`` seals the provider key under each model's prefix at
``_provider.DEPLOYED_API_BASE`` through ``POST /api/v1/org/credentials``, and a run
resolves that credential. Without a base the run fails with the broker's own
"no api_base" refusal. The program's LM carries neither a key nor a base.

Requires:
  - PLATFORM_WASM_WORKER=1: an explicit statement that the target platform provisions
    onto the wasm worker. Which worker answers a deployment is recorded server-side and
    reported to no client, so this cannot be detected — and without the opt-in this file
    would run on the ordinary stress lane and fail every sandbox assertion for the right
    reason at the wrong time.
  - PLATFORM_API_KEY: as ``test_optimize_loop.py``.
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000).
  - a provider key: PLATFORM_BEDROCK_KEY / AWS_BEARER_TOKEN_BEDROCK for the Bedrock
    default, or PLATFORM_LM_KEY for any other OpenAI-compatible provider.
  - PLATFORM_BEDROCK_REGION (Bedrock only): must match the region the token was
    minted for — it is a region-signed presign, so a mismatch surfaces as an auth
    failure rather than as a region error. Defaults to us-east-1, which is what
    ``mint_bedrock_token.py`` defaults to.

Run — hosted, against staging:
    cd python-sdk && PLATFORM_WASM_WORKER=1 PLATFORM_ENDPOINT=https://… \\
      PLATFORM_API_KEY=… PLATFORM_BEDROCK_KEY=$(… mint_bedrock_token.py) \\
      python -m pytest tests/real_models/test_optimize_loop_wasm.py -v

Run — local, which is the iteration loop (a worker and a serve of your own, no staging
lock, no AWS). Wiring serve to the worker is what routes new deployments here:
    just worker-wasm serve-live          # the worker, real broker, on :8083
    just serve dev-wasm                  # serve with BOTH workers wired; new
                                         # deployments provision onto the wasm one
    cd python-sdk && PLATFORM_WASM_WORKER=1 PLATFORM_ENDPOINT=http://localhost:8081 \\
      PLATFORM_API_KEY=$CMPND_API_KEY PLATFORM_LM_KEY=$FIREWORKS_API_KEY \\
      PLATFORM_DEPLOYED_LM_API_BASE=https://api.fireworks.ai/inference/v1 \\
      PLATFORM_DEPLOYED_STUDENT_MODEL=fireworks_ai/accounts/fireworks/models/gpt-oss-120b \\
      PLATFORM_DEPLOYED_REFLECTION_MODEL=fireworks_ai/accounts/fireworks/models/glm-5p2 \\
      python -m pytest tests/real_models/test_optimize_loop_wasm.py -v -s

DEPLOYED_, because every model here is resolved by the guest's broker rather than by a
``dspy.LM`` in this process — the distinction ``tests/real_models/_provider.py`` documents.
``just worker-wasm stress-local`` sets both sets, since a laptop has one provider.
"""

from __future__ import annotations

import inspect
import logging
import time
import uuid
from typing import Any

import dspy
import pytest

import cmpnd
import cmpnd.exporter
from cmpnd import authored, configuration, deployment
from tests.e2e import committee_task
from tests.e2e.helpers import platform_client
from tests.real_models import _provider, _readiness
from tests.real_models._reliability import tolerate_external_outage
from tests.real_models._result import assert_optimization_scored

log = logging.getLogger(__name__)

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY

# The credential's `api_base` is REQUIRED here — the worker's broker refuses to infer a
# destination from a model name. `_provider.DEPLOYED_API_BASE` resolves it: it falls back to
# Bedrock's NATIVE surface exactly when PLATFORM_WASM_WORKER is set, which this file's
# pytestmark already requires. The models are the committee task's own — the SAME ids the
# Lambda lane runs, which is the point: this lane's premise is "the same suite, a second
# time, against a second worker", and with different models per worker a failure is ambiguous
# between the worker and the model. They became reachable here when the broker learned
# Bedrock's Converse shape (CMP-628); before that this worker could only see
# `openai.gpt-oss-*` and the 20b student's dropped fields red-ed the lane.
#
# The DEPLOYED_ side, not the in-process one: every id here is handed to `optimize_deployment()` and
# resolved by the guest's broker, never by a `dspy.LM` in this process. That distinction is
# the whole reason the two sets exist — see `_provider`'s note.
STUDENT = _provider.deployed_model("student", committee_task.STUDENT_3B)
# NOT `committee_task.REFLECTION_MODEL`, which is llama3-3-70b: its output ceiling is 8192
# and a reflection turn asks for 16384, so Bedrock refuses the call outright (CMP-629). Until
# that cap is clamped against the model rather than asserted as a constant, this lane names a
# reflector that can actually answer — otherwise GEPA proposes nothing and the run looks like
# a worker fault. Still a strong-reflector / weak-student split, which is what GEPA needs.
REFLECTION = _provider.deployed_model("reflection", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")

# The fixture model prefix. Only a fake broker answers it, so its absence from the run
# is the "scored by a real model" claim.
FAKE_PREFIX = "cmpnd-fake/"

# GEPA's budget, which every worker REQUIRES: dspy's rule is exactly one of `auto`,
# `max_metric_calls` or `max_full_evals`, and a worker enforces it rather than defaulting
# one, because "silently preferring one would run a budget the caller did not ask for" —
# and here that budget is real money. `optimize_deployment()` refuses a call naming none before
# it reaches a worker at all, so every lane names one.
#
# `max_metric_calls` rather than `auto` because it is the one that bounds spend
# predictably: a metric call is a rollout, so this is also the ceiling on guests this run
# will instantiate. 30 over a 5-example valset leaves room for the baseline eval plus a
# couple of proposal iterations — enough for a mutation to be accepted and observed.
BUDGET_METRIC_CALLS = 30

pytestmark = [
    # Carried so the wasm stress lane's `-m forall_workers` selects this file too. The
    # marker's claim still holds: a worker that reports `rollouts`/`guest_instances` is the
    # only one that can pass, and this is the test that would catch a lane silently running
    # against the Lambda worker because the target was not wired to the wasm one.
    pytest.mark.forall_workers,
    pytest.mark.skipif(
        not _provider.WASM_WORKER or not PLATFORM_API_KEY or not LM_KEY,
        reason="PLATFORM_WASM_WORKER (the target provisions onto the wasm worker), "
        "PLATFORM_API_KEY and a provider key required",
    ),
]


# The committee signature, declared here rather than imported from
# ``tests.e2e.committee_task``, because a *deployed* program may only reference what
# the runtime will have. ``cmpnd.packaging`` walks ``__init__``'s bytecode, and
# ``committee_task.ExtractCommittee`` is a LOAD_GLOBAL of the module object — which
# it then refuses, correctly: only ``cmpnd``, ``dspy``, ``pydantic`` and ``requests``
# exist there, and `tests.e2e` never will.
#
# The shared metric survives the same trip because it is written self-contained —
# every import is inside its body — which is the pattern to copy, not to work around.
# Same fields and same instruction text as the shared task, so the scores here stay
# comparable to ``test_optimize_loop.py``'s.
class ExtractCommittee(dspy.Signature):
    """Identify the specific campaign committee responsible for sending a
    political fundraising email."""

    email_body: str = dspy.InputField()
    committee: str = dspy.OutputField()


class SandboxedCommittee(dspy.Module):
    """The committee task, with the sandbox check inside the rollout.

    The check is in ``forward`` rather than at module scope because ``forward`` is
    what a rollout runs: an import-time check would prove where the program was
    *constructed*, and construction happens once per guest while the claim being made
    is about every rollout. ``CMPND_SANDBOX`` is set by the wasm guest and by nothing
    else in the platform, so this is the one thing a program can say about where it is.

    It is an explicit ``raise`` and must stay one. pytest rewrites every ``assert`` in
    a collected module, which puts ``_pytest.assertion.rewrite`` in this function's
    globals — and ``cmpnd.packaging`` then refuses to deploy a program that references
    a module the runtime will not have. A bare ``assert`` here fails at *package* time,
    before anything reaches the worker.
    """

    # The external contract belongs to this program, rather than to `answer`. The
    # authored worker records its interface by inspecting this explicit signature.
    # DSPy uses Signature classes at runtime despite its instance annotation.
    signature = ExtractCommittee  # pyright: ignore[reportAssignmentType]

    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict(ExtractCommittee)

    def forward(self, email_body):
        import os

        if os.environ.get("CMPND_SANDBOX") != "1":
            raise AssertionError(
                "this rollout did not run in the wasm sandbox (CMPND_SANDBOX unset) — "
                "the target is probably not wired to the wasm worker, or this "
                "deployment was created before it was (a deployment is pinned to a "
                "worker at creation, not at execution)"
            )
        return self.answer(email_body=email_body)


def _authored_program_source() -> str:
    """Return the self-contained source for the parent deployment.

    The deployed artifact imports this source in the worker, where the explicit
    outer signature and the forward-time sandbox check describe the same program
    the test exercises. It names the model and its destination, but never embeds
    a key: the test seals the credential through the credentials route instead.
    """
    lm = f"dspy.LM({STUDENT!r}, api_base={_provider.DEPLOYED_API_BASE!r}, temperature=0.0, max_tokens=400, cache=False)"
    return (
        "\n\n".join(
            [
                "import dspy",
                inspect.getsource(ExtractCommittee).strip(),
                inspect.getsource(SandboxedCommittee).strip(),
                f"dspy.configure(lm={lm})",
                "program = SandboxedCommittee()",
            ]
        )
        + "\n"
    )


class _ServerClient:
    """The platform reads this test needs and ``optimize_deployment`` does not return.

    ``optimize_deployment()`` hands back the best program and its score; the run's own id and the
    per-run sandbox counters are in the poll envelope it discards. So they are fetched
    here — the counters are the point of this file.
    """

    def __init__(self):
        import httpx

        self._client = httpx.Client(
            base_url=PLATFORM_ENDPOINT,
            headers={"X-API-Key": PLATFORM_API_KEY or "", "Content-Type": "application/json"},
            timeout=60.0,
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

    def search_traces(self, *, timeout: float = 60.0, **filters) -> dict[str, Any]:
        resp = self._client.post("/api/v1/traces/search", json=filters, timeout=timeout)
        resp.raise_for_status()
        return resp.json()

    def get_trace(self, trace_id: str, *, timeout: float = 60.0) -> dict[str, Any]:
        resp = self._client.get(f"/api/v1/traces/{trace_id}", timeout=timeout)
        resp.raise_for_status()
        return resp.json()

    def poll_optimize(self, deployment_id: str, optimizer: str, run_id: str) -> dict[str, Any]:
        """The worker's own status envelope, passed through by serve.

        This is where ``sandbox.{rollouts,guest_instances}`` lives: the wasm worker
        reports it on a completed run and serve's poll handler strips only the trace
        fields, so the counters survive to a client.
        """
        resp = self._client.get(f"/api/v1/deployments/{deployment_id}/optimize/{optimizer}/{run_id}")
        resp.raise_for_status()
        return resp.json()


@pytest.fixture(scope="module")
def server_client():
    client = _ServerClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def stress_session():
    if not PLATFORM_API_KEY or not LM_KEY:
        yield None
        return
    cmpnd.configure(
        api_key=PLATFORM_API_KEY,
        endpoint=PLATFORM_ENDPOINT,
        project="optimize-loop-wasm",
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()
    cmpnd.exporter.ensure_exporter_started()
    yield True
    cmpnd.exporter.shutdown_exporter()


def _build_program(model: str) -> dspy.Module:
    """Configure the student LM and return the program.

    No key and no ``api_base``: the credential the run resolves carries both — see the
    module docstring. ``cache=False`` because a cached completion is not a brokered egress
    call, and this test is about what crossed the boundary.
    """
    lm = dspy.LM(model, temperature=0.0, max_tokens=400, cache=False)
    dspy.configure(lm=lm)
    return SandboxedCommittee()


def _find_run(server_client: _ServerClient, since: str, program_id: str) -> dict[str, Any]:
    """The GEPA run this test just drove. ``optimize_deployment()`` does not return its id.

    Only a run of this test's own program counts. The org is the release lane's machine
    tenant, and the real-model agent test runs in parallel in a job of its own and starts
    a GEPA run of its own program; taking the org's newest completed run picked that one
    up, and the poll under this test's deployment then answered 404.

    Filtered on time and status server-side, then matched on the optimizer name HERE,
    case-insensitively, because the same optimizer is recorded under two spellings
    depending on which writer got there first: serve's own initiate path takes it from
    the URL segment (``gepa``, CMP-412) and the SDK's optimizer tracker reports dspy's
    class name (``GEPA``). Asking the API for one spelling silently finds nothing when
    the other writer produced the row — which is what happened here on the first local
    run, and is a platform-side inconsistency rather than a fact this test should encode.
    """
    deadline = time.time() + 120
    while time.time() < deadline:
        rows = server_client.search_optimizations(status="completed", start_time_from=since, per_page=50).get(
            "optimization_runs", []
        )
        gepa = [
            row
            for row in rows
            if (row.get("optimizer_type") or "").lower() == "gepa" and row.get("program_id") == program_id
        ]
        if gepa:
            return gepa[0]
        time.sleep(5)
    raise AssertionError(f"no completed GEPA run of {program_id} landed after {since}")


class TestOptimizeLoopWasm:
    def test_gepa_loop_runs_every_rollout_in_a_fresh_guest(self, stress_session, server_client: _ServerClient):
        before = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # Real Bedrock calls, server-side: upstream latency is not a regression a PR
        # author can fix, so an outage skips rather than fails — the same policy as
        # every other stress lane. The platform assertions below stay hard.
        #
        # The model's FORMAT is no longer tolerated, and that narrowing went away with its
        # cause rather than being argued away. It existed because the worker could only reach
        # `openai.gpt-oss-*`, and the 20B student dropped the `committee` field often enough
        # to red the lane — a model-capability question the substrate test should not have
        # been answering. With Converse (CMP-628) the student is the committee task's own
        # gemma-3-4b, which is the model the task's documented lift was measured with, so an
        # unparseable completion is a real signal again.
        with tolerate_external_outage("wasm-worker gepa optimize loop (real LM)"):
            # The student and the reflector may name different providers, so each prefix
            # gets its own credential. `deploy_bundle` uploads only checked source and its
            # facts and never carries a key.
            _provider.seal_deployed_credential(STUDENT, REFLECTION)
            _build_program(STUDENT)  # configures the student LM the bundle runs on
            trainset, valset = committee_task.load_examples()
            trainset, valset = trainset[:8], valset[:5]

            prepared = authored.prepare_stdin(
                _authored_program_source(), api_key=PLATFORM_API_KEY, endpoint=PLATFORM_ENDPOINT
            )
            deployed = deployment.deploy_bundle(
                prepared.bundle,
                prepared.facts,
                timeout=300,
                program_name=f"test_optimize_loop_wasm-{uuid.uuid4().hex[:8]}",
                config=configuration.Config(api_key=PLATFORM_API_KEY or "", endpoint=PLATFORM_ENDPOINT),
            )
            # The parent already proves the sandbox: its own execute runs `forward`,
            # whose assert fires if this deployment was not pinned to the wasm worker.
            # Better here than 20 rollouts later, where it reads as an optimizer fault.
            baseline = committee_task.score_baseline(deployed, valset)

            result = platform_client().optimize_deployment(
                deployed,
                optimizer="gepa",
                trainset=trainset,
                valset=valset,
                metric=committee_task.committee_feedback_metric,
                reflection_lm=REFLECTION,
                config={"max_metric_calls": BUDGET_METRIC_CALLS},
                poll_interval=5.0,
                timeout=1800.0,
            )

            # End to end means a result program that can be executed — that is what an
            # optimization is for, so a completed run with an unusable child is a fail.
            assert result.deployment_id
            assert isinstance(result, cmpnd.DeployedProgram)
            record = server_client.get_deployment(result.deployment_id)
            assert record["status"] == "ready"
            optimized = committee_task.score_baseline(result, valset)

            run = _find_run(server_client, before, server_client.get_deployment(str(deployed))["program_id"])
            run_id = run.get("run_id") or run.get("OptID")
            assert run_id, f"a completed run with no id: {run}"

            # --- the sandbox claim, as arithmetic ---------------------------------
            envelope = server_client.poll_optimize(str(deployed), "gepa", run_id)
            sandbox = envelope.get("sandbox")
            assert sandbox, (
                f"the completed run reported no sandbox counters: {envelope.keys()} — "
                "either this run was served by the default worker (the org is not "
                "flagged, or the parent deployment predates the flip) or the wasm "
                "worker stopped reporting them"
            )
            rollouts, guests = sandbox.get("rollouts"), sandbox.get("guest_instances")
            assert rollouts and rollouts > 0, f"a GEPA run with no rollouts: {sandbox}"
            # The isolation guarantee: one fresh guest per rollout, no reuse and
            # nothing served elsewhere. Introspections run in guests too, so the count
            # is at least the rollouts rather than exactly them.
            assert guests is not None and guests >= rollouts, (
                f"{guests} guest instances for {rollouts} rollouts — a rollout that "
                f"ran outside a fresh guest is the one thing this substrate forbids: {sandbox}"
            )

        # --- the real-model claim --------------------------------------------
        # Only a fake broker answers `cmpnd-fake/`, so its presence anywhere in the
        # run would mean the scores came from a fixture.
        deployment_ids = (str(deployed), result.deployment_id)

        def read_run_source_models(
            remaining_timeout: _readiness.RemainingTimeout,
        ) -> _readiness.ScopeSourceEvidence:
            def search_deployment_traces(deployment_id: str, timeout: float):
                return server_client.search_traces(
                    deployment_id=deployment_id,
                    per_page=100,
                    timeout=timeout,
                ).get("traces", [])

            return _readiness.read_scope_source_models(
                deployment_ids,
                search_deployment_traces,
                lambda trace_id, timeout: server_client.get_trace(trace_id, timeout=timeout),
                remaining_timeout,
                fake_prefix=FAKE_PREFIX,
            )

        def student_model_is_published(evidence: _readiness.ScopeSourceEvidence) -> bool:
            return _readiness.each_scope_has_real_model(evidence, model=STUDENT, fake_prefix=FAKE_PREFIX)

        publication = _readiness.wait_for_publication(read_run_source_models, student_model_is_published)
        evidence = publication.value
        models_by_scope = evidence.models_by_scope if evidence is not None else {}
        model_names_by_scope = {
            deployment_id: sorted(model for model in models if model)
            for deployment_id, models in models_by_scope.items()
        }
        assert publication.published and evidence is not None, (
            f"the run did not publish the student model within 90 seconds for deployments {deployment_ids}; "
            f"last observed source models by deployment={model_names_by_scope}"
        )
        assert _readiness.each_scope_has_real_model(evidence, model=STUDENT, fake_prefix=FAKE_PREFIX), (
            f"no trace in every deployment names the student model {STUDENT}; "
            f"got source models by deployment={model_names_by_scope}"
        )

        # The score claim, shared with the Lambda-shaped lane so the two cannot
        # drift into diagnosing the same failure differently. Asserting lift
        # MAGNITUDE stays out on purpose — that is the noise both lanes avoid.
        assert_optimization_scored(result, baseline)

        log.info(
            "wasm gepa: baseline=%.3f optimized=%.3f platform_score=%s rollouts=%s guests=%s",
            baseline,
            optimized,
            result.score,
            rollouts,
            guests,
        )
