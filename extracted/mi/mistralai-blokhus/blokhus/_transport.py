import asyncio
import gzip
import logging
import math
import random
import re
import ssl
import time
from collections.abc import AsyncIterator, Callable, Coroutine, Mapping, Sequence
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, TypedDict, Unpack
from urllib.parse import urlsplit

import aiohttp
import aiohttp.http
import websockets.http11
from aiohttp.http_exceptions import ContentLengthError, TransferEncodingError
from websockets.asyncio.client import ClientConnection, connect as websocket_connect
from websockets.exceptions import InvalidHandshake, InvalidMessage, InvalidStatus
from websockets.typing import Origin, Subprotocol

from . import errors, models
from ._auth import credentials, handshake_authorization, origin
from ._version import __version__
from ._wire import Request, Value

if TYPE_CHECKING:
    from pydantic import JsonValue

FRAME_BYTES = 64 * 1024


def output_head_bytes(limit: int, truncation: str) -> int:
    """How much of the start of output `ClientConfig.output_limit_bytes` keeps."""
    return {"start": limit, "middle": limit // 2, "end": 0}[truncation]


RETRY_AFTER_CAP_S = 5.0
RESET_FIRST_DELAY_S = 0.5
# A checkpoint no node can restore may be one a roll is still bringing back, but
# after a finished roll it never is: retry a few times, then raise its hint.
RUNTIME_UNAVAILABLE_RETRIES = 3
_RETRY_AFTER_BUDGET_S = 600.0
_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "PUT", "DELETE"})
# Larger JSON bodies, such as creates with an HTTP filter, are gzipped: a
# 435 KB filter compresses to 14 KB and fits one round trip to a remote API.
GZIP_MIN_BYTES = 16 * 1024


# Tells the API which SDK version sent a request.
_SDK_PRODUCT = f"blokhus-sdk/{__version__}"
_WEBSOCKET_USER_AGENT = f"{_SDK_PRODUCT} {websockets.http11.USER_AGENT}"
_CLIENT_FEATURES = (
    "checkpoint_runtime_unavailable,"
    "checkpoint_unrestorable,"
    "cluster_secret_references,"
    "empty_dirs,"
    "exec_failed,"
    "git_signing_secrets,"
    "gpu_sandboxes,"
    "image_registry_rate_limited,"
    "image_registry_secrets,"
    "image_volumes,"
    "inline_secret_references,"
    "memory_volumes,"
    "oom_killed,"
    "script_recovery_failed,"
    "secret_refusals,"
    "snake_case_fields,"
    "start_timeout_reasons,"
    "terminal_fresh_if_missing,"
    "tunnel_mux,"
    "volume_sources,"
    "writable_image_volumes"
)
# Ingress hashes this header so one sandbox's requests reach the API worker that
# has its route cached.
_SANDBOX_ID_HEADER = "x-sandbox-id"
_RETRY_HEADER = "X-Blokhus-Retry"
# Sent on every HTTP request of the current context, e.g. a caller's routing key.
context_headers: ContextVar[dict[str, str] | None] = ContextVar(
    "context_headers", default=None
)
_SANDBOX_PATH = re.compile(
    r"/v1/(?:sandboxes|terminals|tunnels)/(sbx_[A-Za-z0-9]+)(?:/|$|\?)"
)


def _sandbox_headers(path: str) -> dict[str, str]:
    match = _SANDBOX_PATH.search(path)
    return {} if match is None else {_SANDBOX_ID_HEADER: match[1]}


class RequestOptions(TypedDict, total=False):
    params: Mapping[str, str] | Sequence[tuple[str, str]]
    headers: Mapping[str, str]
    data: bytes | AsyncIterator[bytes] | None


@dataclass
class SandboxEndpoint:
    """Shared by existing handles when central discovery updates a sandbox route."""

    url: str | None
    # Reach the advertised path through this URL instead of the advertised origin.
    base: str | None = None

    def path(self, suffix: str) -> str:
        assert self.url is not None, "Sandbox has no advertised endpoint yet"
        url = urlsplit(self.url)
        if self.base is not None:
            base = urlsplit(self.base)
            url = base._replace(path=f"{base.path.rstrip('/')}{url.path}")
        return url._replace(path=f"{url.path.rstrip('/')}{suffix}").geturl()


