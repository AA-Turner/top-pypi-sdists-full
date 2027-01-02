"""Run supported review checks with Harbor on a prebuilt-image cluster."""

import asyncio
from contextlib import contextmanager
import fcntl
import json
import os
import shlex
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from cosmosforge.core.agent_usage import rubric_trials
from cosmosforge.core.environment.harbor_task import stage_harbor_task, load_task_config
from cosmosforge.core.environment.harbor_timeouts import task_timeouts
from cosmosforge.core.environment.review_progress import can_retry, retry_limit, save_attempt, write_progress
from cosmosforge.core.checks import CHECK_NAMES, EVIDENCE_CHECKS, MODEL_CHECKS
from cosmosforge.core.k8s.cluster import cluster_scope, review_settings, task_images, validate_review_limit
from cosmosforge.core.k8s.isolation.identity import ROOT_USERS
from cosmosforge.core.oracle_nop import EXPECTED_REWARDS, _task_display_name, run_harbor_job, write_oracle_job
from cosmosforge.core.report import CheckResult, EvaluationReport
from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError

SUPPORTED = frozenset(CHECK_NAMES)


def oracle(task_dir, output, cluster, images, attempt):
    from cosmosforge.core.structure import require_single_stage
    require_single_stage(task_dir)
    output.mkdir(parents=True, exist_ok=True)
    from cosmosforge.core.k8s.instruments import instrument
    side = instrument(task_dir / "environment", load_task_config(task_dir)) if images.get("instrument") else None
    task_dir = stage_harbor_task(task_dir, output / "task" / task_dir.name,
                                 transform=side.stage if side else None)
    _, _, timeout = task_timeouts(task_dir, attempts=len(EXPECTED_REWARDS))
    path = output / "job-config.yaml"
    task = load_task_config(task_dir)
    agent_environment = task.environment
    identity = {} if task.agent.user in ROOT_USERS else {"oracle_agent_user": task.agent.user}
    from cosmosforge.core.k8s.jobs import environment

    backend = environment(cluster, attempt, images, timeout, **identity,
                          verifier_storage_mb=agent_environment.storage_mb,
                          verifier_memory_mb=agent_environment.memory_mb)
    write_oracle_job(task_dir, path, backend)
    runs, error = run_harbor_job(path, output, timeout)
    for run in runs:
        run.passed = run.error is None and run.reward == EXPECTED_REWARDS[run.agent]
    status = ("error" if error or {r.agent for r in runs} != set(EXPECTED_REWARDS)
              or len(runs) != len(EXPECTED_REWARDS) or any(run.error or run.reward is None for run in runs)
              else "passed" if all(run.passed for run in runs) else "failed")
    details = [error] if error else []
    for run in runs:
        if run.error:
            details.append(f"{run.agent}: {run.error} (reward: {run.reward})")
        elif not run.passed:
            details.append(f"{run.agent}: expected {EXPECTED_REWARDS[run.agent]}, got {run.reward}")
    return CheckResult("oracle-nop", status, details, artifacts=str(output)), runs


