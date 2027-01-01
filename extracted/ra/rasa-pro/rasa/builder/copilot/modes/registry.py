"""The one place that lists Copilot's modes for the host."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rasa.builder.copilot.modes.eval.job import EvaluationKind
from rasa.builder.copilot.modes.plan.build_job import PlanBuildKind
from rasa.builder.copilot.modes.plan.planning_jobs import (
    PlanningKind,
    PlanRevisionKind,
)
from rasa.builder.copilot.modes.plan.store import SQLitePlanStore
from rasa.builder.job_runner import JobKind, JobRunner
from rasa.builder.workspace import WorkspaceManager

if TYPE_CHECKING:
    from rasa.builder.copilot.modes.eval.capability import EvalMode
    from rasa.builder.copilot.modes.plan.capability import PlanMode


def mode_job_kinds(
    plan_store: SQLitePlanStore, workspace_manager: WorkspaceManager
) -> list[JobKind]:
    """Return the job kinds of every mode, for the job runner."""
    return [
        PlanBuildKind(plan_store, workspace_manager),
        PlanningKind(plan_store),
        PlanRevisionKind(plan_store),
        EvaluationKind(workspace_manager),
    ]


def mode_capabilities(
    plan_store: SQLitePlanStore,
    job_runner: JobRunner,
    workspace_manager: WorkspaceManager,
) -> list[PlanMode | EvalMode]:
    """Return every mode's capability, which also handles the mode's clicks.

    The capabilities need the ``copilot-v2`` extra, which the chat route checks
    before it builds the runtime, so they are imported here and not at the top.
    """
    from rasa.builder.copilot.modes.eval.capability import EvalMode
    from rasa.builder.copilot.modes.plan.capability import PlanMode

    return [
        PlanMode(plan_store, job_runner, workspace_manager),
        EvalMode(job_runner, workspace_manager),
    ]
