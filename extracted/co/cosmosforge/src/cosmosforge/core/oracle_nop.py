"""Oracle/nop validation via the harbor framework.

Runs both agents in a single harbor job using a job config
(`harbor run -c`), then parses the job's result.json with harbor's own
models to get per-agent rewards.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from cosmosforge.core.environment.download_proxy import download_proxy, proxy_env
from cosmosforge.core.report import RunResult
from cosmosforge.core.environment.harbor_timeouts import task_timeouts
from cosmosforge.core.environment.harbor_settings import docker_overlays
from cosmosforge.core.environment.network_probe import prepare_docker_network_probe
from cosmosforge.core.environment.mirror_task import stage_task, vision_cache
from cosmosforge.core.structure import check_structure

EXPECTED_REWARDS = {"oracle": 1.0, "nop": 0.0}


def _write_job_config(task_dir: Path, config_path: Path, original_task: Path | None = None) -> None:
    from cosmosforge.core.environment.harbor_task import load_task_config

    environment = {"import_path": "cosmosforge.core.images.docker:DownloadEnvironment", "kwargs": {
        "original_task": str(original_task or task_dir), "staged_task": str(task_dir),
        "sequential_stages": not bool(load_task_config(task_dir).steps),
        "persistent_env": proxy_env(), "extra_docker_compose": docker_overlays(config_path.parent, binary=False)}}
    write_oracle_job(task_dir, config_path, environment)


def write_oracle_job(task_dir, config_path, environment):
    config = {"tasks": [{"path": str(task_dir)}], "agents": [{"name": name} for name in EXPECTED_REWARDS],
              "job_name": "cosmosforge-eval", "n_concurrent_trials": 1, "quiet": True,
              "environment": environment}
    config_path.write_text(yaml.safe_dump(config))


def _mean_reward(trial_result) -> float | None:
    rewards = trial_result.verifier_result.rewards if trial_result.verifier_result else None
    if not rewards:
        return None
    return sum(float(v) for v in rewards.values()) / len(rewards)


def run_harbor_job(config_path: Path, jobs_dir: Path, job_timeout: float) -> tuple[list[RunResult], str | None]:
    from harbor.models.trial.result import TrialResult
    cmd = ["harbor", "run", "-c", str(config_path), "-o", str(jobs_dir)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=job_timeout, check=False)

    job_dir = jobs_dir / "cosmosforge-eval"
    trial_results = sorted(job_dir.glob("*/result.json"))
    if not trial_results:
        return [], f"harbor run produced no trial results (rc={proc.returncode}): {proc.stderr[-2000:]}"

    runs: dict[str, RunResult] = {}
    for path in trial_results:
        trial = TrialResult.model_validate_json(path.read_text())
        agent = trial.agent_info.name
        reward = _mean_reward(trial)
        error = None
        if trial.exception_info is not None:
            error = f"{trial.exception_info.exception_type}: {trial.exception_info.exception_message}"
            if trial.exception_info.exception_type == "DownloadVerifierDirError":
                marker = path.parent / "k8s-verifier-download-error.json"
                if marker.is_file():
                    import json
                    try:
                        reason = json.loads(marker.read_text()).get("reason")
                    except (OSError, ValueError):
                        reason = None
                    if reason == "OOMKilled":
                        error = "Verifier container was OOMKilled (exit code 137)"
            if trial.exception_info.exception_type == "RewardFileNotFoundError":
                from cosmosforge.core.environment.diagnostics.verifier import diagnostic
                if status := diagnostic(path.parent):
                    error += f" (verifier exit={status.get('return_code')})"
                verifier_stdout = path.parent / "verifier" / "test-stdout.txt"
                if verifier_stdout.is_file():
                    with verifier_stdout.open("rb") as stream:
                        if b"/tests/test.sh: Permission denied" in stream.read(4096):
                            error = "Verifier cannot execute tests/test.sh: set its executable bit before uploading"
        if agent == "oracle" and reward != 1 and trial.exception_info is None:
            log = path.parent / "agent" / "oracle.txt"
            try:
                with log.open("rb") as stream:
                    stream.seek(max(0, log.stat().st_size - 8192))
                    import re
                    missing = re.search(rb"ModuleNotFoundError: No module named [\x27\x22]([a-zA-Z0-9_.-]+)[\x27\x22]",
                                        stream.read())
                if missing:
                    error = f"Oracle missing Python dependency: {missing[1].decode('ascii')}"
            except OSError:
                pass
        exit_code = path.parent / "agent" / "exit-code.txt"
        if agent == "oracle" and error is None and exit_code.is_file():
            code = exit_code.read_text().strip()
            if code != "0":
                error = f"Oracle solution exited with code {code}"
        if agent == "oracle" and reward == 0 and error is None:
            for log in (path.parent / "agent" / "oracle.txt",
                        path.parent / "verifier" / "test-stdout.txt"):
                # Fail-closed sandbox diagnostics sometimes accompany a numeric zero.
                if log.is_file():
                    with log.open("rb") as stream:
                        for line in stream:
                            if (b"refusing unsandboxed verification" in line
                                    or b"neither Landlock" in line and
                                    b"nor bubblewrap" in line and b"unsandboxed" in line):
                                error = "Required verifier sandbox unavailable: Landlock or bubblewrap required"
                                break
                if error:
                    break
        entry = runs.setdefault(agent, RunResult(agent=agent, reward=None, passed=False))
        if reward is not None:
            entry.reward = reward
        if error and not entry.error:
            entry.error = error

    for agent in EXPECTED_REWARDS.keys() - runs.keys():
        runs[agent] = RunResult(agent, None, False, "no trial result for this agent")
    error = f"harbor run exited with rc={proc.returncode}" if proc.returncode else None
    return [runs[a] for a in EXPECTED_REWARDS], error


@download_proxy()
def run_oracle_nop(task_dir: Path, jobs_dir: Path, mirrors: bool = True) -> tuple[list[RunResult], str | None]:
    """Run oracle/nop in one Harbor Docker job."""
    _, _, job_timeout = task_timeouts(task_dir, attempts=len(EXPECTED_REWARDS))
    from cosmosforge.core.structure import require_single_stage
    require_single_stage(task_dir)
    prepare_docker_network_probe(task_dir, oracle_nop=True)
    jobs_dir.mkdir(parents=True, exist_ok=True)
    original = task_dir
    task_dir = stage_task(task_dir, jobs_dir / "mirror-task", mirrors=mirrors,
                         dataset_cache=vision_cache())
    config_path = jobs_dir / "job-config.yaml"
    _write_job_config(task_dir, config_path, original)
    return run_harbor_job(config_path, jobs_dir, job_timeout)


def _task_display_name(task_dir: Path) -> str:
    try:
        import tomllib

        meta = tomllib.loads((task_dir / "task.toml").read_text())
        return meta.get("metadata", {}).get("name") or task_dir.name
    except Exception:
        return task_dir.name


def evaluate_oracle_nop(task_id: str, task_dir: Path, jobs_dir: Path, mirrors: bool = True):
    from cosmosforge.core.report import EvaluationReport

    errors = check_structure(task_dir)
    from cosmosforge.core.structure import multi_stage_error
    if error := multi_stage_error(task_dir):
        errors.append(error)
    report = EvaluationReport(task_id, _task_display_name(task_dir), not errors, errors)
    if errors:
        return report

    report.runs, report.job_error = run_oracle_nop(task_dir, jobs_dir, mirrors=mirrors)
    for run in report.runs:
        expected = EXPECTED_REWARDS.get(run.agent)
        run.passed = run.reward == expected and run.error is None
        if not run.passed and run.error is None:
            run.error = f"expected reward {expected}, got {run.reward}"
    report.passed = report.job_error is None and all(r.passed for r in report.runs)
    return report
