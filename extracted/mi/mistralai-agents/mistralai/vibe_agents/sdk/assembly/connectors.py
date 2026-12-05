"""Mistral connector adapters for local Harness Sessions."""

import asyncio
import dataclasses
import difflib
import json
import random
import re
import sys
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from http.cookiejar import CookieJar, DefaultCookiePolicy
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, JsonValue, TypeAdapter, ValidationError

from mistralai.client import Mistral
from mistralai.client import errors as mistral_errors
from mistralai.client.httpclient import AsyncHttpClient
from mistralai.client.httpclient import httpx as client_http
from mistralai.client.types.basemodel import Unset
from mistralai.extra.observability.telemetry import configure_telemetry
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.capabilities import (
    ConnectorAllowlistSelection,
    McpHostSourceConfiguration,
    McpIntegrationMetadata,
    McpRemoteToolDefinition,
    McpSourceConfiguration,
    McpToolCallFailed,
    McpToolCallRequest,
    McpToolCallResult,
    McpToolCallSucceeded,
    McpToolCatalog,
    MistralConnectorCatalog,
    MistralConnectorConfiguration,
    MistralConnectorDescriptor,
)
from mistralai.vibe.harness.runtime.capabilities.identifiers import normalize_core_tool_identifier
from mistralai.vibe.harness.runtime.capabilities.mcp_annotations import parse_mcp_tool_hints
from mistralai.vibe.harness.runtime.capabilities.models import (
    CapabilitySourceSnapshot,
    McpSourceSnapshot,
    MistralConnectorSourceSnapshot,
)
from mistralai.vibe.harness.runtime.capabilities.plugins import mistral_connectors as harness_connectors
from mistralai.vibe.harness.runtime.capabilities.plugins.mcp import McpCapabilityHost
from mistralai.vibe.harness.runtime.capabilities.plugins.mistral_connectors import (
    ConnectorAccess,
    ConnectorAccessOutcome,
    MistralConnectorHost,
    MistralConnectorHostListing,
    MistralConnectorNotConnectedError,
    MistralConnectorVerificationUnavailableError,
)
from mistralai.vibe.harness.runtime.completion.providers.utils import is_retryable_httpx_error
from mistralai.vibe.harness.runtime.content import to_model_json_text
from mistralai.vibe.harness.runtime.hosts.mcp_http import McpHttpCapabilityHost
from mistralai.vibe.harness.runtime.hosts.workflows import sharing_model_http
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.state import RuntimeSessionState
from mistralai.vibe_agents._http import _header_api_key
from mistralai.vibe_agents.sdk.assembly import connector_gateway
from mistralai.vibe_agents.sdk.assembly.local_mistral import MissingLocalMistralIdentity, local_mistral_client
from mistralai.vibe_agents.sdk.authoring import connector_selection
from mistralai.vibe_agents.sdk.authoring.errors import MistralConnectorNotFoundError
from mistralai.vibe_agents.sdk.authoring.permissions import AnyPermissionPolicy, always_allows, always_denies
from mistralai.vibe_agents.session_workflow.agent_settings import (
    UNIFIED_SEARCH_CONNECTOR_NAME,
    URL_PATH_SAFE_CONNECTOR_NAME,
)
from mistralai.workflows.client import get_mistral_client as get_workflows_mistral_client
from mistralai.workflows.core.config.config import config as workflows_config
from mistralai.workflows.core.dependencies import DependencyInjector, Depends
from mistralai.workflows.plugins.mistralai.connectors import decorator as connector_decorator
from mistralai.workflows.plugins.mistralai.connectors.run_as import RunAs

logger = get_logger(__name__)


# TODO: drop for the plugin's get_mistral_client once the control plane pins a
# mistralai-workflows-plugins-mistralai release that passes executor_credentials_server_url.
def get_workflow_mistral_client(run_as: RunAs) -> Mistral:
    """The Mistral client for connector and Registry skill calls from a Workflow worker, as the given identity.

    These calls go to the worker's Mistral API URL. Executor tokens come from the Workflows API the
    worker is registered with: a worker inside the platform cluster reaches it on an internal URL, with
    its identity headers, which the Mistral API URL does not accept.
    """
    agent = workflows_config.worker.agent
    api_key = agent.mistral_client_api_key
    return get_workflows_mistral_client(
        api_key=_header_api_key(api_key.get_secret_value(), name="The worker's Mistral API key") if api_key else None,
        server=agent.mistral_client_server,
        server_url=agent.mistral_client_server_url,
        url_params=agent.mistral_client_url_params,
        timeout_ms=agent.mistral_client_timeout_ms,
        run_as=run_as,
        executor_credentials_server_url=workflows_config.worker.server_url,
    )


@dataclass(frozen=True)
class _SharedHttp:
    """The HTTP clients of a Mistral client the Workflows SDK built, which the calls of a worker share, and where they
    send. They hold the connections, and the executor-credentials hook with its tokens."""

    server_url: str
    timeout_ms: int | None
    client: client_http.Client
    async_client: client_http.AsyncClient


# The shared HTTP clients of each worker's event loop, by identity mode. Only `sharing_workflow_http` adds and removes
# a loop, and only that loop's thread changes its clients. Any other loop, such as the one a synchronous tool starts
# with `asyncio.run` on its thread, gets clients of its own, which its caller closes.
_SHARED_WORKFLOW_HTTP: dict[asyncio.AbstractEventLoop, dict[RunAs, _SharedHttp]] = {}
# How many `sharing_workflow_http` blocks each of those loops is in: two workers of one process can share a loop, and
# their blocks overlap rather than nest when the first to enter is the first to stop.
_SHARING_BLOCKS: dict[asyncio.AbstractEventLoop, int] = {}


@asynccontextmanager
async def sharing_workflow_http() -> AsyncIterator[None]:
    """Let the calls that this event loop's Activities make from the worker share their HTTP clients, until the block
    ends, then close them. Its model calls share theirs too, from the Harness's pool (``sharing_model_http``).

    A worker runs its Activities on its event loop for its whole life, and every worker enters it for its run: it is a
    worker dependency (``_worker_shares_workflow_http``), which ``workflows.run_worker`` enters around the worker
    whichever host calls it. Blocks on one loop, such as two workers' that one process runs, share the same clients,
    which the last block to end closes.
    """
    loop = asyncio.get_running_loop()
    shared_http = _SHARED_WORKFLOW_HTTP.setdefault(loop, {})
    _SHARING_BLOCKS[loop] = _SHARING_BLOCKS.get(loop, 0) + 1
    if _SHARING_BLOCKS[loop] == 1:
        # Without this line in a worker's log, its calls open a client and new connections each.
        logger.info("The worker's Workflows Mistral calls and model calls share their HTTP clients")
    try:
        async with sharing_model_http():
            yield
    finally:
        _SHARING_BLOCKS[loop] -= 1
        if not _SHARING_BLOCKS[loop]:
            del _SHARING_BLOCKS[loop], _SHARED_WORKFLOW_HTTP[loop]
            await _close_shared_http(list(shared_http.values()))


async def _close_shared_http(shared_http: list[_SharedHttp]) -> None:
    """Close every one of ``shared_http``'s clients, whichever fails: once out of the cache, nothing else would. A
    cancelled worker stop does not stop the closing, which goes on in the background."""
    for http in shared_http:
        http.client.close()
    closing = asyncio.gather(*(http.async_client.aclose() for http in shared_http), return_exceptions=True)
    for http, outcome in zip(shared_http, await asyncio.shield(closing), strict=True):
        if isinstance(outcome, BaseException):
            logger.warning(
                "Failed to close a shared Mistral HTTP client", server_url=http.server_url, error=str(outcome)
            )


def _worker_shares_workflow_http(_sharing: None = Depends(sharing_workflow_http)) -> None:
    """Declares ``sharing_workflow_http`` as a dependency of every Workflows worker of this process."""


# `workflows.run_worker` enters every dependency registered in its process around the worker's run, so any host that
# serves an Agent, such as one that calls `workflows.run_worker` itself, shares its HTTP clients.
# shortcut: registers through the injector, since the Workflows SDK documents a worker-lifetime dependency only when an
# Activity declares it; use its public worker-dependency API once the Workflows SDK has one.
DependencyInjector.get_singleton_instance().auto_resolve_dependencies(_worker_shares_workflow_http)


def shared_workflow_mistral_client(run_as: RunAs) -> tuple[Mistral, bool]:
    """The Mistral client for a call from a Workflow worker as ``run_as``, and whether its HTTP clients are shared.

    In the worker's event loop (``sharing_workflow_http``) it is a new Mistral client, of the call's own, around the
    HTTP clients that the loop's Activities share for ``run_as``. A change to its configuration, such as
    ``retry_config``, stays with the call, and leaving it, with ``with`` or ``async with``, leaves the shared HTTP
    clients open: Mistral never closes a client it was given. Never close the HTTP clients, and never change their
    headers, cookies or hooks, which go out with every Session's calls (their cookie policy refuses only the cookies
    that answers set).
    Their request hook authenticates each request as the calling Activity's Workflow context says, and caches executor
    tokens by execution, so they serve every Session's user: they share connections, not a credential.
    Each identity mode has its own: a deployment client sends the worker's own headers with every request.
    Anywhere else, or once the shared ones were closed, it is a client with HTTP clients of its own, which the caller
    closes.
    """
    try:
        shared_http = _SHARED_WORKFLOW_HTTP.get(asyncio.get_running_loop())
    except RuntimeError:
        shared_http = None
    if shared_http is None:
        return get_workflow_mistral_client(run_as), False
    http = shared_http.get(run_as)
    if http is None:
        http = shared_http[run_as] = _share(get_workflow_mistral_client(run_as))
    elif http.async_client.is_closed:
        # Only `sharing_workflow_http` closes them, after it stopped sharing them. Clients that replaced them would
        # leave the sync and token-exchange HTTP clients open, and this function cannot close async ones: build a whole
        # client for this call.
        logger.error(
            "The worker's shared Mistral HTTP client was closed: each call builds a client of its own", run_as=run_as
        )
        return get_workflow_mistral_client(run_as), False
    return _client_around(http), True


def _share(client: Mistral) -> _SharedHttp:
    """``client``'s HTTP clients, made to refuse every cookie, the async one with the shared limits."""
    configuration = client.sdk_configuration
    async_http, sync_http = configuration.async_client, configuration.client
    if not isinstance(async_http, client_http.AsyncClient) or not isinstance(sync_http, client_http.Client):
        # The Workflows SDK builds them with the HTTP library the installed mistralai uses.
        raise TypeError(
            f"The worker's Mistral client has HTTP clients that are not httpx's ({type(async_http).__name__}, "
            f"{type(sync_http).__name__}): they cannot be made to refuse cookies, so the worker cannot share them"
        )
    for http in (async_http, sync_http):
        # A cookie that one user's answer sets would go out with the next user's requests: keep none.
        http.cookies = CookieJar(policy=DefaultCookiePolicy(allowed_domains=()))
    _lift_connection_cap(async_http)
    server_url, _variables = configuration.get_server_details()
    return _SharedHttp(
        server_url=server_url, timeout_ms=configuration.timeout_ms, client=sync_http, async_client=async_http
    )


