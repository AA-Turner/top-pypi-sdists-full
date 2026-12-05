"""Turn an authored Agent into its settings (``AgentSettings``), and settings back into authoring.

The settings hold the Agent's data, not its code: tools, Hooks, guardrails, subagents, an output type,
Sandbox Hooks, secrets, redaction, a ``completion=`` config and gateway connectors such as ``WebSearch()``
stay with the code that declares them. So ``to_authoring`` rebuilds an Agent without them: an Agent with
``completion=`` comes back on the default provider. A sandbox type that the settings have no kind for, such
as a custom one, leaves ``environment`` out. The settings name a local skill by its folder and never hold its
files, so ``to_authoring`` refuses one: only the agent's code has them. A skill that the settings cannot name
leaves ``skills`` out. An authored ``GitHubBinding`` is a ``git_provider`` entry, as
``experimental.agent_settings(ctx)`` reads it, and ``to_authoring`` makes it a ``GitHubBinding`` again. An
authored ``HeaderBinding`` is a ``header_binding`` entry that holds its secret's reference, never its value,
and ``to_authoring`` declares that secret again under a name of its own.

A ``MistralSandbox`` fills every value the author left out from the settings of the process that builds
it. The settings keep only what the author passed, so the worker that makes the sandbox applies its own.

``customize`` applies one Session's patch to an authored Agent and keeps its code, so a deployed worker
builds the Session's agent as it built the agent at startup.
"""

from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from types import MappingProxyType
from typing import Any, assert_never

from pydantic import TypeAdapter

from mistralai.vibe.harness.app_server.session import McpHttpSourceConfiguration
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring import types as authoring_types
from mistralai.vibe_agents.sdk.authoring.agent import AgentAuthoring, allow_reserved_agent_name, check_agent
from mistralai.vibe_agents.sdk.authoring.connector_selection import AllConnectors
from mistralai.vibe_agents.sdk.authoring.errors import SdkError
from mistralai.vibe_agents.sdk.authoring.sandbox_policy import (
    GitHubBinding,
    HeaderBinding,
    SandboxHeaderBinding,
    network_blocks,
)
from mistralai.vibe_agents.sdk.authoring.secrets import MistralSecret
from mistralai.vibe_agents.sdk.authoring.skills import AllRegistrySkills, RegistrySkill, all_registry_skills
from mistralai.vibe_agents.session_workflow.agent_settings import SKILLS_MAX_COUNT
from mistralai.workflows.plugins.mistralai.connectors import decorator as connector_decorator

from . import effective_settings
from .connectors import RunAs

logger = get_logger(__name__)


class SettingsRefusal(SdkError):
    """A patch that the agent cannot take. The reason is fixed text that never quotes the patch's values."""

    def __init__(
        self, message: str, *, code: wire.SessionStartFailureCode = wire.SessionStartFailureCode.START_INPUT_INVALID
    ) -> None:
        super().__init__(message)
        self.code = code


# The Agent's model and loop settings: the fields that the settings and the authoring share by name.
# `builtins` and `keyed_instructions` are converted separately, because the settings leave them out
# when they are the default.
_AGENT_FIELDS: set[str] = set(wire.AgentSettings.model_fields) & set(AgentAuthoring.model_fields) - {
    "builtins",
    "keyed_instructions",
}
_HEADER_BINDING = TypeAdapter[SandboxHeaderBinding](SandboxHeaderBinding)


def agent_settings(agent: AgentAuthoring, harness: contracts.Harness) -> wire.AgentSettings:
    """The Agent's settings: everything it holds that is data."""

    return wire.AgentSettings.model_validate(
        {
            **agent.model_dump(mode="json", include=_AGENT_FIELDS),
            # Left out when default, so the settings stay the same for every Agent that does not change them.
            "builtins": None if agent.builtins == authoring_types.Builtins() else agent.builtins,
            "keyed_instructions": agent.keyed_instructions or None,
            # Experimental keywords of Agent(...), which the authoring holds apart from its fields.
            "max_identical_tool_failures": agent._max_identical_tool_failures,
            "stream_idle_timeout_seconds": agent._stream_idle_timeout_seconds,
            "program_timeout_seconds": agent._program_timeout_seconds,
            "environment": _environment(harness.sandbox),
            "connectors": list(_connectors(harness)),
            "mcps": {
                name: wire.RemoteMCPSettings.model_validate(source, from_attributes=True)
                for name, source in harness.mcps.items()
            },
            "skills": _skills(harness),
        }
    )