def timeout(
    seconds: float, *, connect: float, read: float | None = None
) -> aiohttp.ClientTimeout:
    connect = min(seconds, connect)
    return aiohttp.ClientTimeout(
        total=None,
        connect=connect,
        sock_connect=connect,
        sock_read=seconds if read is None else read,
    )


async def _single_attempt(
    request: aiohttp.ClientRequest, handler: aiohttp.ClientHandlerType
) -> aiohttp.ClientResponse:
    try:
        try:
            return await handler(request)
        except (aiohttp.ClientConnectorError, aiohttp.ConnectionTimeoutError):
            raise
        except (aiohttp.ClientOSError, aiohttp.ServerDisconnectedError) as error:
            # Bypass aiohttp's internal PUT retry without claiming non-delivery.
            raise aiohttp.ClientConnectionError(str(error)) from error
    except BaseException:
        # The handler closes the connection on failure; join its cancelled body
        # writer before the caller closes its generator or exits its timeout.
        await request.close()
        raise


async def request(
    client: aiohttp.ClientSession,
    wire: Request,
    *,
    config: models.ClientConfig,
    timeout: aiohttp.ClientTimeout | None = None,
    stream: bool = False,
    auto_decompress: bool = True,
    **options: Unpack[RequestOptions],
) -> aiohttp.ClientResponse:
    """Buffer/release control replies; streaming callers own the native response.

    Every request puts the SDK product first in the User-Agent, because caller
    sessions have their own default headers.
    """
    method, path = wire.method, wire.path
    if wire.params:
        options.setdefault("params", wire.params)
    headers = dict(wire.headers)
    body = wire.body
    if (
        body is not None
        and len(body) >= GZIP_MIN_BYTES
        and headers.get("Content-Type") == "application/json"
    ):
        body = gzip.compress(body)
        headers["Content-Encoding"] = "gzip"
    options["headers"] = headers | dict(options.get("headers", {}))
    if body is not None:
        options.setdefault("data", body)
    user_agent = client.headers.get("User-Agent", aiohttp.http.SERVER_SOFTWARE)
    headers = {
        **_sandbox_headers(path),
        **(context_headers.get() or {}),
        **options.get("headers", {}),
        "User-Agent": f"{_SDK_PRODUCT} {user_agent}",
        "Blokhus-Client-Features": _CLIENT_FEATURES,
    }
    if (authorization := config._authorization()) is not None:
        headers["Authorization"] = authorization
    options["headers"] = headers
    limits = client.timeout if timeout is None else timeout
    if not stream and limits.total is None:
        # Control bodies must not stall before the socket-read timer starts.
        limits = aiohttp.ClientTimeout(
            total=limits.sock_read,
            connect=limits.connect,
            sock_connect=limits.sock_connect,
            sock_read=limits.sock_read,
            ceil_threshold=limits.ceil_threshold,
        )
    response = await client.request(
        method,
        path.removeprefix("/"),
        timeout=limits,
        auto_decompress=auto_decompress,
        allow_redirects=False,
        raise_for_status=False,
        # Per-request middlewares replace the session's.
        middlewares=(credentials, _single_attempt),
        **options,
    )
    if not stream:
        try:
            # read() waits for the writer and returns the connection to the pool.
            await response.read()
        except BaseException:
            response.close()
            raise
    return response


def reconnectable(error: aiohttp.ClientError) -> bool:
    """A connection failure, or a reply body that ended early; not a decoder error."""
    match error:
        case aiohttp.ConnectionTimeoutError():
            return True
        case TimeoutError() | aiohttp.ClientSSLError():
            return False
        case aiohttp.ClientPayloadError(
            __cause__=ContentLengthError() | TransferEncodingError()
        ):
            return True
        case aiohttp.ClientPayloadError():
            return False
    return True


def retry_after_s(status: int, value: str | None) -> float | None:
    if status != 503 or value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        return None
    if math.isnan(seconds):
        return None  # NaN would make the retry sleep forever.
    return min(max(seconds, 0.0), RETRY_AFTER_CAP_S)


