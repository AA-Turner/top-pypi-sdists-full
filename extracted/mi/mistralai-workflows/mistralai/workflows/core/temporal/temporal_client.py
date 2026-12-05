import asyncio
import concurrent.futures
import contextvars
import math
import ssl
import threading
from http import HTTPStatus
from pathlib import Path
from typing import List, Type

from pydantic import SecretStr
from temporalio.client import Client as TemporalClient
from temporalio.client import Interceptor
from temporalio.contrib.pydantic import PydanticPayloadConverter
from temporalio.converter import (
    DataConverter,
    DefaultFailureConverter,
    FailureConverter,
    PayloadCodec,
    PayloadConverter,
)
from temporalio.runtime import Runtime
from temporalio.service import ConnectConfig, HttpConnectProxyConfig, TLSConfig
from temporalio.service import ServiceClient as TemporalServiceClient

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.auth import (
    TokenProvider,
    get_token_provider,
)
from mistralai.workflows.core.auth.header_files import get_deployment_headers, get_header_files
from mistralai.workflows.core.auth.startup_read import read_credential_at_startup
from mistralai.workflows.core.config.config import config
from mistralai.workflows.core.logging import extract_error_context
from mistralai.workflows.core.temporal.runtime_metrics import build_client_runtime
from mistralai.workflows.core.tracing._temporal_tracing_interceptor import get_temporal_tracing_interceptors
from mistralai.workflows.exceptions import ErrorCode, WorkflowsException

logger = get_logger(__name__)

DEFAULT_NAMESPACE = "default"


# Temporal's bridge flattens tonic/h2 connection failures into RuntimeError text.
_TEMPORAL_UNAUTHORIZED_STATUS_MARKERS = ("status: 401 Unauthorized", "code: Unauthenticated")

_worker_service_client: contextvars.ContextVar["TemporalServiceClient | None"] = contextvars.ContextVar(
    "worker_service_client", default=None
)


def set_worker_service_client(service_client: "TemporalServiceClient | None") -> None:
    _worker_service_client.set(service_client)


def get_worker_service_client() -> "TemporalServiceClient | None":
    return _worker_service_client.get()


# Fire this long after the provider's internal refresh point (exp - margin), so get_token() has already
# re-read the rotated token; also the wait when no new token is ready yet.
_TEMPORAL_TOKEN_REFRESH_DELAY_SECONDS = 5.0

# Header files carry no expiry, so they are polled; rotated Kubernetes tokens stay valid for minutes
# after the kubelet writes the new one.
_TEMPORAL_HEADER_FILES_REFRESH_SECONDS = 60.0


def _get_proxy_basic_auth(
    proxy_user: str | None,
    proxy_pass: SecretStr | None,
) -> tuple[str, str] | None:
    """
    Helper function to validate and return basic auth (user, password) for `HttpConnectProxyConfig`.
    Logs a warning when only one of user/pass is set instead of silently disabling auth.
    """
    user = (proxy_user or "").strip() or None
    pass_val = (proxy_pass.get_secret_value() if proxy_pass else "") or None
    if user and pass_val:
        return (user, pass_val)
    if (user is not None) != (pass_val is not None):
        logger.warning(
            "Incomplete proxy basic auth config, both user and pass must be set; ignoring auth",
            has_user=user is not None,
            has_pass=pass_val is not None,
        )
    return None


def _resolve_temporal_tls(
    tls: bool,
    ca_path: str | None,
    client_identity: tuple[str, str] | None = None,
) -> bool | TLSConfig:
    """Resolve the TLS setting for a Temporal connection, adding a pinned root CA and/or an mTLS
    client identity when configured.

    ``tls`` stays authoritative over whether TLS is used at all; a CA only supplies a trust root and
    a client cert only supplies the worker's identity. Callers pass the effective flag: local
    configuration if it set ``temporal.tls``, else the value config discovery took from whoami.

    A pinned CA *replaces* the default trust roots, so every failure to honour either the CA or the
    client identity raises rather than falling back to plain ``tls``: falling back would connect over
    the public roots -- or in the clear, or without the required identity -- to precisely the
    endpoint the caller meant to pin.
    """
    if not ca_path and client_identity is None:
        return tls

    if not tls:
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=(
                "Temporal TLS material (root CA or mTLS client certificate) is configured but TLS "
                "is off; set TEMPORAL_TLS=true or unset the TLS material"
            ),
        )

    server_root_ca_cert = _read_temporal_ca(ca_path) if ca_path else None
    client_cert, client_private_key = (
        _read_temporal_client_identity(*client_identity) if client_identity is not None else (None, None)
    )
    logger.info(
        "configuring temporal TLS",
        pinned_root_ca=server_root_ca_cert is not None,
        mtls_client_cert=client_cert is not None,
    )
    return TLSConfig(
        server_root_ca_cert=server_root_ca_cert,
        client_cert=client_cert,
        client_private_key=client_private_key,
    )


