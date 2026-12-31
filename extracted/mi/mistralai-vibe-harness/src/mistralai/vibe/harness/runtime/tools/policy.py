"""Host resolution of AgentHarnessState built-ins against what one Host supports.

`resolve_builtin_tool_policy()` resolves sandbox access, background
processes and the session tools from AgentHarnessState and the Host's installed
handlers. A level the Host
cannot honor fails before the Session opens. `apply_builtin_tool_policy()`
removes the handler of every built-in the Session does not expose. The Core
settings built from the same policy remove those tools from model context.
Hosts pass their background process handler only when
`BuiltinToolPolicy.allows_background_processes()` is true.
"""

from collections.abc import Mapping

from ...app_server.session.models.configuration import (
    SANDBOX_ACCESS_RANK,
    AgentHarnessState,
    SandboxAccess,
)
from ...core import protocol as core_protocol
from ..model import RuntimeModel
from .handler import BuiltinToolHandler
from .processes import BUILTIN_PROCESS_TOOLS, BackgroundProcessToolHandler

BUILTIN_FILESYSTEM_TOOLS: tuple[core_protocol.RuntimeBuiltinToolName, ...] = (
    "file_system.read_file",
    "file_system.write_file",
    "file_system.bash",
    "file_system.edit",
)

_FILE_TOOLS: tuple[core_protocol.RuntimeBuiltinToolName, ...] = (
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
)

_SESSION_TOOLS: tuple[core_protocol.RuntimeBuiltinToolName, ...] = (
    "sessions.list",
    "sessions.read",
)


class BuiltinToolPolicy(RuntimeModel):
    """The resolved built-ins one Session exposes on one Host."""

    sandbox_access: SandboxAccess
    background_processes: bool
    # Experimental: the end of a command that outlives the Turn starts a Turn in the idle agent.
    wake_idle_on_commands: bool = False
    # Experimental: `tools.sessions.list` and `tools.sessions.read`, offered when the Host runs
    # both and the Session has programmatic tool calling.
    sessions: bool = False

    def allows(self, name: core_protocol.RuntimeBuiltinToolName) -> bool:
        if name in _FILE_TOOLS:
            return self.sandbox_access != "none"
        if name == "file_system.bash":
            return self.sandbox_access == "full"
        if name in BUILTIN_PROCESS_TOOLS:
            return self.background_processes
        if name in _SESSION_TOOLS:
            return self.sessions
        return True

    def allows_background_processes(self) -> bool:
        return self.background_processes


def supported_sandbox_access(
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
    command_environment: core_protocol.CommandEnvironment,
) -> SandboxAccess:
    """Return the widest sandbox access the Host handlers can serve."""

    if not all(name in runtime_builtin_tools for name in _FILE_TOOLS):
        return "none"
    if "file_system.bash" not in runtime_builtin_tools or isinstance(
        command_environment, core_protocol.DisabledCommandEnvironment
    ):
        return "files"
    return "full"


def resolve_builtin_tool_policy(
    agent_config: AgentHarnessState,
    *,
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
    command_environment: core_protocol.CommandEnvironment,
    background_process_handler: BackgroundProcessToolHandler | None,
) -> BuiltinToolPolicy:
    """Resolve omitted levels to the Host support and reject a level the Host cannot honor."""

    supported = supported_sandbox_access(runtime_builtin_tools, command_environment)
    requested = agent_config.sandbox_access
    if requested is None:
        access = supported
    elif SANDBOX_ACCESS_RANK[requested] > SANDBOX_ACCESS_RANK[supported]:
        raise ValueError(
            f"sandbox_access {requested!r} exceeds what the Host sandbox supports ({supported!r})"
        )
    else:
        access = requested
    builtins = agent_config.builtins
    processes_available = (
        background_process_handler is not None
        and access == "full"
        and builtins.programmatic_enabled
    )
    if builtins.background_processes and not processes_available:
        raise ValueError(
            "builtins.background_processes requires a Host process handler and "
            "sandbox_access 'full'"
        )
    processes = (
        processes_available
        if builtins.background_processes is None
        else builtins.background_processes
    )
    return BuiltinToolPolicy(
        sandbox_access=access,
        background_processes=processes,
        wake_idle_on_commands=builtins.wake_idle_on_commands,
        sessions=builtins.programmatic_enabled
        and all(name in runtime_builtin_tools for name in _SESSION_TOOLS),
    )


def validate_large_output_configuration(
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
    large_output: core_protocol.LargeOutputPolicy,
) -> None:
    """Reject a stored large-output policy the model could not read back."""

    if isinstance(large_output, core_protocol.FilesystemLargeOutputPolicy) and not all(
        name in runtime_builtin_tools for name in _FILE_TOOLS
    ):
        raise ValueError("the filesystem large-output policy requires the file tool handlers")


def apply_builtin_tool_policy(
    installed_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
    policy: BuiltinToolPolicy,
) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
    """Remove the handler of every built-in the Session does not expose."""

    return {name: handler for name, handler in installed_tools.items() if policy.allows(name)}


def builtin_command_environment(
    command_environment: core_protocol.CommandEnvironment,
    policy: BuiltinToolPolicy,
) -> core_protocol.CommandEnvironment:
    """Return the Host command environment, disabled below `full` access."""

    if policy.sandbox_access == "full":
        return command_environment
    return core_protocol.DisabledCommandEnvironment()


__all__ = [
    "BUILTIN_FILESYSTEM_TOOLS",
    "BuiltinToolPolicy",
    "apply_builtin_tool_policy",
    "builtin_command_environment",
    "resolve_builtin_tool_policy",
    "supported_sandbox_access",
    "validate_large_output_configuration",
]
