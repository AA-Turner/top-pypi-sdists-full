"""End-to-end smoketest for ``cmpnd deploy - --run``.

Drives the same invocation a developer would run by hand:

    cat cli_deploy_smoketest.py | cmpnd deploy - --run '{"question":"What is 2+2?"}'

through Rails, the fake provider's parser, and the executor's in-process LM
stub (``/v1/chat/completions`` on the same stub). The point of running this
under CI — vs. the existing in-process integration tests — is to verify the
**packaged CLI surface** itself: argument parsing, stdin handling,
``--run`` JSON decoding, snippet exec, and the configured-by-env
deploy happy path through a real subprocess.

Skipped when:
  - bin/dev or the fake provider aren't reachable (see ``conftest.py``)
  - the stub is too old to serve the LM endpoint (predates this test)
  - the ``cmpnd`` CLI isn't on PATH (``uv tool install --editable python-sdk``)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest

pytestmark = [pytest.mark.integration]


REPO_ROOT = Path(__file__).resolve().parents[3]
SNIPPET_PATH = REPO_ROOT / "cli_deploy_smoketest.py"


@pytest.fixture(scope="session")
def stub_lm_available(stub_health: dict) -> None:
    """Skip if the stub doesn't have the /v1/chat/completions LM endpoint.

    Older stubs (before the smoketest landed) 404 here — without this guard
    the snippet would deploy fine but the executor's LM call would 404 and
    the smoketest would fail with an unhelpful error.
    """
    stub_url = os.environ.get("CMPND_STUB_URL", "http://localhost:9292")
    try:
        resp = httpx.post(
            f"{stub_url}/v1/chat/completions",
            json={
                "model": "probe",
                "messages": [
                    {"role": "system", "content": "Your output fields are:\n1. `answer` (str):\n\n"},
                    {"role": "user", "content": "probe"},
                ],
            },
            timeout=2.0,
        )
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"fake provider unreachable for LM probe: {exc}")
    if resp.status_code == 404:
        pytest.skip("fake provider predates the /v1/chat/completions LM endpoint; restart bin/dev")
    resp.raise_for_status()


@pytest.fixture(scope="session")
def cmpnd_cli() -> str:
    """Resolve the ``cmpnd`` CLI binary, skipping when it isn't installed.

    Mirrors how a developer or CI would invoke the CLI — no Python import,
    just a subprocess. The uv-tool install path is the supported one.
    """
    binary = shutil.which("cmpnd")
    if binary is None:
        pytest.skip("`cmpnd` CLI not on PATH; run `uv tool install --editable python-sdk`")
    return binary


def test_cli_deploy_run_round_trips(
    rails_client: httpx.Client,
    parser_running: None,
    stub_lm_available: None,
    cmpnd_cli: str,
) -> None:
    """``cmpnd deploy - --run '{...}'`` deploys the snippet, executes it, and
    prints a non-empty answer. The fake provider answers a fixed filler for a
    field no demo in the prompt shows a value for, which is every field here —
    we assert on shape, not content.

    Also the cross-backend contract for the deploy metadata blob (CMP-293):
    the same ``--metadata`` object must round-trip back through the deployment
    record regardless of which backend (serve or observe) ``CMPND_ENDPOINT``
    points at — the closest thing this repo has to a formal SDK↔server
    contract for that field (no shared schema; the parity/smoketest suites are
    the enforcement).
    """
    snippet = SNIPPET_PATH.read_text()

    env = os.environ.copy()
    # API key + endpoint must already be set by the dev seed (locally) or
    # the CI workflow (in CI). The test fixture ``rails_client`` already
    # asserts CMPND_API_KEY is present.

    # A deployment always names its program: mint one through the CLI, whose
    # stdout is the bare id, and deploy under it.
    created = subprocess.run(
        [cmpnd_cli, "programs", "create", "--name", "cli-deploy-smoketest"],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )
    assert created.returncode == 0, f"cmpnd programs create failed\n{created.stdout}\n{created.stderr}"
    program_id = created.stdout.strip()
    assert program_id.startswith("p_"), created.stdout

    metadata = {"checkpoint_id": "ckpt_smoketest", "cursor": "abc123"}
    proc = subprocess.run(
        [
            cmpnd_cli,
            "deploy",
            "-",
            "--program-id",
            program_id,
            "--run",
            json.dumps({"question": "What is 2+2?"}),
            "--metadata",
            json.dumps(metadata),
            "--json",
        ],
        input=snippet,
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )

    assert proc.returncode == 0, (
        f"cmpnd deploy exited {proc.returncode}\n--- stdout ---\n{proc.stdout}\n--- stderr ---\n{proc.stderr}"
    )

    # Stdout shape:
    #   <deployment_id>
    #   {                        ← --json emits the prediction with indent=2
    #     "answer": "deterministic"
    #   }
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    assert len(lines) >= 2, f"expected deployment_id + JSON result, got:\n{proc.stdout}"

    deployment_id = lines[0].strip()
    assert deployment_id, "first line should be the deployment_id"

    # Everything from the first `{` onwards is the (multi-line) prediction blob.
    json_start = next(i for i, ln in enumerate(lines) if ln.lstrip().startswith("{"))
    result = json.loads("\n".join(lines[json_start:]))
    assert "answer" in result, f"expected 'answer' field in result, got: {result!r}"
    assert isinstance(result["answer"], str) and result["answer"], f"expected non-empty answer string, got: {result!r}"

    # CMP-293 contract: the deploy metadata blob round-trips through the
    # deployment record on whichever backend CMPND_ENDPOINT serves. Reading it
    # back off GET /api/v1/deployments/{id} is the cross-impl assertion serve
    # and observe are both held to.
    show = rails_client.get(f"/api/v1/deployments/{deployment_id}")
    assert show.status_code == 200, show.text
    assert show.json().get("metadata") == metadata, (
        f"deploy metadata did not round-trip: {show.json().get('metadata')!r}"
    )
