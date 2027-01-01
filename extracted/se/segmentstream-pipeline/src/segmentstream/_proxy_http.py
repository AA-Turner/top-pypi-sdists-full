"""HTTPX-backed streaming proxy transport, shared by local and managed execution."""

import base64
import importlib.util
import json
import ssl
import urllib.request
from collections.abc import AsyncIterator, Iterator
from contextlib import AsyncExitStack, ExitStack
from uuid import UUID

import anyio
import certifi
import httpx

from segmentstream._proxy_stream import (
    STREAM_MEDIA_TYPE,
    BodyDecoder,
    Frames,
    invalid_response,
    metadata,
)
from segmentstream._runtime_context import (
    ConnectionOwnerRequiredError,
    RuntimeContextError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    _unique_object,
)


def _detail(content: bytes) -> str | None:
    """The `detail` of SegmentStream's JSON error answer, which says what failed and why."""
    try:
        answer = json.loads(content)
    except (ValueError, UnicodeError):
        return None
    detail = answer.get("detail") if isinstance(answer, dict) else None
    return detail if isinstance(detail, str) and detail.strip() else None


def _code(content: bytes) -> str | None:
    """The `error` code of SegmentStream's JSON error answer."""
    try:
        answer = json.loads(content)
    except (ValueError, UnicodeError):
        return None
    code = answer.get("error") if isinstance(answer, dict) else None
    return code if isinstance(code, str) else None


def _status_error(response: httpx.Response, content: bytes) -> RuntimeContextError | None:
    if response.status_code == 200:
        return None
    request_id = response.headers.get("x-request-id")
    if request_id:
        try:
            request_id = str(UUID(request_id))
        except ValueError:
            request_id = None
    reference = f" (request {request_id})" if request_id else ""
    detail = None
    error: RuntimeContextError
    if response.status_code == 409 and _code(content) == "connection_owner_required":
        error = ConnectionOwnerRequiredError(
            "The connection is owned: each user of the workspace app connects their own account, "
            "and a pipeline never uses one. Declare a shared connection for the pipeline."
            + reference
        )
    elif response.status_code == 403:
        error = RuntimeValueNotGrantedError(
            "The HTTP connection was not granted to this execution." + reference
        )
    elif response.status_code >= 500:
        detail = _detail(content)
        error = RuntimeContextUnavailableError(
            (detail or "SegmentStream HTTP proxy is temporarily unavailable.") + reference
        )
    else:
        detail = _detail(content)
        message = (
            f"SegmentStream rejected the HTTP connection request (HTTP {response.status_code})"
        )
        error = RuntimeContextError(message + (f": {detail}" if detail else ".") + reference)
    error.request_id = request_id
    error.detail = detail
    return error


# SegmentStream's own JSON error answer is read, at most this much; nothing else of a failed answer.
_ERROR_BYTES = 16_384


def _explains(response: httpx.Response) -> bool:
    media = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()

    # A 409 is read too, for a refusal the SDK names, such as `connection_owner_required`.
    return (
        response.status_code >= 400 and response.status_code != 403 and media == "application/json"
    )


def _check_status(response: httpx.Response) -> None:
    if response.status_code == 200:
        return
    content = b""
    if _explains(response):
        for chunk in response.iter_bytes():
            content += chunk
            if len(content) >= _ERROR_BYTES:
                break
    error = _status_error(response, content[:_ERROR_BYTES])
    if error is not None:
        raise error


async def _check_status_async(response: httpx.Response) -> None:
    if response.status_code == 200:
        return
    content = b""
    if _explains(response):
        async for chunk in response.aiter_bytes():
            content += chunk
            if len(content) >= _ERROR_BYTES:
                break
    error = _status_error(response, content[:_ERROR_BYTES])
    if error is not None:
        raise error


def _tls_context() -> ssl.SSLContext:
    # Managed runtimes trust their own CA roots. Some local Pythons (python.org macOS builds
    # without "Install Certificates.command") load none, so fall back to certifi's bundle.
    context = ssl.create_default_context()
    if not context.cert_store_stats()["x509_ca"]:
        context.load_verify_locations(cafile=certifi.where())
    return context


_PROXY_SCHEMES = frozenset({"http", "https", "socks5", "socks5h"})


