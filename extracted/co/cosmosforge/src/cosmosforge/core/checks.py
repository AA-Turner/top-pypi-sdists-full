"""Selection and execution of independent task evaluation checks."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone
import tempfile
from contextlib import nullcontext
from pathlib import Path

from cosmosforge.core.agent_usage import rubric_trials
from cosmosforge.core.environment.harbor_task import stage_harbor_task
from cosmosforge.core.environment.review_progress import can_retry, retry_limit, save_attempt, write_progress
from cosmosforge.core.environment.download_proxy import download_proxy
from cosmosforge.core.internal_analysis import ANALYSES
from cosmosforge.core.oracle_nop import run_oracle_nop
from cosmosforge.core.report import CheckResult
from cosmosforge.core.structure import check_structure, multi_stage_error
from cosmosforge.core.text.overlap import _ngrams

EVIDENCE_CHECKS = tuple(ANALYSES)
MODEL_CHECKS = ("rubrics", *EVIDENCE_CHECKS)
CHECK_NAMES = ("ngrams", "format", "oracle-nop", *MODEL_CHECKS)
DEFAULT_CHECKS = ("oracle-nop",)


def parse_checks(values: list[str] | None) -> list[str]:
    if not values:
        return list(DEFAULT_CHECKS)
    names = [name.strip() for value in values for name in value.split(",")]
    invalid = [name for name in names if name not in CHECK_NAMES]
    if invalid:
        raise ValueError(f"invalid check: {invalid[0]!r}; choose from {', '.join(CHECK_NAMES)}")
    return list(dict.fromkeys(names))


def _format(task_dir: Path) -> CheckResult:
    if error := multi_stage_error(task_dir):
        return CheckResult("format", "failed", [error])
    from harbor.lint import lint_task
    from harbor.lint.models import LintRule
    from harbor.models.task.task import Task

    errors = check_structure(task_dir)
    rules = {LintRule.INVALID_TASK_CONFIG, LintRule.UNKNOWN_CONFIG_FIELD,
             LintRule.INVALID_TASK_FILES}
    with tempfile.TemporaryDirectory(prefix="cf-format-") as temporary:
        if not errors:
            try:
                task_dir = stage_harbor_task(task_dir, Path(temporary) / task_dir.name)
                Task(task_dir)
            except ValueError as exc:
                errors.append(f"Harbor task validation: {exc}")
        for finding in lint_task(task_dir, selected_rules=rules):
            errors.append(f"{finding.rule}: {finding.message}")
    return CheckResult("format", "failed" if errors else "passed", errors)


def _oracle_nop(task_dir: Path, jobs_dir: Path, mirrors: bool = True) -> tuple[CheckResult, list]:
    if error := multi_stage_error(task_dir):
        return CheckResult("oracle-nop", "failed", [error]), []
    runs, error = run_oracle_nop(task_dir, jobs_dir / "oracle-nop", mirrors=mirrors)
    details = [error] if error else []
    for run in runs:
        expected = 1.0 if run.agent == "oracle" else 0.0
        run.passed = run.reward == expected and run.error is None
        if not run.passed:
            details.append(f"{run.agent}: expected {expected}, got {run.reward}; {run.error or ''}")
    if len(runs) != 2:
        details.append("expected oracle and nop trial results")
    execution_error = (bool(error) or len(runs) != 2
                       or any(run.error or run.reward is None for run in runs))
    status = "error" if execution_error else "failed" if details else "passed"
    return CheckResult("oracle-nop", status, details,
                       artifacts=str(jobs_dir / "oracle-nop")), runs


@download_proxy()
def _rubrics(task_dir: Path, jobs_dir: Path, mirrors: bool = True,
             model: str = "deepseek-flash", harness: str = "codex", *, name="rubrics") -> CheckResult:
    from cosmosforge.core.images.review import run_checks

    from cosmosforge.core.environment.harbor_settings import review_settings
    from cosmosforge.core.environment.metto_proxy import metto_proxy

    artifacts_root = jobs_dir / name
    artifacts_root.mkdir(parents=True, exist_ok=True)
    bridge = (metto_proxy(anthropic=harness == "claude-code")
              if model == "kimi-k3.1-pro" else nullcontext(None))
    with bridge as proxy_url:
        settings = review_settings(artifacts_root, mirrors=mirrors, model=model,
                                   proxy_url=proxy_url, harness=harness)
        if name == "trace-audit":
            from cosmosforge.core.internal_analysis.harbor import skipped
            if result := skipped():
                return result
        if name in ANALYSES:
            settings["analysis"] = name
        try:
            report, job_dir = asyncio.run(run_checks(
                path=task_dir, jobs_dir=artifacts_root, n_concurrent=1,
                quiet=True, **settings))
        except Exception as exc:
            job_dirs = sorted((p for p in artifacts_root.iterdir() if p.is_dir()),
                              key=lambda p: p.stat().st_mtime, reverse=True)
            job_dir = job_dirs[0] if job_dirs else artifacts_root
            return CheckResult(name, "error", [str(exc)],
                               artifacts=str(job_dir), trials=rubric_trials(job_dir))
    return report if name in EVIDENCE_CHECKS else rubric_result(report, job_dir)


def rubric_result(report, job_dir: Path) -> CheckResult:
    evidence = {"artifacts": str(job_dir), "harbor_report": report.model_dump(mode="json"),
                "trials": rubric_trials(job_dir)}
    if len(report.results) != 1:
        return CheckResult("rubrics", "error", ["Harbor returned no single-task result"],
                           **evidence)
    result = report.results[0]
    if result.error:
        return CheckResult("rubrics", "error", [result.error],
                           **evidence)
    details = [f"{name}: {check.outcome.value}: {check.explanation}"
               for name, check in result.checks.items()]
    failures = [check for check in result.checks.values() if check.outcome.value == "fail"]
    status = "failed" if failures else "passed" if result.checks else "error"
    criteria = [{"name": name, "outcome": check.outcome.value,
                 "explanation": check.explanation}
                for name, check in result.checks.items()]
    return CheckResult("rubrics", status, details, criteria, **evidence)


def evaluate(task_dir: Path, jobs_dir: Path, selected: list[str],
             mirrors: bool = True, model: str = "deepseek-flash", harness: str = "codex") -> tuple[list[CheckResult], list]:
    retries = retry_limit()
    results, runs = [], []
    completed = {}
    from cosmosforge.core.providers import cooldown
    from cosmosforge.core.providers.deepseek import finish_attempt, provider, review_route
    for name in selected:
        model_check = name in MODEL_CHECKS
        if model_check:
            rubric_model, route = review_route(model, harness, backend="docker")
        history = []
        for attempt in range(1, retries + 2):
            if model_check and attempt > 1 and route and route.attempt:
                rubric_model, route = review_route(model, harness, backend="docker")
            write_progress(jobs_dir, completed, [name], attempt)
            attempt_dir = (jobs_dir if attempt == 1 else
                           jobs_dir / "retries" / name / f"attempt-{attempt}")
            attempt_dir.mkdir(parents=True, exist_ok=True)
            started_at = datetime.now(timezone.utc).isoformat()
            attempt_runs = []
            try:
                if model_check:
                    cooldown.wait(rubric_model)
                if name == "format":
                    result = _format(task_dir)
                elif name == "ngrams":
                    result = _ngrams(task_dir)
                elif name == "oracle-nop":
                    result, attempt_runs = _oracle_nop(task_dir, attempt_dir, mirrors=mirrors)
                else:
                    result = _rubrics(task_dir, attempt_dir, mirrors=mirrors, model=rubric_model,
                                      harness=harness, name=name)
            except Exception as exc:
                result = CheckResult(name, "error", [f"{type(exc).__name__}: {exc}"])
            report_path = attempt_dir / f"{name}-attempt.json"
            record = {"attempt": attempt, "started_at": started_at,
                      "finished_at": datetime.now(timezone.utc).isoformat(),
                      "status": result.status, "artifacts": result.artifacts,
                      "report": str(report_path)}
            if model_check:
                record["trials"] = result.trials
                record["model"] = rubric_model
                record["provider"] = provider(rubric_model)
                rubric_model = finish_attempt(rubric_model, harness, result, backend="docker", route=route)
            save_attempt(report_path, result, attempt_runs)
            history.append(record)
            # Persist progress even before the final task report is available.
            journal = jobs_dir / f"{name}-attempts.json"
            temporary = journal.with_suffix(".tmp")
            temporary.write_text(json.dumps(history, indent=2))
            temporary.replace(journal)
            if name == "oracle-nop":
                runs = attempt_runs
            if not can_retry(result, attempt, retries):
                break
            time.sleep(min(5 * 2 ** (attempt - 1), 60))
        result.attempts = history
        results.append(result)
        completed[name] = result.status
        write_progress(jobs_dir, completed, [])
    return results, runs