def _client_around(http: _SharedHttp) -> Mistral:
    """A Mistral client for one call, around the shared HTTP clients, configured as ``get_mistral_client`` configures
    the client it builds: no API key, since the HTTP clients' hooks authenticate each request."""
    client = Mistral(
        api_key=None,
        server_url=http.server_url,
        timeout_ms=http.timeout_ms,
        client=http.client,
        async_client=http.async_client,
    )
    if workflows_config.common.otel_enabled:
        try:
            # The tracing hook wraps the HTTP clients' `send` once: it marks the clients it wrapped.
            configure_telemetry(client, provider="global", redaction=False)
        except Exception as error:
            logger.warning("Failed to configure Mistral SDK telemetry", error=str(error))
    return client


# TODO: pass the limits to the Workflows SDK's get_mistral_client, and drop this, once the control plane pins a
# mistralai-workflows release whose get_mistral_client takes limits.
def _lift_connection_cap(http: client_http.AsyncClient) -> None:
    """Let ``http`` open a connection for each call at once, and keep one idle for each Activity the worker runs at
    once (``MAX_CONCURRENT_ACTIVITIES``), since a call can hold its connection for minutes. A limit the operator set
    (``MISTRAL_WORKFLOWS_HTTP_MAX_CONNECTIONS``, ``MISTRAL_WORKFLOWS_HTTP_MAX_KEEPALIVE_CONNECTIONS``) stays.

    The Workflows SDK built its transports with its own limits (100 connections, 20 idle by default), and httpx reads
    limits only when it builds a transport: past 100 calls at once, a call would wait for a connection.
    """
    operator_set = workflows_config.http.model_fields_set
    limits = {
        name: value
        for name, setting, value in (
            ("_max_connections", "max_connections", sys.maxsize),
            (
                "_max_keepalive_connections",
                "max_keepalive_connections",
                workflows_config.worker.max_concurrent_activities,
            ),
        )
        if setting not in operator_set
    }
    pools: list[Any] = [
        pool
        for transport in (http._transport, *http._mounts.values())
        if hasattr(pool := getattr(transport, "_pool", None), "_max_connections")
        and hasattr(pool, "_max_keepalive_connections")
    ]
    if not pools:
        logger.warning(
            "agents_sdk keeps the Workflows SDK's connection limits on the worker's shared Mistral client",
            transport=type(http._transport).__name__,
        )
    for pool in pools:
        for name, value in limits.items():
            setattr(pool, name, value)


_JSON_VALUE_ADAPTER: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)
_SOURCE_PREFIX = "agents-sdk-connector:"
_DISCOVERED_REF = re.compile(r"(?P<digest>[0-9a-f]{16})@(?P<name>.+)", re.DOTALL)
_MCP_NOT_SUPPORTED_DETAIL = "Connector does not support MCP."
_UNSUPPORTED_REASON = "it exposes no MCP-compatible tool interface."
_UNAVAILABLE_REASON = "the connectors API failed for it."
_NOT_FOUND_REASON = "no connector has this name."
# Ends every warning for a connector the Session starts without. Each of these has a notice too,
# which `agents chat` prints, so the chat leaves out the log lines that end with it.
SESSION_GOES_ON_WITHOUT_IT = "the Session goes on without it"
# Enough of an error message to diagnose it. An API error's message is not logged at all: it
# embeds the response body.
_LOGGED_ERROR_MAX_CHARS = 300
# How many connectors to probe at once. The connectors API limits MCP operations by rate, not by
# concurrency, so going faster does not finish sooner - it only converts requests into retries.
# Measured over a 129-connector catalog: at 8 at a time, 236 calls were rate-limited and 86
# connectors were described; at 3, 106 were rate-limited and 115 were described. Pacing the probe
# wastes fewer calls and answers for more connectors.
_PROBE_CONCURRENCY = 3
_RATE_LIMITED_STATUS = 429
# Tool listing answers 401 only when the Session user holds no usable credential for the connector:
# the default one, or the one a slot names. The caller's own API key was already accepted by
# resolve, so a 401 here never means the key itself is bad. The wording of the detail has changed
# before ("No credentials found with name X" became "Credential 'X' does not exist for connector
# 'Y'."), so the status is what classifies it.
_MISSING_CREDENTIAL_STATUS = 401
_NOT_FOUND_STATUS = 404
# The connectors API client puts a connector or tool name into the request path unencoded, and the HTTP client
# then resolves dot segments. A tool name comes from the connector's MCP server, so it could reach another route,
# such as another connector's tools, as the Session user.
_PATH_CHANGING_CHARACTERS = frozenset("/\\?#%")
_RATE_LIMIT_MAX_ATTEMPTS = 6
_RATE_LIMIT_BASE_DELAY_SECONDS = 0.5
_RATE_LIMIT_MAX_DELAY_SECONDS = 8.0
# The connectors SDK's own default when the client configures no timeout.
_CONNECTORS_API_TIMEOUT_MS = 300_000


async def _await_rate_limit(headers: Mapping[str, str], attempt: int) -> None:
    """Wait out one rate-limited connectors API call.

    The server's ``Retry-After`` is a floor: retrying before it only spends an attempt on a
    request the server has already said it will reject. Otherwise the delay doubles per
    attempt. Either way the delay gets jitter, because preparation probes many connectors
    at once and without it every one of them would come back at the same instant and be
    rejected together; jitter only ever lengthens a delay the server set.
    """

    spread = random.random()  # noqa: S311 - spreading retries, not a secret
    server_delay = _retry_after_seconds(headers)
    if server_delay is not None:
        await asyncio.sleep(server_delay * (1 + 0.5 * spread))
        return
    delay = min(_RATE_LIMIT_BASE_DELAY_SECONDS * (2**attempt), _RATE_LIMIT_MAX_DELAY_SECONDS)
    await asyncio.sleep(delay * (0.5 + spread))


def _retry_after_seconds(headers: Mapping[str, str]) -> float | None:
    retry_after = headers.get("retry-after")
    if retry_after is None:
        return None
    try:
        delay = float(retry_after)
    except ValueError:
        return None
    return delay if delay >= 0 else None


async def _retrying_rate_limits[T](operation: Callable[[], Awaitable[T]], *, what: str) -> T:
    """Run one connectors API call, waiting out the MCP rate limit rather than failing.

    A discovered connector set is as large as the organization's catalog, so a Session on a
    large one will be rate-limited during preparation as a matter of course. Treating that as
    a failure makes the mounted set depend on which probes won the race, which means the same
    Agent offers a different set of connectors on every Session.
    """

    for attempt in range(_RATE_LIMIT_MAX_ATTEMPTS):
        try:
            return await operation()
        except mistral_errors.SDKError as error:
            if error.status_code != _RATE_LIMITED_STATUS or attempt == _RATE_LIMIT_MAX_ATTEMPTS - 1:
                raise
            logger.debug(
                "agents_sdk waiting out the connectors API rate limit",
                operation=what,
                attempt=attempt + 1,
            )
            await _await_rate_limit(error.headers, attempt)
    raise AssertionError("unreachable: the loop either returns or raises")


class ConnectorAuthenticationRequiredError(RuntimeError):
    """The selected connector has no usable credential for this executor."""


class ConnectorMcpNotSupportedError(RuntimeError):
    """The selected connector exposes no MCP-compatible tool interface."""


class _ConnectorApiError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: str


@dataclass(frozen=True, slots=True)
class ResolvedConnector:
    """One connector as the connectors API resolved it.

    ``instructions`` is the API's ``system_prompt``: the instructions the connector's MCP
    server returned at ``initialize``. ``display_name`` and ``icon_url`` are how a client
    shows the connector's tool calls; the gateway answers neither.
    """

    id: str
    name: str
    authenticated: bool | None = None
    instructions: str | None = None
    display_name: str | None = None
    icon_url: str | None = None


@dataclass(frozen=True, slots=True)
class BootstrappedConnector:
    """One connector as the connectors API resolved it for this identity.

    ``is_ready`` is the API's own verdict on whether the Session user can call the
    connector, and ``tools`` is the tool list it already resolved. Both arrive without
    a per-connector request, which is the whole reason for preferring bootstrap over
    listing the catalog and probing it.

    ``needs_auth`` separates the two ways a connector can be unready: the user has not
    connected it, which they can fix, or the API failed to reach it, which they cannot.

    ``instructions``, ``display_name`` and ``icon_url`` mean what they mean on
    :class:`ResolvedConnector`.
    """

    id: str
    name: str
    is_ready: bool
    tools: tuple[McpRemoteToolDefinition, ...] = ()
    needs_auth: bool = False
    instructions: str | None = None
    display_name: str | None = None
    icon_url: str | None = None
    # The connector template it was created from, such as ``notion`` for ``notion_1a2b``.
    template_ref: str | None = None

    @property
    def unreachable(self) -> bool:
        """Whether the API failed to reach the connector, which the user cannot fix."""

        return not self.is_ready and not self.needs_auth


@dataclass(frozen=True, slots=True)
class _ConnectorSourceBinding:
    connector_id: str
    credentials_name: str | None
    # Kept with the route because the connector tool listing does not return them.
    instructions: str | None = None
    gateway: bool = False
    # Whether the connector's tool calls name the Session in their request `_meta`.
    receives_session_id: bool = False
    # Whether a call carries the Session's connectors as the corpora unified search searches.
    carries_corpora: bool = False


class UnifiedSearchTool(BaseModel):
    """One tool of a connector that unified search searches, and whether calling it needs the user's approval."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    requires_confirmation: bool


class UnifiedSearchConnector(BaseModel):
    """One connector the Session mounted, as a unified search call names it to Search Studio.

    ``id`` is the connector id the connectors gateway routes by. ``credentials_name`` is the named login the Session
    listed the connector with, when its slot names one.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    title: str | None = Field(default=None, exclude_if=lambda value: value is None)
    credentials_name: str | None = Field(default=None, exclude_if=lambda value: value is None)
    tools: tuple[UnifiedSearchTool, ...] = ()


type SessionConnectorsReader = Callable[[], Sequence[UnifiedSearchConnector] | None]
"""Reads the connectors a unified search call searches, from the Session; None when it cannot tell."""


@dataclass(frozen=True, slots=True)
class _ConnectorSourceRef:
    """Opaque pointer from a Harness MCP source back to one connector slot.

    Deliberately carries no connector id. A source configuration is caller-authored, so anything
    read out of a ref is attacker-chosen; routing resolves the slot through the connectors API and
    takes the id from that answer instead. The digest covers the credential name so that rebinding
    a slot under different credentials mints a new source rather than reusing the old route.

    A discovered slot's ref also names its connector. Authored slots can be matched against the
    ref offline, but discovered ones exist only in a catalog, and routing restores a binding on
    every tool call: without the name, each call would have to fetch the whole catalog again to
    find the one slot it routes to. The name is caller-authored like the rest of the ref, so it
    is only accepted for a connector the selection admits.
    """

    digest: str
    retired_connector_id: str | None = None
    discovered_name: str | None = None

    @classmethod
    def for_slot(cls, authored_name: str, credentials_name: str | None) -> "_ConnectorSourceRef":
        return cls(digest=_slot_digest(authored_name, credentials_name))

    @classmethod
    def for_discovered_slot(cls, connector_name: str, credentials_name: str | None) -> "_ConnectorSourceRef":
        return cls(digest=_slot_digest(connector_name, credentials_name), discovered_name=connector_name)

    @classmethod
    def parse(cls, source_ref: str) -> "_ConnectorSourceRef | None":
        if not source_ref.startswith(_SOURCE_PREFIX):
            return None
        remainder = source_ref[len(_SOURCE_PREFIX) :]
        if not remainder:
            return None
        discovered = _DISCOVERED_REF.fullmatch(remainder)
        if discovered is not None:
            return cls(digest=discovered["digest"], discovered_name=discovered["name"])
        retired_connector_id, separator, digest = remainder.rpartition(":")
        if not separator:
            return cls(digest=remainder)
        # A ref minted while the id was still embedded. Sessions retain their materialized sources
        # and replay them on resume, so refs in the retired shape outlive the deploy that changed it.
        return cls(digest=digest, retired_connector_id=retired_connector_id) if digest else None

    def owned_by(self, authored_name: str, credentials_name: str | None) -> bool:
        """Whether this ref was minted for the given slot.

        A retired id is only ever a digest input here, never a routing target: matching still
        yields an authored slot, and the connector id still comes from resolving that slot.
        """

        if self.retired_connector_id is None:
            return self.digest == _slot_digest(authored_name, credentials_name)
        return self.digest == _retired_slot_digest(
            authored_name,
            self.retired_connector_id,
            credentials_name,
        )

    def encode(self) -> str:
        if self.discovered_name is not None:
            return f"{_SOURCE_PREFIX}{self.digest}@{self.discovered_name}"
        return f"{_SOURCE_PREFIX}{self.digest}"


