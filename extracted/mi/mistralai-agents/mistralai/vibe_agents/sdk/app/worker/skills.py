"""Serve a Workflow Session's skills as files that its sandbox writes.

The worker keeps the declared skills in process memory when it compiles the Harness. A Session's
sandbox write then carries only references, and the sandbox driver resolves them inside its own
activity, so skill bytes stay out of Workflow history and Continue-As-New state.
"""

from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import cast
from uuid import UUID

from pydantic import JsonValue

import mistralai.workflows as workflows
from mistralai.client import Mistral
from mistralai.vibe.harness.app_server.session import AgentConfig, MaterializedSkillDefinition
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.capabilities.skills import SkillHost
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import WorkflowHarnessDefinition
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.sandbox import SandboxResource
from mistralai.vibe.harness.runtime.session.commands import (
    ContextMessage,
    SendMessageCommand,
    StartTurnCommand,
    SteerTurnCommand,
)
from mistralai.vibe.harness.runtime.session.intake import PendingSessionCommand, pending_command_bytes
from mistralai.vibe.harness.runtime.session.state import RuntimeSessionState
from mistralai.vibe_agents.sdk.app.worker import runtime_metrics
from mistralai.vibe_agents.sdk.app.worker.model_clients import workflow_client
from mistralai.vibe_agents.sdk.assembly import assemble, registry_skills, sandbox_skills
from mistralai.vibe_agents.sdk.assembly.connectors import RunAs
from mistralai.vibe_agents.session_workflow.skills import skill_id_from_link, skill_resource_uri
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.exceptions import WorkflowError

logger = get_logger(__name__)


@asynccontextmanager
async def _workflow_registry_client() -> AsyncIterator[Mistral]:
    # The worker reads skills as itself, so an agent serves the same skills to every caller.
    async with workflow_client(RunAs.DEPLOYMENT) as client:
        yield client


@asynccontextmanager
async def _workflow_discovery_client() -> AsyncIterator[Mistral]:
    context = retrieve_context()
    if context is None or not context.on_behalf_of:
        raise WorkflowError("Registry skill discovery requires an on-behalf-of Workflow context", non_retryable=True)
    async with workflow_client(RunAs.AUTO) as client:
        yield client


_SKILL_METRICS = runtime_metrics.WorkerSkillMetrics()

# One resolver for the process: its name keeps it, so every compiled Harness registers this object.
_SKILL_FILE_RESOLVER = sandbox_skills.SkillFileResolver(
    sandbox_skills.WORKFLOW_SKILL_FILE_RESOLVER,
    _workflow_registry_client,
    discovery_client=_workflow_discovery_client,
    metrics=_SKILL_METRICS,
)


def skill_file_resolver() -> sandbox_skills.SkillFileResolver:
    """The worker's skill file resolver: declared skills as the deployment, discovered and linked ones as the user."""

    return _SKILL_FILE_RESOLVER


RESOLVE_SKILL_CATALOG_TIMEOUT = timedelta(minutes=2)


@workflows.activity(
    name="agents_sdk_resolve_skill_catalog",
    retry_policy_max_attempts=3,
    start_to_close_timeout=RESOLVE_SKILL_CATALOG_TIMEOUT,
)
async def resolve_skill_catalog(refs: list[JsonValue]) -> JsonValue:
    """Read the catalog a write of ``refs`` reports, without a sandbox: only metadata enters history."""
    return await _SKILL_FILE_RESOLVER.catalog(refs)


async def resolve_root_catalog(root: sandbox_skills.RootSkills, files_root: str) -> None:
    """Fix a root's skill catalog before its first sandbox, so the Session can open without one."""

    await root.resolve_catalog(resolve_skill_catalog, files_root)


