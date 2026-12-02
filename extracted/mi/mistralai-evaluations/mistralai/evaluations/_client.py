import os
import weakref
from typing import Any

from mistralai.client import Mistral as _BaseMistral
from mistralai.client import sdk as _base_sdk
from mistralai.client.httpclient import close_clients

from mistralai.evaluations._managers import _EvaluationManager, _ProjectManager

# A sandbox whose MISTRAL_API_KEY is a proxy credential sets the proxy that makes it valid here, and
# leaves HTTPS_PROXY unset so the sandbox's other traffic stays direct.
MISTRAL_API_HTTP_PROXY = "MISTRAL_API_HTTP_PROXY"
# Positions of client and async_client in the base client's __init__, for callers that pass them by position.
_CLIENT_POSITION = 4
_ASYNC_CLIENT_POSITION = 5


def _mistral_api_http_proxy() -> str | None:
    return os.environ.get(MISTRAL_API_HTTP_PROXY, "").strip() or None


def _route_through_proxy(args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[bool, bool]:
    """Give the base client HTTP clients that send through ``MISTRAL_API_HTTP_PROXY`` when it is set.

    Only the clients the caller did not pass: a caller's own client keeps its own transport. The
    clients come from the HTTP library the installed mistralai builds on (httpx for 2.x, httpx2 for
    3.x), configured as its defaults are, plus the proxy. Returns which of the two it created.
    """
    proxy = _mistral_api_http_proxy()
    if proxy is None:
        return False, False
    http = _base_sdk.httpx
    created_client = len(args) <= _CLIENT_POSITION and kwargs.get("client") is None
    created_async_client = len(args) <= _ASYNC_CLIENT_POSITION and kwargs.get("async_client") is None
    if created_client:
        kwargs["client"] = http.Client(follow_redirects=True, proxy=proxy)
    if created_async_client:
        kwargs["async_client"] = http.AsyncClient(follow_redirects=True, proxy=proxy)
    return created_client, created_async_client


class Mistral(_BaseMistral):
    evaluation: _EvaluationManager
    project: _ProjectManager

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Optional AI Studio console URL override (console_url=...) for building
        # run links, for deployments whose console host doesn't follow the
        # api.->console. convention. Popped from kwargs rather than declared as a
        # typed parameter so callers that splat an untyped **kwargs into the base
        # client keep type-checking. Read by _ObservabilityAPI.from_client; set
        # before the managers, which build their API from this client.
        console_url: str | None = kwargs.pop("console_url", None)
        created_client, created_async_client = _route_through_proxy(args, kwargs)
        super().__init__(*args, **kwargs)
        self._own_proxied_clients(created_client, created_async_client)
        self._console_url = console_url
        self.evaluation = _EvaluationManager(self)
        self.project = _ProjectManager(self)

    def _own_proxied_clients(self, created_client: bool, created_async_client: bool) -> None:
        """Close the proxied clients this client created, as the base client closes the default ones
        (on exiting a ``with`` block, or when the client is garbage collected): the base client
        received them as caller-supplied, and leaves those open."""
        if not (created_client or created_async_client):
            return
        config = self.sdk_configuration
        if created_client:
            config.client_supplied = False
        if created_async_client:
            config.async_client_supplied = False
        weakref.finalize(
            self,
            close_clients,
            config,
            config.client if created_client else None,
            False,
            config.async_client if created_async_client else None,
            False,
        )
