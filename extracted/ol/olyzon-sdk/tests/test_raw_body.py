"""Raw binary bodies (an image, a file), through the API `just codegen`
generates from sdk/fixtures/openapi/pictures.json, against the fake platform,
which verifies every proof: sent as they are, with their `Content-Type`, and
left out of the proof where the operation says (`x-olyzon-body: "unsigned"`);
there, its chunks too, sent as they come. The TypeScript SDK's
`test/raw-body.test.ts`."""

from __future__ import annotations

import queue
import threading
from collections.abc import AsyncIterator, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast

import anyio
import httpx2
import pytest

from olyzon import AsyncClient, Client, ServiceError
from olyzon._core.dpop import sha256
from olyzon._core.transport import AsyncTransport, CallScope, Transport

from ._generated.pictures._facade import AsyncPicturesApi, PicturesApi
from .fake_platform import FakePlatform, decode_jwt

PICTURES = "https://pictures.us.stg.api.olyzon.ai"
#: A PNG's first bytes, and one that is not valid UTF-8.
IMAGE = b"\x89PNG\r\n\x1a\n\xff"
SETTINGS: dict[str, Any] = {
    "api_key": "ak_test",
    "org_id": "org_agency",
    "environment": "stg",
    "region": "us",
    "from_environment": False,
}
SCOPE = CallScope(org_id="org_agency")


def pictures(transport: httpx2.BaseTransport) -> PicturesApi:
    """The fixture's API, as a `Client` would have it."""
    client = Client(transport=transport, **SETTINGS)
    return PicturesApi(Transport(client.user, SCOPE, "pictures", PICTURES))


def test_an_unsigned_body_is_sent_as_it_is_its_proof_without_hbd() -> None:
    platform = FakePlatform()
    pictures(platform.transport).set_profile_image(body=IMAGE, content_type="image/jpeg")
    call = platform.calls[-1]
    assert call.request.method == "PUT"
    assert call.request.url.path == "/v1/profile/image"
    assert call.request.content == IMAGE
    assert call.request.headers["Content-Type"] == "image/jpeg"
    assert call.request.headers["X-Olyzon-Body"] == "unsigned"
    assert "hbd" not in call.proof.claims


def test_a_signed_raw_body_its_proof_covering_its_bytes() -> None:
    platform = FakePlatform()
    pictures(platform.transport).put_document("doc_1", body=IMAGE)
    call = platform.calls[-1]
    assert call.request.url.path == "/v1/documents/doc_1"
    assert call.request.content == IMAGE
    assert call.request.headers["Content-Type"] == "application/pdf"
    assert "X-Olyzon-Body" not in call.request.headers
    assert call.proof.claims["hbd"] == sha256(IMAGE)


def test_an_error_answer_is_a_service_error() -> None:
    platform = FakePlatform()

    def too_large(request: httpx2.Request) -> httpx2.Response:
        if request.url.host != "pictures.us.stg.api.olyzon.ai":
            return platform.handle(request)
        return httpx2.Response(
            413, json={"error": "payload_too_large", "error_description": "at most 5 MB"}
        )

    with pytest.raises(ServiceError) as raised:
        pictures(httpx2.MockTransport(too_large)).set_profile_image(
            body=IMAGE, content_type="image/png"
        )
    assert (raised.value.status, raised.value.code) == (413, "payload_too_large")


def test_async_an_unsigned_body() -> None:
    platform = FakePlatform()

    async def main() -> None:
        async with AsyncClient(transport=platform.transport, **SETTINGS) as client:
            api = AsyncPicturesApi(AsyncTransport(client.user, SCOPE, "pictures", PICTURES))
            await api.set_profile_image(body=IMAGE, content_type="image/gif")

    anyio.run(main)
    call = platform.calls[-1]
    assert call.request.content == IMAGE
    assert call.request.headers["Content-Type"] == "image/gif"
    assert call.request.headers["X-Olyzon-Body"] == "unsigned"
    assert "hbd" not in call.proof.claims


