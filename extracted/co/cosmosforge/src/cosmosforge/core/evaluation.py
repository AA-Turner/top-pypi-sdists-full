"""Assemble a report from explicitly selected checks."""

from pathlib import Path

from cosmosforge.core.checks import evaluate, parse_checks
from cosmosforge.core.oracle_nop import _task_display_name
from cosmosforge.core.report import EvaluationReport
from cosmosforge.core.structure import check_structure, multi_stage_error


def evaluate_task(task_id: str, task_dir: Path, jobs_dir: Path,
                  checks: list[str] | None = None, mirrors: bool = True,
                  model: str = "deepseek-flash", harness: str = "codex") -> EvaluationReport:
    selected = parse_checks(checks)
    errors = check_structure(task_dir)
    if set(selected) & {"format", "oracle-nop"} and (error := multi_stage_error(task_dir)):
        errors.append(error)
    results, runs = evaluate(task_dir, jobs_dir, selected, mirrors=mirrors, model=model, harness=harness)
    return EvaluationReport(
        task_id=task_id,
        task_name=_task_display_name(task_dir),
        structure_ok=not errors,
        structure_errors=errors,
        runs=runs,
        checks=results,
        passed=all(result.status == "passed" for result in results),
    )
