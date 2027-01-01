"""Builder subagent that implements an approved :class:`AgentBuildPlan`.

Runs once, headless: it keeps no chat history and makes no git commits, and
its caller reads its progress from the run's stream events. The agent gets the
same native file tools and Mantle system prompt as the interactive Copilot v2
runtime, plus one local tool to validate the project it is editing. Writing
skills is its whole task, so the ``building-skills`` Copilot skill is part of
its instructions from the start rather than loaded on demand.
"""

from __future__ import annotations

import asyncio
import uuid

try:
    from pydantic_ai import Agent
    from pydantic_ai.agent.abstract import EventStreamHandler
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.agent_id import agent_id_of_file, restore_agent_id_in_file
from rasa.builder.copilot.pydantic_ai.document_search import (
    register_document_search_tools,
)
from rasa.builder.copilot.pydantic_ai.file_tools import register_file_tools
from rasa.builder.copilot.pydantic_ai.prompt_loader import (
    MANTLE_SYSTEM_PROMPT,
    SECRET_REFERENCES_GUIDANCE,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.skills import (
    register_skill_tools,
    skill_capabilities,
)
from rasa.builder.copilot.pydantic_ai.types import RunRequest
from rasa.builder.copilot.skill_catalog import CopilotSkill, get_skill_catalog
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.copilot.subagents.base import SubagentProfile, build_subagent_agent
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.copilot.subagents.project_validation import (
    ProjectValidation,
    register_project_validation,
)
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.shared.project_structure import MANTLE_AGENT_FILE

BUILDER_TASK_INSTRUCTIONS = """
# Task
You are building a NEW Mantle agent from an approved plan (provided in the user message as JSON). The project was just scaffolded from the template. Implement the plan:
- Build exactly the skills in the plan's `skills` list. `plan_text` is the plan the user reviewed: use it for context and wording, never to add skills.
- Write skills/<id>/skill.md for each planned skill, following the building-skills instructions: YAML frontmatter (the plan's display name as `name`, or its id when the name is blank, and its description), markdown body implementing the outline.
- Update agent.yml: set the top-level `name:` to the plan's name (never under `agent:`, which only takes `id`, `language` and `persona`), and `agent.persona` to the plan's persona summary.
- Declare memory entries a skill writes in the skill's memory.yml, following the building-skills instructions.
- Then call validate_project and fix every finding. Stop when validation passes.
Do not train (the job only validates after you finish). Do not invent skills beyond the plan, but do add the builtin_session_start greeting override, unless the plan says the user speaks first.
"""  # noqa: E501

BUILDER_INSTRUCTIONS = (
    MANTLE_SYSTEM_PROMPT
    + "\n"
    + BUILDER_TASK_INSTRUCTIONS
    + "\n\n"
    + SECRET_REFERENCES_GUIDANCE
)

BUILDER_PROFILE = SubagentProfile(
    name="copilot_v2_plan_builder",
    description="Implements an approved build plan as the files of a Mantle agent.",
    request_limit=30,
)

# Copilot skills the builder always has. Their ``tools:`` must be tools this
# agent registers.
BUILDER_SKILL_NAMES = ("building-skills",)


def _builder_skills() -> tuple[CopilotSkill, ...]:
    """Return the packaged Copilot skills the builder gets.

    A skill missing from the catalog (for example one that failed to load) is
    logged and left out, so the build still runs without it.
    """
    return get_skill_catalog().get_present(BUILDER_SKILL_NAMES)


def _build_agent(
    validation: ProjectValidation, skills: tuple[CopilotSkill, ...] = ()
) -> Agent[CopilotRunContext, str]:
    """Construct the plan-builder agent.

    Its ``validate_project`` tool and its output validator share *validation*.
    *skills* are added to its instructions up front, and their reference files
    are readable with ``load_skill_reference``.
    """
    agent: Agent[CopilotRunContext, str] = build_subagent_agent(
        BUILDER_PROFILE,
        deps_type=CopilotRunContext,
        output_type=str,
        instructions=BUILDER_INSTRUCTIONS,
        capabilities=skill_capabilities(skills, defer_loading=False),
    )
    register_file_tools(agent)
    register_document_search_tools(agent)
    register_skill_tools(agent)
    register_project_validation(agent, validation)
    return agent


async def build_from_plan(
    plan: AgentBuildPlan,
    project_generator: ProjectGenerator,
    model_choice: ModelChoice,
    event_stream_handler: EventStreamHandler[CopilotRunContext] | None = None,
) -> bool:
    """Run the builder agent once against *project_generator*, implementing *plan*.

    Args:
        plan: The approved build plan to implement.
        project_generator: The project generator whose folder was just
            scaffolded from the Mantle template; the agent reads and writes
            files under ``project_generator.project_folder``.
        model_choice: The model and thinking setting the user picked.
        event_stream_handler: Gets every event of the run, tool calls and
            their results included.

    Returns:
        Whether the project passed validation at the end of the run. It is
        ``False`` when the run ended on its last retry, so the caller must
        validate the project itself.
    """
    # Off the event loop: the first call reads the packaged skills from disk.
    skills = await asyncio.to_thread(_builder_skills)
    validation = ProjectValidation(project_generator)
    agent = _build_agent(validation, skills)
    deps = CopilotRunContext(
        request=RunRequest(
            thread_id="agent-plan-build",
            run_id=uuid.uuid4().hex,
            messages=(),
        ),
        project_path=str(project_generator.project_folder),
        skills=skills,
        uses_mantle_layout=True,
    )
    agent_file = project_generator.project_folder / MANTLE_AGENT_FILE
    agent_id = agent_id_of_file(agent_file)
    try:
        await agent.run(
            plan.model_dump_json(),
            deps=deps,
            model=model_choice.model(),
            model_settings=model_choice.model_settings(),
            usage_limits=BUILDER_PROFILE.usage_limits(),
            event_stream_handler=event_stream_handler,
        )
    finally:
        # The file tools keep the id only when `agent.yml` still has one. If the
        # builder deletes and rewrites the file, validation writes a fresh id.
        restore_agent_id_in_file(agent_file, agent_id)
    return validation.passed(deps)
