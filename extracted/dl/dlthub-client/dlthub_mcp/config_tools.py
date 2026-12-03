"""Read-only tools over the variables and configuration files of a workspace.

The tools never serve secret values, because this server has the credentials that
the file tools of the agent cannot read. They serve plain variables and
configuration file listings as the runtime reports them.
"""

from __future__ import annotations

# Python internals
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

# Current package
from dlthub_dlt_shim import Annotated
from dlthub_dlt_shim.mcp_context import (
    TEnvironmentArgument,
    TProfileArgument,
    with_mcp_tool_telemetry,
)
from dlthub_mcp._access import CONTEXT_READ
from dlthub_mcp._client import tool, workspace
from dlthub_sdk import FileEntry


@dataclass(frozen=True)
class VariableInfo:
    """One variable as the runtime reports it.

    Attributes:
        name: The name of the variable, unique within its scope.
        secret: Whether the runtime stores it as a secret.
        value: A plain variable's value, or ``None`` for a secret.
        updated_at: When it was last changed.
        updated_by: Who last changed it.
    """

    name: str
    secret: bool
    value: str | None
    updated_at: datetime
    updated_by: str


@dataclass(frozen=True)
class VariableScopeInfo:
    """The variables one scope holds.

    Attributes:
        profile: The profile these belong to, or ``None`` for the
            workspace-level scope every profile inherits.
        variables: The variables of the scope, in the order of the runtime.
    """

    profile: str | None
    variables: tuple[VariableInfo, ...]


@dataclass(frozen=True)
class ConfigurationFiles:
    """One configuration version and the files it holds.

    Attributes:
        version: Which version this is, counting up from 1 per workspace.
        id: Its ID.
        profiles: The profiles the configuration files define.
        file_count: How many files it holds, as the runtime recorded it.
        size: Total size in bytes.
        content_hash: Hash of the uploaded content, so two versions can be told
            apart without reading them.
        created_at: When it was uploaded.
        created_by: Who uploaded it.
        files: One entry per file, with its path, size and hash, never its content.
    """

    version: int
    id: str
    profiles: tuple[str, ...]
    file_count: int
    size: int
    content_hash: str
    created_at: datetime
    created_by: str
    files: tuple[FileEntry, ...]


@with_mcp_tool_telemetry()
@tool
def dlthub_list_variables(
    profile: TProfileArgument = None,
    workspace_scope: bool = False,
    environment: TEnvironmentArgument = None,
) -> Annotated[tuple[VariableScopeInfo, ...], CONTEXT_READ]:
    """List the variables of the dltHub workspace per scope, without secret values.

    There is one scope per profile, and a workspace scope that every profile
    inherits. Each variable carries its secret flag, its plain value and its latest
    change. Outside a job run on the runtime, workspace viewers and developers
    cannot read variables.

    Args:
        profile: Only the scope of this profile.
        workspace_scope: Only the workspace scope. The tool ignores it when
            `profile` is set.
        environment: The environment whose remote workspace to read. The default
            is the environment of `profile`, else of the active profile.

    Returns:
        One entry per scope.

    Raises:
        Exception: A ``ToolError`` when the caller cannot read the variables of
            this workspace, or ``profile`` is not a profile of the environment.
            Outside a job run on the runtime, workspace viewers and developers
            cannot read them.
    """
    if profile is not None:
        scopes = workspace().variables.list(profile=profile)
    elif workspace_scope:
        scopes = workspace().variables.list(profile=None)
    else:
        scopes = workspace().variables.list()
    return tuple(
        VariableScopeInfo(
            profile=scope.profile,
            variables=tuple(
                VariableInfo(
                    name=variable.name,
                    secret=variable.secret,
                    value=None if variable.secret else variable.value,
                    updated_at=variable.updated_at,
                    updated_by=variable.updated_by,
                )
                for variable in scope.variables
            ),
        )
        for scope in scopes
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_get_configuration_files(
    version: Optional[int] = None, environment: TEnvironmentArgument = None
) -> Annotated[ConfigurationFiles, CONTEXT_READ]:
    """Get one configuration version with its profiles and its file list.

    Each file carries its path, size and hash. The tool never returns file
    contents. New job runs use the latest configuration version.

    Args:
        version: Version number, from 1. Without it, the tool reads the latest
            configuration version.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The configuration version and its files.

    Raises:
        Exception: A ``ToolError`` when no such version exists, or the
            workspace has no configuration at all.
    """
    configurations = workspace().configurations
    configuration = (
        configurations.latest()
        if version is None
        else configurations.get(version=version)
    )
    return ConfigurationFiles(
        version=configuration.version,
        id=configuration.id,
        profiles=configuration.profiles,
        file_count=configuration.file_count,
        size=configuration.size_bytes,
        content_hash=configuration.content_hash,
        created_at=configuration.created_at,
        created_by=configuration.created_by,
        files=configuration.files(),
    )


__tools__ = (dlthub_list_variables, dlthub_get_configuration_files)
