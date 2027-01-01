"""
Where the Company Brain's REST API lives for a given SDK configuration.

The brain answers for one person: the owner of the API key. It is served at
`https://api.<env>.xpander.ai/v1/brain/*` for a person's own key, and at
`<agent-controller>/{org}/brain/*` inside a deployment. The SDK's default base
URL is the cloud inbound gateway (`inbound.<env>.xpander.ai`), so it is mapped to
the matching `api.` host; any other base URL is used as is.
"""

from os import getenv
from typing import Optional
from urllib.parse import urlparse, urlunparse

from xpander_sdk.models.configuration import XPANDER_INBOUND_GATEWAY_HOSTS, Configuration
from xpander_sdk.utils.env import ensure_scheme

BRAIN_BASE_URL_ENV = "XPANDER_BRAIN_BASE_URL"


def _is_agent_controller(base_url: str) -> bool:
    """A controller is any host that is neither an inbound gateway nor the REST API (`api.` host or a `/v1` path)."""
    parsed = urlparse(base_url)
    host = (parsed.hostname or "").lower()
    if host in XPANDER_INBOUND_GATEWAY_HOSTS or parsed.port == 8085:
        return False
    return not (host.startswith("api.") or parsed.path.rstrip("/").endswith("/v1"))


def resolve_brain_base_url(
    configuration: Configuration, override: Optional[str] = None
) -> str:
    """
    The base URL the brain's `/brain/...` routes are appended to.

    Order: an explicit `override`, then the `XPANDER_BRAIN_BASE_URL`
    environment variable, then a value derived from `configuration.base_url`:

    - an agent-controller URL is kept (the org is appended per request);
    - a cloud inbound gateway `inbound.<domain>` becomes `https://api.<domain>/v1`;
    - any other URL is kept as is.

    Args:
        configuration (Configuration): The SDK configuration in use.
        override (Optional[str]): An explicit base URL, for example
            `https://api.xpander.ai/v1`.

    Returns:
        str: The base URL, without a trailing slash.
    """
    explicit = override or getenv(BRAIN_BASE_URL_ENV)
    if explicit:
        return ensure_scheme(explicit).rstrip("/")

    base_url = (configuration.base_url or "").rstrip("/")
    if _is_agent_controller(base_url):
        return base_url

    parsed = urlparse(base_url)
    host = (parsed.hostname or "").lower()
    if host in XPANDER_INBOUND_GATEWAY_HOSTS:
        netloc = "api." + parsed.netloc.split(".", 1)[1]
        path = parsed.path.rstrip("/")
        return urlunparse((parsed.scheme, netloc, f"{path}/v1", "", "", ""))
    return base_url


def brain_configuration(
    configuration: Configuration, override: Optional[str] = None
) -> Configuration:
    """
    A copy of `configuration` whose base URL points at the brain's REST API.

    The API key, organization and agent id are kept; only the base URL moves.
    An explicit URL that points at an agent controller keeps the org segment.
    """
    base_url = resolve_brain_base_url(configuration, override)
    if _is_agent_controller(base_url):
        if base_url == (configuration.base_url or "").rstrip("/"):
            return configuration
        return configuration.model_copy(
            update={"base_url": base_url, "append_organization_id": True}
        )
    # the brain REST API is not a controller: it never takes the org segment
    return configuration.model_copy(
        update={"base_url": base_url, "append_organization_id": False}
    )
