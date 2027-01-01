"""The plan's lifecycle state: statuses, revisions and stored records."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel

from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan

# The plan text a client may save in one click. A planner's text is a few
# thousand characters, and the revision job sends the whole plan to the model.
MAX_PLAN_TEXT_CHARS = 50_000

BUILD_JOB_KIND = "build"
PLANNING_JOB_KIND = "planning"
PLAN_REVISION_JOB_KIND = "plan_revision"

# Who made a plan revision. Restart recovery tells a planner revision from a
# user edit by this value, so the store and the jobs must agree on it.
PLANNER_REVISION_SOURCE = "planner"
USER_REVISION_SOURCE = "user"


# The one plan kind in v1. The plan routes still send it, so Studio's contract
# keeps its field.
NEW_AGENT_PLAN_KIND = "new_agent"


class PlanStatus(str, Enum):
    """Lifecycle status of an agent build plan."""

    DRAFT = "draft"
    APPROVED = "approved"
    BUILDING = "building"
    BUILT = "built"
    FAILED = "failed"
    DISCARDED = "discarded"


# What the user can still act on. A plan that is approved or building is
# neither open nor done: the job owns it until it is built or failed.
OPEN_PLAN_STATUSES = frozenset({PlanStatus.DRAFT, PlanStatus.FAILED})


class PlanRevision(BaseModel):
    """One immutable, versioned snapshot of a plan."""

    revision: int
    source: str
    plan: AgentBuildPlan
    created_at: datetime


class AgentPlanRecord(BaseModel):
    """A plan and its latest revision, as persisted in the store."""

    plan_id: str
    agent_id: str
    status: PlanStatus
    prompt: str
    latest_revision: PlanRevision
    job_id: str | None = None
    thread_id: str | None = None
    created_at: datetime
    updated_at: datetime
