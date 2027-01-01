"""The one place that lists Copilot's subagents."""

from __future__ import annotations

from rasa.builder.copilot.subagents.base import SubagentProfile
from rasa.builder.copilot.subagents.builder.agent import BUILDER_PROFILE
from rasa.builder.copilot.subagents.evaluator.agent import EVALUATOR_PROFILE
from rasa.builder.copilot.subagents.planner.agent import PLANNER_PROFILE

SUBAGENTS: tuple[SubagentProfile, ...] = (
    PLANNER_PROFILE,
    BUILDER_PROFILE,
    EVALUATOR_PROFILE,
)
