"""The caller-credential provider both hosts install.

One provider for both, because an MCP server that imports the API (an MCP App relay) gets the API
host's provider installed over its own.
"""

from collections.abc import Callable

from env.app import env as app_env
from mistralai_capabilities.apps.tokens import current_token, token_from
from utils.mistral import CallerCredentials, CallerNotAuthenticatedError

__all__ = ["caller_credentials_via", "serving_token"]


def serving_token() -> str | None:
    """The token a route's middleware bound, else the one on the MCP request being served."""
    token = current_token()
    if token:
        return token
    try:
        from fastmcp.server.dependencies import get_http_headers
    except ImportError:
        return None
    # Also the headers a background task carried from its request; empty outside an MCP request.
    return token_from(get_http_headers(include_all=True))


def caller_credentials_via(proxy_url: str) -> Callable[[], CallerCredentials]:
    """A provider that reaches the Mistral API at `proxy_url` as the caller being served."""

    def credentials() -> CallerCredentials:
        token = serving_token()
        if not token:
            raise CallerNotAuthenticatedError(_no_gateway_token())
        return CallerCredentials(server_url=proxy_url, token=token)

    return credentials


def _no_gateway_token() -> str:
    # The gateway adds the token to every request it serves, so only a request that bypassed it
    # lands here: under `mistral dev`, a browser on a module's own port. Name the way back in.
    # `mistral dev` sets the public origin to the gateway's URL (`http://<app>.apps.localhost:8080`).
    gateway = f"through the gateway, at {app_env.public_origin}" if app_env.public_origin else "through its gateway"
    return (
        "This call carries no gateway token, so there is no caller to act for: "
        f"open the app {gateway}, not on a module's own port."
    )