def gateway_failure(response: aiohttp.ClientResponse) -> bool:
    return (
        response.status in (502, 503, 504)
        and response.content_type != "application/json"
    )


async def runtime_unavailable(response: aiohttp.ClientResponse) -> bool:
    if response.status != 503 or response.content_type != "application/json":
        return False
    try:
        payload = await response.json()
    except ValueError:
        return False
    match errors.detail_from_payload(payload, status=response.status):
        case errors.ApiError(reason="checkpoint_runtime_unavailable"):
            return True
    return False


def jittered_delay(
    rng: random.Random, backoff: float, retry_after: float | None = None
) -> float:
    return max(retry_after or 0.0, rng.uniform(0.0, backoff))


def retry_deadline() -> float:
    return time.monotonic() + _RETRY_AFTER_BUDGET_S


async def request_retrying(
    client: aiohttp.ClientSession,
    wire: Request,
    *,
    config: models.ClientConfig,
    timeout: aiohttp.ClientTimeout | None = None,
    **options: Unpack[RequestOptions],
) -> aiohttp.ClientResponse:
    replayable = isinstance(options.get("data"), bytes | None)  # noqa: APS007
    keyed = "Idempotency-Key" in dict(wire.headers) | dict(options.get("headers", {}))
    idempotent = replayable and (wire.method in _IDEMPOTENT_METHODS or keyed)
    deadline = math.inf
    backoff = RESET_FIRST_DELAY_S
    runtime_retries = 0
    rng = random.Random()
    while True:
        try:
            response = await request(
                client, wire, config=config, timeout=timeout, **options
            )
        except (aiohttp.ClientConnectionError, aiohttp.ClientPayloadError) as error:
            deadline = min(deadline, retry_deadline())
            delay = jittered_delay(rng, backoff)
            if (
                not idempotent
                or not reconnectable(error)
                or time.monotonic() + delay > deadline
            ):
                raise
        else:
            retry_after = retry_after_s(
                response.status, response.headers.get("Retry-After")
            )
            runtime = (
                replayable
                and retry_after is None
                and runtime_retries < RUNTIME_UNAVAILABLE_RETRIES
                and await runtime_unavailable(response)
            )
            if not replayable or (
                retry_after is None
                and not runtime
                and not (idempotent and gateway_failure(response))
            ):
                return response
            runtime_retries += runtime
            delay = jittered_delay(rng, backoff, retry_after)
            deadline = min(deadline, retry_deadline())
            if time.monotonic() + delay > deadline:
                return response
            response.release()
        await asyncio.sleep(delay)
        backoff = min(backoff * 2, RETRY_AFTER_CAP_S)
        if keyed:
            options["headers"] = {**options.get("headers", {}), _RETRY_HEADER: "1"}


async def raise_for_response(response: aiohttp.ClientResponse) -> None:
    if response.status < 400:
        return
    try:
        payload: JsonValue = await response.json(content_type=None)
    except ValueError:
        payload = await response.text(errors="replace")
    raise errors.SandboxSDKError(
        errors.detail_from_payload(payload, status=response.status)
    )


async def call(
    client: aiohttp.ClientSession,
    wire: Request,
    *,
    config: models.ClientConfig,
    timeout: aiohttp.ClientTimeout | None = None,
    **options: Unpack[RequestOptions],
) -> bytes:
    """Send one control request and return its body, raising API errors."""
    response = await request_retrying(
        client, wire, config=config, timeout=timeout, **options
    )
    await raise_for_response(response)
    return await response.read()