def _read_temporal_ca(ca_path: str) -> bytes:
    try:
        ca_cert = Path(ca_path).read_bytes()
    except (OSError, ValueError) as exc:
        # ValueError rather than OSError for a path holding an embedded NUL byte.
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=f"Cannot read Temporal TLS root CA at {ca_path}",
        ) from exc

    if not ca_cert.strip():
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=f"Temporal TLS root CA at {ca_path} is empty",
        )

    # Parse it here, otherwise a wrong-but-readable file surfaces as an opaque error from Temporal's
    # Rust core. `ssl` decodes the DER inside the PEM envelope, so a truncated or corrupted
    # certificate is caught too.
    try:
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=ca_cert.decode())
    # ValueError also covers the UnicodeDecodeError of a binary (DER) file; ssl.SSLError is an OSError.
    except (ssl.SSLError, ValueError) as exc:
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=f"Temporal TLS root CA at {ca_path} is not a valid PEM certificate: {exc}",
        ) from exc

    return ca_cert


def _read_temporal_client_identity(cert_path: str, key_path: str) -> tuple[bytes, bytes]:
    # load_cert_chain reads both files and checks the key matches the cert, so a wrong-but-readable
    # or mismatched pair fails here with a clear error instead of an opaque one from Temporal's core.
    try:
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_cert_chain(cert_path, key_path)
    except (ssl.SSLError, OSError, ValueError) as exc:
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=f"Cannot load Temporal mTLS client cert/key ({cert_path}, {key_path}): {exc}",
        ) from exc
    return Path(cert_path).read_bytes(), Path(key_path).read_bytes()


def _resolve_temporal_token() -> TokenProvider | None:
    """Resolve the Temporal bearer source: explicit ``config.temporal.api_key`` wins, else the SDK provider.

    ``get_token_provider`` already applies that precedence — a truthy ``explicit_key`` is wrapped as a
    ``StaticTokenProvider``, otherwise it falls back to the SA-token path then ``MISTRAL_API_KEY``.
    """
    return get_token_provider(config.temporal.api_key)


async def _read_temporal_token(provider: TokenProvider) -> str:
    return await read_credential_at_startup(provider.get_token, "token")


async def _read_temporal_rpc_metadata() -> dict[str, str]:
    return await read_credential_at_startup(get_deployment_headers, "header files")


def _connection_error_status(exc: Exception, *, uses_http_connect_proxy: bool) -> HTTPStatus:
    message = str(exc)
    if uses_http_connect_proxy and "CONNECT call failed with status: 401 Unauthorized" in message:
        return HTTPStatus.INTERNAL_SERVER_ERROR
    if any(marker in message for marker in _TEMPORAL_UNAUTHORIZED_STATUS_MARKERS):
        return HTTPStatus.UNAUTHORIZED
    return HTTPStatus.INTERNAL_SERVER_ERROR


