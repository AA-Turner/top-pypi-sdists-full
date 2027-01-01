import asyncio
import base64
import json
import ssl
from functools import partial

import certifi
import httpx
import pytest

from segmentstream import _proxy_http
from segmentstream._proxy_stream import MAX_FRAME_BYTES, STREAM_MEDIA_TYPE
from segmentstream._runtime_context import (
    RuntimeContextError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    _RuntimeConnection,
)
from segmentstream.connections._http_client import Connection


def frame(value):
    return json.dumps(value, separators=(",", ":")).encode() + b"\n"


HEADER = frame({"statusCode": 200, "headers": [["content-type", "application/json"]]})
END = frame({"end": True})


def data(value):
    return frame({"data": base64.b64encode(value).decode()})


class Wire(httpx.SyncByteStream, httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks
        self.read = 0
        self.closed = False

    def __iter__(self):
        for chunk in self.chunks:
            self.read += 1
            yield chunk

    async def __aiter__(self):
        for chunk in self:
            await asyncio.sleep(0)
            yield chunk

    def close(self):
        self.closed = True

    async def aclose(self):
        self.closed = True


def transport(wire, status=200):
    def handle(request):
        assert request.headers["accept"] == STREAM_MEDIA_TYPE
        return httpx.Response(status, headers={"Content-Type": STREAM_MEDIA_TYPE}, stream=wire)

    return httpx.MockTransport(handle)


def open_sync(wire, **kwargs):
    return _proxy_http.open_proxy(
        "https://proxy.example/", {}, {}, transport=transport(wire, **kwargs)
    )


async def open_async(wire, **kwargs):
    return await _proxy_http.open_async_proxy(
        "https://proxy.example/", {}, {}, transport=transport(wire, **kwargs)
    )


@pytest.mark.parametrize("use_async", [False, True])
def test_streaming_is_lazy_and_early_close_releases_network(use_async):
    wire = Wire([HEADER, *([data(b"x" * 65536)] * 100), END])
    if use_async:

        async def run():
            response = await open_async(wire)
            assert wire.read == 1
            assert await anext(response.aiter_bytes()) == b"x" * 65536
            assert wire.read == 2
            await response.aclose()

        asyncio.run(run())
    else:
        response = open_sync(wire)
        assert wire.read == 1
        assert next(response.iter_bytes()) == b"x" * 65536
        assert wire.read == 2
        response.close()
    assert wire.closed


@pytest.mark.parametrize("use_async", [False, True])
@pytest.mark.parametrize("read_body", [False, True])
def test_httpx_large_json_and_client_close_of_unread_response(monkeypatch, use_async, read_body):
    chunks = [b'{"value":"', *([b"x" * 65536] * 100), b'"}']
    wire = Wire([HEADER, *(data(chunk) for chunk in chunks), END])
    mock = transport(wire)
    monkeypatch.setattr(_proxy_http, "open_proxy", partial(_proxy_http.open_proxy, transport=mock))
    monkeypatch.setattr(
        _proxy_http, "open_async_proxy", partial(_proxy_http.open_async_proxy, transport=mock)
    )

    class Provider:
        def get_connection_configuration(self, key):
            return _RuntimeConnection(
                key=key, apis={"api": "https://api.example/"}, defaultApi="api"
            )

        def get_connection_request(self, key):
            return "https://proxy.example/", {}

    connection = Connection("test", Provider())
    if use_async:

        async def run():
            async with connection.get_async_http_client() as client:
                request = client.build_request("POST", "/report", json={"query": "report"})
                response = await client.send(request, stream=not read_body)
                if read_body:
                    assert len(response.json()["value"]) == 6553600
                else:
                    assert wire.read == 1

        asyncio.run(run())
    else:
        with connection.get_http_client() as client:
            request = client.build_request("POST", "/report", json={"query": "report"})
            response = client.send(request, stream=not read_body)
            if read_body:
                assert len(response.json()["value"]) == 6553600
            else:
                assert wire.read == 1
    assert wire.closed


@pytest.mark.parametrize("use_async", [False, True])
@pytest.mark.parametrize(
    "chunks",
    [
        [HEADER, data(b"partial")],
        [HEADER, data(b"partial"), frame({"error": "connection_proxy_unavailable"})],
        [HEADER, END, data(b"extra")],
        [HEADER, frame({"data": "not-base64"}), END],
        [HEADER, b"x" * (MAX_FRAME_BYTES + 1)],
        [HEADER, data(b"x"), b'{"end":tr'],
        [frame({"statusCode": True, "headers": []})],
    ],
)
def test_invalid_or_incomplete_streams_raise_and_close(chunks, use_async):
    wire = Wire(chunks)
    with pytest.raises(RuntimeContextError):
        if use_async:

            async def run():
                response = await open_async(wire)
                await response.aread()

            asyncio.run(run())
        else:
            open_sync(wire).read()
    assert wire.closed


def test_frames_can_be_split_at_every_byte_and_provider_status_preserved():
    raw = frame({"statusCode": 429, "headers": [["retry-after", "30"]]}) + data(b"quota") + END
    wire = Wire([bytes([byte]) for byte in raw])
    response = open_sync(wire)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"
    assert response.read() == b"quota"
    assert wire.closed


@pytest.mark.parametrize(
    "status,error",
    [
        (403, RuntimeValueNotGrantedError),
        (503, RuntimeContextUnavailableError),
    ],
)
def test_proxy_errors_are_not_provider_responses(status, error):
    wire = Wire([b"sensitive diagnostic"])
    with pytest.raises(error) as caught:
        open_sync(wire, status=status)
    assert "sensitive" not in str(caught.value)
    assert wire.read == 0
    assert wire.closed


@pytest.mark.parametrize("use_async", [False, True])
def test_refusal_reports_segmentstream_detail(use_async):
    body = json.dumps(
        {
            "error": "invalid_connection",
            "detail": "The provider redirected to https://storage.example/.",
            "requestId": "00000000-0000-4000-8000-000000000000",
            "retryable": False,
        }
    ).encode()

    def handle(request):
        return httpx.Response(
            400,
            headers={
                "Content-Type": "application/json",
                "x-request-id": "00000000-0000-4000-8000-000000000000",
            },
            content=body,
        )

    mock = httpx.MockTransport(handle)
    with pytest.raises(RuntimeContextError) as caught:
        if use_async:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)
    assert str(caught.value) == (
        "SegmentStream rejected the HTTP connection request (HTTP 400): "
        "The provider redirected to https://storage.example/. "
        "(request 00000000-0000-4000-8000-000000000000)"
    )
    assert caught.value.detail == "The provider redirected to https://storage.example/."
    assert caught.value.request_id == "00000000-0000-4000-8000-000000000000"


