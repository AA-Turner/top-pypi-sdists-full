"""Evaluation report models shared by client and server."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

@dataclass
class RunResult:
    agent: str  # "oracle" | "nop"
    reward: float | None
    passed: bool
    error: str | None = None


@dataclass
class CheckResult:
    name: str
    status: str
    details: list[str] = field(default_factory=list)
    criteria: list[dict[str, str]] = field(default_factory=list)
    artifacts: str | None = None
    harbor_report: dict | None = None
    attempts: list[dict] = field(default_factory=list)
    trials: list[dict] = field(default_factory=list)


@dataclass
class EvaluationReport:
    task_id: str
    task_name: str
    structure_ok: bool
    structure_errors: list[str] = field(default_factory=list)
    runs: list[RunResult] = field(default_factory=list)
    checks: list[CheckResult] = field(default_factory=list)
    job_error: str | None = None
    passed: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_json(cls, text: str) -> "EvaluationReport":
        data = json.loads(text)
        data["runs"] = [RunResult(**r) for r in data["runs"]]
        data["checks"] = [CheckResult(**r) for r in data.get("checks", [])]
        return cls(**data)


def execution_error(report: dict | None) -> str | None:
    """Separate failed quality criteria from incomplete evaluation execution."""
    if not report:
        return None
    if report.get("kind") == "rollout":
        return report.get("error")
    errors = [str(report[key]) for key in ("error", "job_error") if report.get(key)]
    for check in report.get("checks", []):
        if check.get("status") == "error":
            detail = "; ".join(str(v) for v in check.get("details", []))
            errors.append(f"{check.get('name', 'check')}: {detail or 'execution did not produce a valid result'}")
    return "; ".join(errors) or None