def to_authoring(settings: wire.AgentSettings, *, agent_name: str) -> tuple[AgentAuthoring, contracts.Harness]:
    """The Agent and harness that the settings stand for, with no code."""

    refuse_unknown_kinds(settings)
    agent = AgentAuthoring.model_validate(
        {
            **settings.model_dump(include=_AGENT_FIELDS, exclude_none=True),
            "name": agent_name,
            "builtins": settings.builtins,
            "permission_policy": settings.permission_policy,
            "keyed_instructions": settings.keyed_instructions or {},
        }
    )
    agent._max_identical_tool_failures = settings.max_identical_tool_failures
    agent._stream_idle_timeout_seconds = settings.stream_idle_timeout_seconds
    agent._program_timeout_seconds = settings.program_timeout_seconds
    harness = contracts.Harness(
        sandbox=None if settings.environment is None else _sandbox(settings.environment),
        mcps=_harness_mcps(settings.mcps or {}),
        connectors=_harness_connectors(settings.connectors or ()),
        skills=_harness_skills(settings.skills or (), local_skills=None),
    )
    check_agent(agent, harness)
    return agent, harness


def _environment(sandbox: contracts.Sandbox) -> wire.SandboxSettings | None:
    if type(sandbox) is contracts.NoSandbox:
        return wire.NoSandboxSettings()
    if type(sandbox) is contracts.BashkitSandbox:
        return wire.BashkitSandboxSettings(
            instance_id=sandbox.instance_id,
            network=_network(sandbox.network),
            block_private_ips=sandbox.block_private_ips,
            access=sandbox.access,
        )
    if type(sandbox) is contracts.MistralSandbox:
        return wire.MistralSandboxSettings.model_validate(
            {
                **sandbox.authored_settings,
                "network": _network(sandbox.network),
                "egress": sandbox.egress,
                "header_bindings": [
                    *(
                        effective_settings.header_binding_entry(binding, sandbox.secret_origins).model_dump(mode="json")
                        for binding in sandbox.header_bindings
                    ),
                    *(access.model_dump(mode="json") for access in sandbox._session_git_access),
                ],
                "access": sandbox.access,
            }
        )
    return None


def _network(network: wire.Network) -> wire.Network | None:
    # The default, no network, is left out.
    return None if network == wire.Network.none() else network


def _connectors(harness: contracts.Harness) -> Iterator[dict[str, Any]]:
    for slot in harness.connectors:
        # A gateway connector, such as `WebSearch()`, is code, like a tool: the settings do not describe it.
        if getattr(slot, "gateway", False) is True:
            continue
        yield {
            "connector_name": slot.connector_name,
            "run_as": RunAs(slot.run_as).value,
            "auto_auth": slot.auto_auth,
            "credentials_name": slot.credentials_name,
            "allow_mcp_ui": slot.allow_mcp_ui,
        }
    if (discovery := harness.connector_discovery) is not None:
        yield {
            "kind": "all_connectors",
            **wire.AllConnectorsSettings.model_validate(discovery, from_attributes=True).model_dump(exclude={"kind"}),
        }


def _skills(harness: contracts.Harness) -> list[wire.SkillEntry] | None:
    """The skills as the settings name them: ``None`` when the agent has none, or one that the settings cannot name."""

    if harness.workspace_skills:
        return None
    entries: list[wire.SkillEntry] = []
    skills_folders: set[Path] = set()
    for skill in harness.skills:
        if isinstance(skill, RegistrySkill):
            entries.append(wire.RegistrySkillSettings.model_validate(skill, from_attributes=True))
            continue
        if (reference := contracts.local_skill_reference(skill)) is None:
            return None
        skills_folder, directory = reference
        skills_folders.add(skills_folder)
        entries.append(wire.LocalSkillBundleSettings(directory=directory))
    # Compared resolved: one folder reached through a symlink or a relative path is still one. Two `skills/` folders
    # would let one directory name a folder of either.
    if len({folder.resolve() for folder in skills_folders}) > 1:
        return None
    named = [
        wire.skill_key(entry)
        for entry in entries
        if isinstance(entry, wire.LocalSkillBundleSettings | wire.RegistrySkillSettings)
    ]
    if len(named) != len(set(named)):
        # A skill declared twice: the settings name each skill once.
        return None
    if harness.skill_discovery is not None:
        entries.append(wire.AllRegistrySkillsSettings())
    if len(entries) > SKILLS_MAX_COUNT:
        return None
    return entries or None


