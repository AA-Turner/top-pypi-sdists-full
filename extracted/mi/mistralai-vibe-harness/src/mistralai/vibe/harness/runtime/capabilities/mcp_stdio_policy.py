"""The operator opt-in that enables stdio MCP sources.

One rule for both places that check it: Session start, which refuses a stdio source before any
Host lists it, and the stdio Host, which runs the configured commands. Without the check at
Session start, a Host that cannot run stdio sources reports a permanent configuration error as a
source that is temporarily unavailable. A local host that builds the stdio Host itself, to run its
user's own servers outside a Session's configuration, opts that Host in with
`allow_configured_sources`; Session start still checks this setting.
"""

import os

ALLOW_STDIO_MCP_ENV = "ALLOW_DANGEROUS_STDIO_MCP"


def stdio_mcp_allowed() -> bool:
    """Whether the operator enabled stdio MCP sources, which support is incomplete for."""

    return os.environ.get(ALLOW_STDIO_MCP_ENV) == "1"


__all__ = ["ALLOW_STDIO_MCP_ENV", "stdio_mcp_allowed"]
