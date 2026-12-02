"""Real-inference client-side committee GEPA — the live twin of the review seeder.

The per-deploy review app is seeded from a captured fixture (no inference); this
is where the *live* client-side path runs for real, on the staging/prod stress
gate. It runs ``dspy.GEPA`` in-process (``cmpnd.auto_instrument`` patches it) over
the committee task with a real OpenRouter student + real Groq reflection, and
asserts the run lifts the seed — the same shape ``scripts/seed_review_run.py``
replays, but exercised end to end against real providers.

Complements ``test_optimize_loop.py`` (the deploy-driven, server-side optimize
path); this covers the client-side ``auto_instrument`` + tracker export path.

Env (stress convention):
  - PLATFORM_API_KEY:     cmpnd server API key
  - LM_KEY: Bedrock API key (bearer token) for student + reflection
  - PLATFORM_ENDPOINT:    server URL (defaults to http://localhost:3000)
"""

from __future__ import annotations

import os

import dspy
import pytest

import cmpnd
from tests.e2e import committee_task
from tests.real_models import _provider
from tests.real_models._reliability import skip_if_slower_than, tolerate_external_outage

PLATFORM_API_KEY = _provider.API_KEY
PLATFORM_ENDPOINT = _provider.ENDPOINT
LM_KEY = _provider.LM_KEY

# A wall-clock ceiling on the GEPA compile, well above a healthy run (a few minutes) and
# far below the 40-minute job cap. A degraded-but-not-erroring provider (Bedrock has served
# this run's student model tens of minutes per call, throttle-free) makes GEPA score every
# call at failure_score and grind through its budget without raising, so only a ceiling
# turns that into a skip within minutes instead of a 40-minute job.
GEPA_COMPILE_DEADLINE_SECONDS = int(os.environ.get("PLATFORM_GEPA_COMPILE_DEADLINE_SECONDS") or "600")

# The IN-PROCESS side of both roles, which is the only side this file has: `dspy.GEPA`
# runs here, so every call it makes goes out through this process's litellm and is
# constrained by nothing a worker decides. Hence `_provider.model` / `lm_kwargs`, never
# their `deployed_*` twins — and the committee task's own defaults rather than its
# deployed-resolved constants, so a lane that aims the deployed side elsewhere does not
# reach in here.
STUDENT = _provider.model("student", committee_task.STUDENT_DEFAULT)
REFLECTION = _provider.model("reflection", committee_task.REFLECTION_DEFAULT)

# The optimizer runs HERE, in this process, and only its tracked telemetry crosses to
# serve — no deployment, no rollout, no worker. One run per real-provider lane.
pytestmark = [pytest.mark.worker_independent, _provider.requires_platform()]


def test_client_committee_gepa_lifts_and_exports():
    cmpnd.configure(
        api_key=PLATFORM_API_KEY,
        endpoint=PLATFORM_ENDPOINT,
        project_tags=["stress-optimize"],
        flush_interval_seconds=1,
    )
    cmpnd.auto_instrument()  # patches dspy.GEPA so the compile is tracked + exported

    # build_program configures the student on dspy.settings; the reflection LM is passed
    # straight to GEPA. Both carry `_provider.lm_kwargs()` — the in-process credentials,
    # with no `api_base` unless one is configured for THIS process — because both LMs are
    # called from here. The vendored committee subset is 30 train / 20 val; budget 120
    # (minibatch 5) lifts the weak student (~0.35 baseline) well clear of the seed on that
    # valset.
    program = committee_task.build_program(STUDENT, lm_kwargs=_provider.lm_kwargs())
    trainset, valset = committee_task.load_examples()
    reflection_lm = dspy.LM(
        REFLECTION,
        temperature=1.0,
        max_tokens=8192,
        cache=False,
        **_provider.lm_kwargs(),
    )
    gepa = dspy.GEPA(
        metric=committee_task.committee_feedback_metric,
        reflection_lm=reflection_lm,
        max_metric_calls=120,
        reflection_minibatch_size=5,
        num_threads=8,
        track_stats=True,
    )

    try:
        # The GEPA compile is dominated by real Bedrock calls (student + a
        # low-RPM llama-3.3-70b reflection). A read timeout / 504 there is
        # upstream latency, not a cmpnd regression, so it skips the gate (#318);
        # the lift assertions below stay hard. A provider that answers slowly
        # rather than erroring never raises to skip and would ride the job's
        # 40-minute cap, so a wall-clock ceiling skips it fast on the same
        # not-our-fault grounds.
        with tolerate_external_outage("committee GEPA compile (real Bedrock)"):
            with skip_if_slower_than(GEPA_COMPILE_DEADLINE_SECONDS, "committee GEPA compile"):
                optimized = gepa.compile(program, trainset=trainset, valset=valset)
    finally:
        cmpnd.shutdown_exporter()

    results = getattr(optimized, "detailed_results", None)
    assert results is not None, "GEPA did not return detailed_results (track_stats)"
    scores = list(getattr(results, "val_aggregate_scores", []) or [])
    assert scores, "no candidate scores recorded"
    seed, best = scores[0], max(scores)
    assert best > seed, f"expected a lift over the seed; seed={seed:.3f} best={best:.3f}"
