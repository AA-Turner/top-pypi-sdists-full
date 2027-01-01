"""Collaborators that skill lifecycle concerns read for one turn."""

from collections.abc import Mapping
from dataclasses import dataclass

from rasa.mantle.config.preconditions import PreconditionBinding
from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.conditions import RequiresConfirmation


@dataclass(frozen=True)
class LifecycleDeps:
    """Shared executor collaborators, injected once per turn."""

    skill_catalog: SkillCatalog
    turn_state: ExecutorTurnState
    ask_before_filling: AskBeforeFilling
    response_registry: ResponseRegistry
    preconditions: Mapping[str, PreconditionBinding]
    cancel_skill_confirmation: RequiresConfirmation | None
    verbatim_trigger_evaluator: VerbatimTriggerEvaluator
    pending_hold: PendingHold
