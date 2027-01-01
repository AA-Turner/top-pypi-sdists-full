"""Streaming downloads retain transport policy without buffering the file."""

import gzip

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError


class TrackedStream(httpx.SyncByteStream):
    def __init__(self, chunks, failure=None):
        self.chunks = chunks
        self.failure = failure
        self.consumed = 0
        self.closed = False

    def __iter__(self):
        for chunk in self.chunks:
            self.consumed += 1
            yield chunk
        if self.failure is not None:
            raise self.failure

    def close(self):
        self.closed = True


def attach(sdk, stream, *, status=200, headers=None):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(status, stream=stream, headers=headers)

    sdk.ams_admin._client.close()
    sdk.ams_admin._client = httpx.Client(transport=httpx.MockTransport(respond))
    return requests


def test_stream_is_lazy_bounded_and_keeps_encoded_route_and_auth():
    stream = TrackedStream([b"\xff" * 65536, b"\x00" * 200000, b"tail\r\n"])
    with HCSDK(access_token="synthetic-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        requests = attach(sdk, stream)
        with sdk.ams_admin.agent_files.stream_download("agent/one", "file/one") as chunks:
            assert stream.consumed == 0
            first = next(chunks)
            assert first == b"\xff" * 65536
            assert stream.consumed == 1
            remaining = list(chunks)
            assert all(0 < len(chunk) <= 65536 for chunk in remaining)
            assert b"".join(remaining) == b"\x00" * 200000 + b"tail\r\n"
        assert stream.closed
        # Closing a response must leave the SDK transport usable.
        assert not sdk.ams_admin._client.is_closed
    assert len(requests) == 1
    assert str(requests[0].url) == "https://ams.example.test/api/ams/agents/agent%2Fone/files/file%2Fone/content"
    assert requests[0].headers["Authorization"] == "Bearer synthetic-token"


@pytest.mark.parametrize("payload,compressed", [(b"", False), (b"\xff\x00\r\n" * 20000, True)], ids=["empty", "gzip"])
def test_stream_keeps_empty_and_content_decoded_bytes(payload, compressed):
    wire = gzip.compress(payload) if compressed else payload
    stream = TrackedStream([wire[:5], wire[5:]])
    with HCSDK() as sdk:
        attach(sdk, stream, headers={"Content-Encoding": "gzip"} if compressed else {})
        with sdk.ams_admin.agent_files.stream_download("agent", "file") as chunks:
            assert b"".join(chunks) == payload
    assert stream.closed


@pytest.mark.parametrize("failure", [httpx.ReadTimeout("synthetic"), httpx.ReadError("synthetic")])
def test_mid_stream_network_failure_is_wrapped_and_closes_response(failure):
    stream = TrackedStream([b"x" * 65536], failure)
    with HCSDK() as sdk:
        attach(sdk, stream)
        with pytest.raises(HealthCloudNetworkError) as error:
            with sdk.ams_admin.agent_files.stream_download("agent", "file") as chunks:
                assert next(chunks) == b"x" * 65536
                next(chunks)
        assert error.value.cause is failure
        assert stream.closed


@pytest.mark.parametrize("failure", [httpx.ConnectError("synthetic"), httpx.ConnectTimeout("synthetic")])
def test_stream_open_network_failure_uses_shared_category(failure):
    with HCSDK() as sdk:

        def respond(request):
            raise failure

        sdk.ams_admin._client.close()
        sdk.ams_admin._client = httpx.Client(transport=httpx.MockTransport(respond))
        with pytest.raises(HealthCloudNetworkError) as error:
            with sdk.ams_admin.agent_files.stream_download("agent", "file"):
                pytest.fail("failed response entered")
        assert error.value.cause is failure


@pytest.mark.parametrize("status", [101, 404, 500])
def test_stream_http_failure_preserves_status_and_closes(status):
    stream = TrackedStream([b'{"error":"synthetic error"}'])
    with HCSDK() as sdk:
        attach(sdk, stream, status=status)
        with pytest.raises(HealthCloudHTTPError) as error:
            with sdk.ams_admin.agent_files.stream_download("agent", "file"):
                pytest.fail("failed response entered")
        assert error.value.status_code == status
        assert error.value.parsed_body == {"status": status}
        assert str(error.value) == f"HTTP {status}"
    assert stream.closed


def test_stream_redirect_is_not_followed_or_read_and_hides_location():
    stream = TrackedStream([b"private redirect body"])
    with HCSDK() as sdk:
        requests = attach(sdk, stream, status=302, headers={"Location": "https://other.example.test/private"})
        with pytest.raises(HealthCloudHTTPError) as error:
            with sdk.ams_admin.agent_files.stream_download("agent", "file"):
                pytest.fail("redirect response entered")
        assert error.value.status_code == 302
        assert str(error.value) == "Service redirects are not allowed"
    assert len(requests) == 1
    assert stream.consumed == 0
    assert stream.closed


@pytest.mark.parametrize("cancel", [False, True])
def test_early_exit_and_cancellation_close_response(cancel):
    stream = TrackedStream([b"x" * 65536, b"unread"])
    with HCSDK() as sdk:
        attach(sdk, stream)
        try:
            with sdk.ams_admin.agent_files.stream_download("agent", "file") as chunks:
                next(chunks)
                if cancel:
                    raise KeyboardInterrupt
        except KeyboardInterrupt:
            assert cancel
        assert stream.closed
        assert stream.consumed == 1


def test_stream_url_guard_rejects_foreign_origin_before_request():
    with HCSDK() as sdk:
        stream = TrackedStream([])
        requests = attach(sdk, stream)
        with pytest.raises(ValueError):
            with sdk.ams_admin.stream_bytes("GET", "https://other.example.test/file"):
                pytest.fail("foreign response entered")
        assert requests == []