async def create_temporal_service_client(
    runtime: Runtime | None = None,
    *,
    target_host: str | None = None,
    tls: bool | None = None,
    lazy: bool = False,
) -> TemporalServiceClient:
    """Connect to Temporal, by default at ``config.temporal.server_url`` with ``config.temporal.tls``.

    ``target_host`` and ``tls`` connect to another frontend with the same credentials and TLS material.
    A ``lazy`` client connects on its first call, so an unreachable frontend doesn't fail the caller's startup.
    """
    # The worker passes its pre-built (buffered) runtime; pump-less callers get a direct-OTLP client runtime
    # (self-exporting, no drainer) — metrics for static creds / explicit endpoints, disabled under rotation.
    if runtime is None:
        runtime = build_client_runtime()
    if target_host is None:
        target_host = config.temporal.server_url
    resolved_tls = _resolve_temporal_tls(
        config.temporal.tls if tls is None else tls,
        config.temporal.tls_server_root_ca_cert_path,
        config.common.mtls_client_identity,
    )
    logger.info(
        "creating temporal service client",
        url=target_host,
        tls=bool(resolved_tls),
        pinned_root_ca=config.temporal.tls_server_root_ca_cert_path is not None,
        mtls_client_cert=config.common.mtls_client_identity is not None,
        runtime=runtime,
    )
    provider = _resolve_temporal_token()
    temporal_api_key = await _read_temporal_token(provider) if provider else None
    rpc_metadata = await _read_temporal_rpc_metadata()

    http_connect_proxy_config = None
    if config.temporal.http_proxy_target_host:
        basic_auth = _get_proxy_basic_auth(
            config.temporal.http_proxy_basic_auth_user,
            config.temporal.http_proxy_basic_auth_pass,
        )
        http_connect_proxy_config = HttpConnectProxyConfig(
            target_host=config.temporal.http_proxy_target_host,
            basic_auth=basic_auth,
        )
        logger.info(
            "using HTTP CONNECT proxy for temporal connection",
            proxy_target_host=config.temporal.http_proxy_target_host,
        )

    connect_config = ConnectConfig(
        target_host=target_host,
        api_key=temporal_api_key or None,
        rpc_metadata=rpc_metadata,
        runtime=runtime,
        tls=resolved_tls,
        http_connect_proxy_config=http_connect_proxy_config,
        lazy=lazy,
    )
    try:
        service_client = await TemporalServiceClient.connect(connect_config)
    except Exception as exc:
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message="Failed to connect to Temporal Service Client",
            status=_connection_error_status(exc, uses_http_connect_proxy=http_connect_proxy_config is not None),
        ) from exc
    logger.info("connected to temporal service client", url=target_host, lazy=lazy)
    return service_client


async def refresh_temporal_api_key(
    service_client: TemporalServiceClient,
    *,
    delay_seconds: float = _TEMPORAL_TOKEN_REFRESH_DELAY_SECONDS,
) -> None:
    """Keep the live Temporal connection's bearer current for a rotating credential.

    Temporal sets the api_key once at connect and exposes no per-RPC auth callback, so the only way to
    refresh is to push via ``update_api_key``. The provider reports how long until it next refreshes the
    token (``get_token_with_max_age``); we wake ``delay_seconds`` after that point, by which time
    ``get_token()`` has already re-read the rotated token — so the push always lands before expiry.
    Non-rotating credentials never change, so they need no loop.

    The loop runs in a dedicated thread: an async activity that never awaits blocks the event loop, while
    the Temporal pollers keep running in Rust threads and would otherwise poll with an expired token.
    """
    provider = _resolve_temporal_token()
    if provider is None:
        return
    stop = threading.Event()
    finished: concurrent.futures.Future[None] = concurrent.futures.Future()

    def run() -> None:
        try:
            _refresh_temporal_api_key_until_stopped(service_client, provider, stop, delay_seconds)
        except BaseException as exc:
            finished.set_exception(exc)
        else:
            finished.set_result(None)

    # A pending future gets cancelled by a second task.cancel(), and the thread's set_result would then raise.
    finished.set_running_or_notify_cancel()
    # Not asyncio.to_thread: this loop lives as long as the worker, so it would hold a default-executor
    # thread that activities share. Daemon, so a missed cancellation never blocks process exit.
    threading.Thread(
        target=contextvars.copy_context().run, args=(run,), name="temporal-token-refresh", daemon=True
    ).start()
    refresh = asyncio.wrap_future(finished)
    try:
        await asyncio.shield(refresh)
    finally:
        stop.set()
        # Wait for the thread to exit, so no token is pushed once the worker has shut down.
        await refresh