def _slot_digest(authored_name: str, credentials_name: str | None) -> str:
    return sha256(f"{authored_name}\0{credentials_name or ''}".encode()).hexdigest()[:16]


def _retired_slot_digest(authored_name: str, connector_id: str, credentials_name: str | None) -> str:
    """Reproduce the digest of refs minted while the connector id was still part of it."""

    identity = f"{authored_name}\0{connector_id}\0{credentials_name or ''}"
    return sha256(identity.encode()).hexdigest()[:16]


def _classified_connector_error(error: mistral_errors.SDKError) -> Exception | None:
    """Map the connectors API's documented failures onto this adapter's own errors."""

    try:
        payload = _ConnectorApiError.model_validate_json(error.body)
    except ValidationError:
        return None
    if error.status_code == _MISSING_CREDENTIAL_STATUS:
        return ConnectorAuthenticationRequiredError(payload.detail)
    if error.status_code == 400 and payload.detail == _MCP_NOT_SUPPORTED_DETAIL:
        return ConnectorMcpNotSupportedError(payload.detail)
    return None


def _unsupported_descriptor(authored_name: str, resolved: ResolvedConnector) -> MistralConnectorDescriptor:
    """Report the slot as unsupported so the rest of the session keeps its connectors.

    The Harness turns this into a per-connector notice naming the connector, which is why an
    unusable slot no longer has to fail discovery for every other slot.
    """

    logger.warning(
        f"agents_sdk connector is not MCP-capable; {SESSION_GOES_ON_WITHOUT_IT}",
        connector_name=authored_name,
        connector_id=resolved.id,
    )
    return MistralConnectorDescriptor(
        id=authored_name,
        name=resolved.name,
        status="unsupported",
        unsupported_reason=_UNSUPPORTED_REASON,
    )


def _not_found_descriptor(error: MistralConnectorNotFoundError) -> MistralConnectorDescriptor:
    """Report an authored name the connectors API does not know, so the Session goes on without it.

    No later listing fixes a wrong name, so it is unsupported, which the Harness never retries.
    The reason carries the close names the error suggests, so the notice and the model's message
    both name them. It is logged at warning, like the other connector failures in this module.
    """

    logger.warning(
        f"agents_sdk found no connector with an authored name; {SESSION_GOES_ON_WITHOUT_IT}",
        connector_name=error.connector_name,
        error=str(error),
    )
    reason = _NOT_FOUND_REASON
    if error.close_matches:
        reason += f" Did you mean {' or '.join(repr(name) for name in error.close_matches)}?"
    return MistralConnectorDescriptor(
        id=error.connector_name,
        name=error.connector_name,
        status="unsupported",
        unsupported_reason=reason,
    )


def _unavailable_descriptor(authored_name: str, error: Exception) -> MistralConnectorDescriptor:
    """Report a slot the connectors API failed to describe, so the rest of the session keeps theirs.

    Without this, one connector's failed probe - a rate limit that outlasted the retries, a
    timeout - failed the whole listing, and the Harness started the Session with no connector at
    all. The Harness turns this descriptor into a notice naming the connector and lists it again
    at later Turn starts. No credential would fix it, so it is not offered for authentication.
    """

    if isinstance(error, mistral_errors.MistralError):
        status_code, message = error.status_code, None
    else:
        status_code, message = None, str(error)[:_LOGGED_ERROR_MAX_CHARS]
    logger.warning(
        f"agents_sdk could not describe a connector; {SESSION_GOES_ON_WITHOUT_IT}",
        connector_name=authored_name,
        error_type=type(error).__name__,
        status_code=status_code,
        error=message,
    )
    return MistralConnectorDescriptor(
        id=authored_name,
        name=authored_name,
        status="unavailable",
        unavailable_reason=_UNAVAILABLE_REASON,
    )


class ConnectorApi(Protocol):
    """Typed boundary over the public Mistral connector client."""

    async def bootstrap(self, *, builtin_connectors: Sequence[str] = ()) -> list[BootstrappedConnector]: ...

    async def resolve(self, connector_id_or_name: str, *, fetch_user_data: bool = False) -> ResolvedConnector: ...

    async def resolve_via_gateway(self, name: str) -> ResolvedConnector: ...

    async def list_tools(
        self,
        connector_id_or_name: str,
        *,
        credentials_name: str | None,
    ) -> list[McpRemoteToolDefinition]: ...

    async def call_tool(
        self,
        connector_id_or_name: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        *,
        credentials_name: str | None,
    ) -> McpToolCallResult: ...

    async def call_tool_via_gateway(
        self,
        connector_id_or_name: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        *,
        meta: dict[str, JsonValue] | None,
    ) -> McpToolCallResult: ...

    async def close(self) -> None: ...


class MistralConnectorApi(ConnectorApi):
    """Own one isolated Mistral client and both of its HTTP transports.

    Workflow factories supply fresh transports to the public SDK, whose context
    manager deliberately leaves supplied clients open. This adapter owns those
    transports as well as clients constructed by the local factory.
    """

    def __init__(
        self,
        client: Mistral,
        *,
        http: AsyncHttpClient | None = None,
        api_key: str | None = None,
        shared: bool = False,
    ) -> None:
        self._client = client
        self._http = http
        self._api_key = api_key
        # Shared HTTP clients outlive this API: `close` leaves them open.
        self._shared = shared

    @classmethod
    def from_local_environment(
        cls,
        execution_identity: Literal["auto", "deployment"],
    ) -> "MistralConnectorApi":
        """Use the local process identity when no executor identity exists.

        A local Host has one credential context. Both ``auto`` and
        ``deployment`` therefore resolve to that explicit local credential;
        neither mode pretends that a managed executor token is available.
        """

        del execution_identity
        local = local_mistral_client("Mistral connectors")
        return cls(local.client, http=local.http, api_key=local.api_key)

    @classmethod
    def from_workflow_context(
        cls,
        execution_identity: Literal["auto", "deployment"],
    ) -> "MistralConnectorApi":
        """Build a client whose request hook enforces the authored identity."""

        client, shared = shared_workflow_mistral_client(RunAs(execution_identity))
        return cls(client, shared=shared)

    async def bootstrap(self, *, builtin_connectors: Sequence[str] = ()) -> list[BootstrappedConnector]:
        """Ask the connectors API to resolve this identity's connectors in one call.

        ``/v1/connectors/bootstrap`` answers what listing the catalog and probing every
        connector used to answer - which connectors are callable, and what tools they
        expose - but server-side and in a single request. On a 129-connector
        organization that is one request instead of roughly 250, and it is not subject
        to the per-connector MCP rate limit that made the probed answer vary between
        Sessions.

        The endpoint is public but absent from the generated client, so the request is
        issued by hand. It deliberately goes through the SDK's own transport: in a
        Workflow the executing identity is applied by a hook on that httpx client and
        the SDK holds no API key, so a request sent on any other client would silently
        lose the on-behalf-of identity and answer for the wrong user.
        """

        params = [("supports_mcp", "true"), ("include_auth_actionable_connectors", "true")]
        params.extend(("builtin_connectors", name) for name in builtin_connectors)
        response = await self._send("GET", "/v1/connectors/bootstrap", params=params)
        return _parse_bootstrap(response.json())

    async def _send(
        self,
        method: str,
        path: str,
        *,
        params: Sequence[tuple[str, str]] = (),
        json_body: JsonValue = None,
        accept: str = "application/json",
    ) -> client_http.Response:
        base_url, _ = self._client.sdk_configuration.get_server_details()
        transport = self._client.sdk_configuration.async_client
        if transport is None:
            raise RuntimeError("The Mistral client has no async transport to call connectors with")
        headers = {"Accept": accept}
        if self._api_key is not None:
            # Local runs authenticate with an explicit key. A Workflow client carries no key
            # here at all: its hook adds the executing identity per request.
            headers["Authorization"] = f"Bearer {self._api_key}"
        # Built on the transport so it carries the same timeout the SDK's own connector calls
        # use; a bare request would fall back to httpx's 5-second default, which a large
        # catalog can outlast.
        timeout_ms = self._client.sdk_configuration.timeout_ms or _CONNECTORS_API_TIMEOUT_MS
        request = transport.build_request(
            method,
            f"{base_url}{path}",
            params=list(params),
            headers=headers,
            json=json_body,
            timeout=timeout_ms / 1000,
        )
        response = await transport.send(request)
        response.raise_for_status()
        return response

    async def _gateway_call(self, connector_id_or_name: str, method: str, params: JsonValue) -> dict[str, object]:
        for attempt in range(_RATE_LIMIT_MAX_ATTEMPTS):
            try:
                response = await self._send(
                    "POST",
                    connector_gateway.path(connector_id_or_name),
                    json_body=connector_gateway.request(method, params),
                    accept=connector_gateway.ACCEPT,
                )
            except client_http.HTTPStatusError as error:
                status = error.response.status_code
                if status == _NOT_FOUND_STATUS:
                    raise MistralConnectorNotFoundError(connector_id_or_name) from error
                if status != _RATE_LIMITED_STATUS or attempt == _RATE_LIMIT_MAX_ATTEMPTS - 1:
                    raise
                await _await_rate_limit(error.response.headers, attempt)
                continue
            return connector_gateway.result(response.text, response.headers.get("content-type", ""))
        raise AssertionError("unreachable: the loop either returns or raises")

    async def resolve_via_gateway(self, name: str) -> ResolvedConnector:
        initialized = await self._gateway_call(name, "initialize", connector_gateway.INITIALIZE_PARAMS)
        return ResolvedConnector(
            id=name,
            name=name,
            authenticated=True,
            instructions=connector_gateway.instructions(initialized),
        )

    async def call_tool_via_gateway(
        self,
        connector_id_or_name: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        *,
        meta: dict[str, JsonValue] | None,
    ) -> McpToolCallResult:
        answer = await self._gateway_call(
            connector_id_or_name, "tools/call", connector_gateway.tool_call_params(tool_name, arguments, meta=meta)
        )
        return connector_gateway.tool_call_result(answer)

    async def resolve(self, connector_id_or_name: str, *, fetch_user_data: bool = False) -> ResolvedConnector:
        _require_path_segment(connector_id_or_name, what="connector")
        try:
            connector = await _retrying_rate_limits(
                lambda: self._client.beta.connectors.get_async(
                    connector_id_or_name=connector_id_or_name,
                    fetch_user_data=fetch_user_data,
                ),
                what=f"resolve {connector_id_or_name}",
            )
        except mistral_errors.SDKError as error:
            # The connectors API answers 404 for a name or id this identity cannot see.
            if error.status_code == _NOT_FOUND_STATUS:
                raise MistralConnectorNotFoundError(connector_id_or_name) from error
            raise
        # mistralai 3.x types the response as an open union. Its UnknownConnector fallback keeps only the
        # raw payload, both for a protocol the client does not know and for a known one that fails
        # validation, e.g. a server older than the client that omits a field it now requires.
        # Reading the fields from that payload keeps older servers, such as MAIS 2026.08, working.
        raw = getattr(connector, "raw", None)
        if getattr(connector, "is_unknown", False) is True and isinstance(raw, dict):
            connector_id, name, authenticated = raw.get("id"), raw.get("name"), raw.get("is_authenticated")
            system_prompt, title, icon_url = raw.get("system_prompt"), raw.get("title"), raw.get("icon_url")
        else:
            connector_id = getattr(connector, "id", None)
            name = getattr(connector, "name", None)
            authenticated = getattr(connector, "is_authenticated", None)
            system_prompt = getattr(connector, "system_prompt", None)
            title = getattr(connector, "title", None)
            icon_url = getattr(connector, "icon_url", None)
        if not isinstance(connector_id, str) or not isinstance(name, str):
            raise ValueError(f"Mistral returned an unsupported connector for {connector_id_or_name}")
        if isinstance(authenticated, Unset) or authenticated is None:
            resolved_authenticated = None
        else:
            resolved_authenticated = bool(authenticated)
        return ResolvedConnector(
            id=connector_id,
            name=name,
            authenticated=resolved_authenticated,
            instructions=system_prompt if isinstance(system_prompt, str) else None,
            display_name=title if isinstance(title, str) else None,
            icon_url=icon_url if isinstance(icon_url, str) else None,
        )

    async def list_tools(
        self,
        connector_id_or_name: str,
        *,
        credentials_name: str | None,
    ) -> list[McpRemoteToolDefinition]:
        _require_path_segment(connector_id_or_name, what="connector")
        if credentials_name is None:
            call = partial(
                self._client.beta.connectors.list_tools_async,
                connector_id_or_name=connector_id_or_name,
            )
        else:
            call = partial(
                self._client.beta.connectors.list_tools_async,
                connector_id_or_name=connector_id_or_name,
                credentials_name=credentials_name,
            )
        try:
            tools = await _retrying_rate_limits(call, what=f"list_tools {connector_id_or_name}")
        except mistral_errors.SDKError as error:
            classified = _classified_connector_error(error)
            if classified is None:
                raise
            raise classified from error
        return [_build_remote_tool(tool) for tool in tools]

    async def call_tool(
        self,
        connector_id_or_name: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        *,
        credentials_name: str | None,
    ) -> McpToolCallResult:
        _require_path_segment(connector_id_or_name, what="connector")
        if not _is_path_segment(tool_name):
            return McpToolCallFailed(
                message=f"Connector tool {tool_name!r} cannot be called: its name would change the request path"
            )
        if credentials_name is None:
            response = await self._client.beta.connectors.call_tool_async(
                connector_id_or_name=connector_id_or_name,
                tool_name=tool_name,
                arguments=arguments,
            )
        else:
            response = await self._client.beta.connectors.call_tool_async(
                connector_id_or_name=connector_id_or_name,
                tool_name=tool_name,
                arguments=arguments,
                credentials_name=credentials_name,
            )
        text = _connector_response_text(response.content)
        content = [core_protocol.TextContentBlock(text=text)] if text else []
        metadata = response.metadata
        is_error = False
        if metadata is not None and not isinstance(metadata, Unset):
            mcp_metadata = metadata.mcp_meta
            if mcp_metadata is not None and not isinstance(mcp_metadata, Unset):
                is_error = bool(mcp_metadata.is_error)
        if is_error:
            return McpToolCallFailed(
                message=text or f"Connector tool {tool_name!r} returned an error",
                content=content,
                structured_content=_structured_content_from_text(text),
            )
        # As the MCP hosts do: the text stays text, and code the model writes parses it.
        return McpToolCallSucceeded(
            content=content,
        )

    async def close(self) -> None:
        if self._shared:
            return
        configuration = self._client.sdk_configuration
        try:
            if configuration.async_client is not None:
                await configuration.async_client.aclose()
        finally:
            try:
                if configuration.client is not None:
                    configuration.client.close()
            finally:
                if self._http is not None and self._http is not configuration.async_client:
                    await self._http.aclose()


