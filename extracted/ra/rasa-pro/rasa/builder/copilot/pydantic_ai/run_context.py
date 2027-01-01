from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from rasa.builder.copilot.pydantic_ai.types import RunRequest
from rasa.shared.engine_version import CALM_ENGINE_VERSION, MANTLE_ENGINE_VERSION

if TYPE_CHECKING:
    from rasa.builder.commit_authors import StudioUser
    from rasa.builder.copilot.deployment import ModelServiceAccess
    from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutputs
    from rasa.builder.copilot.pydantic_ai.leftover_changes import LeftoverChanges
    from rasa.builder.copilot.pydantic_ai.persisted_messages import UnresolvedStop
    from rasa.builder.copilot.pydantic_ai.plan import PlanState
    from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget
    from rasa.builder.copilot.pydantic_ai.run_progress import RunProgress
    from rasa.builder.copilot.pydantic_ai.run_stop import RunStop
    from rasa.builder.copilot.pydantic_ai.workspace import CopilotWorkspace
    from rasa.builder.copilot.skill_catalog import CopilotSkill
    from rasa.builder.git_service import GitService
    from rasa.builder.shared.tracker_context import TrackerContext


def _new_plan_state() -> PlanState:
    """Build an empty plan. Imported lazily to avoid a plan ↔ run_context cycle."""
    from rasa.builder.copilot.pydantic_ai.plan import PlanState

    return PlanState()


def _new_run_progress() -> RunProgress:
    """Build an empty run progress, imported lazily like the plan state."""
    from rasa.builder.copilot.pydantic_ai.run_progress import RunProgress

    return RunProgress()


@dataclass
class CopilotRunContext:
    """Per-run dependencies for a Copilot v2 run.

    ``project_path`` is resolved server-side (from the app's project generator)
    and is the single source of truth for both reads/writes and the end-of-run
    commit, so the client cannot redirect file operations to another directory.
    ``made_changes`` flips to ``True`` the moment a write tool succeeds; the
    end-of-run finalizer reads it, with ``leftover_changes`` and
    ``leftover_changes_kept``, to decide whether a commit is due.
    ``train_requested`` flips to ``True`` when the model calls ``train_agent``;
    the end-of-run finalizer reads it to ask Studio to train a run that made no
    commit.

    The completed turn is not accumulated here: persistence reads pydantic-ai's
    own ordered record of the run (``AgentRunResult.new_messages()``) at the end
    of the run, so history matches what the user saw without a parallel buffer.
    A stopped run has no result, so ``progress`` keeps what it streamed.

    ``unresolved_stop`` is read from the thread store after ``RUN_STARTED``:
    whether the previous turn was stopped, or left a stopped turn's files for
    the user to keep or discard. ``leftover_changes`` is read from git once
    after ``RUN_STARTED``, only when ``unresolved_stop`` is set. It lists the
    files changed since the last commit, and stays ``None`` when git cannot
    tell. ``discard_changes`` drops the files it puts back, and
    ``keep_changes`` sets ``leftover_changes_kept``. The end-of-run finalizer
    commits the files still listed only when the run kept them or changed
    files itself; otherwise the turn is saved as still waiting for the user's
    decision.

    ``tracker_context`` is resolved server-side after ``RUN_STARTED`` and read
    only at prompt-build time.

    ``plan`` is the per-run checklist written by ``update_plan``. A new turn
    always starts empty — there is no cross-turn plan continuity.

    ``agent_id`` is sent with every MCP tool call's ``_meta`` so the MCP
    server, which serves every agent the builder hosts, resolves the same
    workspace as ``project_path``. ``uses_mantle_layout`` is decided once per
    run, off the event loop, and the system prompt, the documentation corpus,
    the skills and the MCP tool filter all read it. An empty agent counts as
    Mantle, because a new agent is built as one.

    ``user_id`` is the caller, ``commit_author`` the Studio user the run's commit
    is written as, ``assistant_id`` the id Studio links the agent's
    events by, which a build writes as the new agent's id, and ``agent_empty``
    tells whether the agent's ``main`` has no work yet. ``active_modes`` names
    the run modes that are active for this run (see
    :mod:`rasa.builder.copilot.pydantic_ai.run_modes`).

    ``workspace`` is set only when the client opted into branching. It owns the
    branch the run is on; ``create_branch`` moves it to a new branch and
    repoints ``project_path`` and ``git_service`` at that branch's checkout.

    ``git_service`` runs git in the checkout at ``project_path``. Tools that
    write through git hold its shared git lock, so they never run under another
    git operation on the same checkout. It is ``None`` when the host has no
    checkout.

    ``skills`` are the Copilot skills this run offers, picked by the skill
    policy of the project's engine at the start of the turn. The model loads
    them on demand; an empty tuple means the run offers no skills at all.

    ``remote_eval`` is set when Studio sent a deployment and relay token, and
    the builder knows the model service. Only then can the agent be evaluated:
    eval mode offers ``run_evaluations``, whose job hands the target to the
    evaluator subagent, and the MCP evaluation tools are offered only where
    ``_offers_mcp_tool`` allows. Only ``evaluate_agent`` calls carry the token.

    ``model_service`` is set when Studio sent its session token and the builder
    knows the model service. Tools read the agent's deployments through it.
    With ``model_service`` set and no ``remote_eval``, Studio named no running
    deployment: see ``agent_preview_not_running``.

    ``custom_event_outputs`` are the runtime's capabilities that can end the run
    with a custom event. The stream and the thread store both read them, so each
    hides the same output-tool calls and shows the same card.

    ``run_stop`` is the turn's stop control when the host can stop the turn.
    The ``after_run`` persist hook closes it before it saves the turn, so a stop
    that arrives while the turn is being saved is refused, not half applied.
    """

    request: RunRequest
    project_path: str | None = None
    agent_id: str | None = None
    user_id: str | None = None
    commit_author: StudioUser | None = None
    assistant_id: str | None = None
    agent_empty: bool = False
    uses_mantle_layout: bool = False
    made_changes: bool = False
    train_requested: bool = False
    tracker_context: TrackerContext | None = None
    plan: PlanState = field(default_factory=_new_plan_state)
    workspace: CopilotWorkspace | None = None
    git_service: GitService | None = None
    skills: tuple[CopilotSkill, ...] = ()
    remote_eval: RemoteEvalTarget | None = None
    model_service: ModelServiceAccess | None = None
    custom_event_outputs: tuple[CustomEventOutputs, ...] = ()
    active_modes: frozenset[str] = frozenset()
    progress: RunProgress = field(default_factory=_new_run_progress)
    unresolved_stop: UnresolvedStop | None = None
    leftover_changes: LeftoverChanges | None = None
    leftover_changes_kept: bool = False
    run_stop: RunStop | None = None

    def is_mode_active(self, mode_name: str) -> bool:
        """Return whether the run mode *mode_name* is active for this run."""
        return mode_name in self.active_modes

    @property
    def agent_preview_not_running(self) -> bool:
        """Return whether Studio named no running deployment of this Mantle agent.

        An empty agent has nothing to start in Agent Preview, so it is excluded.
        """
        return (
            self.model_service is not None
            and self.remote_eval is None
            and self.agent_id is not None
            and self.uses_mantle_layout
            and not self.agent_empty
        )

    @property
    def engine_version(self) -> str:
        """Return the engine version that the run's prompt, docs and skills use."""
        return MANTLE_ENGINE_VERSION if self.uses_mantle_layout else CALM_ENGINE_VERSION