class UserLinkedSkills:
    """The Registry skills the user linked in this Session: the only ones its ``materialize_resource`` copies.

    Read from the live ``linked_skill.<id>`` instructions, which a continued run keeps, and from the user messages
    of this run, including a revived run's restored history. Only the Session's client, its Hooks and these links
    write those instructions, so content the model reads cannot add to them. A child links nothing.
    """

    def __init__(self, messages: Iterable[core_protocol.Message] = (), *, child: bool = False) -> None:
        self.child = child
        self._ids: dict[UUID, None] = {}
        self._instruction_keys: Callable[[], Iterable[str]] = tuple
        for message in messages:
            if isinstance(message, core_protocol.UserMessage) and not message.context:
                self._record(message.content)

    def bind(self, instruction_keys: Callable[[], Iterable[str]]) -> None:
        """Read the live instruction keys through ``instruction_keys`` once the Runtime is open."""

        self._instruction_keys = instruction_keys

    def record(self, command: StartTurnCommand | SteerTurnCommand | SendMessageCommand) -> None:
        self._record(command.content)

    def _record(self, content: Iterable[core_protocol.ContentBlock] | None) -> None:
        for _link, skill_id in _linked_skills_in(content):
            self._ids.setdefault(skill_id)

    def __contains__(self, skill_id: object) -> bool:
        if self.child or not isinstance(skill_id, UUID):
            return False
        return skill_id in self._ids or f"{LINKED_SKILL_INSTRUCTIONS_PREFIX}{skill_id}" in set(self._instruction_keys())


class SkillLinks:
    """Add a model-only note to a user message that links Registry skills, before Harness admits it, and
    give each skill the agent can load instructions to keep after the message.

    The note points at each linked skill: a catalogue skill is named, to load with ``skill``; any other
    is to be copied with ``materialize_resource`` when this agent can, and said to be out of reach
    otherwise. Compaction drops the note with its message, so each loadable skill is also held as
    instructions keyed ``linked_skill.<id>`` (``kept``), which compaction keeps. Nothing is read, so a
    message that links skills is admitted as fast as any other, and the catalogue never changes.
    """

    def __init__(
        self,
        *,
        agent_config: AgentConfig,
        pending_bytes: int,
        loads_linked_skills: bool,
        user_linked: UserLinkedSkills,
    ) -> None:
        self._names = _catalogue_names(agent_config.skills)
        self._pending_bytes = pending_bytes
        self._loads_linked_skills = loads_linked_skills
        self.user_linked = user_linked

    def note[CommandT: StartTurnCommand | SteerTurnCommand | SendMessageCommand](
        self, command_id: str, command: CommandT
    ) -> CommandT:
        """Note each distinct Registry skill the message links, under the first URI that links it, and record it as
        linked by the user."""

        self.user_linked.record(command)
        notes = [self._note(link, skill_id) for link, skill_id in _linked_skills(command)]
        return self._noted(command_id, command, notes)

    def kept(self, command: StartTurnCommand | SteerTurnCommand | SendMessageCommand) -> list[tuple[str, str]]:
        """The instructions, as ``(key, content)``, that keep each skill the message links and the agent can load."""

        kept: list[tuple[str, str]] = []
        for link, skill_id in _linked_skills(command):
            uri = skill_resource_uri(skill_id)
            if skill_id in self._names:
                text = _KEPT_NAMED.format(uri=uri, name=self._names[skill_id])
            elif self._loads_linked_skills:
                name = _link_name(link)
                text = _KEPT_LINKED.format(uri=uri, name=name) if name else _KEPT_LINKED_UNNAMED.format(uri=uri)
            else:
                # Out of this agent's reach: there is nothing to follow.
                continue
            kept.append((f"{LINKED_SKILL_INSTRUCTIONS_PREFIX}{skill_id}", text))
        return kept

    def _note(self, link: core_protocol.ResourceLinkContentBlock, skill_id: UUID) -> str:
        if skill_id in self._names:
            return _NAMED.format(uri=link.uri, name=self._names[skill_id])
        if not self._loads_linked_skills:
            return _NOT_LOADABLE.format(uri=link.uri)
        name = _link_name(link)
        return _LINKED.format(uri=link.uri, name=name) if name else _LINKED_UNNAMED.format(uri=link.uri)

    def _noted[CommandT: StartTurnCommand | SteerTurnCommand | SendMessageCommand](
        self, command_id: str, command: CommandT, notes: list[str]
    ) -> CommandT:
        if not notes:
            return command
        context = ContextMessage(content=[core_protocol.TextContentBlock(text="\n".join(notes))])
        noted = cast(CommandT, command.model_copy(update={"context_messages": [*command.context_messages, context]}))
        # The intake byte limit counts the note; it must never refuse a message that fits without it.
        if _pending_bytes(command_id, noted) > self._pending_bytes >= _pending_bytes(command_id, command):
            # Called from Workflow code: the replay-safe logger drops the line while a replay runs it again.
            logger.warning("agents_sdk linked skill note dropped", reason="pending_bytes")
            return command
        return noted