class _Chunks(BaseHTTPRequestHandler):
    """A service that reads a chunked body frame by frame, as it arrives."""

    server: _ChunkServer

    def do_PUT(self) -> None:
        self.server.headers = dict(self.headers)
        assert self.headers["Transfer-Encoding"] == "chunked", "sent as it comes"
        while size := int(self.rfile.readline().strip(), 16):
            self.server.chunks.put(self.rfile.read(size))
            self.rfile.readline()
        self.rfile.readline()
        self.send_response(204)
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        pass


class _ChunkServer(ThreadingHTTPServer):
    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Chunks)
        self.chunks: queue.Queue[bytes] = queue.Queue()
        self.headers: dict[str, str] = {}

    @property
    def origin(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


class _Routed(httpx2.BaseTransport, httpx2.AsyncBaseTransport):
    """The fake platform's STS; the local server for the service."""

    def __init__(self, platform: FakePlatform) -> None:
        self._platform = platform.transport
        self._http = httpx2.HTTPTransport()
        self._async_http = httpx2.AsyncHTTPTransport()

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "127.0.0.1":
            return self._http.handle_request(request)
        return self._platform.handle_request(request)

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "127.0.0.1":
            return await self._async_http.handle_async_request(request)
        return await self._platform.handle_async_request(request)


LINES = [b'{"caption":"one"}\n', b'{"caption":"two"}\n']


def _check_unsigned(server: _ChunkServer) -> None:
    headers = {key.lower(): value for key, value in server.headers.items()}
    assert headers["x-olyzon-body"] == "unsigned"
    assert headers["content-type"] == "application/x-ndjson"
    claims = decode_jwt(headers["dpop"])
    assert "hbd" not in claims
    assert "ath" in claims, "with the session"


def test_a_streamed_body_reaches_the_service_chunk_by_chunk_before_it_ends() -> None:
    server = _ChunkServer()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = Client(transport=_Routed(FakePlatform()), **SETTINGS)
        api = PicturesApi(Transport(client.user, SCOPE, "pictures", server.origin))

        def lines() -> Iterator[bytes]:
            yield LINES[0]
            # The first line has arrived before the second is written.
            assert server.chunks.get(timeout=5) == LINES[0]
            yield LINES[1]

        api.stream_captions("alb_1", body=lines())
        assert server.chunks.get(timeout=5) == LINES[1]
        _check_unsigned(server)
    finally:
        server.shutdown()


def test_async_a_streamed_body_reaches_the_service_chunk_by_chunk() -> None:
    server = _ChunkServer()
    threading.Thread(target=server.serve_forever, daemon=True).start()

    async def main() -> None:
        async with AsyncClient(transport=_Routed(FakePlatform()), **SETTINGS) as client:
            api = AsyncPicturesApi(AsyncTransport(client.user, SCOPE, "pictures", server.origin))

            async def lines() -> AsyncIterator[bytes]:
                yield LINES[0]
                first = await anyio.to_thread.run_sync(lambda: server.chunks.get(timeout=5))
                assert first == LINES[0]
                yield LINES[1]

            await api.stream_captions("alb_1", body=lines())

    try:
        anyio.run(main)
        assert server.chunks.get(timeout=5) == LINES[1]
        _check_unsigned(server)
    finally:
        server.shutdown()


def test_an_unsigned_raw_body_may_be_chunks_too() -> None:
    platform = FakePlatform()
    pictures(platform.transport).set_profile_image(
        body=iter([IMAGE[:4], IMAGE[4:]]), content_type="image/png"
    )
    call = platform.calls[-1]
    assert call.request.content == IMAGE
    assert "hbd" not in call.proof.claims


def test_chunks_the_proof_would_cover_are_refused_before_any_request() -> None:
    platform = FakePlatform()
    with pytest.raises(TypeError, match="cannot be covered by the proof"):
        # Its type takes none: a caller without types.
        pictures(platform.transport).put_document("doc_1", body=cast(Any, iter([IMAGE])))
    assert platform.calls == []
