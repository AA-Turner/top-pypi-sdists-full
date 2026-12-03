"""The run context, the CLI and the settings of a dlt workspace, and its remote connection."""

# Python internals
import os
from typing import Any, Optional

# Other libraries
import dlt
from dlt._workspace._workspace_context import WorkspaceRunContext, active
from dlt._workspace.cli import echo as fmt
from dlt._workspace.cli.exceptions import CliCommandInnerException
from dlt._workspace.cli.utils import open_url, track_command
from dlt._workspace.exceptions import (
    WorkspaceException,
    WorkspaceRunContextNotAvailable,
)
from dlt.common.configuration.container import Container
from dlt.common.configuration.providers.toml import (
    ConfigTomlProvider,
    SecretsTomlProvider,
)
from dlt.common.configuration.resolve import resolve_configuration
from dlt.common.configuration.specs import RuntimeConfiguration
from dlt.common.configuration.specs.pluggable_run_context import (
    PluggableRunContext,
    RunContextBase,
)
from dlt.common.json import json
from dlt.common.runtime.anon_tracker import get_anonymous_id
from dlt.common.utils import set_working_dir

# Current package
from dlthub_dlt_shim import HAS_ENVIRONMENTS

if HAS_ENVIRONMENTS:
    # Other libraries
    from dlt._workspace import environment as _environment
    from dlt._workspace.environment import set_global_secret
else:

    def set_global_secret(
        ctx: WorkspaceRunContext,
        key: str,
        value: Any,
        *sections: str,
        reload_context: bool = True,
    ) -> None:
        """Write `value` under `key` in `sections` of the global `secrets.toml`.

        It mirrors `set_global_secret` of dlt 1.33 and later.
        """
        os.makedirs(ctx.global_dir, exist_ok=True)
        secrets = SecretsTomlProvider(ctx.global_dir)
        secrets.set_value(key, value, None, *sections)
        secrets.write_toml()
        if not reload_context:
            return
        plug = Container()[PluggableRunContext]
        if plug.context is ctx:
            plug.reload_providers()
        else:
            ctx.reset_config()


def connect_remote_workspace(
    ctx: WorkspaceRunContext,
    *,
    workspace_id: Optional[str] = None,
    workspace_name: Optional[str] = None,
    organization_id: Optional[str] = None,
) -> None:
    """Store the remote workspace that the local workspace connects to.

    On dlt 1.33 and later, dlt stores the given values in the section of the current
    environment, and the organization in `[runtime]`. On dlt before 1.33, the IDs go
    to `[runtime]` and the name goes to `[workspace.settings]`, and the resolved
    `runtime_config` of `ctx` also gets the IDs.
    """
    if HAS_ENVIRONMENTS:
        _environment.connect_remote_workspace(
            ctx,
            _environment.select_environment()["name"],
            workspace_id=workspace_id,
            workspace_name=workspace_name,
            organization_id=organization_id,
        )
        return
    provider = ConfigTomlProvider(ctx.settings_dir)
    for key, value in (
        ("workspace_id", workspace_id),
        ("organization_id", organization_id),
    ):
        if value is not None:
            provider.set_value(key, value, None, RuntimeConfiguration.__section__)
            setattr(ctx.runtime_config, key, value)
    if workspace_name is not None:
        provider.set_value("name", workspace_name, None, "workspace", "settings")
    provider.write_toml()


def disconnect_remote_workspace(ctx: WorkspaceRunContext) -> None:
    """Forget the remote workspace of the current environment.

    On dlt before 1.33, it forgets the remote workspace in `[runtime]`.
    """
    if HAS_ENVIRONMENTS:
        _environment.disconnect_remote_workspace(
            ctx, _environment.select_environment()["name"]
        )
        return
    provider = ConfigTomlProvider(ctx.settings_dir)
    # TOML has no None: setting it deletes the key
    provider.set_value("workspace_id", None, None, RuntimeConfiguration.__section__)
    ctx.runtime_config.workspace_id = None
    provider.write_toml()


__all__ = [
    "CliCommandInnerException",
    "ConfigTomlProvider",
    "Container",
    "PluggableRunContext",
    "RunContextBase",
    "RuntimeConfiguration",
    "SecretsTomlProvider",
    "WorkspaceException",
    "WorkspaceRunContext",
    "WorkspaceRunContextNotAvailable",
    "active",
    "connect_remote_workspace",
    "disconnect_remote_workspace",
    "dlt",
    "fmt",
    "get_anonymous_id",
    "json",
    "open_url",
    "resolve_configuration",
    "set_global_secret",
    "set_working_dir",
    "track_command",
]