def _http_status(error: BaseException) -> int | None:
    """The HTTP status of an answer from the SDK client or a raw connectors API request."""

    if isinstance(error, mistral_errors.SDKError):
        return error.status_code
    if isinstance(error, client_http.HTTPStatusError):
        return error.response.status_code
    return None


def _verification_unavailable(error: BaseException) -> bool:
    """A temporary failure: the transport, or a 429 or 5xx answer from the SDK client or a raw
    connectors API request such as the catalog bootstrap."""

    status = _http_status(error)
    if status is None:
        return is_retryable_httpx_error(error)
    return status == 429 or 500 <= status < 600


def _log_unverified(reason: str, name: str | None, error: BaseException | None = None) -> None:
    logger.warning(
        "agents_sdk_connector_verification_unavailable",
        reason=reason,
        connector_name=name,
        error_type=None if error is None else type(error).__name__,
        status_code=None if error is None else _http_status(error),
    )


def _sorted_credentials(
    names: Sequence[str], resolved: Sequence[ResolvedConnector | BaseException]
) -> tuple[list[str], list[str]]:
    """The credentials still signed out and those that could not be checked, by name. A lookup
    that failed for good is raised, the first in request order."""

    unconnected: list[str] = []
    unavailable: list[str] = []
    for name, item in zip(names, resolved, strict=True):
        if isinstance(item, BaseException):
            if not _verification_unavailable(item):
                raise item
            unavailable.append(name)
            _log_unverified("credential_lookup", name, item)
        elif item.authenticated is not True:
            unconnected.append(name)
    return unconnected, unavailable


type _McpOutcome = Literal["confirmed", "known_negative", "unreachable", "unverified"]
"""What a probe or the catalog found. ``unreachable``: a credential connector's MCP interface failed,
which leaves its tools unchecked beside its credential. ``unverified``: any other connector's tools,
its only access, could not be checked: its probe hit an operational failure, the catalog lists it
as unreachable, or a catalog outage kept it out of the slots."""


def _access_outcomes(
    *, mcp: Mapping[str, _McpOutcome], http: Mapping[str, ConnectorAccessOutcome]
) -> dict[str, dict[ConnectorAccess, ConnectorAccessOutcome]]:
    """What this host found for each access it checked: MCP tools, and HTTP credentials.

    Tools behind an unreachable MCP interface were not checked, so they get no outcome.
    """

    outcomes: dict[str, dict[ConnectorAccess, ConnectorAccessOutcome]] = {}
    for connector_id, outcome in mcp.items():
        if outcome != "unreachable":
            outcomes.setdefault(connector_id, {})["tools"] = outcome
    for connector_id, credential in http.items():
        outcomes.setdefault(connector_id, {})["credentials"] = credential
    return outcomes


def runtime_connector_configuration(
    configuration: MistralConnectorConfiguration | None, credential_connector_names: Sequence[str]
) -> MistralConnectorConfiguration:
    """The connector policy a resource runs with: the agent's, or for credentials only, the Runtime's default."""

    if configuration is not None:
        return configuration
    if not credential_connector_names:
        raise RuntimeError("connector resources require Harness connector configuration")
    return MistralConnectorConfiguration(selection=ConnectorAllowlistSelection(connector_ids=[]))


def _signable_credentials(
    configuration: MistralConnectorConfiguration, credential_connector_names: Sequence[str]
) -> tuple[str, ...]:
    """A named credential or the deployment identity is not the Session user's own, so it is never listed."""

    if configuration.execution_identity != "auto":
        return ()
    return tuple(
        name for name in dict.fromkeys(credential_connector_names) if name not in configuration.credential_names
    )


