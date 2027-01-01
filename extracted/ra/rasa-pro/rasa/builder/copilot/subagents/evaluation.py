"""What the evaluator subagent is asked to cover, and what it reports back."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from rasa.builder.copilot.mcp_server.models import EvaluateAgentResponse


class SkillToEvaluate(BaseModel):
    """A skill of the agent that the scenarios must cover.

    ``may_add_scenarios`` is False for a skill the evaluator must not write
    new scenarios for, even when it has none: it existed before a scenario was
    deleted, so the deleted scenarios may have been its own, or it is a
    built-in skill.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    may_add_scenarios: bool = True


class EvaluationBrief(BaseModel):
    """The evaluator's input: the skills to write scenarios for.

    With ``scenario_paths`` the evaluator writes no scenarios and runs only
    those files.
    """

    model_config = ConfigDict(frozen=True)

    skills: list[SkillToEvaluate]
    scenario_paths: list[str] | None = None


class EvaluationReport(BaseModel):
    """What one evaluator run found and changed.

    ``result`` is the batch outcome as the evaluation tools returned it, read
    from the tool results rather than from the model's words. It is None when
    no batch completed, for example because the deployment was not running;
    ``summary`` then says why.
    """

    model_config = ConfigDict(frozen=True)

    summary: str
    result: EvaluateAgentResponse | None = None
    project_valid: bool