def _environment_proxy(url: str) -> str | None:
    """The proxy the environment names for this SegmentStream URL, or None.

    Only the request to SegmentStream takes it: the provider request travels in its payload and
    SegmentStream sends it, so provider traffic never leaves through this proxy. It reads the
    standard variables as urllib, curl and pip do (HTTPS_PROXY, HTTP_PROXY, ALL_PROXY, NO_PROXY,
    lowercase first). Nothing else comes from the environment: the client keeps `trust_env` off,
    so no `.netrc` credentials are sent.
    """
    target = httpx.URL(url)
    proxies = urllib.request.getproxies_environment()
    proxy = proxies.get(target.scheme) or proxies.get("all")
    if not proxy:
        return None
    # With proxies in the environment, proxy_bypass reads NO_PROXY from it on every platform.
    host = target.host if target.port is None else f"{target.host}:{target.port}"
    if urllib.request.proxy_bypass(host):
        return None
    if "://" not in proxy:
        proxy = f"http://{proxy}"
    scheme = proxy.split("://", 1)[0].lower()
    if scheme not in _PROXY_SCHEMES:
        raise RuntimeContextError(
            f"The environment names a {scheme}:// proxy for SegmentStream; use an http://, "
            "https:// or socks5:// proxy, or exclude the host with NO_PROXY."
        )
    if scheme.startswith("socks") and importlib.util.find_spec("socksio") is None:
        raise RuntimeContextError(
            "The environment names a SOCKS proxy for SegmentStream; install httpx[socks] "
            "or use an http:// or https:// proxy."
        )
    return proxy


def _proxy_origin(proxy: str) -> str:
    """The proxy's scheme, host and port, without credentials, for messages."""
    parsed = httpx.URL(proxy)
    port = f":{parsed.port}" if parsed.port is not None else ""
    return f"{parsed.scheme}://{parsed.host}{port}"


def _connection_error(error: httpx.HTTPError, proxy: str | None = None) -> RuntimeContextError:
    seen: set[int] = set()
    cause: BaseException | None = error
    while cause is not None and id(cause) not in seen:
        seen.add(id(cause))
        if isinstance(cause, ssl.SSLCertVerificationError):
            return RuntimeContextError(
                "Could not verify the SegmentStream HTTP proxy's TLS certificate "
                f"({cause.verify_message}); check this Python installation's CA "
                "certificates or SSL_CERT_FILE."
            )
        cause = cause.__cause__ or cause.__context__
    if proxy is not None and isinstance(error, (httpx.ProxyError, httpx.ConnectError)):
        return RuntimeContextUnavailableError(
            f"Could not reach SegmentStream through the environment's proxy "
            f"{_proxy_origin(proxy)}; check that proxy, or exclude the host with NO_PROXY."
        )
    return RuntimeContextUnavailableError("SegmentStream HTTP proxy is temporarily unavailable.")


# @legacy connections.proxy-legacy-json-envelope
def _legacy(content: bytes) -> Iterator[dict[str, object]]:
    try:
        value = json.loads(content, object_pairs_hook=_unique_object)
        if not isinstance(value, dict) or set(value) != {"statusCode", "headers", "body"}:
            raise ValueError()
        body = base64.b64decode(value.pop("body"), validate=True)
        if len(body) > 2 * 1024 * 1024:
            raise ValueError()
    except (ValueError, TypeError, UnicodeError):
        raise invalid_response() from None
    yield value
    for offset in range(0, len(body), 65536):
        yield {"data": base64.b64encode(body[offset : offset + 65536]).decode("ascii")}
    yield {"end": True}


def _frames(response: httpx.Response) -> Iterator[dict[str, object]]:
    decoder = Frames()
    legacy = bytearray()
    streaming = response.headers.get("content-type", "").split(";")[0] == STREAM_MEDIA_TYPE
    try:
        for chunk in response.iter_bytes():
            if streaming:
                yield from decoder.feed(chunk)
            else:
                if len(legacy) + len(chunk) > 4 * 1024 * 1024:
                    raise invalid_response()
                legacy.extend(chunk)
        if streaming:
            decoder.finish()
        else:
            # @legacy connections.proxy-legacy-json-envelope
            yield from _legacy(bytes(legacy))
    except httpx.HTTPError as error:
        raise RuntimeContextUnavailableError(
            "SegmentStream HTTP proxy stream was interrupted."
        ) from error


