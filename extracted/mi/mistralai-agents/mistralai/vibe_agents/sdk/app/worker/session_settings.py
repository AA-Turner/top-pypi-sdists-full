"""A Session tree's agent settings on a deployed worker.

The worker builds the agent again from its authored ``Agent``, with the patch of the tree's root applied, and
not by patching the built definition: tools, Hooks, Sandbox Hooks, subagents and secrets stay the code's. The
build runs in Workflow code and registers no capability: the code is the one the worker registered at startup.

The worker takes the same settings as the Agent Controller: ``PLATFORM_AGENT_SESSION_SETTINGS`` on a platform
agent, whose reserved name, such as ``vibe.code``, only the platform's code may hold, and
``WORKER_SESSION_SETTINGS`` on another agent. A platform agent also takes ``CONTROL_PLANE_SESSION_SETTINGS``, which
the Agent Controller sets itself: the worker cannot tell who started a Session, so a platform agent's Session Workflow
started without the Controller can set them too.

For the same reason, the Agent Controller's rule that only a caller who may update the agent changes its settings
covers only the Sessions the Controller starts, as its other managed-agent permissions do. A Session Workflow started
directly takes ``WORKER_SESSION_SETTINGS`` from anyone allowed to start it: it runs as its attested caller, and never
gets the author's guardrails or an authority beyond the caller's (``session_refused_settings``).

A Session's ``skills`` pick among the folders of the agent's ``skills/`` folder, which the worker reads when it
starts. Applied once at the start of each run, they are the same on every run of the Session, so its skill catalog
and the system prompt that lists it never change mid-Session.
"""

from collections.abc import Callable
from typing import NamedTuple

from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import WorkflowHarnessDefinition
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.agents_client.api_models import is_reserved_agent_name
from mistralai.vibe_agents.sdk.app.worker import skills as worker_skills
from mistralai.vibe_agents.sdk.app.worker import start_input
from mistralai.vibe_agents.sdk.assembly import agent_settings, assemble, sandbox_skills
from mistralai.vibe_agents.sdk.authoring import agent as sdk_agent
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.errors import UnsupportedAgentFeatureError
from mistralai.vibe_agents.session_workflow.agent_settings import (
    CONTROL_PLANE_SESSION_SETTINGS,
    changed_settings,
    settings_the_agent_refuses,
)

type Customize = Callable[[wire.SessionAgentCustomization], SessionAgent]
"""Builds the agent with one Session tree's settings."""


class SessionAgent(NamedTuple):
    """The agent that one Session tree runs."""

    definition: WorkflowHarnessDefinition
    sandbox: contracts.Sandbox
    skills: sandbox_skills.SandboxSkillFiles | None
    """The skills written into the root's sandbox, which its children read."""


def assemble_deployed_agent(
    agent: sdk_agent.AgentAuthoring, harness: contracts.Harness, *, name: str, register_capabilities: bool = True
) -> assemble.AgentAssembly:
    """The agent as a deployed worker assembles it, at startup and for a Session tree's settings alike."""

    return assemble.assemble_agent(
        agent._to_agent_config(),
        harness,
        permission_mode=agent.permission_mode,
        subagents=agent.subagents,
        capability_provider_id=name,
        tool_errors=agent.tool_errors,
        # Only a deployed Session has the upload API and the session user's identity its resource tools read with.
        with_resource_tools=True,
        register_capabilities=register_capabilities,
    )


def builder(
    agent: sdk_agent.AgentAuthoring,
    harness: contracts.Harness,
    *,
    name: str,
    on_behalf_of: bool,
    skills: sandbox_skills.SandboxSkillFiles | None,
) -> Customize:
    """What builds the agent with one Session tree's settings, as the worker built it at startup.

    ``skills``: the agent's skills, as the worker prepared them at startup, for a Session that keeps them. Required:
    a Session that changes another setting keeps them.
    """

    platform_agent = is_reserved_agent_name(agent.name)
    # Read once, now: a Session's skills name some of these folders, and its run reads no file. Each is checked now
    # too, so a folder that is not a valid skill fails the worker's start, not a Session's. Two folders may share a
    # skill name, as variants of one skill do: only a Session that names both is refused.
    local_skills = agent_settings.skill_folders(harness) if platform_agent else {}
    for directory, bundle in local_skills.items():
        try:
            sandbox_skills.skill_file_refs([bundle])
        except sandbox_skills.SkillProvisioningError as error:
            raise ValueError(f"skill folder {directory!r} is not a valid skill: {error}") from error

    def customize(customization: wire.SessionAgentCustomization) -> SessionAgent:
        # First: an entry of a newer kind explains every other refusal it causes.
        agent_settings.refuse_unknown_kinds(customization)
        if refused := settings_the_agent_refuses(customization, platform_agent=platform_agent, on_worker=True):
            raise agent_settings.SettingsRefusal(
                f"agent {agent.name!r} does not take agent settings {', '.join(refused)}",
                code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED
                if all(path.startswith("environment.") for path in refused)
                else wire.SessionStartFailureCode.START_INPUT_INVALID,
            )
        customized_agent, customized_harness = agent_settings.customize(
            agent,
            harness,
            customization,
            on_behalf_of=on_behalf_of,
            control_plane_settings=CONTROL_PLANE_SESSION_SETTINGS,
            local_skills=local_skills,
        )
        try:
            # The same code under the same provider id, which the worker registered when it started.
            assembly = assemble_deployed_agent(
                customized_agent, customized_harness, name=name, register_capabilities=False
            )
            session_skills = skills if customization.skills is None else worker_skills.prepare(assembly.skills)
        except UnsupportedAgentFeatureError as error:
            if customization.skills is None or error.feature != "skills":
                raise
            raise agent_settings.SettingsRefusal("skills needs an agent whose sandbox holds files") from error
        except sandbox_skills.SkillProvisioningError as error:
            if customization.skills is None:
                raise
            # The folders and names are the agent's code, not the Session's values.
            raise agent_settings.SettingsRefusal(
                f"skills names skill folders that cannot be served together: {error}"
            ) from error
        return SessionAgent(assembly.harness_definition, customized_harness.sandbox, session_skills)

    return customize


def apply(
    params: wire.SessionWorkflowStartInput,
    definition: WorkflowHarnessDefinition,
    sandbox: contracts.Sandbox,
    skills: sandbox_skills.SandboxSkillFiles | None,
    customize: Customize | None,
) -> SessionAgent:
    """The definition, sandbox and skills with the settings that the Session tree's root changes.

    Only the completion's settings change nothing here: `read_start_input` applies them to the definition.
    A run that resumes a Session applies its settings again, and is refused like a first run if the agent's code
    no longer takes them: a Session never runs with fewer restrictions than its caller set.
    """

    customization = start_input.read_root_customization(params)
    if customization is None or not changed_settings(customization):
        return SessionAgent(definition, sandbox, skills)
    try:
        if customize is None:
            raise start_input.StartInputRefusal(
                "this worker takes no agent setting beyond model, reasoning_effort and additional_instructions",
                code=wire.SessionStartFailureCode.START_INPUT_INVALID,
            )
        return customize(customization)
    except ValueError as error:
        refusal = (
            start_input.StartInputRefusal(str(error), code=error.code)
            if isinstance(error, agent_settings.SettingsRefusal)
            else error
        )
        raise start_input.reject_start_input(params, refusal) from error


__all__ = ["Customize", "SessionAgent", "apply", "assemble_deployed_agent", "builder"]