def test_refusal_without_detail_reports_status():
    mock = httpx.MockTransport(lambda request: httpx.Response(400, content=b"not json"))
    with pytest.raises(RuntimeContextError) as caught:
        _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)
    assert str(caught.value) == "SegmentStream rejected the HTTP connection request (HTTP 400)."


@pytest.mark.parametrize("status", [400, 403, 503])
def test_proxy_request_reference_without_a_json_body(status):
    reference = "7a000000-0000-4000-8000-000000000000"
    body = Wire([b"provider content"])
    mock = httpx.MockTransport(
        lambda _: httpx.Response(status, headers={"x-request-id": reference}, stream=body)
    )
    with pytest.raises(RuntimeContextError) as caught:
        _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)
    assert caught.value.request_id == reference
    assert reference in str(caught.value)
    assert caught.value.detail is None
    assert body.read == 0


def test_async_cancellation_closes_active_network_stream():
    async def run():
        blocked = asyncio.Event()

        class BlockedWire(Wire):
            async def __aiter__(self):
                yield HEADER
                blocked.set()
                await asyncio.Event().wait()

        wire = BlockedWire([])
        response = await open_async(wire)
        task = asyncio.create_task(response.aread())
        await blocked.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert wire.closed

    asyncio.run(run())


@pytest.mark.parametrize("asynchronous", [False, True])
def test_proxy_uses_runtime_tls_roots_without_environment_proxy_routing(monkeypatch, asynchronous):
    context = ssl.create_default_context()
    assert context.check_hostname
    assert context.verify_mode == ssl.CERT_REQUIRED
    monkeypatch.setattr(_proxy_http.ssl, "create_default_context", lambda: context)
    client_name = "AsyncClient" if asynchronous else "Client"
    original = getattr(httpx, client_name)
    captured = []

    def client(**kwargs):
        captured.append(kwargs)
        return original(**kwargs)

    monkeypatch.setattr(httpx, client_name, client)
    wire = Wire([HEADER, data(b"ok"), END])
    if asynchronous:

        async def consume():
            response = await _proxy_http.open_async_proxy(
                "https://proxy.example/", {}, {}, transport=transport(wire)
            )
            assert await response.aread() == b"ok"
            await response.aclose()

        asyncio.run(consume())
    else:
        response = open_sync(wire)
        assert response.read() == b"ok"
        response.close()
    assert captured[0]["verify"] is context
    assert captured[0]["trust_env"] is False
    # A supplied transport is the whole route: no environment proxy is mounted over it.
    assert captured[0]["proxy"] is None
    assert captured[0]["follow_redirects"] is False


