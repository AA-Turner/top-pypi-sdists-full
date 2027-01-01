import json
import os
import tempfile
import threading
from collections.abc import Callable, Iterator

import pytest

import segmentstream
from segmentstream import (
    RuntimeContextError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    _runtime_context,
)

GOOGLE_SCOPE = "https://www.googleapis.com/auth/adwords"


@pytest.fixture(autouse=True)
def reset_runtime_context(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    _runtime_context._reset_runtime_context_for_testing()
    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    yield
    _runtime_context._reset_runtime_context_for_testing()


def _context_payload() -> dict[str, object]:
    return {
        "schemaVersion": 3,
        "connections": [
            {
                "key": "google_ads",
                "apis": {"default": "https://api.example.com/v1/"},
                "defaultApi": None,
            }
        ],
        "proxyGrant": "local-grant",
        "apiUrl": "https://cloud.segmentstream.com",
        "workspaceId": "0191f5e9-7375-7d31-9d7d-461d16f3b680",
    }


def _connection(payload: dict[str, object]) -> dict[str, object]:
    connections = payload["connections"]
    assert isinstance(connections, list)
    connection = connections[0]
    assert isinstance(connection, dict)
    return connection


def _install_context(
    monkeypatch: pytest.MonkeyPatch,
    payload: object,
) -> int:
    read_descriptor, write_descriptor = os.pipe()
    encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    os.write(write_descriptor, encoded)
    os.close(write_descriptor)
    monkeypatch.setenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, str(read_descriptor))
    return read_descriptor


def test_runtime_context_loads_connection_metadata_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    descriptor = _install_context(monkeypatch, _context_payload())

    base_url = str(segmentstream.get_connection("google_ads").get_http_client().base_url)

    assert base_url == "https://api.example.com/v1/"
    assert _runtime_context.RUNTIME_CONTEXT_FD_ENV not in os.environ
    with pytest.raises(OSError):
        os.fstat(descriptor)

    monkeypatch.delenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, raising=False)
    assert (
        str(segmentstream.get_connection("google_ads").get_http_client().base_url)
        == "https://api.example.com/v1/"
    )


def test_runtime_context_reports_actionable_error_when_not_in_an_execution() -> None:
    with pytest.raises(RuntimeContextUnavailableError, match="managed pipeline"):
        segmentstream.get_secret("example-secret")


def test_runtime_context_rejects_values_that_were_not_granted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_context(monkeypatch, _context_payload())

    with pytest.raises(RuntimeContextError, match="managed pipeline"):
        segmentstream.get_secret("other-secret")
    with pytest.raises(RuntimeValueNotGrantedError, match="google_analytics"):
        segmentstream.get_connection("google_analytics").get_http_client()


def test_local_runtime_context_rejects_secrets_and_invalid_connection_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_context(monkeypatch, _context_payload())

    with pytest.raises(RuntimeContextError, match="managed pipeline"):
        segmentstream.get_secret(" Google-Ads-Developer-Token ")
    with pytest.raises(ValueError, match="connection key"):
        segmentstream.get_connection("Google_Ads")


@pytest.mark.parametrize(
    "mutate",
    [
        lambda payload: payload.update({"schemaVersion": 1}),
        lambda payload: payload.update({"schemaVersion": True}),
        lambda payload: payload.update({"unexpected": True}),
        lambda payload: _connection(payload).update({"clientSecret": "forbidden"}),
        lambda payload: _connection(payload).update({"accessToken": ""}),
        lambda payload: payload["connections"].append(payload["connections"][0]),
        lambda payload: payload.update(
            {"secrets": [{"name": "api-token", "value": "must-not-leak", "version": 1}]}
        ),
    ],
)
def test_runtime_context_rejects_invalid_schema_without_exposing_values(
    monkeypatch: pytest.MonkeyPatch,
    mutate: Callable[[dict[str, object]], object],
) -> None:
    payload = _context_payload()
    mutate(payload)
    _install_context(monkeypatch, payload)

    with pytest.raises(RuntimeContextError, match="invalid") as captured:
        segmentstream.get_secret("google-ads-developer-token")

    assert "must-not-leak" not in str(captured.value)
    assert captured.value.__cause__ is None


def test_runtime_context_rejects_duplicate_json_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    read_descriptor, write_descriptor = os.pipe()
    os.write(
        write_descriptor,
        b'{"schemaVersion":2,"schemaVersion":2,"connections":[],"secrets":[]}',
    )
    os.close(write_descriptor)
    monkeypatch.setenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, str(read_descriptor))

    with pytest.raises(RuntimeContextError, match="invalid"):
        segmentstream.get_secret("example-secret")


def test_runtime_context_rejects_more_than_sixteen_total_capabilities(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = _context_payload()
    payload["connections"] = [
        {
            "key": f"connection_{index}",
            "apis": {"default": "https://api.example.com/"},
            "defaultApi": None,
        }
        for index in range(17)
    ]
    _install_context(monkeypatch, payload)

    with pytest.raises(RuntimeContextError, match="invalid"):
        segmentstream.get_secret("secret-1")


def test_runtime_context_rejects_an_oversized_payload_and_closes_the_descriptor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with tempfile.TemporaryFile() as context_file:
        context_file.write(b"x" * (_runtime_context._MAXIMUM_CONTEXT_BYTES + 1))
        context_file.seek(0)
        descriptor = os.dup(context_file.fileno())
        monkeypatch.setenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, str(descriptor))

        with pytest.raises(RuntimeContextError, match="invalid"):
            segmentstream.get_secret("example-secret")

        with pytest.raises(OSError):
            os.fstat(descriptor)


def test_runtime_context_load_is_thread_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_context(monkeypatch, _context_payload())
    barrier = threading.Barrier(3)
    values: list[str] = []

    def read_token() -> None:
        barrier.wait()
        values.append(str(segmentstream.get_connection("google_ads").get_http_client().base_url))

    first = threading.Thread(target=read_token)
    second = threading.Thread(target=read_token)
    first.start()
    second.start()
    barrier.wait()
    first.join()
    second.join()

    assert values == ["https://api.example.com/v1/", "https://api.example.com/v1/"]


def test_sdk_has_no_provider_credential_accessors() -> None:
    for name in ("get_connection_access_token", "get_connection_credentials", "OAuth2Credentials"):
        assert not hasattr(segmentstream, name)
        assert not hasattr(segmentstream.connections, name)


def test_local_context_hides_its_scoped_grant(monkeypatch) -> None:
    _install_context(monkeypatch, _context_payload())
    conn = segmentstream.get_connection("google_ads")
    assert "local-grant" not in repr(conn)
    assert "local-grant" not in repr(_runtime_context._execution_credentials_provider()._payload)