def _pending_bytes(command_id: str, command: StartTurnCommand | SteerTurnCommand | SendMessageCommand) -> int:
    return pending_command_bytes(PendingSessionCommand(command_id=command_id, command=command))


_NAMED = "The user linked the skill `{name}` as {uri}. Before you start the task, load it with `skill` and follow it."
_MATERIALIZE = (
    "Before you start the task, call materialize_resource with this URI, then read the SKILL.md at the path it "
    "returns and follow it."
)
_LINKED = "The user linked the skill `{name}` as {uri}. " + _MATERIALIZE
_LINKED_UNNAMED = "The user linked a skill as {uri}. " + _MATERIALIZE
_NOT_LOADABLE = "The skill linked as {uri} is not one of this agent's skills, and this agent cannot load other skills."

LINKED_SKILL_INSTRUCTIONS_PREFIX = "linked_skill."
_FOLLOW = "Follow it whenever a task it covers comes up. If its SKILL.md is no longer in your context, "
_KEPT_NAMED = (
    "Earlier in this session the user linked the skill `{name}` as {uri}. " + _FOLLOW + "load it again with `skill`."
)
_KEPT_LINKED = (
    "Earlier in this session the user linked the skill `{name}` as {uri}. "
    + _FOLLOW
    + "call materialize_resource with this URI again and read the SKILL.md it returns."
)
_KEPT_LINKED_UNNAMED = (
    "Earlier in this session the user linked a skill as {uri}. "
    + _FOLLOW
    + "call materialize_resource with this URI again and read the SKILL.md it returns."
)

_MAX_LINK_NAME_LENGTH = 128
# The name a product message's link gets when it has none (``active_turn.command_content``).
_UNNAMED_LINK = "resource"


def _link_name(link: core_protocol.ResourceLinkContentBlock) -> str | None:
    """The link's name, safe to quote in a note; ``None`` when it names nothing more than the URI does."""

    if link.name in (link.uri, _UNNAMED_LINK):
        return None
    name = " ".join(link.name.replace("`", "").split())[:_MAX_LINK_NAME_LENGTH].strip()
    return name or None


def _linked_skills(
    command: StartTurnCommand | SteerTurnCommand | SendMessageCommand,
) -> list[tuple[core_protocol.ResourceLinkContentBlock, UUID]]:
    """Each distinct Registry skill the message links, with the first link to it, in link order."""

    return _linked_skills_in(command.content)


def _linked_skills_in(
    content: Iterable[core_protocol.ContentBlock] | None,
) -> list[tuple[core_protocol.ResourceLinkContentBlock, UUID]]:
    linked: dict[UUID, core_protocol.ResourceLinkContentBlock] = {}
    for link, mime_types in _skill_links(content):
        try:
            skill_id = _linked_skill_id(link.uri, mime_types)
        except ValueError:
            # A malformed skill link, or one with another MIME type: the controller refuses those, and
            # ``materialize_resource`` tells the model the form a skill link has.
            continue
        if skill_id is not None:
            linked.setdefault(skill_id, link)
    return [(link, skill_id) for skill_id, link in linked.items()]


def _linked_skill_id(uri: str, mime_types: list[str | None]) -> UUID | None:
    # Every link to the URI must pass, so their order in the message cannot change the outcome.
    (skill_id, *_) = [skill_id_from_link(uri, mime_type) for mime_type in mime_types]
    return skill_id


def _skill_links(
    content: Iterable[core_protocol.ContentBlock] | None,
) -> list[tuple[core_protocol.ResourceLinkContentBlock, list[str | None]]]:
    """The first link to each URI the message links, in link order, with the MIME types of every link to it."""

    # A send of context only has no content, and links nothing. A URI linked twice counts once.
    links: dict[str, tuple[core_protocol.ResourceLinkContentBlock, list[str | None]]] = {}
    for block in content or ():
        if isinstance(block, core_protocol.ResourceLinkContentBlock):
            links.setdefault(block.uri, (block, []))[1].append(block.mime_type)
    return list(links.values())


