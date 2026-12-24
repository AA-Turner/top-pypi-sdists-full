"""Stress: continue a completed optimization from its best candidate onto another model.

The real-model twin of ``tests/e2e/test_optimize_continuation.py``. It runs the same task,
``continuation_task``, whose gold answer to every question is the word ``correct``. A real
reflector can learn that rule only from the metric's feedback, so its proposals score
above the seed. The test optimizes a deployment, picks the best candidate from
``list_candidates``, and continues the completed run from it with a new budget on another
student model. That continuation is a model sweep. It names no credential, so it keeps
the parent's.

The assertions are about the platform, and the scores are logged. A sweep starts from the
chosen candidate's instructions, runs on the named model, completes, and records where it
came from. Real models do not repeat their scores exactly, so no score is asserted.

Env (stress convention, as ``test_optimize_loop_wasm.py``):
  - PLATFORM_API_KEY: cmpnd server API key, an org owner's or one with ``credentials:write``
  - PLATFORM_ENDPOINT: server URL (defaults to http://localhost:3000)
  - PLATFORM_WASM_WORKER=1, and a provider key: PLATFORM_BEDROCK_KEY or PLATFORM_LM_KEY
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

import dspy
import httpx
import pytest

import cmpnd
from cmpnd_ingest.endpoints import Endpoints
from tests.e2e import committee_task, continuation_task
from tests.real_models import _provider
from tests.real_models._reliability import tolerate_external_outage

log = logging.getLogger(__name__)

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY

# The models the optimize loop lane runs, for the same reasons: the committee task's weak
# student, and a reflector whose output ceiling fits a reflection turn.
STUDENT = _provider.deployed_model("student", committee_task.STUDENT_3B)
REFLECTION = _provider.deployed_model("reflection", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")
# The model the sweep moves the chosen candidate onto: the stress lane's fast model, from
# the same provider as the student, so the parent's credential serves it.
SWEPT = _provider.deployed_model("stress", "bedrock/us.amazon.nova-micro-v1:0")

# Room for the seed's evaluation on the six-question valset and a few proposals, in each
# of the two runs.
BUDGET_METRIC_CALLS = 30

pytestmark = [
    pytest.mark.forall_workers,
    pytest.mark.skipif(
        not _provider.WASM_WORKER or not PLATFORM_API_KEY or not LM_KEY,
        reason="PLATFORM_WASM_WORKER (the target provisions onto the wasm worker), "
        "PLATFORM_API_KEY and a provider key required",
    ),
]


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key=PLATFORM_API_KEY, endpoint=PLATFORM_ENDPOINT)


def _read(path: str) -> dict[str, Any]:
    resp = httpx.get(
        Endpoints(PLATFORM_ENDPOINT, PLATFORM_API_KEY).url("GET", f"/api/v1/{path}"),
        headers={"X-API-Key": PLATFORM_API_KEY or ""},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()


def _optimization(run_id: str) -> dict[str, Any]:
    return _read(f"optimizations/{run_id}")


def _describe(candidates: list[dict[str, Any]]) -> str:
    return "; ".join(
        f"{c['candidate_id']} #{c['idx']} {c['aggregate_score']:.3f} {c['instructions']}" for c in candidates
    )


def _best_first(candidate: dict[str, Any]) -> tuple[float, int]:
    return (candidate["aggregate_score"], -candidate["idx"])


def _idx(candidate: dict[str, Any]) -> int:
    return candidate["idx"]


class TestContinuationOnRealModels:
    def test_a_sweep_starts_from_the_best_candidate_on_the_named_model_and_records_it(self):
        with tolerate_external_outage("model sweep of a gepa run (real LM)"):
            # The student and the reflector may name different providers, so each prefix
            # gets its own credential. The program's LM carries neither a key nor a base.
            _provider.seal_deployed_credential(STUDENT, REFLECTION, SWEPT)
            lm = dspy.LM(STUDENT, temperature=0.0, max_tokens=400, cache=False)
            program = cmpnd.Program(
                f"test_optimize_continuation-{uuid.uuid4().hex[:8]}",
                module=continuation_task.build_program(),
                lm=lm,
            )
            trainset, valset = continuation_task.load_examples()

            with _client() as client:
                deployed = client.deploy_program(program, timeout=300)
                best = client.optimize_deployment(
                    deployed,
                    trainset=trainset,
                    valset=valset,
                    metric=continuation_task.feedback_metric,
                    reflection_lm=REFLECTION,
                    max_metric_calls=BUDGET_METRIC_CALLS,
                    poll_interval=5.0,
                    timeout=1800.0,
                )
                parent = best.optimization_run_id
                assert parent, "an optimization's result names its run"
                candidates = client.list_candidates(parent)
                log.info("continuation: parent %s candidates: %s", parent, _describe(candidates))
                assert candidates, f"{parent} recorded no candidates"
                chosen = max(candidates, key=_best_first)

                result = client.continue_optimization(
                    parent,
                    candidate=chosen["candidate_id"],
                    model=SWEPT,
                    max_metric_calls=BUDGET_METRIC_CALLS,
                    poll_interval=5.0,
                    timeout=1800.0,
                )
                child = result.optimization_run_id
                assert child and child != parent
                child_candidates = client.list_candidates(child)
                log.info("continuation: child %s candidates: %s", child, _describe(child_candidates))

        # The continuation's own seed is the chosen candidate's program.
        seed = min(child_candidates, key=_idx)
        assert seed["instructions"] == chosen["instructions"], (
            f"continuation {child} started from {seed['instructions']}, not from {chosen['candidate_id']}'s "
            f"{chosen['instructions']}"
        )
        log.info(
            "continuation: chosen %s scored %.3f in %s and %.3f as %s's seed; %s's best %.3f",
            chosen["candidate_id"],
            chosen["aggregate_score"],
            parent,
            seed["aggregate_score"],
            child,
            child,
            max(c["aggregate_score"] for c in child_candidates),
        )

        # The sweep ran on the named model, and its best deployment records it.
        detail = _optimization(child)
        assert detail["model_name"] == SWEPT, f"sweep {child} ran on {detail['model_name']}, not {SWEPT}"
        assert _read(f"deployments/{result.deployment_id}")["litellm_model"] == SWEPT

        # The lineage reads both ways.
        assert (detail["status"], detail["continued_from_run_id"], detail["continued_from_candidate_id"]) == (
            "completed",
            parent,
            chosen["candidate_id"],
        )
        assert child in _optimization(parent).get("continuations", [])
