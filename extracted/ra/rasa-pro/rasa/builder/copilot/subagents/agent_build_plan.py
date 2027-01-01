"""The agent build plan: the planner's output and the builder's input."""

from __future__ import annotations

from collections import defaultdict
from typing import Annotated

from pydantic import AfterValidator, BaseModel, model_validator

MAX_OPEN_QUESTIONS = 5


def _drop_blank_entries(entries: list[str]) -> list[str]:
    return [entry.strip() for entry in entries if entry.strip()]


_StrippedText = Annotated[str, AfterValidator(str.strip)]
_TextEntries = Annotated[list[str], AfterValidator(_drop_blank_entries)]


class PlannedSkill(BaseModel):
    """A single Mantle skill proposed by the plan.

    Maps directly onto ``skills/<id>/skill.md``: ``id`` is the skill's folder
    name, ``name`` is the display name in its frontmatter, ``description`` is
    the routing description an orchestrator matches against, ``outline`` is
    the step-by-step body in plain language, and ``tools`` are the function
    names it calls.

    Whitespace is stripped and blank list entries are dropped on construction;
    a blank ``id`` or ``description`` is rejected.
    """

    id: _StrippedText
    name: _StrippedText = ""
    description: _StrippedText
    outline: _TextEntries
    memory: _TextEntries = []
    responses: _TextEntries = []
    tools: _TextEntries = []

    @model_validator(mode="after")
    def _reject_blank_fields(self) -> PlannedSkill:
        if not self.id:
            raise ValueError("Every skill needs a non-blank name.")
        if not self.description:
            raise ValueError(f"Skill '{self.id}' needs a non-blank description.")
        return self


class PlannedIntegration(BaseModel):
    """An external service the agent calls, and the functions it offers."""

    name: _StrippedText
    description: _StrippedText
    functions: _TextEntries

    @property
    def tool_file(self) -> str:
        """Return the path of the file that holds this integration's tools."""
        return f"tools/{self.name.replace('-', '_')}.py"

    @model_validator(mode="after")
    def _reject_blank_fields(self) -> PlannedIntegration:
        if not self.name:
            raise ValueError("Every integration needs a non-blank name.")
        if not self.description:
            raise ValueError(
                f"Integration '{self.name}' needs a non-blank description."
            )
        return self


class AgentBuildPlan(BaseModel):
    """The structured build plan produced (or edited) for one Mantle agent.

    The invariants below live on the model rather than on the planner agent so
    they hold for every plan that enters the system, whether the planner
    produced it or a client sent it to the direct-edit endpoint. A planner run
    that violates one fails output validation, which pydantic-ai turns into a
    model retry.

    ``plan_text`` is the markdown plan the user reviews. ``assumptions`` and
    ``open_questions`` feed the planner's next refinement.
    """

    name: _StrippedText
    persona_summary: _StrippedText
    plan_text: _StrippedText = ""
    skills: list[PlannedSkill]
    integrations: list[PlannedIntegration] = []
    assumptions: _TextEntries
    open_questions: _TextEntries

    @model_validator(mode="after")
    def _check_plan_invariants(self) -> AgentBuildPlan:
        if not self.name:
            raise ValueError("The plan needs a non-blank agent name.")
        if not self.persona_summary:
            raise ValueError("The plan needs a non-blank persona_summary.")
        if not self.skills:
            raise ValueError("The plan must include at least one skill.")
        if len(self.open_questions) > MAX_OPEN_QUESTIONS:
            raise ValueError(
                f"Too many open_questions ({len(self.open_questions)}); keep only "
                f"the most important {MAX_OPEN_QUESTIONS}."
            )

        seen_names: set[str] = set()
        for skill in self.skills:
            normalized_name = skill.id.lower()
            if normalized_name in seen_names:
                raise ValueError(
                    f"Duplicate skill name '{skill.id}'; give every skill a "
                    f"unique name."
                )
            seen_names.add(normalized_name)
        self._check_integrations_have_own_tool_files()
        self._check_each_tool_has_one_integration()
        return self

    def _check_integrations_have_own_tool_files(self) -> None:
        # Compared without case, because the agent may live on a
        # case-insensitive file system.
        names_by_file: dict[str, str] = {}
        for integration in self.integrations:
            tool_file = integration.tool_file.lower()
            if tool_file in names_by_file:
                raise ValueError(
                    f"Integrations '{names_by_file[tool_file]}' and "
                    f"'{integration.name}' share the tool file "
                    f"{integration.tool_file}; give them distinct names."
                )
            names_by_file[tool_file] = integration.name

    def _check_each_tool_has_one_integration(self) -> None:
        owners: dict[str, list[str]] = defaultdict(list)
        for integration in self.integrations:
            for function in integration.functions:
                if integration.name not in owners[function]:
                    owners[function].append(integration.name)
        for skill in self.skills:
            for tool in skill.tools:
                tool_owners = owners.get(tool, [])
                if not tool_owners:
                    raise ValueError(
                        f"Skill '{skill.id}' calls '{tool}', but no integration "
                        f"offers it; add it to exactly one integration."
                    )
                if len(tool_owners) > 1:
                    raise ValueError(
                        f"Skill '{skill.id}' calls '{tool}', which several "
                        f"integrations offer ({', '.join(tool_owners)}); keep "
                        f"it in exactly one."
                    )