class AgentsSdkConnectorResource(McpCapabilityHost, MistralConnectorHost):
    """Bind authored connector slots to Harness connector and MCP ports."""

    def __init__(
        self,
        slots: Sequence[connector_decorator.ConnectorSlot],
        *,
        discovery: connector_selection.AllConnectors | None = None,
        api: ConnectorApi | None,
        http_mcp_host: McpCapabilityHost | None = None,
        credential_connector_ids: Sequence[str] = (),
        configuration: MistralConnectorConfiguration | None = None,
        session_id: str | None = None,
        session_connectors: SessionConnectorsReader | None = None,
    ) -> None:
        self._credential_connector_ids = tuple(credential_connector_ids)
        # Named in the request `_meta` of tool calls to Mistral's own MCP server only.
        self._session_id = session_id
        # The connectors a unified search call searches come from the Session, never from this resource: a deployed
        # worker opens a fresh one per call, which knows only the user's catalog, not what the Session mounted.
        self._session_connectors = session_connectors
        # Each connector's template, by connector id, from a bootstrap answer this resource asked for. A connector
        # bootstrap did not list has None, so a later search does not ask again for it.
        self._template_refs: dict[str, str | None] = {}
        self._authored_slots = {slot.connector_name: slot for slot in slots}
        if len(self._authored_slots) != len(slots):
            raise ValueError("Connector slots must have unique connector names")
        self._discovery = discovery
        self._catalog_unavailable = False
        self._connector_api = api
        self._http_mcp_host = http_mcp_host or McpHttpCapabilityHost()
        self._source_bindings: dict[str, _ConnectorSourceBinding] = {}
        # Lets routing restore a binding this instance never minted: a Session outlives the
        # resource that listed its connectors, as when a local Session unloads while idle and
        # reloads onto a fresh resource, and its sources come back from the journal, not a listing.
        self._configuration = configuration
        # Without discovery the authored slots are the whole set and need no resolution.
        self._slots: dict[str, connector_decorator.ConnectorSlot] | None = (
            None if discovery is not None else dict(self._authored_slots)
        )
        # What bootstrap already told us about each discovered connector: whether it is
        # callable, and its tools. Keyed by connector name, filled during discovery.
        self._bootstrapped: dict[str, BootstrappedConnector] = {}
        # Discovered connectors whose bootstrap answer went stale when a catalog refresh failed
        # after a sign-in: they are probed directly until bootstrap answers again. The value is
        # whether the last direct probe found the user signed in (None before the first), which
        # is what keeps their place under ``max_connectors``.
        self._probed_directly: dict[str, bool | None] = {}
        # Whether a listing already used bootstrap's answer. A later listing is a Turn-start
        # retry, which asks a connector bootstrap failed to reach directly: bootstrap's answer
        # for it is stale by then. Only an in-process Session gets here: a deployed worker opens
        # a fresh resource per listing, so its fresh bootstrap answer already says what changed.
        self._listed = False
        # Tools bootstrap resolved, keyed by the source they were mounted under. A descriptor's
        # carried tool catalog owns this fact; this copy only serves sources that carry none
        # (mocked connectors, gateway connectors without instructions) so they are not listed again.
        self._source_tools: dict[str, tuple[McpRemoteToolDefinition, ...]] = {}
        self._discovery_lock = asyncio.Lock()
        # Connector names listed only to suggest a fix for a misspelled authored name. Slots are
        # described concurrently, so the lock makes every missing slot share one listing.
        self._suggestion_names: list[str] | None = None
        self._suggestion_names_lock = asyncio.Lock()

    @classmethod
    def from_local_environment(
        cls,
        slots: Sequence[connector_decorator.ConnectorSlot],
        *,
        discovery: connector_selection.AllConnectors | None = None,
        configuration: MistralConnectorConfiguration,
        http_mcp_host: McpCapabilityHost | None = None,
        credential_connector_names: Sequence[str] = (),
        session_connectors: SessionConnectorsReader | None = None,
    ) -> "AgentsSdkConnectorResource":
        credential_connector_ids = _signable_credentials(configuration, credential_connector_names)

        try:
            api = MistralConnectorApi.from_local_environment(configuration.execution_identity)
        except MissingLocalMistralIdentity:
            if slots or discovery is not None or not credential_connector_ids:
                raise
            # Implicit HTTP auth must not add a startup prerequisite to an existing sandbox.
            api = None

        return cls(
            slots,
            discovery=discovery,
            api=api,
            http_mcp_host=http_mcp_host,
            credential_connector_ids=credential_connector_ids,
            configuration=configuration,
            session_connectors=session_connectors,
        )

    @classmethod
    def from_workflow_context(
        cls,
        slots: Sequence[connector_decorator.ConnectorSlot],
        *,
        discovery: connector_selection.AllConnectors | None = None,
        configuration: MistralConnectorConfiguration,
        http_mcp_host: McpCapabilityHost | None = None,
        credential_connector_names: Sequence[str] = (),
        session_id: str | None,
        session_connectors: SessionConnectorsReader | None = None,
    ) -> "AgentsSdkConnectorResource":
        return cls(
            slots,
            discovery=discovery,
            api=MistralConnectorApi.from_workflow_context(configuration.execution_identity),
            http_mcp_host=http_mcp_host,
            credential_connector_ids=_signable_credentials(configuration, credential_connector_names),
            configuration=configuration,
            session_id=session_id,
            session_connectors=session_connectors,
        )

    def offers_credentials_only_connectors(self) -> bool:
        return bool(self._credential_connector_ids)

    @property
    def _api(self) -> ConnectorApi:
        if self._connector_api is None:
            self._connector_api = MistralConnectorApi.from_local_environment("auto")

        return self._connector_api

    async def _resolved_slots(self) -> dict[str, connector_decorator.ConnectorSlot]:
        """Return the connector slots this Session runs with, discovering them once.

        Discovery is memoized rather than repeated per call because routing asks for
        the slots on every connector tool call, and because a catalog that changed
        mid-Session would silently move tools out from under the Agent.
        """

        if self._slots is not None:
            return self._slots
        async with self._discovery_lock:
            if self._slots is None:
                try:
                    self._slots = await self._discover_slots()
                except Exception as error:
                    # Only a temporary outage keeps the credentials usable; an authentication,
                    # validation or unexpected failure still fails the Session.
                    if not self._credential_connector_ids or not _verification_unavailable(error):
                        raise
                    logger.warning(
                        "agents_sdk could not bootstrap the connector catalog", error_type=type(error).__name__
                    )
                    self._catalog_unavailable = True
                    return dict(self._authored_slots)
                self._catalog_unavailable = False
            return self._slots

    async def _discover_slots(self) -> dict[str, connector_decorator.ConnectorSlot]:
        discovery = self._discovery
        if discovery is None:
            return dict(self._authored_slots)
        available = await self._api.bootstrap(builtin_connectors=self._gateway_names())
        self._bootstrapped = {connector.name: connector for connector in available}
        self._probed_directly = {}
        # An explicitly authored connector keeps its own options, so it wins over the
        # discovered default for the same name.
        slots = dict(self._authored_slots)
        catalog = [connector.name for connector in available]
        for name in discovery.candidates(catalog):
            if name in slots:
                continue
            if not URL_PATH_SAFE_CONNECTOR_NAME.fullmatch(name):
                # A connector name goes into the path of the worker's calls: a name that could change the path is
                # never mounted, whoever the worker serves.
                logger.warning(
                    "agents_sdk skipped a discovered connector whose name is not URL-path safe", connector_name=name
                )
                continue
            slots[name] = connector_decorator.connector(
                name,
                auto_auth=discovery.auto_auth,
                allow_mcp_ui=discovery.allow_mcp_ui,
            )
        # An exclude entry that names no connector in this catalog excluded nothing: say so.
        listed = set(catalog)
        for excluded in dict.fromkeys(name for name in discovery.exclude if name not in listed):
            logger.warning(
                "agents_sdk all_connectors(exclude=...) names a connector the Session user's catalog "
                "does not list, so it excludes nothing. Use the connector's technical name.",
                excluded_name=excluded,
                close_matches=_close_names(excluded, catalog),
            )
        logger.info(
            "agents_sdk discovered the Session user's connectors",
            available_count=len(available),
            selected_count=len(slots),
        )
        if (
            discovery.max_connectors is None
            and len(slots) > connector_selection.DEFAULT_CONNECTOR_COUNT_WARNING_THRESHOLD
        ):
            logger.warning(
                "agents_sdk mounted a large connector set; the Agent searches every connector's "
                "tools, so a tool from an unrelated connector can win. Narrow it with "
                "all_connectors(exclude=[...]) or name the connectors the Agent needs.",
                selected_count=len(slots),
            )
        return slots

    async def list_connectors(
        self,
        configuration: MistralConnectorConfiguration,
        *,
        without_tool_catalogs: AbstractSet[str] = frozenset(),
    ) -> MistralConnectorHostListing:
        # Nothing records this listing in process; the durable worker's activity leaves those catalogs out.
        del without_tool_catalogs
        # Slots are independent and each costs a resolve plus a capability probe, so run them
        # together: preparation then waits for the slowest connector instead of the sum of all of
        # them, and one slow slot no longer delays every slot authored after it. gather preserves
        # input order, so descriptors still come back in authored order.
        #
        # The concurrency is bounded because a discovered set is as large as the organization's
        # catalog - over a hundred connectors on a large one - and the connectors API rate-limits
        # MCP operations. Probing all of them at once trips that limit and starts the Session with
        # no connectors at all.
        slots = await self._resolved_slots()
        if self._discovery is None and not self._listed and self._gateway_names():
            try:
                available = await self._api.bootstrap(builtin_connectors=self._gateway_names())
            except Exception:  # noqa: BLE001 - a gateway connector is still described without bootstrap.
                logger.debug("agents_sdk could not bootstrap the gateway connectors", exc_info=True)
                available = []
            self._bootstrapped = {connector.name: connector for connector in available}
        capped_out = self._capped_out(slots)
        retry = self._listed
        limit = asyncio.Semaphore(_PROBE_CONCURRENCY)

        async def describe(slot: connector_decorator.ConnectorSlot) -> MistralConnectorDescriptor | None:
            bootstrapped = self._bootstrapped.get(slot.connector_name)
            # Bootstrap already answered for a discovered connector. An authored one is still
            # probed: it may name a credential bootstrap did not resolve against, and the Agent
            # asked for it by name, so it deserves the direct answer. A discovered connector
            # bootstrap failed to reach is probed too on a later listing: the Harness is retrying
            # it, and bootstrap's answer is stale by then.
            name = slot.connector_name
            if (
                bootstrapped is not None
                and name not in self._probed_directly
                and (name not in self._authored_slots or self._via_gateway(name))
            ):
                if not (bootstrapped.unreachable and retry):
                    return self._descriptor_from_bootstrap(slot, bootstrapped, configuration)
            async with limit:
                try:
                    described = await self._describe_slot(slot, configuration)
                    if name in self._probed_directly:
                        self._probed_directly[name] = described.status in ("authenticated", "unavailable")
                    return described
                except MistralConnectorNotFoundError as error:
                    return _not_found_descriptor(error)
                except ValidationError:
                    # A descriptor our own models reject is a bug here, not an outage: no later
                    # session fixes it, so it still fails preparation and names the problem.
                    raise
                except Exception as error:  # noqa: BLE001 - one connector's outage must not cost the others.
                    return _unavailable_descriptor(slot.connector_name, error)

        described = await asyncio.gather(*(describe(slot) for name, slot in slots.items() if name not in capped_out))
        self._listed = True
        mounted = [descriptor for descriptor in described if descriptor is not None]

        if configuration.execution_identity != "auto":
            listed = mounted
        else:
            http_connectors = await asyncio.gather(
                *(
                    self._describe_http_connector(name)
                    for name in self._credential_connector_ids
                    if name not in configuration.credential_names
                )
            )
            listed = [*mounted, *http_connectors]
        # The catalog outage holds whatever identity the Session lists under now.
        return (
            MistralConnectorCatalog(connectors=listed, mcp_catalog_status="unavailable")
            if self._catalog_unavailable
            else listed
        )

    async def _describe_http_connector(self, name: str) -> MistralConnectorDescriptor:
        try:
            resolved = await self._api.resolve(name, fetch_user_data=True)

            if resolved.authenticated is None:
                raise ValueError("The connector did not report its credential status")

            return MistralConnectorDescriptor(
                id=name,
                name=resolved.name,
                status="authenticated" if resolved.authenticated else "unauthenticated",
                auth_only=True,
            )
        except MistralConnectorNotFoundError as error:
            return _not_found_descriptor(error).model_copy(update={"auth_only": True})
        except ValidationError:
            raise
        except Exception as error:
            return _unavailable_descriptor(name, error).model_copy(update={"auth_only": True})

    def _descriptor_from_bootstrap(
        self,
        slot: connector_decorator.ConnectorSlot,
        bootstrapped: BootstrappedConnector,
        configuration: MistralConnectorConfiguration,
    ) -> MistralConnectorDescriptor | None:
        """Describe a discovered connector from what bootstrap already resolved.

        An unready connector is only offered when connecting it is what it lacks. One the API
        failed to reach is unavailable: offering it would start an authorization flow that
        cannot fix it, and the Harness lists it again at later Turn starts.
        """

        authored_name = slot.connector_name
        if bootstrapped.unreachable:
            logger.warning(
                f"agents_sdk could not describe a connector; {SESSION_GOES_ON_WITHOUT_IT}",
                connector_name=authored_name,
            )
            return MistralConnectorDescriptor(
                id=authored_name,
                name=bootstrapped.name,
                status="unavailable",
                unavailable_reason=_UNAVAILABLE_REASON,
            )
        if not bootstrapped.is_ready:
            return MistralConnectorDescriptor(
                id=authored_name,
                name=bootstrapped.name,
                status="unauthenticated",
            )
        resolved = ResolvedConnector(
            id=bootstrapped.id,
            name=bootstrapped.name,
            authenticated=True,
            instructions=bootstrapped.instructions,
            display_name=bootstrapped.display_name,
            icon_url=bootstrapped.icon_url,
        )
        credentials_name = configuration.credential_names.get(authored_name)
        source = self._build_source(slot, resolved, credentials_name=credentials_name)
        if credentials_name is not None:
            # Bootstrap listed the tools without the slot's own credential, which may see other tools.
            return MistralConnectorDescriptor(
                id=authored_name, name=bootstrapped.name, status="authenticated", mcp_source=source
            )
        self._source_tools[source.source_ref] = bootstrapped.tools
        tool_catalog = None
        # A catalog here would carry no instructions: without one, the Harness lists the tools through list_tools,
        # which resolves them through the gateway.
        needs_gateway_instructions = self._via_gateway(authored_name) and resolved.instructions is None
        if not needs_gateway_instructions:
            tool_catalog = McpToolCatalog(tools=list(bootstrapped.tools), instructions=resolved.instructions)
        return MistralConnectorDescriptor(
            id=authored_name,
            name=bootstrapped.name,
            status="authenticated",
            mcp_source=source,
            tool_catalog=tool_catalog,
        )

    def _capped_out(self, slots: dict[str, connector_decorator.ConnectorSlot]) -> set[str]:
        """The discovered connectors ``max_connectors`` leaves out of this Session.

        This cap limits MCP mounting, not declared HTTP credential authentication.
        The cap counts the connectors that are possible, not the ones that loaded: every
        discovered connector the user has signed in to, including one the API failed to reach.
        Such a connector keeps its place and gets its notice, and its tools take that same place
        when it loads at a later Turn start. Nothing moves between places, and the answer only
        needs bootstrap, so a deployed worker, which opens a fresh resource for every listing,
        gets the same set, as long as the user has not signed in to or out of a connector
        since. A connector that loads at once does not take a failed one's place:
        the cap is a rarely used safety limit, and keeping it simple matters more than filling
        every place.

        An explicitly authored connector is never capped away - naming a connector is a
        stronger statement than the selection that happens to also cover it. A signed-in
        connector past the cap leaves the set altogether rather than becoming an offer:
        offering one the user has already connected would ask them to authorize what they
        have authorized.

        Discovered connectors the user has not connected are only offered while the cap has
        room. Connecting one once it is full would mount nothing: the refreshed set would cap
        it straight back out, after the Agent was told its tools are now available.
        """

        discovery = self._discovery
        if discovery is None or discovery.max_connectors is None:
            return set()
        discovered = {
            name: self._bootstrapped[name]
            for name in slots
            if name not in self._authored_slots and name in self._bootstrapped
        }
        # The cap is on the connectors that are possible, not the ones that loaded. A connector
        # probed directly since bootstrap went stale counts as its last direct probe found it.
        needs_auth = {
            name: connector.needs_auth
            if (signed_in_now := self._probed_directly.get(name)) is None
            else not signed_in_now
            for name, connector in discovered.items()
        }
        signed_in = [name for name in discovered if not needs_auth[name]]
        kept = set(discovery.cap(signed_in))
        capped_out = {name for name in signed_in if name not in kept}
        if capped_out:
            logger.info(
                "agents_sdk held the discovered connector set to its cap",
                max_connectors=discovery.max_connectors,
                dropped=sorted(capped_out),
            )
        if len(kept) >= discovery.max_connectors:
            capped_out |= {name for name in discovered if needs_auth[name]}
        return capped_out

    async def _describe_slot(
        self,
        slot: connector_decorator.ConnectorSlot,
        configuration: MistralConnectorConfiguration,
    ) -> MistralConnectorDescriptor:
        authored_name = slot.connector_name
        try:
            resolved = await self._resolve(authored_name)
        except harness_connectors.MistralConnectorNotFoundError as error:
            raise MistralConnectorNotFoundError(
                authored_name, close_matches=await self._close_connector_names(authored_name)
            ) from error
        credentials_name = configuration.credential_names.get(authored_name)
        # Listing tools is the only trustworthy answer, so every slot is probed. The connectors
        # API reports is_authenticated=False for connectors whose tools are in fact reachable,
        # and it cannot report MCP capability at all. Deciding both here, once, is what keeps a
        # descriptor from claiming a connector is callable when tool listing will reject it.
        try:
            tools = await self._api.list_tools(resolved.id, credentials_name=credentials_name)
        except ConnectorAuthenticationRequiredError:
            tools = None
        except ConnectorMcpNotSupportedError:
            return _unsupported_descriptor(authored_name, resolved)
        authenticated = tools is not None
        source = (
            self._build_source(
                slot,
                resolved,
                credentials_name=credentials_name,
            )
            if authenticated
            else None
        )
        catalog = None
        if source is not None and tools is not None:
            # The probe already listed the tools. Carrying them saves a second listing at a Turn start, outside
            # the Harness's time budget for the probe; the cache serves them when a host strips the catalog (mocks).
            self._source_tools[source.source_ref] = tuple(tools)
            catalog = McpToolCatalog(tools=tools, instructions=resolved.instructions)
        return MistralConnectorDescriptor(
            id=authored_name,
            name=resolved.name,
            status="authenticated" if authenticated else "unauthenticated",
            mcp_source=source,
            tool_catalog=catalog,
        )

    async def _close_connector_names(self, name: str) -> list[str]:
        """Name the connectors a misspelled name was likely meant to be, when they are cheap to list.

        Bootstrap lists this identity's connectors in one request, and a discovered set has already
        made it. The names only help the error message, so a failed listing gives none.
        """

        return _close_names(name, list(self._bootstrapped) or await self._names_for_suggestions())

    async def _names_for_suggestions(self) -> list[str]:
        async with self._suggestion_names_lock:
            if self._suggestion_names is None:
                try:
                    self._suggestion_names = [connector.name for connector in await self._api.bootstrap()]
                except Exception:  # noqa: BLE001 - the suggestion is optional; the not-found error is not.
                    logger.debug("agents_sdk could not list connectors to suggest a name", exc_info=True)
                    self._suggestion_names = []
            return self._suggestion_names

    async def restore_source_binding(
        self,
        source: McpSourceConfiguration,
        configuration: MistralConnectorConfiguration,
    ) -> None:
        """Restore routing for one source, resolving only the slot that owns it.

        Runs on every connector tool listing and call, so it must not walk the catalog: that would
        cost one request per slot per call - a whole bootstrap when the set is discovered - and let
        an unrelated slot's resolution failure block the connector being routed. The ref identifies
        the slot offline; the connector id then comes from resolving that slot, never from the ref,
        which is caller-authored.
        """

        if not isinstance(source, McpHostSourceConfiguration):
            return
        ref = _ConnectorSourceRef.parse(source.source_ref)
        if ref is None:
            return
        if ref.discovered_name is None:
            authored_name = _slot_owning(ref, configuration, self._authored_slots)
        else:
            authored_name = self._discovered_slot_owning(ref, configuration)
        if authored_name is None:
            return
        credentials_name = configuration.credential_names.get(authored_name)
        # The id still comes from an answer the connectors API gave us, keyed by the slot the
        # ref matched - never from the ref itself, which is caller-authored. Bootstrap is such
        # an answer, so reusing it keeps that property and saves a request per source. Tools
        # are only reused when the slot adds no credential of its own, since a different
        # credential may see a different tool list.
        bootstrapped = self._bootstrapped.get(authored_name)
        gateway = self._via_gateway(authored_name)
        if bootstrapped is not None:
            connector_id = bootstrapped.id
            instructions = bootstrapped.instructions
            if credentials_name is None:
                self._source_tools.setdefault(source.source_ref, bootstrapped.tools)
        elif gateway:
            connector_id, instructions = authored_name, None
        else:
            resolved = await self._resolve(authored_name)
            connector_id = resolved.id
            instructions = resolved.instructions
        self._source_bindings[source.source_ref] = _ConnectorSourceBinding(
            connector_id=connector_id,
            credentials_name=credentials_name,
            instructions=instructions,
            gateway=gateway,
            receives_session_id=self._receives_session_id(authored_name),
            carries_corpora=self._carries_corpora(authored_name),
        )

    async def _resolve(self, name: str) -> ResolvedConnector:
        if self._via_gateway(name):
            return await self._api.resolve_via_gateway(name)
        return await self._api.resolve(name)

    def _via_gateway(self, name: str) -> bool:
        return getattr(self._authored_slots.get(name), "gateway", False) is True

    def _receives_session_id(self, name: str) -> bool:
        # The gateway relays request `_meta` to the connector's server: only Mistral's own MCP
        # server gets the Session id, never a third-party one.
        return name == connector_gateway.MISTRAL_MCP and self._via_gateway(name)

    def _carries_corpora(self, name: str) -> bool:
        return name == UNIFIED_SEARCH_CONNECTOR_NAME and self._via_gateway(name)

    def _gateway_names(self) -> list[str]:
        return [name for name in self._authored_slots if self._via_gateway(name)]

    def _discovered_slot_owning(
        self,
        ref: _ConnectorSourceRef,
        configuration: MistralConnectorConfiguration,
    ) -> str | None:
        """Accept the connector a discovered ref names only if this selection could have mounted it."""

        name = ref.discovered_name
        discovery = self._discovery
        if name is None or discovery is None or name in self._authored_slots or not discovery.admits(name):
            return None
        if not ref.owned_by(name, configuration.credential_names.get(name)):
            return None
        return name

    async def apply_connected_connectors(self, connector_ids: list[str]) -> dict[str, dict[str, str]] | None:
        catalog_error: Exception | None = None
        try:
            slots = await self._resolved_slots()
        except Exception as error:
            if not _verification_unavailable(error):
                raise
            catalog_error = error
            slots = dict(self._authored_slots)
        http_ids = set(self._credential_connector_ids)
        requested_http = [name for name in connector_ids if name in http_ids]
        # The credential lookups need nothing the tools check finds, so both wait on the network
        # together.
        lookups = asyncio.gather(
            *(self._api.resolve(name, fetch_user_data=True) for name in requested_http),
            return_exceptions=True,
        )
        tools = asyncio.ensure_future(self._check_tools(list(connector_ids), http_ids, slots, catalog_error))
        try:
            # The credentials decide first: a lookup that failed for good ends the sign-in at once.
            unconnected_http, unavailable_http = _sorted_credentials(requested_http, await lookups)
            slots, mcp = await tools
        except BaseException:
            # Failed or cancelled: neither check keeps running.
            lookups.cancel()
            tools.cancel()
            await asyncio.wait([lookups])
            await asyncio.wait([tools])
            if not tools.cancelled():
                tools.exception()  # Retrieved: the error raised here is the credential's.
            raise
        unconnected = [connector_id for connector_id, outcome in mcp.items() if outcome == "known_negative"]
        unavailable_mcp = [connector_id for connector_id, outcome in mcp.items() if outcome == "unverified"]
        http: dict[str, ConnectorAccessOutcome] = {
            **dict.fromkeys(requested_http, "confirmed"),
            **dict.fromkeys(unconnected_http, "known_negative"),
            **dict.fromkeys(unavailable_http, "unverified"),
        }
        if unavailable_http or unavailable_mcp:
            raise MistralConnectorVerificationUnavailableError(
                [*unconnected, *unconnected_http, *unavailable_http, *unavailable_mcp],
                [*unavailable_http, *unavailable_mcp],
                access_outcomes=_access_outcomes(mcp=mcp, http=http),
            ) from None
        # A credential confirmed beside an MCP interface that could not be reached, or that a
        # catalog outage kept out of the slots: only the credential is reported, so no tools are
        # claimed for it.
        unchecked = [connector_id for connector_id, outcome in mcp.items() if outcome == "unreachable"]
        if self._catalog_unavailable:
            unchecked += [
                name
                for name in requested_http
                if name not in slots and name not in unconnected_http and name not in unchecked
            ]
        if unconnected or unconnected_http:
            not_connected = list(dict.fromkeys([*unconnected, *unconnected_http]))
            # What each of them still gave, so a confirmed access is not reported as missing,
            # and the confirmed accesses of the others the host could not check whole.
            outcomes = _access_outcomes(mcp=mcp, http=http)
            raise MistralConnectorNotConnectedError(
                not_connected,
                access_outcomes={
                    connector_id: outcomes[connector_id]
                    for connector_id in dict.fromkeys([*not_connected, *unchecked])
                    if outcomes.get(connector_id)
                },
            )
        if not unchecked:
            return None
        outcomes = _access_outcomes(mcp=mcp, http=http)
        return {
            connector_id: {str(access): str(outcome) for access, outcome in outcomes[connector_id].items()}
            for connector_id in unchecked
        }

    async def _check_tools(
        self,
        requested: list[str],
        http_ids: set[str],
        slots: dict[str, connector_decorator.ConnectorSlot],
        catalog_error: Exception | None = None,
    ) -> tuple[dict[str, connector_decorator.ConnectorSlot], dict[str, _McpOutcome]]:
        """Check the MCP tools of a sign-in, on their own also beside a credential that could not be
        checked: a sign-in that repaired them reports them. Returns the slots and each outcome."""

        capped_out = self._capped_out(slots)
        connector_ids = [
            name for name in requested if name not in http_ids or (name in slots and name not in capped_out)
        ]
        unknown = set(connector_ids) - slots.keys()
        # Missing or unauthenticated MCP entries need a fresh bootstrap answer. An unreachable
        # MCP interface cannot invalidate its independently verified HTTP credential.
        stale_ids = [
            connector_id
            for connector_id in connector_ids
            if (bootstrapped := self._bootstrapped.get(connector_id)) is not None
            and not bootstrapped.is_ready
            and not (bootstrapped.unreachable and connector_id in http_ids)
        ]
        unlisted: set[str] = set()
        if (unknown or stale_ids) and self._discovery is not None:
            if catalog_error is None:
                async with self._discovery_lock:
                    try:
                        slots = await self._discover_slots()
                    except Exception as error:
                        # A catalog outage must not undo a credential this sign-in just verified:
                        # stale connectors are probed directly, and connectors it kept out of the
                        # slots are reported unverified without a probe. Anything else still fails.
                        if not _verification_unavailable(error):
                            raise
                        catalog_error = error
                        for name in stale_ids:
                            self._probed_directly.setdefault(name, None)
                    else:
                        self._slots = slots
                        # The catalog listed again: a bootstrap outage before it is over.
                        self._catalog_unavailable = False
            if catalog_error is not None:
                unlisted = unknown
                for name in sorted(unlisted):
                    _log_unverified("catalog_outage", name, catalog_error)
            capped_out = self._capped_out(slots)
            connector_ids = [
                name for name in requested if name not in http_ids or (name in slots and name not in capped_out)
            ]
            unknown = set(connector_ids) - slots.keys() - unlisted
        if catalog_error is not None and not unlisted:
            _log_unverified("catalog_outage", None, catalog_error)
        if unknown:
            raise ValueError(f"Unknown connector ids in callback result: {sorted(unknown)}")
        # The callback answer is the app's word, and an app can be wrong: the user closed the
        # sign-in page, or it answered before sign-in finished. Check each connector the way
        # Session start did, so the model is never told tools are available when none mount.
        probed = [connector_id for connector_id in connector_ids if connector_id not in unlisted]
        outcomes = dict(
            zip(
                probed,
                await asyncio.gather(*(self._mcp_outcome(slots[connector_id]) for connector_id in probed)),
                strict=True,
            )
        )
        mcp: dict[str, _McpOutcome] = {
            connector_id: outcomes.get(connector_id, "unverified") for connector_id in connector_ids
        }
        for connector_id, outcome in mcp.items():
            if connector_id in self._probed_directly:
                self._probed_directly[connector_id] = outcome != "known_negative"
        return slots, mcp

    async def _mcp_outcome(self, slot: connector_decorator.ConnectorSlot) -> _McpOutcome:
        """What the MCP probe found: tools confirmed, still signed out, not reachable, or not checked.

        Only a credential connector's MCP interface may be unreachable: its credential is
        checked on its own, so it does not fail with it. That proves nothing about its tools.
        """

        name = slot.connector_name
        bootstrapped = self._bootstrapped.get(name)
        if (
            bootstrapped is not None
            and name not in self._probed_directly
            and (name not in self._authored_slots or self._via_gateway(name))
        ):
            if bootstrapped.is_ready:
                return "confirmed"
            if bootstrapped.unreachable:
                if name in self._credential_connector_ids:
                    return "unreachable"
                _log_unverified("catalog_unreachable", name)
                return "unverified"
            return "known_negative"

        try:
            resolved = await self._resolve(name)
        except Exception as error:
            if not _verification_unavailable(error):
                raise
            return self._unchecked_outcome(name, error)

        try:
            await self._api.list_tools(resolved.id, credentials_name=slot.credentials_name)
        except ConnectorAuthenticationRequiredError:
            return "known_negative"
        except ValidationError:
            raise
        except Exception as error:
            # An operational failure (network, 429, 5xx) leaves any connector's tools unchecked. A
            # credential connector also survives an unsupported MCP interface.
            if _verification_unavailable(error):
                return self._unchecked_outcome(name, error)
            if name not in self._credential_connector_ids or not isinstance(error, ConnectorMcpNotSupportedError):
                raise
            return "unreachable"
        return "confirmed"

    def _unchecked_outcome(self, name: str, error: Exception) -> _McpOutcome:
        if name in self._credential_connector_ids:
            return "unreachable"
        _log_unverified("probe", name, error)
        return "unverified"

    async def list_tools(
        self,
        source: McpSourceConfiguration,
    ) -> McpToolCatalog:
        if not isinstance(source, McpHostSourceConfiguration):
            return await self._http_mcp_host.list_tools(source)
        binding = await self._source_binding(source)
        if binding is not None and binding.gateway and binding.instructions is None:
            resolved = await self._api.resolve_via_gateway(binding.connector_id)
            binding = dataclasses.replace(binding, instructions=resolved.instructions)
            self._source_bindings[source.source_ref] = binding
        instructions = binding.instructions if binding is not None else None
        # Bootstrap resolved these tools already. Serving them from that answer is what keeps
        # a Session with a dozen connectors from making a dozen more MCP calls to learn what
        # it has just been told, against the rate limit that makes those calls expensive.
        cached = self._source_tools.get(source.source_ref)
        if cached is not None:
            return McpToolCatalog(tools=list(cached), instructions=instructions)
        if binding is None:
            return await self._http_mcp_host.list_tools(source)
        tools = await self._api.list_tools(
            binding.connector_id,
            credentials_name=binding.credentials_name,
        )
        return McpToolCatalog(tools=tools, instructions=instructions)

    async def call_tool(self, request: McpToolCallRequest) -> McpToolCallResult:
        if not isinstance(request.source, McpHostSourceConfiguration):
            return await self._http_mcp_host.call_tool(request)
        binding = await self._source_binding(request.source)
        if binding is None:
            return await self._http_mcp_host.call_tool(request)
        if binding.gateway:
            meta = connector_gateway.session_meta(self._session_id) if binding.receives_session_id else None
            if binding.carries_corpora:
                meta = await self._unified_search_meta()
                if meta is None:
                    return McpToolCallFailed(
                        message="Unified search could not list the session's connectors, so it searched nothing. "
                        "Try again."
                    )
            return await self._api.call_tool_via_gateway(
                binding.connector_id,
                request.remote_tool_name,
                dict(request.arguments),
                meta=meta,
            )
        return await self._api.call_tool(
            binding.connector_id,
            request.remote_tool_name,
            dict(request.arguments),
            credentials_name=binding.credentials_name,
        )

    async def _unified_search_meta(self) -> dict[str, JsonValue] | None:
        """The corpora Search Studio searches for this call: the connectors the Session mounted, with their tools.

        The Session decides the set; bootstrap only adds each connector's template. None when either cannot be read:
        an empty search would tell the model the user has none.
        """

        try:
            mounted = self._session_connectors() if self._session_connectors is not None else None
            if mounted is None:
                logger.warning("agents_sdk could not read the connectors the Session mounted for unified search")
                return None
            template_refs = await self._connector_templates({connector.id for connector in mounted})
        except Exception:  # noqa: BLE001 - the call fails as a tool error, which the model can retry.
            logger.warning("agents_sdk could not list the connectors unified search searches", exc_info=True)
            return None
        corpora: list[JsonValue] = [
            _unified_search_corpus(connector, template_refs.get(connector.id)) for connector in mounted
        ]
        return {_UNIFIED_SEARCH_CORPORA_META_KEY: corpora}

    async def _connector_templates(self, connector_ids: set[str]) -> dict[str, str | None]:
        """The template of each connector, by id, from a bootstrap answer: one this resource holds, or else one it asks
        for. A connector created from a store template, such as ``notion_1a2b``, is known to Search Studio by it."""

        known = {connector.id: connector.template_ref for connector in self._bootstrapped.values()}
        known.update(self._template_refs)
        missing = connector_ids - known.keys()
        if missing:
            answered = {connector.id: connector.template_ref for connector in await self._api.bootstrap()}
            self._template_refs.update({**dict.fromkeys(missing), **answered})
            known.update(self._template_refs)

        return known

    async def _source_binding(self, source: McpHostSourceConfiguration) -> _ConnectorSourceBinding | None:
        binding = self._source_bindings.get(source.source_ref)
        if binding is None and self._configuration is not None:
            await self.restore_source_binding(source, self._configuration)
            binding = self._source_bindings.get(source.source_ref)
        return binding

    async def close(self) -> None:
        if self._connector_api is not None:
            await self._connector_api.close()

    def _build_source(
        self,
        slot: connector_decorator.ConnectorSlot,
        resolved: ResolvedConnector,
        *,
        credentials_name: str | None,
    ) -> McpHostSourceConfiguration:
        authored_name = slot.connector_name
        if authored_name in self._authored_slots:
            ref = _ConnectorSourceRef.for_slot(authored_name, credentials_name)
        else:
            ref = _ConnectorSourceRef.for_discovered_slot(authored_name, credentials_name)
        source_ref = ref.encode()
        binding = _ConnectorSourceBinding(
            connector_id=resolved.id,
            credentials_name=credentials_name,
            instructions=resolved.instructions,
            gateway=self._via_gateway(authored_name),
            receives_session_id=self._receives_session_id(authored_name),
            carries_corpora=self._carries_corpora(authored_name),
        )
        self._source_bindings[source_ref] = binding
        return McpHostSourceConfiguration(
            id=source_ref,
            name=resolved.name,
            namespace=connector_namespace(authored_name),
            source_ref=source_ref,
            mcp_app_connector_id=(resolved.id if slot.allow_mcp_ui else None),
            integration=McpIntegrationMetadata(
                id=resolved.id,
                name=resolved.name,
                display_name=resolved.display_name,
                icon_url=resolved.icon_url,
            ),
            model_access="direct",
        )