def skill_folders(harness: contracts.Harness) -> dict[str, contracts.LocalSkillBundle]:
    """The skill folders that the settings of ``harness``'s agent may name, by ``directory``: every folder with a
    ``SKILL.md`` in the ``skills/`` folder of its local skills, read now. A folder keeps the name the agent's code
    gives it, a symlink included, as ``LocalSkillBundle.from_directory`` names it.

    Empty when no local skill comes from a ``skills/`` folder. Raises ``ValueError`` when they come from more than
    one: a ``directory`` could name a folder of either.
    """

    skills_folders = sorted(
        {
            reference[0]
            for skill in harness.skills
            if isinstance(skill, contracts.LocalSkillBundle)
            and (reference := contracts.local_skill_reference(skill)) is not None
        }
    )
    if not skills_folders:
        return {}
    if len(skills_folders) > 1:
        raise ValueError(
            f"the agent's local skills come from {len(skills_folders)} skills/ folders "
            f"({', '.join(map(str, skills_folders))}): keep them in one, so a Session's skills name one folder"
        )
    folders: dict[str, contracts.LocalSkillBundle] = {}
    for folder in sorted(skills_folders[0].iterdir()):
        directory = f"{contracts.LOCAL_SKILLS_FOLDER}/{folder.name}"
        if contracts.SKILL_DIRECTORY.fullmatch(directory) is None:
            continue
        if not (folder / contracts.SKILL_ENTRY_FILE).is_file():
            continue
        folders[directory] = contracts.LocalSkillBundle.from_directory(folder)
    return folders


def _harness_skills(
    entries: Sequence[wire.SkillEntry], *, local_skills: Mapping[str, contracts.LocalSkillBundle] | None
) -> list[contracts.HarnessSkill | AllRegistrySkills]:
    """The skills that ``entries`` name. ``local_skills``: the agent's skill folders by ``directory``, or ``None``
    without the agent's code."""

    skills: list[contracts.HarnessSkill | AllRegistrySkills] = []
    for entry in entries:
        match entry:
            case wire.LocalSkillBundleSettings():
                if local_skills is None:
                    raise SettingsRefusal("a local_skill_bundle needs the agent's code, which holds the skill's files")
                if (bundle := local_skills.get(entry.directory)) is None:
                    # A directory matches SKILL_DIRECTORY, so it is safe to quote; the folders are the agent's code.
                    raise SettingsRefusal(
                        f"skills names {entry.directory!r}, which is not one of the agent's skill folders: "
                        f"{', '.join(sorted(local_skills)) or 'none'}"
                    )
                skills.append(bundle)
            case wire.RegistrySkillSettings():
                skills.append(RegistrySkill(id=entry.id, version=entry.version))
            case wire.AllRegistrySkillsSettings():
                skills.append(all_registry_skills())
            case wire.UnknownSkillSettings():
                # Backs up `refuse_unknown_kinds`, which `to_authoring` and `customize` run first.
                raise SettingsRefusal(f"skill kind {entry.kind!r} needs a newer Agents SDK")
            case unknown_entry:
                assert_never(unknown_entry)
    return skills


