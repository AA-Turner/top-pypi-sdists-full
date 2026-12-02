"""This tree's SDK and CLI still deploy and run against an older self-hosted serve.

A self-hosted install keeps the serve of the release it installed, while the SDK
releases on its own schedule. This drives the calls a customer depends on, through
the SDK and the CLI built from this tree, against one running self-hosted serve:

- ``cmpnd.Client.deploy_program`` and ``run_deployment``, with the run id read back
- ``submit_deployment_run``, ``list_deployment_runs``, ``wait_deployment_run``,
  ``get_deployment_run`` and ``get_deployment_run_result``
- ``cmpnd deploy - PROGRAM_NAME --run '{...}' --json`` through the installed CLI

It makes no optimization, because a self-hosted test serve runs no optimizer, and
no real model call: the serve's worker answers the model call itself. Each run
uses a fresh program name, because the serve keeps every run's data.

The serve and its key come from the environment, never from this file:
``CMPND_ENDPOINT`` and ``CMPND_API_KEY``.

CI dependency: .github/workflows/ci-sdk.yml (`sdk-selfhost-compat` job).
Runnable standalone:

    cd python-sdk && CMPND_ENDPOINT=... CMPND_API_KEY=... uv run python scripts/selfhost_compat.py
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import uuid

import dspy

import cmpnd

QUESTION = "What is 2+2?"
# Any model name works: the serve's worker answers the call without a provider.
MODEL = "openai/gpt-4o-mini"

PROGRAM_SOURCE = f"""\
import dspy
dspy.configure(lm=dspy.LM({MODEL!r}))
program = dspy.Predict("question -> answer")
"""


def _check(label: str, ok: bool, detail: object) -> bool:
    print(f"{'ok  ' if ok else 'FAIL'} {label}: {detail}", flush=True)
    return ok


def check_client(client: cmpnd.Client, run_tag: str) -> bool:
    """Deploy and run through the client, and read the runs back."""
    program = cmpnd.Program(
        f"selfhost-compat-sdk-{run_tag}", module=dspy.Predict("question -> answer"), lm=dspy.LM(MODEL)
    )
    deployed = client.deploy_program(program, timeout=300)
    results = [_check("deploy_program", isinstance(deployed, cmpnd.DeployedProgram), deployed)]

    prediction = client.run_deployment(deployed, question=QUESTION)
    run_id = client.deployment_run_id(prediction)
    results.append(_check("run_deployment", bool(getattr(prediction, "answer", None)), prediction))
    results.append(_check("deployment_run_id", bool(run_id and run_id.startswith("dr_")), run_id))

    submitted = client.submit_deployment_run(deployed, {"question": QUESTION})
    submitted_id = submitted["deployment_run_id"]
    results.append(_check("submit_deployment_run", submitted_id.startswith("dr_"), submitted_id))
    settled = client.wait_deployment_run(submitted_id, timeout=120)
    results.append(_check("wait_deployment_run", settled["status"] == "completed", settled["status"]))
    header = client.get_deployment_run(submitted_id)
    results.append(_check("get_deployment_run", header["status"] == "completed", header["status"]))
    answer = client.get_deployment_run_result(submitted_id)
    results.append(_check("get_deployment_run_result", "output" in answer, answer))
    listed = {run["deployment_run_id"] for run in client.list_deployment_runs(deployed)["deployment_runs"]}
    results.append(_check("list_deployment_runs", {run_id, submitted_id} <= listed, sorted(listed)))
    return all(results)


def check_cli(run_tag: str) -> bool:
    """Deploy and run through the CLI installed beside this SDK."""
    completed = subprocess.run(
        [
            str(pathlib.Path(sys.executable).parent / "cmpnd"),
            "deploy",
            "-",
            f"selfhost-compat-cli-{run_tag}",
            "--run",
            json.dumps({"question": QUESTION}),
            "--json",
        ],
        input=PROGRAM_SOURCE.encode(),
        capture_output=True,
        timeout=600,
        check=False,
    )
    stdout = completed.stdout.decode()
    if not _check("cmpnd deploy --run exits 0", completed.returncode == 0, completed.returncode):
        print(completed.stderr.decode(), file=sys.stderr)
        return False
    deployment_id, _, output = stdout.partition("\n")
    results = [_check("cmpnd deploy prints a deployment id", deployment_id.startswith("d_"), deployment_id)]
    try:
        answer = json.loads(output)
    except json.JSONDecodeError:
        answer = None
    results.append(
        _check("cmpnd deploy --run prints the answer", isinstance(answer, dict) and "answer" in answer, output)
    )
    return all(results)


def main() -> int:
    if not os.environ.get("CMPND_ENDPOINT") or not os.environ.get("CMPND_API_KEY"):
        print("set CMPND_ENDPOINT and CMPND_API_KEY to the self-hosted serve under test", file=sys.stderr)
        return 2
    print(f"cmpnd {cmpnd.__version__} against {os.environ['CMPND_ENDPOINT']}", flush=True)
    run_tag = uuid.uuid4().hex[:8]
    with cmpnd.Client() as client:
        client_ok = check_client(client, run_tag)
    cli_ok = check_cli(run_tag)
    return 0 if client_ok and cli_ok else 1


if __name__ == "__main__":
    sys.exit(main())