def _slot_owning(
    ref: _ConnectorSourceRef,
    configuration: MistralConnectorConfiguration,
    slots: Mapping[str, connector_decorator.ConnectorSlot],
) -> str | None:
    for authored_name in slots:
        credentials_name = configuration.credential_names.get(authored_name)
        if ref.owned_by(authored_name, credentials_name):
            return authored_name
    return None


def is_agents_sdk_connector_source(source: McpSourceConfiguration) -> bool:
    """Return whether this adapter minted the Host-routed MCP source."""

    return isinstance(source, McpHostSourceConfiguration) and source.source_ref.startswith(_SOURCE_PREFIX)


# The `_meta` key Search Studio reads a unified search call's corpora from.
_UNIFIED_SEARCH_CORPORA_META_KEY = "mistral_unified_search_enabled_corpora"
# The header that picks a connector's named login at the connectors gateway.
_CREDENTIALS_NAME_HEADER = "X-Credentials-Name"


def session_unified_search_connectors(state: RuntimeSessionState) -> tuple[UnifiedSearchConnector, ...]:
    """The connectors a unified search call of this Session searches now: those of its active capability revision.

    Its tools are judged under the permission policy the Session's Core enforces, not the agent definition's: a
    restored Session keeps the policy it was created with.
    """

    materialization = state.capability_materializations[state.active_capability_revision]

    return unified_search_connectors(materialization.source_snapshots, state.config.settings.tools.permissions)


