"""Run Harbor rollouts with verification after an agent exception."""

import json
import math
import os
import subprocess
import sys

import yaml

AGENT_FAILURE = "rollout-agent-failure.json"


def command(config, output):
    return [sys.executable, "-m", "cosmosforge.core.rollouts.harbor_runner",
            "run", "-c", str(config), "-o", str(output)]


def rollout_config(task, agent, attempts, agent_timeout, declared):
    if not declared:
        agent["override_timeout_sec"] = agent_timeout
    return {"tasks": [{"path": str(task.resolve())}], "agents": [agent],
            "job_name": "cosmosforge-rollout", "n_attempts": attempts,
            "n_concurrent_trials": 1, "quiet": True}


def run_job(path, config, timeout, *, timeout_label=None):
    """Docker propagates the initial timeout. ACK and retries keep partial results."""
    path.write_text(yaml.safe_dump(config))
    args = command(path, path.parent)
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        if timeout_label is None:
            raise
        return subprocess.CompletedProcess(args, 124, stderr=f"{timeout_label} timed out after {timeout:g}s")


async def run_trial(trial):
    from harbor.models.task.verifier_mode import VerifierEnvironmentMode, resolve_task_verifier_mode

    from cosmosforge.core.images.policy.gpu import rejected

    mode = resolve_task_verifier_mode(trial.task.config)
    separate = mode == VerifierEnvironmentMode.SEPARATE
    try:
        await trial._run_agent()
    except Exception as exc:
        if rejected(exc) or trial.result.agent_execution is None:
            raise
        trial._record_exception(exc)

    failure = trial.result.exception_info
    reported = False
    if (os.getenv("COSMOSFORGE_BINGXING_CONCURRENCY") and os.getenv("COSMOSFORGE_DATABASE_URL")
            and (attempt := os.getenv("COSMOSFORGE_PROVIDER_ATTEMPT"))):
        from cosmosforge.server.queue.admission.providers import release
        from cosmosforge.core.providers.health import classify

        reason = classify(f"{failure.exception_type}: {failure.exception_message}") if failure else None
        try:
            reported = release(attempt, reason, failure.exception_message if failure else "")
        except Exception:
            trial.logger.warning("Provider release deferred to queue completion", exc_info=True)
    if failure is not None:
        (trial.paths.trial_dir / AGENT_FAILURE).write_text(json.dumps({
            "reported": reported, "type": failure.exception_type, "message": failure.exception_message,
        }))
    try:
        await trial._upload_agent_logs()
    except Exception:
        if failure is None:
            raise
        trial.logger.warning("Agent logs could not be uploaded after failure", exc_info=True)
    await trial._collect_artifacts(stop_main_before_sidecars=separate)
    if separate:
        await trial._stop_agent_environment()

    # Preserve the agent failure for the report. Harbor must be able to record
    # a verifier failure independently, and a verified reward is authoritative.
    trial.result.exception_info = None
    await trial._run_verifier()
    verifier = trial.result.verifier_result
    if failure is not None and not (
        verifier and verifier.rewards and all(math.isfinite(v) for v in verifier.rewards.values())
    ):
        trial.result.exception_info = failure
    if not separate:
        await trial._stop_agent_environment()


def main():
    from harbor.cli.main import app
    from harbor.trial.single_step import SingleStepTrial

    from cosmosforge.core.rollouts.model_lookup import install

    install()
    SingleStepTrial._run = run_trial
    app()


if __name__ == "__main__":
    main()
