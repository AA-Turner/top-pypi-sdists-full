"""Isolated process entry point for one claimed Harbor task."""

from __future__ import annotations

import json
import os
import sys
import traceback
from functools import partial
from pathlib import Path

from cosmosforge import config
from cosmosforge.core.environment.harbor_settings import DEFAULT_ROLLOUT_HARNESS, resolve_rollout_model
from cosmosforge.core.evaluation import evaluate_task
from cosmosforge.core.rollout import run_rollout
from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.server import store


def result_path(run_id: str, task_id: str, attempt_id: str) -> Path:
    return (config.run_dir(run_id) / "worker" / task_id.replace("/", "__")
            / attempt_id / "result.json")


def execute(spec: dict) -> dict:
    from cosmosforge.server.execution.networks import attempt_network
    from cosmosforge.core.images.policy.cache_lease import execution_lease
    checks = spec["settings"].get("checks", [])
    if spec["kind"] == "rollout":
        from cosmosforge.core.structure import require_single_stage
        target = spec["settings"].get("rollout_task_id", spec["task_id"])
        require_single_stage(store.find_task_payload(spec["owner"], target))
    if spec["settings"].get("k8s") or (
            spec["kind"] == "eval" and not set(checks) & {"oracle-nop", "rubrics", "tbs-analyze", "trace-audit"}):
        return _execute(spec)
    with execution_lease(), attempt_network(
            store.harbor_dir(spec["run_id"], spec["task_id"], spec["attempt_id"])):
        return _execute(spec)


def _execute(spec: dict, *, isolated: bool = True) -> dict:
    run_id, task_id, owner = spec["run_id"], spec["task_id"], spec["owner"]
    settings = spec["settings"]
    review = spec["kind"] == "eval"
    if isolated and review:
        expected = ("codex", "deepseek-flash")
        actual = (settings.get("harness", expected[0]), settings.get("model") or expected[1])
        from cosmosforge.core.providers.deepseek import ROLLOUT, BACKUP
        if actual != expected and actual not in {("codex", ROLLOUT), ("codex", BACKUP)}:
            raise ValueError(f"{spec['kind']} requires harness={expected[0]} and model={expected[1]}")
    attempt_id = spec["attempt_id"] if isolated else "local" if review else None
    jobs_dir = store.harbor_dir(run_id, task_id, attempt_id)
    k8s = isolated and settings.get("k8s")
    mirrors = settings.get("mirrors", True)
    checks = settings.get("checks", [])
    if review and {"tbs-analyze", "trace-audit"}.intersection(checks):
        import tempfile
        from cosmosforge.core.internal_analysis.harbor import inputs
        from cosmosforge.server.execution.tbs import prepare
        source = store.load_run_meta(run_id)["tbs_sources"][task_id]
        with tempfile.TemporaryDirectory(prefix="cf-tbs-") as temp:
            evidence = Path(temp) / "evidence"
            from cosmosforge.server.execution.tbs import preparation_slot
            with preparation_slot():
                prepare(owner, task_id, source, evidence, audit="trace-audit" in checks)
            with inputs(evidence):
                return _review(owner, task_id, jobs_dir, k8s, settings, mirrors)
    if review:
        return _review(owner, task_id, jobs_dir, k8s, settings, mirrors)

    return _rollout(spec, jobs_dir, k8s, mirrors, isolated, attempt_id)


def _review(owner, task_id, jobs_dir, k8s, settings, mirrors):
    task_dir = store.find_task_payload(owner, task_id)
    options = {"model": settings.get("model", "deepseek-flash"),
               "harness": settings.get("harness", "codex")}
    if k8s:
        from cosmosforge.core.k8s.review import evaluate
        report = evaluate(owner, task_id, task_dir, jobs_dir, settings["checks"], **options)
    else:
        report = evaluate_task(task_id, task_dir, jobs_dir, settings["checks"], mirrors=mirrors, **options)
    return json.loads(report.to_json())