async def static_checks(task_dir, output, checks, cluster, image, attempt):
    from harbor.models.task.config import EnvironmentConfig, NetworkMode, NetworkPolicy
    from harbor.models.trial.paths import TrialPaths
    from cosmosforge.core.k8s.environment import KubernetesEnvironment

    environment = KubernetesEnvironment(
        cluster=cluster, attempt=attempt, images={"agent": image, "guarded": [image]},
        environment_dir=output, environment_name="static-review", session_id="static",
        trial_paths=TrialPaths(output), lifetime_sec=600,
        network_policy=NetworkPolicy(network_mode=NetworkMode.NO_NETWORK),
        task_env_config=EnvironmentConfig(cpus=1, memory_mb=1024, storage_mb=2048,
                                          network_mode="no-network"),
    )
    stage = "pod startup"
    try:
        await environment.start()
        stage = "task upload"
        await environment.upload_dir(task_dir, "/task")
        if "ngrams" in checks:
            stage = "reference corpus upload"
            source = Path(os.environ.get("COSMOSFORGE_NGRAM_CORPUS",
                                        "/data/cosmosforge/reference/terminal-bench-science/tasks"))
            with tempfile.TemporaryDirectory() as temporary:
                for instruction in source.rglob("instruction.md"):
                    target = Path(temporary) / instruction.relative_to(source)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if instruction.is_file():
                        target.write_bytes(instruction.read_bytes())
                await environment.upload_dir(temporary, "/reference")
        # Prebuilt review images may contain an older checker. Ship this release's
        # standalone implementation through Harbor along with the task corpus.
        from cosmosforge.core.text import overlap
        stage = "checker upload"
        await environment.upload_file(Path(overlap.__file__), "/tmp/cosmosforge_overlap.py")
        command = """\
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, '/tmp')
from cosmosforge_overlap import _ngrams
from cosmosforge.core.checks import _format

task = Path('/task')
checks = {'format': _format, 'ngrams': _ngrams}
results = []
for name in sys.argv[1:]:
    try:
        result = asdict(checks[name](task))
    except FileNotFoundError as exc:
        # Harbor uses FileNotFoundError for a missing platform test script.
        missing_tests = (
            name == 'format'
            and str(exc).startswith('Task directory ')
            and ' does not contain tests/' in str(exc)
        )
        result = {'name': name, 'status': 'failed' if missing_tests else 'error',
                  'details': [str(exc)]}
    except Exception as exc:
        result = {'name': name, 'status': 'error', 'details': [f'{type(exc).__name__}: {exc}']}
    results.append(result)
print(json.dumps(results))
"""
        stage = "checker execution"
        result = await environment.exec("python -c " + shlex.quote(command) + " " + shlex.join(checks),
                                        env={"COSMOSFORGE_NGRAM_CORPUS": "/reference"})
        if result.return_code:
            raise RuntimeError(f"Remote static checks exited {result.return_code}: {result.stderr[-2000:]}")
        return [CheckResult(**item) for item in json.loads(result.stdout)]
    except TimeoutError as exc:
        raise KubernetesTransportError(f"ACK static review {stage}: timed out") from exc
    except KubernetesTransportError as exc:
        raise KubernetesTransportError(f"ACK static review {stage}: {exc}") from exc
    finally:
        await environment.stop()


def evaluate(owner, task_id, task_dir, output, checks, *, harness="codex", model="deepseek-flash"):
    if not checks or set(checks) - SUPPORTED:
        raise ValueError("Invalid K8s review checks")
    config = review_settings()
    kind = next((name for name in EVIDENCE_CHECKS if name in checks
                 and (name != "trace-audit" or len(checks) == 1)), "review")
    cluster = cluster_scope(config, output, review_kind=kind)
    lock = Path(config["kubeconfig"]).resolve()
    with review_slot(lock, config.get("max_concurrent_reviews", 1)):
        return _evaluate(owner, task_id, task_dir, output, checks, config, cluster, harness, model)


@contextmanager
def review_slot(lock, limit):
    validate_review_limit(limit)
    while True:
        for number in range(limit):
            with lock.with_suffix(f".review-{number}.lock").open("a") as slot:
                try:
                    fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield
                return
        time.sleep(0.25)


def _evaluate(owner, task_id, task_dir, output, checks, config, cluster, harness, model):
    from cosmosforge.core.structure import check_structure, multi_stage_error
    policy_error = multi_stage_error(task_dir)
    errors = check_structure(task_dir)
    if policy_error and set(checks) & {"format", "oracle-nop"}:
        errors.append(policy_error)
    report = EvaluationReport(task_id, _task_display_name(task_dir),
                              structure_ok=not errors, structure_errors=errors)
    results = {}
    static = [name for name in checks if name in {"format", "ngrams"}]
    if policy_error:
        for name in ("format", "oracle-nop"):
            if name in checks:
                results[name] = CheckResult(name, "failed", [policy_error])
        static = [name for name in static if name != "format"]

    if static:
        _retry_static_checks(task_dir, output, static, cluster, config["review_image"], results)
    if "oracle-nop" in checks and not policy_error:
        images = None

        def run_oracle(check_output):
            nonlocal images
            if images is None:
                # Preserve the initial build layout. Failed preparation must
                # get a new directory, and successful preparation is reusable.
                build_output = output if check_output == output / "oracle-nop" else check_output
                images = task_images(config, owner, task_id, task_dir, build_output)
            return oracle(task_dir, check_output, cluster, images, output.name)

        results["oracle-nop"], report.runs = _retry_check(output, "oracle-nop", results, run_oracle)

    for stage in MODEL_CHECKS:
        if stage not in checks:
            continue
        if stage == "trace-audit":
            from cosmosforge.core.internal_analysis.harbor import skipped
            if result := skipped():
                results[stage] = result
                continue
        from cosmosforge.core.k8s.jobs import rubrics

        from cosmosforge.core.providers.deepseek import finish_attempt, provider, review_route

        rubric_model, route = review_route(model, harness, backend="k8s")

        def run_rubrics(check_output):
            nonlocal rubric_model, route
            if route and route.attempt and check_output != output / stage:
                rubric_model, route = review_route(model, harness, backend="k8s")
            current_model = rubric_model
            stage_cluster = cluster
            if stage in EVIDENCE_CHECKS and (cohort := cluster.get("review_request_canary")):
                stage_cluster = {**cluster, "review_request_canary": {**cohort, "kind": stage}}
            from cosmosforge.core.providers import cooldown
            cooldown.wait(current_model)
            options = {"analysis": stage} if stage != "rubrics" else {}
            result = rubrics(task_dir, check_output, config, stage_cluster, output.name,
                             harness, current_model, **options)
            rubric_model = finish_attempt(current_model, harness, result, backend="k8s", route=route)
            # Keep provider evidence in each persisted attempt as well as its config.
            result.harbor_report = {**(result.harbor_report or {}),
                                   "provider": provider(current_model), "model": current_model}
            return result, []

        results[stage], _ = _retry_check(output, stage, results, run_rubrics)
    write_progress(output, {name: check.status for name, check in results.items()}, [])
    report.checks = [results[name] for name in checks]
    if "format" in results and results["format"].status != "error":
        report.structure_ok = results["format"].status == "passed"
        report.structure_errors = results["format"].details
    report.passed = all(result.status == "passed" for result in report.checks)
    for result in report.checks:
        runs = report.runs if result.name == "oracle-nop" else []
        save_attempt(output / f"{result.name}-attempt.json", result, runs)
    return report


