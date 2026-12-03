"""dltHub Runtime tools, contributed to the MCP server of dlt.

The tools are plain callables over :mod:`dlthub_sdk`. The server that registers them
owns the MCP framework, so nothing here imports ``fastmcp``. dlt sends the requested
feature names to every installed plugin, so an install of ``dlthub-client`` makes
these tools available::

    dlthub ai mcp run --stdio --features=+dlthub.jobs,+dlthub.logs

The plugin hooks call the ``*_features`` functions while dlt builds the CLI parser.
So this module imports little, and the SDK loads only when a tool runs.
"""

from __future__ import annotations

# Python internals
from typing import Optional, Set

# Current package
from dlthub_dlt_shim.mcp import McpFeatures

#: Feature names that turn each group on. The bare alias is accepted too, since
#: dlt's own features are unprefixed.
JOBS_FEATURE = "dlthub.jobs"
LOGS_FEATURE = "dlthub.logs"
CONFIG_FEATURE = "dlthub.config"
TELEMETRY_FEATURE = "dlthub.telemetry"
RESTORE_FEATURE = "dlthub.restore_pipeline"

_JOBS_TOKENS = frozenset({JOBS_FEATURE, "jobs"})
_LOGS_TOKENS = frozenset({LOGS_FEATURE, "logs"})
_CONFIG_TOKENS = frozenset({CONFIG_FEATURE, "config"})
_TELEMETRY_TOKENS = frozenset({TELEMETRY_FEATURE, "telemetry"})
_RESTORE_TOKENS = frozenset({RESTORE_FEATURE, "restore_pipeline"})


def jobs_features(requested: Set[str]) -> Optional[McpFeatures]:
    """Return the workspace, job and job run tools when the caller asked for them.

    Args:
        requested: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    if not _JOBS_TOKENS & requested:
        return None
    # Current package
    from dlthub_mcp import jobs_tools, workspace_tools

    # the workspace tools join this group: dlt owns the bare alias `workspace`, and a
    # `dlthub.workspace` group fires both hookimpls and registers both tool sets
    return McpFeatures(
        name=JOBS_FEATURE,
        tools=[*workspace_tools.__tools__, *jobs_tools.__tools__],
    )


def logs_features(requested: Set[str]) -> Optional[McpFeatures]:
    """Return the job run log tools when the caller asked for them.

    Args:
        requested: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    if not _LOGS_TOKENS & requested:
        return None
    # Current package
    from dlthub_mcp import logs_tools

    return McpFeatures(name=LOGS_FEATURE, tools=list(logs_tools.__tools__))


def config_features(requested: Set[str]) -> Optional[McpFeatures]:
    """Return the variable and configuration tools when the caller asked for them.

    Args:
        requested: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    if not _CONFIG_TOKENS & requested:
        return None
    # Current package
    from dlthub_mcp import config_tools

    return McpFeatures(name=CONFIG_FEATURE, tools=list(config_tools.__tools__))


def telemetry_features(requested: Set[str]) -> Optional[McpFeatures]:
    """Return the telemetry tools when the caller asked for them.

    Args:
        requested: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    if not _TELEMETRY_TOKENS & requested:
        return None
    # Current package
    from dlthub_mcp import telemetry_tools

    return McpFeatures(name=TELEMETRY_FEATURE, tools=list(telemetry_tools.__tools__))


def restore_features(requested: Set[str]) -> Optional[McpFeatures]:
    """Return the pipeline restore tools when the caller asked for them.

    Args:
        requested: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    if not _RESTORE_TOKENS & requested:
        return None
    # Current package
    from dlthub_mcp import restore_tools

    return McpFeatures(name=RESTORE_FEATURE, tools=list(restore_tools.__tools__))


__all__ = [
    "CONFIG_FEATURE",
    "JOBS_FEATURE",
    "LOGS_FEATURE",
    "RESTORE_FEATURE",
    "TELEMETRY_FEATURE",
    "McpFeatures",
    "config_features",
    "jobs_features",
    "logs_features",
    "restore_features",
    "telemetry_features",
]