async def _async_frames(response: httpx.Response) -> AsyncIterator[dict[str, object]]:
    decoder = Frames()
    legacy = bytearray()
    streaming = response.headers.get("content-type", "").split(";")[0] == STREAM_MEDIA_TYPE
    try:
        async for chunk in response.aiter_bytes():
            if streaming:
                for frame in decoder.feed(chunk):
                    yield frame
            else:
                if len(legacy) + len(chunk) > 4 * 1024 * 1024:
                    raise invalid_response()
                legacy.extend(chunk)
        if streaming:
            decoder.finish()
        else:
            for frame in _legacy(bytes(legacy)):
                yield frame
    except httpx.HTTPError as error:
        raise RuntimeContextUnavailableError(
            "SegmentStream HTTP proxy stream was interrupted."
        ) from error


class _Body(httpx.SyncByteStream):
    def __init__(self, frames: Iterator[dict[str, object]], stack: ExitStack) -> None:
        self.frames = frames
        self.stack = stack

    def __iter__(self) -> Iterator[bytes]:
        decoder = BodyDecoder()
        try:
            for frame in self.frames:
                chunk = decoder.decode(frame)
                if chunk:
                    yield chunk
            decoder.finish()
        finally:
            self.close()

    def close(self) -> None:
        self.stack.close()


class _AsyncBody(httpx.AsyncByteStream):
    def __init__(self, frames: AsyncIterator[dict[str, object]], stack: AsyncExitStack) -> None:
        self.frames = frames
        self.stack = stack

    async def __aiter__(self) -> AsyncIterator[bytes]:
        decoder = BodyDecoder()
        try:
            async for frame in self.frames:
                chunk = decoder.decode(frame)
                if chunk:
                    yield chunk
            decoder.finish()
        finally:
            await self.aclose()

    async def aclose(self) -> None:
        with anyio.CancelScope(shield=True):
            await self.stack.aclose()


def open_proxy(
    url: str,
    headers: dict[str, str],
    payload: dict[str, object],
    *,
    timeout_seconds: float = 285,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Response:
    # A supplied transport is the whole route; otherwise the environment may name a proxy.
    proxy = None if transport is not None else _environment_proxy(url)
    with ExitStack() as stack:
        client = stack.enter_context(
            httpx.Client(
                transport=transport,
                proxy=proxy,
                # Trust runtime CA roots; read no other environment configuration.
                verify=_tls_context(),
                trust_env=False,
                follow_redirects=False,
                timeout=timeout_seconds,
            )
        )
        try:
            response = stack.enter_context(
                client.stream(
                    "POST",
                    url,
                    headers={**headers, "Accept": STREAM_MEDIA_TYPE},
                    json=payload,
                )
            )
            _check_status(response)
            frames = _frames(response)
            first = next(frames, None)
            status, pairs = metadata(first)
            body = _Body(frames, stack)
            result = httpx.Response(status, headers=pairs, stream=body)
            body.stack = stack.pop_all()
            return result
        except httpx.HTTPError as error:
            raise _connection_error(error, proxy) from error


async def open_async_proxy(
    url: str,
    headers: dict[str, str],
    payload: dict[str, object],
    *,
    timeout_seconds: float = 285,
    transport: httpx.AsyncBaseTransport | None = None,
) -> httpx.Response:
    # A supplied transport is the whole route; otherwise the environment may name a proxy.
    proxy = None if transport is not None else _environment_proxy(url)
    stack = AsyncExitStack()
    try:
        client = await stack.enter_async_context(
            httpx.AsyncClient(
                transport=transport,
                proxy=proxy,
                # Trust runtime CA roots; read no other environment configuration.
                verify=_tls_context(),
                trust_env=False,
                follow_redirects=False,
                timeout=timeout_seconds,
            )
        )
        response = await stack.enter_async_context(
            client.stream(
                "POST",
                url,
                headers={**headers, "Accept": STREAM_MEDIA_TYPE},
                json=payload,
            )
        )
        await _check_status_async(response)
        frames = _async_frames(response)
        first = await anext(frames, None)
        status, pairs = metadata(first)
        body = _AsyncBody(frames, stack)
        result = httpx.Response(status, headers=pairs, stream=body)
        body.stack = stack.pop_all()
        return result
    except httpx.HTTPError as error:
        raise _connection_error(error, proxy) from error
    finally:
        with anyio.CancelScope(shield=True):
            await stack.aclose()