def _retry_static_checks(task_dir, output, checks, cluster, image, results):
    retries = retry_limit()
    history = {name: [] for name in checks}
    for number in range(1, retries + 2):
        check_output = output if number == 1 else output / "retries" / "static" / f"attempt-{number}"
        check_output.mkdir(parents=True, exist_ok=True)
        write_progress(output, {name: result.status for name, result in results.items()}, checks, number)
        started = datetime.now(timezone.utc).isoformat()
        retryable = False
        try:
            batch = asyncio.run(static_checks(task_dir, check_output, checks, cluster, image, output.name))
        except CapacityWait:
            raise
        except Exception as exc:
            retryable = isinstance(exc, KubernetesTransportError)
            batch = [CheckResult(name, "error", [str(exc)]) for name in checks]
        finished = datetime.now(timezone.utc).isoformat()
        # The root report is reserved for the final check summary.
        attempt_dir = check_output / "static" if number == 1 else check_output
        attempt_dir.mkdir(exist_ok=True)
        for result in batch:
            name = result.name
            report = attempt_dir / f"{name}-attempt.json"
            save_attempt(report, result, [])
            history[name].append({
                "attempt": number, "started_at": started, "finished_at": finished,
                "status": result.status, "artifacts": str(check_output), "report": str(report),
            })
            (output / f"{name}-attempts.json").write_text(json.dumps(history[name], indent=2))
        if not retryable or number > retries:
            for result in batch:
                result.attempts = history[result.name]
                results[result.name] = result
            return
        time.sleep(min(5 * 2 ** (number - 1), 60))


def _retry_check(output, name, results, run):
    retries = retry_limit()
    history = []
    for number in range(1, retries + 2):
        check_output = (output / name if number == 1 else
                        output / "retries" / name / f"attempt-{number}")
        check_output.mkdir(parents=True, exist_ok=True)
        started = datetime.now(timezone.utc).isoformat()
        write_progress(output, {key: check.status for key, check in results.items()}, [name], number)
        try:
            result, runs = run(check_output)
        except CapacityWait:
            raise
        except Exception as exc:
            runs = []
            result = CheckResult(name, "error", [f"{type(exc).__name__}: {exc}"],
                                 artifacts=str(check_output))
            if name in MODEL_CHECKS:
                result.trials = rubric_trials(check_output / "cosmosforge-rubrics")
        attempt_report = check_output / f"{name}-attempt.json"
        save_attempt(attempt_report, result, runs)
        history.append({
            "attempt": number, "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(), "status": result.status,
            "artifacts": result.artifacts, "report": str(attempt_report), "trials": result.trials,
        })
        if name in MODEL_CHECKS and result.harbor_report:
            history[-1].update({key: result.harbor_report[key] for key in ("provider", "model")
                               if key in result.harbor_report})
        (output / f"{name}-attempts.json").write_text(json.dumps(history, indent=2))
        if not can_retry(result, number, retries):
            break
        time.sleep(min(5 * 2 ** (number - 1), 60))
    result.attempts = history
    return result, runs