def may_be_unified_search_source(source: McpSourceConfiguration) -> bool:
    """Whether ``source`` may be unified search's, by its namespace alone. A first filter that needs no Session state:
    the Workflow copies that state only for a call that passes it, then confirms with ``is_unified_search_source``."""

    return is_agents_sdk_connector_source(source) and source.namespace == _UNIFIED_SEARCH_NAMESPACE


def is_unified_search_source(state: RuntimeSessionState, source_id: str) -> bool:
    """Whether ``source_id`` is the source the Session mounted unified search under. False without an active
    capability revision: the call then fails as a tool error, never in the Workflow code that asks."""

    materialization = state.capability_materializations.get(state.active_capability_revision)
    if materialization is None:
        return False

    return any(
        _is_unified_search(descriptor)
        and descriptor.mcp_source is not None
        and descriptor.mcp_source.id == source_id
        and is_agents_sdk_connector_source(descriptor.mcp_source)
        for snapshot in materialization.source_snapshots
        if isinstance(snapshot, MistralConnectorSourceSnapshot)
        for descriptor in snapshot.connectors
    )


def unified_search_connectors(
    sources: Sequence[CapabilitySourceSnapshot], permissions: AnyPermissionPolicy | None
) -> tuple[UnifiedSearchConnector, ...]:
    """The connectors a unified search call searches: those the Session's listing mounted, with the tools it listed.

    A connector counts when the listing mounted MCP tools this module routes and they listed: a connector that is not
    signed in has no MCP source, and one whose listing failed has no listed tools. Unified search itself does not
    count. A tool ``permissions`` denies every call to is left out, and so is a connector with no tool left: Search
    Studio would report it as needing an approval that cannot be given. A tool needs no approval only when its
    connector marks it read-only and ``permissions`` runs every call to it without asking.
    """

    listed = {snapshot.source.id: snapshot for snapshot in sources if isinstance(snapshot, McpSourceSnapshot)}
    mounted: list[UnifiedSearchConnector] = []
    for snapshot in sources:
        if not isinstance(snapshot, MistralConnectorSourceSnapshot):
            continue
        for descriptor in snapshot.connectors:
            source = descriptor.mcp_source
            if (
                _is_unified_search(descriptor)
                or not isinstance(source, McpHostSourceConfiguration)
                or not is_agents_sdk_connector_source(source)
                or source.integration is None
                or (tools := listed.get(source.id)) is None
            ):
                continue
            namespace = normalize_core_tool_identifier(source.namespace)
            searchable: list[UnifiedSearchTool] = []
            for tool in tools.tools:
                tool_id = f"{namespace}.{normalize_core_tool_identifier(tool.name)}"
                if permissions is not None and always_denies(permissions, tool_id):
                    continue
                searchable.append(
                    UnifiedSearchTool(
                        name=tool.name, requires_confirmation=_requires_confirmation(tool, tool_id, permissions)
                    )
                )
            if not searchable:
                continue
            mounted.append(
                UnifiedSearchConnector(
                    id=source.integration.id,
                    name=source.integration.name,
                    title=source.integration.display_name,
                    # A descriptor's id is the name of the slot that listed it, which its named login is keyed by.
                    credentials_name=snapshot.configuration.credential_names.get(descriptor.id),
                    tools=tuple(searchable),
                )
            )

    return tuple(mounted)