def _sandbox(environment: wire.SandboxSettings) -> contracts.Sandbox:
    if isinstance(environment, wire.BashkitSandboxSettings):
        return contracts.BashkitSandbox(
            instance_id=environment.instance_id,
            network=environment.network,
            block_private_ips=True if environment.block_private_ips is None else environment.block_private_ips,
            access=environment.access,
        )
    if isinstance(environment, wire.MistralSandboxSettings):
        values = environment.model_dump(exclude={"kind", "network", "egress", "header_bindings"}, exclude_none=True)
        network = wire.Network.none() if environment.network is None else environment.network
        authored: list[SandboxHeaderBinding] = []
        git_access: list[wire.SessionGitProviderIntegration] = []
        secret_names: dict[str, str] = {}
        for binding in environment.header_bindings:
            if isinstance(binding, wire.HeaderBindingSettings):
                authored.append(_header_binding(binding, secret_names))
            elif not isinstance(binding, wire.SessionGitProviderIntegration):
                authored.append(_HEADER_BINDING.validate_python(binding.model_dump()))
            elif (github := _github_binding(binding, network)) is not None:
                authored.append(github)
            else:
                git_access.append(binding)
        sandbox = contracts.MistralSandbox(
            **values, network=environment.network, egress=environment.egress, header_bindings=authored
        )
        # Git access has no authoring class yet: the sandbox carries it as a Session's Git access does.
        if git_access:
            sandbox = sandbox._for_session(sandbox.header_bindings, git_access)
        # Bound last: a copy for a Session starts without the origins of its secrets.
        return sandbox.bind_secret_origins({name: MistralSecret(ref=ref) for ref, name in secret_names.items()})
    if isinstance(environment, wire.NoSandboxSettings):
        return contracts.NoSandbox()
    # Backs up `refuse_unknown_kinds`, which `to_authoring` runs first.
    raise SettingsRefusal(f"environment has kind {environment.kind!r}, which this Agents SDK does not know")


def _header_binding(entry: wire.HeaderBindingSettings, secret_names: dict[str, str]) -> HeaderBinding:
    # The settings hold the secret's reference; the Agent names the secret, so each reference gets a name here.
    secret_name = secret_names.setdefault(entry.secret_ref, f"HEADER_BINDING_SECRET_{len(secret_names) + 1}")
    return HeaderBinding(
        host=entry.host,
        header=entry.header,
        secret_name=secret_name,
        path_prefix=entry.path_prefix,
        prefix=entry.prefix,
        suffix=entry.suffix,
    )


def _github_binding(entry: wire.SessionGitProviderIntegration, network: wire.Network) -> GitHubBinding | None:
    # The entry of an authored `GitHubBinding`, as `header_binding_entry` writes it. A Git access that it cannot
    # stand for, or whose network does not reach every host a `GitHubBinding` needs, stays a Git access.
    if (entry.provider, entry.connector_name, entry.host) != ("github", "github_app", "github.com"):
        return None
    if entry.resources != "all" and any(
        resource.resource_id is not None or resource.branch is not None for resource in entry.resources
    ):
        return None
    if network_blocks(network, GitHubBinding(repos="all", host=entry.host)) is not None:
        return None
    return GitHubBinding(
        repos="all" if entry.resources == "all" else tuple(resource.path for resource in entry.resources),
        host=entry.host,
        **({} if entry.ttl_seconds is None else {"ttl_seconds": entry.ttl_seconds}),
    )


def customize(
    agent: AgentAuthoring,
    harness: contracts.Harness,
    patch: wire.SessionAgentSettingsPatch,
    *,
    on_behalf_of: bool,
    control_plane_settings: frozenset[str] = frozenset(),
    local_skills: Mapping[str, contracts.LocalSkillBundle] = MappingProxyType({}),
) -> tuple[AgentAuthoring, contracts.Harness]:
    """The Agent and harness with the patch applied, their code kept.

    ``on_behalf_of`` says whether the worker runs the agent as the Session's user. ``control_plane_settings`` are
    the settings the control plane set, as ``changed_settings`` names them: a sandbox that does not have one leaves
    it out, as a sandbox class of its own keeps its size. ``local_skills``: the skill folders that a patch's
    ``skills`` may name, by ``directory`` (``skill_folders``). Raises ``SdkError`` for a patch the agent cannot take:
    another sandbox kind, a sandbox the agent's code makes, a network that blocks a Git host, or a credential of the
    Session's user for an agent that does not run as that user.
    """

    refuse_unknown_kinds(patch)
    # A Session's patch holds a subset of the settings: read it as a full patch that leaves the others out.
    patch = wire.AgentSettingsPatch.model_validate(
        patch.model_dump(mode="json", include=set(wire.AgentSettingsPatch.model_fields))
    )
    environment = patch.environment
    if isinstance(environment, wire.UnknownSandboxSettings):
        # Backs up `refuse_unknown_kinds`, which refused it already.
        raise SettingsRefusal(f"environment has kind {environment.kind!r}, which this Agents SDK does not know")

    customized_harness = harness._with_settings(
        sandbox=harness.sandbox
        if environment is None
        else _customized_sandbox(
            harness.sandbox,
            environment,
            control_plane_settings=frozenset(path.removeprefix("environment.") for path in control_plane_settings),
        ),
        connectors=_authored_connectors(harness)
        if patch.connectors is None
        # A gateway connector is code, like a tool: the settings do not describe it, so the Session keeps it.
        else [*_harness_connectors(patch.connectors), *(slot for slot in harness.connectors if _is_gateway(slot))],
        mcps=harness.mcps if patch.mcps is None else _harness_mcps(patch.mcps),
        skills=None if patch.skills is None else _harness_skills(patch.skills, local_skills=local_skills),
    )
    customized_agent = _customized_agent(agent, patch)
    if not on_behalf_of and (
        contracts.requires_on_behalf_of(customized_harness, customized_agent.subagents)
        or _git_access(customized_harness.sandbox)
    ):
        raise SettingsRefusal(
            "agent settings that act as the Session's user need an agent that runs on behalf of its user",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED
            if environment is not None and environment.header_bindings is not None
            else wire.SessionStartFailureCode.START_INPUT_INVALID,
        )
    return customized_agent, customized_harness


