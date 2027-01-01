"""Skill-level completion contract helpers.

:class:`CompleteWhenSpec` is authored on skill frontmatter ``complete_when``.
Behavioural skill fields (tools, triggers, prose) live on
:class:`~rasa.mantle.skills.skill.Skill` / ``body``.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, model_validator

from rasa.mantle.skills.conditions import Condition


class CompleteWhenSpec(BaseModel):
    """Skill-level completion contract from frontmatter ``complete_when``.

    Authors must use a mapping with a ``condition``.
    Step-level ``complete_when`` stays a plain expression string.
    """

    model_config = ConfigDict(frozen=True)

    condition: str | None = None

    @model_validator(mode="after")
    def _require_condition(self) -> CompleteWhenSpec:
        if not self.condition:
            raise ValueError("complete_when must declare a condition")
        return self


def step_complete_when_from_spec(
    spec: CompleteWhenSpec | None,
) -> Condition | None:
    """Use skill ``condition`` for the synthetic prose step (auto-complete)."""
    if spec is None:
        return None
    return spec.condition
