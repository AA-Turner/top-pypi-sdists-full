from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any

from rasa.builder.copilot.models import EventContent

if TYPE_CHECKING:
    from rasa.builder.commit_authors import StudioUser
    from rasa.builder.copilot.deployment import ModelServiceAccess
    from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget
    from rasa.builder.copilot.pydantic_ai.workspace import CopilotWorkspace
    from rasa.builder.git_service import GitService


class ReasoningEffort(str, Enum):
    """Reasoning effort levels accepted by Copilot v2 providers."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# Anthropic enforces budget_tokens >= 1024 and budget_tokens < max_tokens.
# We cap our exposed budgets to safely fit under our 16384 max_tokens ceiling.
_DEFAULT_THINKING_BUDGET = 8192


@dataclass(frozen=True)
class ThinkingPref:
    """User preference for reasoning/thinking on a single run.

    ``budget`` is the Anthropic ``budget_tokens`` value.
    ``effort`` is the OpenAI Responses ``reasoning.effort`` value.
    Models that don't support reasoning ignore this entirely.
    """

    enabled: bool = False
    budget: int = _DEFAULT_THINKING_BUDGET
    effort: ReasoningEffort = ReasoningEffort.MEDIUM


@dataclass(frozen=True)
class Message:
    """One chat message passed into the v2 runtime."""

    role: str
    content: str


@dataclass(frozen=True)
class RunRequest:
    """Input payload for one AG-UI / Copilot v2 run."""

    thread_id: str
    run_id: str
    messages: tuple[Message, ...]
    state: dict[str, Any] = field(default_factory=dict)
    model: str | None = None
    thinking: ThinkingPref = field(default_factory=ThinkingPref)
    session_id: str | None = None
    attachments: tuple[EventContent, ...] = ()
    # The questions card's answers, as the client sent them in
    # ``state.plan_answers``. The core keeps them on the user row for a reload;
    # plan mode owns their schema.
    plan_answers: dict[str, Any] | None = None


@dataclass(frozen=True)
class RunHost:
    """What the host resolved for one run: its project, agent and caller.

    ``workspace`` is set only when the client opted into branching; it owns the
    branch the run is on. ``agent_empty`` tells whether the agent's ``main``
    has no work yet, which decides the engine and which run modes are active.
    ``remote_eval`` is the Studio deployment ``evaluate_agent`` may run against.
    ``assistant_id`` is the id Studio links the agent's events by, if Studio sent it.
    ``commit_author`` is the Studio user the run's commit is written as.
    ``model_service`` is set when Studio sent its relay token.
    ``git_service`` runs git in the checkout at ``project_path``, under the
    workspace's shared git lock.
    """

    project_path: str | None = None
    agent_id: str | None = None
    user_id: str | None = None
    commit_author: StudioUser | None = None
    assistant_id: str | None = None
    agent_empty: bool = False
    workspace: CopilotWorkspace | None = None
    remote_eval: RemoteEvalTarget | None = None
    model_service: ModelServiceAccess | None = None
    git_service: GitService | None = None