def _is_gateway(slot: contracts.HarnessConnector) -> bool:
    return getattr(slot, "gateway", False) is True


def _authored_connectors(harness: contracts.Harness) -> list[contracts.HarnessConnector]:
    return [*harness.connectors, *(() if harness.connector_discovery is None else (harness.connector_discovery,))]


def _customized_agent(agent: AgentAuthoring, patch: wire.AgentSettingsPatch) -> AgentAuthoring:
    update: dict[str, Any] = {name: getattr(patch, name) for name in patch.model_fields_set & _AGENT_FIELDS}
    if patch.permission_policy is not None:
        update["permission_policy"] = patch.permission_policy
    if patch.builtins is not None:
        update["builtins"] = authoring_types.Builtins.model_validate(
            {**agent.builtins.model_dump(), **patch.builtins.model_dump(exclude_none=True)}
        )
    if "model" in update and agent.completion is not None:
        # A `completion=` config names the model too: the Session's model replaces it there as well.
        update["completion"] = agent.completion.model_copy(update={"model": update["model"]})
    current = {name: getattr(agent, name) for name in AgentAuthoring.model_fields}
    if agent.completion is not None:
        # `completion=` replaces `provider`, which then holds only its default: `Agent(...)` refuses both.
        current.pop("provider")
    # The authoring's own checks run on the result, such as a permission policy that needs permission_mode "auto".
    # The agent keeps its name, which a platform agent such as `vibe.code` holds from the platform's own code.
    with allow_reserved_agent_name():
        AgentAuthoring.model_validate({**current, **update})
    return agent.model_copy(update=update)


_ENVIRONMENT_KINDS: dict[
    type[contracts.Sandbox], type[wire.NoSandboxSettings | wire.BashkitSandboxSettings | wire.MistralSandboxSettings]
] = {
    contracts.NoSandbox: wire.NoSandboxSettings,
    contracts.BashkitSandbox: wire.BashkitSandboxSettings,
    contracts.MistralSandbox: wire.MistralSandboxSettings,
}


# What a Session changes on a subclass of `MistralSandbox`, such as `BlokhusSandbox`, which makes its sandbox its
# own way.
_SUBCLASS_SANDBOX_SETTINGS = frozenset({"kind", "header_bindings"})


def _sandbox_settings(sandbox: contracts.Sandbox) -> frozenset[str]:
    """The settings a Session can change on ``sandbox``."""
    environment_type = _ENVIRONMENT_KINDS.get(type(sandbox))
    if environment_type is not None:
        return frozenset(environment_type.model_fields)
    return _SUBCLASS_SANDBOX_SETTINGS if isinstance(sandbox, contracts.MistralSandbox) else frozenset()


