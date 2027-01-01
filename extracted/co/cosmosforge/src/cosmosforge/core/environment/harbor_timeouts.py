"""Per-task Harbor time budgets for sequential trials."""

import math
from pathlib import Path

from cosmosforge.core.environment.harbor_task import load_task_config

DEFAULT_AGENT_TIMEOUT_SEC = 7200
RUBRIC_AGENT_TIMEOUT_SEC = 7200
TRACE_AUDIT_AGENT_TIMEOUT_SEC = 10800
SETUP_ALLOWANCE_SEC = 900
JOB_ALLOWANCE_SEC = 600


def rubric_agent_timeout(*, audit: bool) -> int:
    return TRACE_AUDIT_AGENT_TIMEOUT_SEC if audit else RUBRIC_AGENT_TIMEOUT_SEC


def task_timeouts(task_dir: Path, attempts: int = 1) -> tuple[float, bool, float]:
    """Return (agent seconds, task-declared agent timeout, outer job seconds)."""
    task = load_task_config(task_dir)
    declared = task.agent.timeout_sec is not None
    agent = task.agent.timeout_sec if declared else DEFAULT_AGENT_TIMEOUT_SEC
    verifier = task.verifier.timeout_sec
    build = task.environment.build_timeout_sec
    verifier_build = (task.verifier.environment.build_timeout_sec
                      if task.verifier.environment else
                      600 if (task_dir / "tests" / "Dockerfile").is_file() else 0)
    if not all(math.isfinite(value) and value > 0
               for value in (agent, verifier, build)):
        raise ValueError("agent, verifier, and environment timeouts must be positive")
    if verifier_build and (not math.isfinite(verifier_build) or verifier_build <= 0):
        raise ValueError("verifier environment timeout must be positive")
    per_trial = agent + verifier + build + verifier_build + SETUP_ALLOWANCE_SEC
    return agent, declared, attempts * per_trial + JOB_ALLOWANCE_SEC
