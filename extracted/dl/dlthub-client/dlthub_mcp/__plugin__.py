"""The MCP tool features dlthub-client contributes to dlt's MCP server."""

# Python internals
from typing import TYPE_CHECKING, Optional, Set

# Current package
from dlthub_dlt_shim import plugins

if TYPE_CHECKING:
    # Current package
    from dlthub_dlt_shim.mcp import McpFeatures


# Registered outside a workspace too, unlike the CLI hooks. There dlt hides the
# `environment` and `profile` arguments, and the tools report that they need a
# workspace.
@plugins.hookimpl(specname="plug_mcp")
def plug_mcp_jobs(features: Set[str]) -> Optional["McpFeatures"]:
    """Contribute the read-only job and job run tools, on `--features=+dlthub.jobs`.

    Args:
        features: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    # Current package
    from dlthub_mcp import jobs_features

    return jobs_features(features)


@plugins.hookimpl(specname="plug_mcp")
def plug_mcp_logs(features: Set[str]) -> Optional["McpFeatures"]:
    """Contribute the read-only job run log tools, on `--features=+dlthub.logs`.

    Args:
        features: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    # Current package
    from dlthub_mcp import logs_features

    return logs_features(features)


@plugins.hookimpl(specname="plug_mcp")
def plug_mcp_config(features: Set[str]) -> Optional["McpFeatures"]:
    """Contribute the read-only variable and configuration tools (`+dlthub.config`).

    Args:
        features: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    # Current package
    from dlthub_mcp import config_features

    return config_features(features)


@plugins.hookimpl(specname="plug_mcp")
def plug_mcp_telemetry(features: Set[str]) -> Optional["McpFeatures"]:
    """Contribute the read-only telemetry tools, on `--features=+dlthub.telemetry`.

    Args:
        features: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    # Current package
    from dlthub_mcp import telemetry_features

    return telemetry_features(features)


@plugins.hookimpl(specname="plug_mcp")
def plug_mcp_restore(features: Set[str]) -> Optional["McpFeatures"]:
    """Contribute the pipeline restore tools, on `--features=+dlthub.restore_pipeline`.

    Args:
        features: Feature names the MCP server is assembling.

    Returns:
        The feature, or ``None`` when it was not requested.
    """
    # Current package
    from dlthub_mcp import restore_features

    return restore_features(features)
