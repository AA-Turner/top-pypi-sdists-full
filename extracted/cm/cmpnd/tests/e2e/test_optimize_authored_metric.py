"""E2E: `cmpnd optimize` scores a run with the author's own metric file.

The CLI stages the optimize file and its `--include` sibling, imports them once in a
child with no environment, and uploads those bytes. Each rollout's kernel imports the
same bytes. This test runs that command against the review app and checks the score the
caller gets back, then the run's traces in its program's trace list: the rollouts spend
the program's model, the metric's judge spends its own `critic` binding, and the
proposer's turns spend the reflection model. A judge the program's model served is the
silent substitution the run's bindings exist to prevent.

The fixture's score comes from the sibling's `grade`, which awards 1.0, 0.25 or 0.0 per
example over four examples. Every mean it can produce is a multiple of 0.0625, and a run
whose metric never reached a kernel scores zero. So a non-zero multiple of 0.0625 shows
that the sibling was imported and called in a kernel.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import uuid
from typing import Any

import pytest

import cmpnd
from tests.e2e import fake_lm, helpers, optimization_evidence
from tests.e2e.target_capabilities import needs_an_optimizer, needs_the_fake_model_credential

pytestmark = [pytest.mark.e2e, needs_an_optimizer, needs_the_fake_model_credential]

FIXTURE = pathlib.Path(__file__).resolve().parents[1] / "integration" / "authored_optimize" / "optimize_hosted.py"

# The workers require a budget term. Small, because the test waits for the run to settle.
BUDGET_METRIC_CALLS = 12

# Every mean `grade` can produce over the fixture's four examples is a multiple of this.
SCORE_QUANTUM = 0.0625

# The models the fixture binds, as `optimize_hosted.py` names them: the program's, and
# the `critic` binding its metric's judge spends. The fixture is imported where no
# environment exists, so they are constants of the file and not read from it here.
FIXTURE_MODEL = "openai/deterministic"
FIXTURE_JUDGE_MODEL = "openai/judge-deterministic"


def test_an_authored_metric_file_scores_a_run(server_client):
    config = cmpnd.require_config()
    program_name = f"test_optimize_authored_metric-{uuid.uuid4().hex[:8]}"
    env = {**os.environ, "CMPND_ENDPOINT": config.endpoint, "CMPND_API_KEY": config.api_key}
    command = [
        sys.executable,
        "-c",
        "import cmpnd.cli; cmpnd.cli.main()",
        "optimize",
        "gepa",
        str(FIXTURE),
        program_name,
        "--include",
        str(FIXTURE.parent / "judge.py"),
        "--reflection-model",
        fake_lm.FAKE_MODEL,
        "--max-metric-calls",
        str(BUDGET_METRIC_CALLS),
        "--json",
    ]

    done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=600, check=False)

    assert done.returncode == 0, f"`cmpnd optimize` exited {done.returncode}:\n{done.stderr}"
    # The first JSON value on stdout. The CLI prints the best deployment id again after it.
    answer, _ = json.JSONDecoder().raw_decode(done.stdout)
    assert answer["best_deployment_id"], "the CLI printed no best deployment"
    score = answer["best_score"]
    assert score is not None, "the CLI printed no best score, so nothing scored a rollout"
    assert score > 0.0, (
        f"the run scored {score}, the failure score every rollout gets when the metric raised or never arrived"
    )
    assert abs(round(score / SCORE_QUANTUM) * SCORE_QUANTUM - score) < 1e-9, (
        f"the run scored {score}, which the authored metric cannot produce over its four examples "
        f"(every reachable value is a multiple of {SCORE_QUANTUM})"
    )

    # The fixture's program is fresh, so its one optimization run is this command's.
    def program_runs() -> list[dict[str, Any]]:
        return list(server_client.search_optimizations(program_name=program_name).get("optimization_runs") or [])

    runs = helpers.poll_until(program_runs, timeout=60.0, interval=3.0)
    assert len(runs) == 1, f"program {program_name!r} lists {len(runs)} optimization runs, want this command's one"
    run_id = runs[0]["run_id"]
    rows = optimization_evidence.run_traces(
        server_client, program_name=program_name, run_id=run_id, phases=("rollout", "metric", "reflection")
    )
    models = optimization_evidence.lm_models_by_phase(
        server_client, rows, phases_with_calls=("rollout", "metric", "reflection")
    )
    optimization_evidence.assert_each_phase_spent_its_binding(
        models,
        {"rollout": FIXTURE_MODEL, "metric": FIXTURE_JUDGE_MODEL, "reflection": fake_lm.FAKE_MODEL},
    )
