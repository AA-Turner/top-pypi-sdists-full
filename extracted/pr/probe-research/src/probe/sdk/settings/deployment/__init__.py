"""What a self-hosted Probe server says about itself (`GET /v1/deployment`): asked for, saved, read back."""

from .deployment import (
    SUPPORT_CONTACT,
    Deployment,
    DeploymentUnreachable,
    PluginSource,
    get_deployment,
    get_docs_prefix,
    get_support_contact,
    has_learned_server,
    is_learned_mcp_url,
    update_deployment,
    load_deployment,
)

__all__ = ["SUPPORT_CONTACT", "Deployment", "DeploymentUnreachable", "PluginSource", "get_deployment", "get_docs_prefix", "get_support_contact",
           "has_learned_server", "is_learned_mcp_url", "update_deployment", "load_deployment"]