def _catalogue_names(catalog: Iterable[MaterializedSkillDefinition]) -> dict[UUID, str]:
    return {skill_id: skill.name for skill in catalog if (skill_id := _registry_skill_id(skill)) is not None}


def _registry_skill_id(skill: MaterializedSkillDefinition) -> UUID | None:
    try:
        binding = registry_skills.registry_skill_binding(skill)
    except ValueError:
        return None
    return binding[0].id if binding is not None else None


def prepare(delivery: assemble.SandboxFileSkills | None) -> sandbox_skills.SandboxSkillFiles | None:
    """Get this worker ready to write a compiled Harness's skills into each Session's sandbox.

    It keeps the local skill bytes in this process and registers the worker's resolver. It runs when the
    worker compiles the Harness, and again in Workflow code for each Session whose ``skills`` replace the
    agent's: then every skill is one the worker already read, so it reads no file.
    """

    if delivery is None:
        return None
    return sandbox_skills.SandboxSkillFiles.prepare(
        delivery.skills,
        resolver=_SKILL_FILE_RESOLVER,
        subagent_skills=delivery.subagents,
        workspace=delivery.workspace,
        discovery=delivery.discovery is not None,
    )


def root_skills(
    files: sandbox_skills.SandboxSkillFiles | None, restored: RuntimeSessionState | None
) -> sandbox_skills.RootSkills | None:
    """The provisioning step that writes a root Session's skills into each of its sandboxes."""

    if files is None:
        return None
    if restored is None:
        return sandbox_skills.RootSkills(files)
    return sandbox_skills.RootSkills(
        files,
        catalog=[
            MaterializedSkillDefinition(name=skill.name, description=skill.description, path=skill.path)
            for skill in restored.base_config.capabilities.skills
        ],
    )


async def serve_skills(
    definition: WorkflowHarnessDefinition,
    sandbox: SandboxResource,
    files: sandbox_skills.SandboxSkillFiles | None,
    restored: RuntimeSessionState | None,
    *,
    child: bool = False,
    session_id: str = "",
    root: sandbox_skills.RootSkills | None = None,
) -> tuple[WorkflowHarnessDefinition, SkillHost | None]:
    """Hand the Harness the catalog of the skills its sandbox holds, and the host that reads them.

    The root writes its skills under ``/skills`` in each sandbox it provisions, through ``root``,
    its ``skills`` provisioning step, so the sandbox must be provisioned first. A child writes only
    the skills it declares, once, when it first opens, in a folder of its own. A child that inherits
    already has its parent's catalog and shares the downloaded files. Discovered Registry bundles
    are installed on first skill-tool use.

    A continued run reuses downloaded files and loads unread skills from the saved catalog. The
    Harness requires the new configuration to match that catalog.
    """

    if files is None:
        return definition, None
    if restored is not None:
        catalog = [
            MaterializedSkillDefinition(name=skill.name, description=skill.description, path=skill.path)
            for skill in restored.base_config.capabilities.skills
        ]
    elif not child:
        if root is None:
            raise ValueError("A root Session serves its skills through its sandbox's skills provisioning step")
        catalog = root.catalog
    elif definition.agent_config.skill_sources:
        catalog = await files.write_declared(sandbox, definition.agent_config.skill_sources, session_id=session_id)
    else:
        catalog = []
    if restored is not None or not child or definition.agent_config.skill_sources or not definition.agent_config.skills:
        agent_config = sandbox_skills.with_skill_catalog(definition.agent_config, catalog)
        definition = definition.model_copy(update={"agent_config": agent_config})
    return definition, sandbox_skills.SandboxSkillHost(
        sandbox,
        resolver=files.resolver,
        catalog=definition.agent_config.skills,
        writer=sandbox,
        metrics=_SKILL_METRICS,
    )


__all__ = [
    "SkillLinks",
    "UserLinkedSkills",
    "prepare",
    "resolve_root_catalog",
    "resolve_skill_catalog",
    "root_skills",
    "serve_skills",
    "skill_file_resolver",
]
