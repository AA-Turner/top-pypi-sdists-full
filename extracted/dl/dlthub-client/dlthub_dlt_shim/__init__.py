"""The shim between dlt and the dltHub clients.

It is the one package that imports dlt. Every client that talks to dlt depends on the
shim, never on dlt. The shim declares no dlt dependency either: dlt is the user's
install, and its `hub` extra brings the clients.

The shim bridges dlt releases. dlt 1.33 declares profiles and environments. dlt
1.28.2-1.32 has profiles but does not declare them, and has no environments. On dlt
before 1.33, the environment functions behave as if the workspace declares no
environment. dlt loads the plugins at every start, so the modules split by import
cost:

- this module is cheap
- `workspace` holds the run context, the CLI and the settings
- `deployment` holds the deployment manifests and the packages
- `mcp` and `mcp_context` hold the MCP features and the tool arguments
"""

# Python internals
import importlib.util
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Optional, Tuple, cast

# Other libraries
from dlt.common.configuration import plugins
from dlt.common.configuration.plugins import (
    SupportsCliCommand,
    TCliCommandCompose,
    only_host,
)
from dlt.common.exceptions import DltException
from dlt.common.runtime.run_context import active as run_context_active
from dlt.common.typing import Annotated, NotRequired, TypedDict

HAS_ENVIRONMENTS = importlib.util.find_spec("dlt._workspace.environment") is not None
"""Whether dlt declares profiles and environments (dlt 1.33 and later)."""

if HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace import environment as _environment

    if not hasattr(_environment, "use_environment"):
        raise ImportError(
            "dlthub-client does not work with this pre-release of dlt 1.33. It works"
            " with dlt 1.28.2-1.32 and with dlt 1.33.0a3 or later. Upgrade dlt, or"
            " install dlt 1.32."
        )

if HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace.typing import TEnvironmentDefinition
else:
    TEnvironmentDefinition = Dict[str, Any]

if TYPE_CHECKING and HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace.cli.dlthub.typing import TProfileOptions
else:
    # a plain dict: the declaration of a command, which dlt before 1.33 ignores
    TProfileOptions = Dict[str, Any]


def _get_connection_runtime(ctx: Any) -> Any:
    """Return the runtime config where dlt reads and writes the connection.

    On dlt 1.33 and later, it is the config of the environment of the profile of
    `ctx`, else of the default environment. The default write profile of that
    environment resolves it. Otherwise, for example on dlt before 1.33 or outside a
    workspace, it is the runtime config of the run context.
    """
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace._workspace_context import WorkspaceRunContext

        if isinstance(ctx, WorkspaceRunContext):
            environment = ctx.environment or ctx.default_environment
            if environment is not None:
                return ctx.get_environment_config(environment).runtime
    return ctx.runtime_config


def get_remote_workspace_id(ctx: Optional[Any] = None) -> Optional[str]:
    """Return the remote workspace ID of the active profile, or of the profile of `ctx`.

    dlt reads it from the connection of the environment of that profile, else of the
    default environment. The client connects and disconnects in this same
    environment.
    """
    runtime = _get_connection_runtime(ctx or run_context_active())
    return getattr(runtime, "workspace_id", None)


def get_remote_organization_id(ctx: Optional[Any] = None) -> Optional[str]:
    """Return the ID of the connected organization.

    The connection of the environment of the active profile, or of the profile of
    `ctx`, stores it. dlt checks this organization when it connects the local
    workspace in that environment.
    """
    runtime = _get_connection_runtime(ctx or run_context_active())
    return getattr(runtime, "organization_id", None)


def get_current_environment() -> Optional[TEnvironmentDefinition]:
    """Return the environment of the active profile, else the default environment.

    The result is `None` on dlt before 1.33.
    """
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.environment import select_environment

        return select_environment()
    return None


def get_other_environment_workspaces() -> Dict[
    str, Tuple[Optional[str], Optional[str]]
]:
    """Return the remote workspace of every declared environment except the current one.

    Each value is `(workspace_id, name)`. `workspace_id` is `None` when the local
    workspace is not connected in that environment, or when the ID resolves to the
    workspace of the current environment. `name` is the name that dlt gives the
    workspace. The result is empty on dlt before 1.33 and outside a workspace.
    """
    if not HAS_ENVIRONMENTS:
        return {}
    # Other libraries
    from dlt._workspace._workspace_context import WorkspaceRunContext

    ctx = run_context_active()
    if not isinstance(ctx, WorkspaceRunContext):
        return {}
    current = ctx.environment or ctx.default_environment
    own_id = get_remote_workspace_id(ctx)
    workspaces: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    for environment in ctx.environment_definitions:
        if environment == current:
            continue
        config = ctx.get_environment_config(environment)
        workspace_id = config.runtime.workspace_id
        # RUNTIME__WORKSPACE_ID names the workspace of the process in every environment
        workspaces[environment] = (
            None if workspace_id == own_id else workspace_id,
            config.settings.name,
        )
    return workspaces


def get_profiles_for_env(environment: TEnvironmentDefinition) -> List[str]:
    """Return the profiles of `environment`, its default write profile first.

    The result is empty on dlt before 1.33.
    """
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.environment import (
            get_profiles_for_env as _get_profiles_for_env,
        )

        return _get_profiles_for_env(environment)
    return []


def get_environment_profiles(
    environment: TEnvironmentDefinition,
) -> List[Tuple[str, str]]:
    """Return the profiles of `environment` with their data access.

    The default write profile comes first. The result is empty on dlt before 1.33.
    """
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.workspace_definition import get_profile_data_access

        return [
            (name, get_profile_data_access(environment["profiles"][name]))
            for name in get_profiles_for_env(environment)
        ]
    return []


def get_profile_environment(profile: str) -> Optional[str]:
    """Return the environment that declares `profile`.

    The result is `None` for a local or undeclared profile, outside a workspace, and on
    dlt before 1.33.
    """
    if not HAS_ENVIRONMENTS:
        return None
    # Other libraries
    from dlt._workspace._workspace_context import WorkspaceRunContext

    ctx = run_context_active()
    if not isinstance(ctx, WorkspaceRunContext):
        return None
    definition = ctx.profile_definitions.get(profile)
    return definition.get("env") if definition else None


def get_data_access_level(access: Optional[Mapping[str, Any]]) -> str:
    """Return the data access that `access` declares: `write`, `read` or `none`."""
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.access import (
            get_data_access_level as _get_data_access_level,
        )

        return _get_data_access_level(cast(Any, access))
    verbs = set((access or {}).get("data") or [])
    if verbs & {"write", "all"}:
        return "write"
    return "read" if "read" in verbs else "none"


def format_data_access(data_access: str) -> str:
    """Return `write data access`, `read data access` or `no data access`."""
    if HAS_ENVIRONMENTS:
        # Other libraries
        from dlt._workspace.access import format_data_access as _format_data_access

        return _format_data_access(data_access)
    return "no data access" if data_access == "none" else f"{data_access} data access"


__all__ = [
    "HAS_ENVIRONMENTS",
    "Annotated",
    "DltException",
    "NotRequired",
    "SupportsCliCommand",
    "TCliCommandCompose",
    "TProfileOptions",
    "TypedDict",
    "format_data_access",
    "get_current_environment",
    "get_data_access_level",
    "get_environment_profiles",
    "get_other_environment_workspaces",
    "get_profile_environment",
    "get_profiles_for_env",
    "get_remote_organization_id",
    "get_remote_workspace_id",
    "only_host",
    "plugins",
    "run_context_active",
]
