"""The version and user agent of the dltHub MCP tools.

They ship in ``dlthub-client`` with the SDK.
"""

# Current package
from dlthub_sdk.version import __version__

USER_AGENT = f"dlthub-mcp/{__version__}"