def _refresh_temporal_api_key_until_stopped(
    service_client: TemporalServiceClient,
    provider: TokenProvider,
    stop: threading.Event,
    delay_seconds: float,
) -> None:
    last_pushed: str | None = None
    while not stop.is_set():
        try:
            token, time_until_refresh = provider.get_token_with_max_age()
            if math.isinf(time_until_refresh):
                return  # non-rotating credential: the connection already holds it; nothing to maintain
            if token != last_pushed:
                service_client.update_api_key(token)
                last_pushed = token
                logger.debug("updated temporal api key from token provider")
        except Exception as exc:
            logger.warning("failed to refresh temporal token", **extract_error_context(exc))
            stop.wait(delay_seconds)
            continue
        # Event.wait raises OverflowError past TIMEOUT_MAX, e.g. for a token that expires centuries from now.
        stop.wait(min(time_until_refresh + delay_seconds, threading.TIMEOUT_MAX))


async def refresh_temporal_header_files(
    service_client: TemporalServiceClient,
    *,
    interval_seconds: float = _TEMPORAL_HEADER_FILES_REFRESH_SECONDS,
) -> None:
    """Keep the live Temporal connection's metadata in sync with ``MISTRAL_API_HEADER_FILES``."""
    if get_header_files() is None:
        return
    last_pushed: dict[str, str] | None = None
    while True:
        try:
            metadata = get_deployment_headers()
            if metadata != last_pushed:
                service_client.update_rpc_metadata(metadata)
                last_pushed = metadata
                logger.debug("updated temporal rpc metadata from header files")
        except Exception as exc:
            logger.warning("failed to refresh temporal header files", **extract_error_context(exc))
        await asyncio.sleep(interval_seconds)


async def refresh_temporal_credentials(service_client: TemporalServiceClient) -> None:
    """Keep the live Temporal connection's rotating credentials current: its bearer and its header files."""
    await asyncio.gather(
        refresh_temporal_api_key(service_client),
        refresh_temporal_header_files(service_client),
    )


async def create_temporal_client(
    namespace: str | None = None,
    temporal_service_client: TemporalServiceClient | None = None,
    payload_converter: Type[PayloadConverter] = PydanticPayloadConverter,
    payload_codec: PayloadCodec | None = None,
    extra_interceptors: List[Interceptor] | None = None,
    add_tracing_interceptors: bool = True,
    runtime: Runtime | None = None,
    failure_converter: Type[FailureConverter] = DefaultFailureConverter,
) -> TemporalClient:
    """
    Create and connect to a Temporal client with appropriate configuration.

    Args:
        namespace: Optional namespace to connect to
        temporal_sevice: Optional Temporal service client to use for namespace lookup

    Returns:
        Connected Temporal client instance

    Raises:
        ValueError: If connection fails
    """
    if not namespace:
        namespace = config.temporal.namespace

    interceptors: List[Interceptor] = []

    if extra_interceptors:
        interceptors.extend(extra_interceptors)

    # The worker supplies pre-ordered tracing interceptors itself (add_tracing_interceptors=False).
    if add_tracing_interceptors:
        tracing_interceptors = get_temporal_tracing_interceptors()
        if tracing_interceptors:
            interceptors.extend(tracing_interceptors)
            logger.debug("adding OpenTelemetry tracing interceptor to Temporal client")

    if temporal_service_client is None:
        temporal_service_client = await create_temporal_service_client(runtime=runtime)

    try:
        # Connect to Temporal
        client = TemporalClient(
            temporal_service_client,
            namespace=namespace,
            data_converter=DataConverter(
                payload_converter_class=payload_converter or PydanticPayloadConverter,
                payload_codec=payload_codec,
                failure_converter_class=failure_converter,
            ),
            interceptors=interceptors,
        )

        logger.info(
            "connected to temporal frontend",
            url=config.temporal.server_url,
            namespace=namespace,
            payload_converter=payload_converter,
            payload_codec=payload_codec,
        )
    except Exception as e:
        raise WorkflowsException(
            code=ErrorCode.TEMPORAL_CONNECTION_ERROR,
            message=f"failed to connect to temporal frontend at {config.temporal.server_url}",
        ) from e

    return client