def _is_unified_search(descriptor: MistralConnectorDescriptor) -> bool:
    """Whether a listed connector is unified search's own slot, by the name it was listed under."""

    return descriptor.id == UNIFIED_SEARCH_CONNECTOR_NAME


def _unified_search_corpus(connector: UnifiedSearchConnector, template_ref: str | None) -> dict[str, JsonValue]:
    """One connector as Search Studio's corpora `_meta` describes it. The connectors gateway adds the user's
    credentials to the calls Search Studio makes through it; a named login rides as the header that picks it."""

    corpus: dict[str, JsonValue] = {
        "id": connector.id,
        "name": connector.name,
        "template_ref": template_ref,
        "title": connector.title,
        "tools": [{"name": tool.name, "requires_confirmation": tool.requires_confirmation} for tool in connector.tools],
    }
    if connector.credentials_name is not None:
        corpus["connection_config"] = {"headers": {_CREDENTIALS_NAME_HEADER: connector.credentials_name}}

    return corpus


def _requires_confirmation(
    tool: McpRemoteToolDefinition, tool_id: str, permissions: AnyPermissionPolicy | None
) -> bool:
    """Whether unified search must leave this tool alone because calling it needs the user's approval: unless its
    MCP read-only hint is true and ``permissions`` runs every call to ``tool_id``, its stable id, without asking. Any
    other hint, or a hint that is not a boolean, keeps the approval."""

    hints = parse_mcp_tool_hints((tool.model_extra or {}).get("annotations"))
    if hints is None or hints.read_only_hint is not True:
        return True

    return permissions is not None and not always_allows(permissions, tool_id)


def _is_path_segment(value: str) -> bool:
    return value not in ("", ".", "..") and value.isprintable() and _PATH_CHANGING_CHARACTERS.isdisjoint(value)


def _require_path_segment(value: str, *, what: str) -> None:
    if not _is_path_segment(value):
        raise ValueError(f"The {what} name {value!r} would change the connectors API request path")


def _parse_bootstrap(payload: object) -> list[BootstrappedConnector]:
    """Read the bootstrap response, skipping any connector it could not describe.

    A connector the API failed on carries its own ``bootstrap_errors`` and no tools; it is
    reported as not ready rather than dropped, and ``auth_action`` then says whether
    connecting it is what it lacks.
    """

    if not isinstance(payload, dict):
        raise ValueError("The connectors bootstrap response is not an object")
    rows = payload.get("connectors")
    if not isinstance(rows, list):
        raise ValueError("The connectors bootstrap response carries no connector list")
    bootstrapped: list[BootstrappedConnector] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        identifier, name = row.get("id"), row.get("name")
        if not isinstance(identifier, str) or not isinstance(name, str):
            continue
        status = row.get("status")
        is_ready = bool(status.get("is_ready")) if isinstance(status, dict) else False
        needs_auth = isinstance(row.get("auth_action"), dict)
        raw_tools = row.get("tools")
        if not isinstance(raw_tools, list):
            raw_tools = []
        tools: list[McpRemoteToolDefinition] = []
        for raw_tool in raw_tools:
            try:
                tools.append(_build_remote_tool(raw_tool))
            except (KeyError, TypeError, ValidationError):
                logger.warning(
                    "agents_sdk skipped a bootstrap tool it could not read",
                    connector_name=name,
                )
        system_prompt, display_name, icon_url = row.get("system_prompt"), row.get("display_name"), row.get("icon_url")
        template_ref = row.get("template_ref")
        bootstrapped.append(
            BootstrappedConnector(
                id=identifier,
                name=name,
                is_ready=is_ready,
                tools=tuple(tools),
                needs_auth=needs_auth,
                instructions=system_prompt if isinstance(system_prompt, str) else None,
                display_name=display_name if isinstance(display_name, str) else None,
                icon_url=icon_url if isinstance(icon_url, str) else None,
                template_ref=template_ref if isinstance(template_ref, str) else None,
            )
        )
    return bootstrapped


def _build_remote_tool(tool: object) -> McpRemoteToolDefinition:
    if isinstance(tool, dict):
        payload = tool
    elif isinstance(tool, BaseModel):
        payload = tool.model_dump(
            mode="json",
            by_alias=True,
            exclude_none=True,
            exclude_unset=True,
            serialize_as_any=True,
        )
    else:
        raise TypeError(f"Unsupported connector tool response {type(tool).__name__}")
    return McpRemoteToolDefinition.model_validate(payload)


def _connector_response_text(content: Sequence[object]) -> str:
    values: list[str] = []
    for block in content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            values.append(text)
            continue
        if hasattr(block, "model_dump"):
            values.append(
                to_model_json_text(
                    block.model_dump(
                        mode="json",
                        by_alias=True,
                        exclude_none=True,
                        exclude_unset=True,
                    )
                )
            )
    return "\n".join(values)


def _structured_content_from_text(text: str) -> JsonValue:
    if not text:
        return None
    try:
        return _JSON_VALUE_ADAPTER.validate_python(json.loads(text))
    except json.JSONDecodeError:
        return text


def connector_namespace(connector_name: str) -> str:
    """The namespace of a connector's tools, such as ``connector_gmail`` for the connector ``gmail``."""

    return f"connector_{_safe_namespace(connector_name)}"


def _safe_namespace(value: str) -> str:
    normalized = "".join(character if character.isalnum() else "_" for character in value)
    return normalized.strip("_") or "connector"


# The namespace the unified search slot's source is minted under.
_UNIFIED_SEARCH_NAMESPACE = f"connector_{_safe_namespace(UNIFIED_SEARCH_CONNECTOR_NAME)}"


def _close_names(name: str, known: Sequence[str]) -> list[str]:
    """The known connector names a misspelled one was likely meant to be.

    Spelling is compared ignoring case, but names are case-sensitive, so every case variant of a
    close match is suggested: ``Linera`` suggests both ``Linear`` and ``linear``.
    """

    by_folded: dict[str, list[str]] = {}
    for candidate in known:
        by_folded.setdefault(candidate.casefold(), []).append(candidate)
    matches = difflib.get_close_matches(name.casefold(), list(by_folded), n=3, cutoff=0.6)
    return [candidate for match in matches for candidate in sorted(by_folded[match])]


__all__ = [
    "AgentsSdkConnectorResource",
    "ConnectorApi",
    "connector_namespace",
    "ConnectorAuthenticationRequiredError",
    "ConnectorMcpNotSupportedError",
    "MistralConnectorApi",
    "ResolvedConnector",
    "SessionConnectorsReader",
    "UnifiedSearchConnector",
    "UnifiedSearchTool",
    "is_agents_sdk_connector_source",
    "is_unified_search_source",
    "may_be_unified_search_source",
    "session_unified_search_connectors",
    "unified_search_connectors",
]