@dataclass(frozen=True)
class Target:
    """Where guest operations go: the sandbox VM or one of its sidecars."""

    client: aiohttp.ClientSession
    config: models.ClientConfig
    endpoint: SandboxEndpoint
    sandbox_id: str
    # "" for the sandbox VM.
    sidecar: str = ""

    @property
    def scope(self) -> str:
        sidecar = f"/sidecars/{self.sidecar}" if self.sidecar else ""
        return f"{self.sandbox_id}{sidecar}"

    def route(
        self,
        sandbox: Callable[..., Request],
        sidecar: Callable[..., Request],
        **values: Value,
    ) -> Request:
        wire = (
            sidecar(sandbox_id=self.sandbox_id, sidecar=self.sidecar, **values)
            if self.sidecar
            else sandbox(sandbox_id=self.sandbox_id, **values)
        )
        return wire.at(self.endpoint.path(""))

    async def send(self, wire: Request) -> bytes:
        return await call(
            self.client,
            wire,
            config=self.config,
            timeout=timeout(
                self.config.request_timeout_s, connect=self.config.connect_timeout_s
            ),
        )

    async def open_terminal_socket(
        self, *, hold_paused: bool = False
    ) -> ClientConnection:
        query = "?hold_paused=1" if hold_paused else ""
        return await open_websocket(
            self.endpoint,
            f"/v1/terminals/{self.scope}{query}",
            min(self.config.request_timeout_s, self.config.connect_timeout_s),
            self.config,
        )


async def open_websocket(
    endpoint: SandboxEndpoint,
    path: str,
    timeout_s: float,
    config: models.ClientConfig,
    *,
    subprotocol: str | Sequence[str] | None = None,
    max_size: int = FRAME_BYTES,
) -> ClientConnection:
    deadline = retry_deadline()
    while True:
        try:
            return await _connect_websocket(
                endpoint, path, timeout_s, config, subprotocol, max_size
            )
        except InvalidStatus as error:
            response = error.response
            delay = retry_after_s(
                response.status_code, response.headers.get("Retry-After")
            )
            if delay is None or time.monotonic() + delay > deadline:
                raise errors.api_error(
                    response.status_code, f"WebSocket rejected: {error}"
                ) from error
        await asyncio.sleep(delay)


class _HappyEyeballs(TypedDict, total=False):
    happy_eyeballs_delay: float


async def _connect_websocket(
    endpoint: SandboxEndpoint,
    path: str,
    timeout_s: float,
    config: models.ClientConfig,
    subprotocol: str | Sequence[str] | None,
    max_size: int,
) -> ClientConnection:
    url = urlsplit(endpoint.path(path))
    headers = {
        **_sandbox_headers(url.path),
        "Blokhus-Client-Features": _CLIENT_FEATURES,
    }
    header = (
        await handshake_authorization(origin(endpoint.path(path)))
        or config._authorization()
    )
    if header is not None:
        headers["Authorization"] = header
    happy_eyeballs: _HappyEyeballs = (
        {"happy_eyeballs_delay": 0.25}
        if isinstance(asyncio.get_running_loop(), asyncio.BaseEventLoop)  # noqa: APS007
        else {}
    )
    try:
        return await connect(
            url._replace(scheme={"http": "ws", "https": "wss"}[url.scheme]).geturl(),
            origin=Origin(f"{url.scheme}://{url.netloc}"),
            subprotocols=_subprotocols(subprotocol),
            open_timeout=timeout_s,
            close_timeout=5,
            max_size=max_size,
            max_queue=4,
            compression=None,
            proxy=None,
            **happy_eyeballs,
            user_agent_header=_WEBSOCKET_USER_AGENT,
            additional_headers=headers,
            logger=_NoDebugLogger(logging.getLogger("websockets.client"))
            if header is not None
            else None,
        )
    except InvalidStatus:
        raise
    except (InvalidHandshake, ssl.SSLError) as error:
        match error:
            case InvalidMessage(__cause__=EOFError()):
                raise ConnectionError(f"WebSocket handshake cut: {error}") from error
        raise errors.api_error(0, f"WebSocket handshake failed: {error}") from error


class _NoRedirects(websocket_connect):
    """Never follow a redirect: websockets < 16.1 resends Authorization cross-origin."""

    def process_redirect(self, exc: Exception) -> Exception | str:
        return exc


connect = _NoRedirects


class _NoDebugLogger(logging.LoggerAdapter[logging.Logger]):
    def isEnabledFor(self, level: int) -> bool:
        return level > logging.DEBUG and super().isEnabledFor(level)


def _subprotocols(subprotocol: str | Sequence[str] | None) -> list[Subprotocol] | None:
    match subprotocol:
        case None:
            return None
        case str():
            return [Subprotocol(subprotocol)]
    return [Subprotocol(name) for name in subprotocol]