def _customized_sandbox(
    sandbox: contracts.Sandbox, patch: wire.SandboxSettingsPatch, *, control_plane_settings: frozenset[str]
) -> contracts.Sandbox:
    if lacking := (patch.model_fields_set & control_plane_settings) - _sandbox_settings(sandbox):
        # The control plane sets them for every Session of the agent, whatever its sandbox: never a refusal.
        logger.info("control_plane_settings_dropped", settings=sorted(lacking), sandbox=type(sandbox).__name__)
        patch = wire.SandboxSettingsPatch.model_validate(
            patch.model_dump(mode="json", exclude_unset=True, exclude=set(lacking))
        )
        if not patch.model_fields_set:
            return sandbox
    environment_type = _ENVIRONMENT_KINDS.get(type(sandbox))
    if environment_type is None and isinstance(sandbox, contracts.MistralSandbox):
        # A subclass, such as `BlokhusSandbox`, makes its sandbox its own way: a Session changes only its bindings.
        if foreign := sorted(patch.model_fields_set - _SUBCLASS_SANDBOX_SETTINGS):
            raise SettingsRefusal(
                f"agent.environment sets {', '.join(foreign)}, which only the code of a {type(sandbox).__name__} sets",
                code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
            )
        environment_type = wire.MistralSandboxSettings
    if environment_type is None:
        raise SettingsRefusal(
            f"agent.environment cannot change a {type(sandbox).__name__}: the agent's code makes its sandbox",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
        )
    kind = environment_type.model_fields["kind"].default
    if patch.kind is not None and patch.kind != kind:
        raise SettingsRefusal(
            f"agent.environment cannot change the agent's {kind!r} sandbox into a {patch.kind!r} one",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
        )
    changed = patch.model_fields_set - {"kind"}
    if foreign := sorted(changed - set(environment_type.model_fields)):
        raise SettingsRefusal(
            f"agent.environment sets {', '.join(foreign)}, which a {kind!r} sandbox does not have",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
        )
    try:
        return _rebuilt_sandbox(sandbox, patch, changed)
    except SettingsRefusal:
        raise
    except ValueError as error:
        # The sandbox's own checks, such as a binding that its network blocks: their text can quote a value.
        raise SettingsRefusal(
            "agent.environment holds a setting that the agent's sandbox refuses",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
        ) from error


def _rebuilt_sandbox(
    sandbox: contracts.Sandbox, patch: wire.SandboxSettingsPatch, changed: set[str]
) -> contracts.Sandbox:
    if isinstance(sandbox, contracts.BashkitSandbox):
        return contracts.BashkitSandbox(
            instance_id=sandbox.instance_id,
            network=sandbox.network if patch.network is None else patch.network,
            block_private_ips=sandbox.block_private_ips if patch.block_private_ips is None else patch.block_private_ips,
            hooks=sandbox.hooks,
            access=patch.access if "access" in changed else sandbox.access,
        )
    if not isinstance(sandbox, contracts.MistralSandbox):
        return sandbox
    values = patch.model_dump(include=changed - {"network", "egress", "header_bindings"})
    bindings: Sequence[wire.SessionHeaderBindingSettings] | None = patch.header_bindings
    if bindings is not None and any(isinstance(binding, HeaderBinding) for binding in sandbox.header_bindings):
        raise SettingsRefusal(
            "agent.environment cannot set header_bindings for an agent whose code declares agents.HeaderBinding",
            code=wire.SessionStartFailureCode.ENVIRONMENT_UNSUPPORTED,
        )
    network = sandbox.network if patch.network is None else patch.network
    if bindings is not None and any(network_blocks(network, binding) for binding in _authoring_bindings(bindings)):
        raise SettingsRefusal(
            "agent.environment names a binding that the agent's sandbox network blocks",
            code=wire.SessionStartFailureCode.ENVIRONMENT_HOST_BLOCKED,
        )
    if type(sandbox) is not contracts.MistralSandbox:
        # A subclass keeps its own object, with the Session's bindings in place of the authored ones.
        return sandbox if bindings is None else _with_bindings(sandbox, bindings)
    # The entrypoint and CMD describe the image the code picks: another image runs its own.
    keeps_image = patch.image is None or patch.image == sandbox.image
    customized = contracts.MistralSandbox(
        **{**sandbox.authored_settings, **values},
        network=network,
        egress=(sandbox.egress if patch.egress is None else patch.egress),
        header_bindings=sandbox.header_bindings if bindings is None else _authoring_bindings(bindings),
        entrypoint=sandbox._entrypoint if keeps_image else None,
        cmd=sandbox._cmd if keeps_image else None,
        hooks=sandbox.hooks,
        limit_runtime_memory=sandbox._limit_runtime_memory,
    )
    git_access = sandbox._session_git_access if bindings is None else _git_bindings(bindings)
    if any(not customized.network.reaches(access.host) for access in git_access):
        raise SettingsRefusal(
            "agent.environment names a Git host that the agent's sandbox network blocks",
            code=wire.SessionStartFailureCode.ENVIRONMENT_HOST_BLOCKED,
        )
    return customized._for_session(customized.header_bindings, git_access) if git_access else customized