def _rollout(spec, jobs_dir, k8s, mirrors, isolated, attempt_id):
    run_id, task_id, owner = spec["run_id"], spec["task_id"], spec["owner"]
    settings = spec["settings"]
    rollout_task_id = settings.get("rollout_task_id", task_id) if isolated else task_id
    task_dir = store.find_task_payload(owner, rollout_task_id)
    harness = settings.get("harness", DEFAULT_ROLLOUT_HARNESS)
    model = settings.get("model")
    if isolated:
        model = resolve_rollout_model(harness, model)
    reserve_retry = None
    release_retry = None
    if isolated:
        from cosmosforge.server.queue.rollout_trials import release_retry as release
        from cosmosforge.server.queue.rollout_trials import reserve_retry as reserve

        def reserve_retry(limit, *, truncated=False, failover=False):
            if not truncated and settings.get("manual_retry_of"):
                return False
            return reserve(run_id, task_id, attempt_id, rollout_task_id, limit, truncated=truncated, failover=failover)

        release_retry = partial(release, run_id, task_id, attempt_id, rollout_task_id)
    if k8s:
        from cosmosforge.core.k8s.jobs import rollout

        return rollout(owner, rollout_task_id, task_dir, jobs_dir, settings["n"], harness, model,
                       reserve_retry=reserve_retry, release_retry=release_retry)
    return run_rollout(rollout_task_id, task_dir, jobs_dir, settings["n"], mirrors=mirrors,
                       harness=harness, model=model, reserve_retry=reserve_retry)


def main() -> int:
    os.environ["COSMOSFORGE_PG_SHORT_CONNECTIONS"] = "1"
    spec = json.loads(sys.argv[1])
    os.environ.update(
        COSMOSFORGE_PROVIDER_BACKEND="k8s" if spec["settings"].get("k8s") else "docker",
        COSMOSFORGE_PROVIDER_ATTEMPT=str(spec["attempt_id"]),
        COSMOSFORGE_BUILD_OWNER=spec["owner"],
        COSMOSFORGE_BUILD_RUN=spec["run_id"],
        COSMOSFORGE_BUILD_TASK=spec["settings"].get("rollout_task_id", spec["task_id"]),
        COSMOSFORGE_BUILD_JOB=spec["task_id"],
        COSMOSFORGE_BUILD_WORKLOAD=(
            "rollout" if spec["kind"] == "rollout" else
            "trace-audit" if "trace-audit" in spec["settings"].get("checks", ()) else
            "tbs-analyze" if "tbs-analyze" in spec["settings"].get("checks", ()) else "review"
        ),
    )
    path = result_path(spec["run_id"], spec["task_id"], spec["attempt_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    code = 0
    try:
        report = execute(spec)
        if spec["kind"] == "rollout" and os.environ.get("COSMOSFORGE_BINGXING_CONCURRENCY"):
            from cosmosforge.server.queue.admission.providers import finish_rollout
            finish_rollout(spec, report, store.harbor_dir(spec["run_id"], spec["task_id"], spec["attempt_id"]))
        report["backend"] = "k8s" if spec["settings"].get("k8s") else "docker"
        if spec["kind"] == "eval" and spec["settings"].get("k8s"):
            marker = store.harbor_dir(spec["run_id"], spec["task_id"], spec["attempt_id"]) / "k8s-attempt.json"
            if marker.is_file():
                name = json.loads(marker.read_text()).get("name")
                if name:
                    report["k8s_cluster"] = name
        for key in ("requested_backend", "fallback_reason"):
            if key in spec["settings"]:
                report[key] = spec["settings"][key]
        result = {"report": report}
    except CapacityWait as exc:
        result = {"capacity_wait": str(exc)}
    except Exception as exc:
        from cosmosforge.core.images.policy.dependencies import BuildDependencyError

        traceback.print_exc()
        message = f"{type(exc).__name__}: {exc}" if isinstance(exc, BuildDependencyError) else str(exc)
        result = {"error": message}
        code = 1
    store._write_json(path, result)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