def test_tls_context_falls_back_to_certifi_when_system_store_is_empty(monkeypatch):
    empty = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    assert empty.cert_store_stats()["x509_ca"] == 0
    monkeypatch.setattr(_proxy_http.ssl, "create_default_context", lambda: empty)
    bundle = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    bundle.load_verify_locations(cafile=certifi.where())

    context = _proxy_http._tls_context()

    assert context is empty
    assert context.cert_store_stats()["x509_ca"] == bundle.cert_store_stats()["x509_ca"] > 0
    assert context.check_hostname
    assert context.verify_mode == ssl.CERT_REQUIRED


def test_tls_context_keeps_populated_system_store(monkeypatch):
    system = ssl.create_default_context(cafile=certifi.where())
    loaded = system.cert_store_stats()
    assert loaded["x509_ca"] > 0
    monkeypatch.setattr(_proxy_http.ssl, "create_default_context", lambda: system)

    def unexpected():
        raise AssertionError("certifi must not be loaded over a populated system store")

    monkeypatch.setattr(_proxy_http.certifi, "where", unexpected)

    context = _proxy_http._tls_context()

    assert context is system
    assert context.cert_store_stats() == loaded


@pytest.mark.parametrize("asynchronous", [False, True])
def test_certificate_verification_failure_is_reported_with_its_cause(asynchronous):
    def handle(request):
        try:
            failure = ssl.SSLCertVerificationError(1, "certificate verify failed")
            failure.verify_message = "unable to get local issuer certificate"
            raise failure
        except ssl.SSLCertVerificationError as error:
            raise httpx.ConnectError(str(error), request=request) from error

    mock = httpx.MockTransport(handle)
    with pytest.raises(RuntimeContextError) as raised:
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)

    assert not isinstance(raised.value, RuntimeContextUnavailableError)
    assert "unable to get local issuer certificate" in str(raised.value)
    assert "SSL_CERT_FILE" in str(raised.value)
    assert isinstance(raised.value.__cause__, httpx.ConnectError)
    assert isinstance(raised.value.__cause__.__cause__, ssl.SSLCertVerificationError)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_connection_failure_remains_temporarily_unavailable(asynchronous):
    def handle(request):
        raise httpx.ConnectError("connection refused", request=request)

    mock = httpx.MockTransport(handle)
    with pytest.raises(RuntimeContextUnavailableError, match="temporarily unavailable") as raised:
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)

    assert isinstance(raised.value.__cause__, httpx.ConnectError)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_a_provider_that_did_not_answer_in_time_is_named_apart_from_a_platform_fault(asynchronous):
    detail = "The connection's provider did not answer within 30 seconds."

    def handle(request):
        return httpx.Response(
            504, json={"error": "connection_provider_timeout", "detail": detail, "retryable": True}
        )

    mock = httpx.MockTransport(handle)
    with pytest.raises(RuntimeContextUnavailableError) as raised:
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)

    assert str(raised.value) == detail


@pytest.mark.parametrize("asynchronous", [False, True])
def test_a_platform_fault_without_a_detail_stays_temporarily_unavailable(asynchronous):
    mock = httpx.MockTransport(lambda request: httpx.Response(503, text="upstream down"))
    with pytest.raises(RuntimeContextUnavailableError, match="temporarily unavailable"):
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_an_owned_connection_is_refused_by_name(asynchronous):
    from segmentstream import ConnectionOwnerRequiredError, RuntimeContextRefusedError

    def handle(request):
        return httpx.Response(
            409, json={"error": "connection_owner_required", "detail": "Owned.", "retryable": False}
        )

    mock = httpx.MockTransport(handle)
    with pytest.raises(ConnectionOwnerRequiredError) as raised:
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)

    assert isinstance(raised.value, RuntimeContextRefusedError)
    assert "rejected" not in str(raised.value)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_another_conflict_stays_a_rejection(asynchronous):
    mock = httpx.MockTransport(
        lambda request: httpx.Response(409, json={"error": "connection_authorization_required"})
    )
    with pytest.raises(RuntimeContextError, match="HTTP 409") as raised:
        if asynchronous:
            asyncio.run(
                _proxy_http.open_async_proxy("https://proxy.example/", {}, {}, transport=mock)
            )
        else:
            _proxy_http.open_proxy("https://proxy.example/", {}, {}, transport=mock)

    assert type(raised.value) is RuntimeContextError