class Recovery:
    """One cumulative outage budget for reattaching a guest stream, with backoff.

    Each wait is a full-jitter delay below the bound, so clients cut by one
    rollout do not reattach in synchronized waves.
    """

    def __init__(self, config: models.ClientConfig) -> None:
        self.remaining_s = config.node_recovery_timeout_s
        self._initial_s = config.reattach_backoff_initial_s
        self._max_s = config.reattach_backoff_max_s
        self.bound_s = 0.0
        self._rng = random.Random()

    def back_off(self) -> None:
        self.bound_s = min(self.bound_s * 2 or self._initial_s, self._max_s)

    def reset(self) -> None:
        self.bound_s = 0.0

    def delay_s(self) -> float:
        return self._rng.uniform(0.0, self.bound_s)

    async def pause(self) -> None:
        if self.bound_s:
            await asyncio.sleep(self.delay_s())

    @asynccontextmanager
    async def spend(self, cap_s: float | None = None) -> AsyncIterator[None]:
        loop = asyncio.get_running_loop()
        started = loop.time()
        try:
            if self.remaining_s <= 0:
                raise TimeoutError("Recovery budget exhausted")
            limit = self.remaining_s if cap_s is None else min(cap_s, self.remaining_s)
            async with asyncio.timeout(limit):
                yield
        finally:
            self.remaining_s -= loop.time() - started


async def shielded(cleanup: Coroutine[Any, Any, None]) -> None:
    """Finish cleanup, then re-raise any cancellation that arrived meanwhile."""
    task = asyncio.create_task(cleanup)
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled = True
    task.result()
    if cancelled:
        raise asyncio.CancelledError


def build_client(config: models.ClientConfig) -> aiohttp.ClientSession:
    headers: dict[str, str] = {}
    if config.placement_node is not None:
        headers["X-Blokhus-Placement-Node"] = config.placement_node
    if models._regional_routing():
        headers["X-Blokhus-Regional-Routing"] = "1"
    read = min(config.request_timeout_s, config.read_timeout_s)
    return aiohttp.ClientSession(
        base_url=f"{config.base_url.rstrip('/')}/",
        headers=headers,
        middlewares=(credentials,),
        cookie_jar=aiohttp.DummyCookieJar(),
        timeout=timeout(
            config.request_timeout_s,
            connect=config.connect_timeout_s,
            read=config.node_recovery_timeout_s,
        ),
        connector=aiohttp.TCPConnector(
            limit=0,
            limit_per_host=0,
            keepalive_timeout=min(110.0, max(read - 5.0, read / 2)),
        ),
    )


class SharedClient:
    """An SDK-owned session per loop and configuration, closed by its last user."""

    _clients: ClassVar[
        dict[tuple[asyncio.AbstractEventLoop, str, bool], "SharedClient"]
    ] = {}

    def __init__(
        self,
        client: aiohttp.ClientSession,
        key: tuple[asyncio.AbstractEventLoop, str, bool],
    ) -> None:
        self.client = client
        self._key = key
        self.references = 0

    @classmethod
    def acquire(
        cls, client: aiohttp.ClientSession | None, config: models.ClientConfig
    ) -> tuple[aiohttp.ClientSession, "SharedClient | None"]:
        """Return the caller's session, or lease the shared SDK-owned one."""
        if client is not None:
            return client, None
        key = (
            asyncio.get_running_loop(),
            config.model_dump_json(),
            models._regional_routing(),
        )
        lease = cls._clients.get(key)
        if lease is None:
            lease = cls._clients[key] = cls(build_client(config), key)
        lease.references += 1
        return lease.client, lease

    async def release(self) -> None:
        # All holders use the same loop: remove the last lease before yielding.
        self.references -= 1
        if self.references == 0:
            del self._clients[self._key]
            await shielded(self.client.close())


@asynccontextmanager
async def borrowed(
    client: aiohttp.ClientSession | None, config: models.ClientConfig | None
) -> AsyncIterator[aiohttp.ClientSession]:
    session, lease = SharedClient.acquire(client, config or models.ClientConfig())
    try:
        yield session
    finally:
        if lease is not None:
            await lease.release()