def _with_bindings(
    sandbox: contracts.MistralSandbox, bindings: Sequence[wire.SessionHeaderBindingSettings]
) -> contracts.MistralSandbox:
    git_access = _git_bindings(bindings)
    if any(not sandbox.network.reaches(access.host) for access in git_access):
        raise SettingsRefusal(
            "agent.environment names a Git host that the agent's sandbox network blocks",
            code=wire.SessionStartFailureCode.ENVIRONMENT_HOST_BLOCKED,
        )
    return sandbox._for_session(_authoring_bindings(bindings), git_access)


def _git_access(sandbox: contracts.Sandbox) -> bool:
    return isinstance(sandbox, contracts.MistralSandbox) and bool(sandbox._session_git_access)


def _git_bindings(bindings: Sequence[wire.SessionHeaderBindingSettings]) -> list[wire.SessionGitProviderIntegration]:
    return [binding for binding in bindings if isinstance(binding, wire.SessionGitProviderIntegration)]


def _authoring_bindings(bindings: Sequence[wire.SessionHeaderBindingSettings]) -> list[SandboxHeaderBinding]:
    # Git access has no authoring class yet: the sandbox carries it apart, as a Session's Git access.
    return [
        _HEADER_BINDING.validate_python(binding.model_dump())
        for binding in bindings
        if not isinstance(binding, wire.SessionGitProviderIntegration)
    ]


def _harness_connectors(connectors: Sequence[wire.ConnectorEntry]) -> list[contracts.HarnessConnector]:
    harness_connectors: list[contracts.HarnessConnector] = []
    for entry in connectors:
        match entry:
            case wire.ConnectorSettings():
                harness_connectors.append(
                    connector_decorator.connector(
                        entry.connector_name,
                        # Left implicit at its default, as the author leaves it, so the Agent compiles to the same
                        # definition.
                        run_as=None if entry.run_as == "auto" else RunAs(entry.run_as),
                        auto_auth=entry.auto_auth,
                        credentials_name=entry.credentials_name,
                        allow_mcp_ui=entry.allow_mcp_ui,
                    )
                )
            case wire.AllConnectorsSettings():
                harness_connectors.append(AllConnectors(**entry.model_dump(exclude={"kind"})))
            case wire.UnknownConnectorSettings():
                # Backs up `refuse_unknown_kinds`, which `to_authoring` and `customize` run first.
                raise SettingsRefusal(f"a connector has kind {entry.kind!r}, which this Agents SDK does not know")
            case unknown_entry:
                assert_never(unknown_entry)
    return harness_connectors


def refuse_unknown_kinds(
    settings: wire.AgentSettings | wire.AgentSettingsPatch | wire.SessionAgentSettingsPatch,
) -> None:
    """Refuse settings that hold an entry of a kind this release does not know.

    The settings read such an entry so that a reader can keep it; running them without it would run another agent.
    """
    if unknown := wire.unknown_kinds(settings):
        raise SettingsRefusal(
            f"the settings hold entries of kinds that this Agents SDK does not know: {', '.join(unknown)}. "
            "Check their spelling, or upgrade mistralai-agents."
        )


def _harness_mcps(mcps: dict[str, wire.RemoteMCPSettings]) -> dict[str, McpHttpSourceConfiguration]:
    return {
        name: McpHttpSourceConfiguration.model_validate(server.model_dump(), by_name=True)
        for name, server in mcps.items()
    }


__all__ = ["SettingsRefusal", "agent_settings", "customize", "refuse_unknown_kinds", "skill_folders", "to_authoring"]
