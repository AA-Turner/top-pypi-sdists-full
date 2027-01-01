"""The sandbox worker's tasks, run in-process with fakes. No network."""

import hashlib
import json
import socket
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from lazaret_ml.worker import main as worker

CLEAN_ENV = {"PATH": "/usr/bin", "HOME": "/home/worker", "LANG": "C.UTF-8"}


def refuse(host: str, port: int, timeout: float) -> socket.socket:
    raise OSError("unreachable")


def selftest(tmp_path: Path, **overrides: object) -> dict[str, worker.Result]:
    quarantine = tmp_path / "q"
    quarantine.mkdir()
    read_only = tmp_path / "ro"
    read_only.mkdir()
    read_only.chmod(0o500)
    kwargs: dict[str, object] = {
        "proxy": None,
        "quarantine": quarantine,
        "read_only_probe": read_only / "missing-dir" / "probe",
        "environ": CLEAN_ENV,
        "connect": refuse,
        "kernel": "4.19.0-gvisor",
        "uid": 1000,
    }
    kwargs.update(overrides)
    return {r.name: r for r in worker.selftest(**kwargs)}  # type: ignore[arg-type]


def test_selftest_passes_in_a_good_sandbox(tmp_path: Path) -> None:
    results = selftest(tmp_path)
    assert all(r.ok for r in results.values()), results
    assert set(results) == {
        "gvisor",
        "not-root",
        "no-secrets",
        "read-only-root",
        "quarantine-writable",
        "no-direct-network",
    }


def test_selftest_fails_outside_gvisor(tmp_path: Path) -> None:
    results = selftest(tmp_path, kernel="6.6.87.2-microsoft-standard-WSL2")
    assert not results["gvisor"].ok


def test_selftest_fails_as_root(tmp_path: Path) -> None:
    assert not selftest(tmp_path, uid=0)["not-root"].ok


@pytest.mark.parametrize("name", ["HF_TOKEN", "AWS_SECRET_ACCESS_KEY", "MY_API_KEY", "GH_TOKEN"])
def test_selftest_fails_with_secrets_in_env(tmp_path: Path, name: str) -> None:
    result = selftest(tmp_path, environ={**CLEAN_ENV, name: "value"})["no-secrets"]
    assert not result.ok
    assert name in result.detail
    assert "value" not in result.detail


def test_selftest_fails_when_root_is_writable(tmp_path: Path) -> None:
    assert not selftest(tmp_path, read_only_probe=tmp_path / "probe")["read-only-root"].ok
    assert not (tmp_path / "probe").exists()


def test_selftest_fails_when_quarantine_is_not_writable(tmp_path: Path) -> None:
    results = selftest(tmp_path, quarantine=tmp_path / "nope" / "missing")
    assert not results["quarantine-writable"].ok


def test_selftest_fails_with_a_direct_route(tmp_path: Path) -> None:
    def connect(host: str, port: int, timeout: float) -> socket.socket:
        if host == "169.254.169.254":
            return socket.socket()
        raise OSError("unreachable")

    result = selftest(tmp_path, connect=connect)["no-direct-network"]
    assert not result.ok
    assert "169.254.169.254:80" in result.detail


class FakeSocket:
    def __init__(self, replies: dict[str, bytes]) -> None:
        self.replies = replies
        self.sent = b""

    def sendall(self, data: bytes) -> None:
        self.sent = data

    def recv(self, size: int) -> bytes:
        host = self.sent.split(b" ")[1].split(b":")[0].decode()
        return self.replies[host]

    def close(self) -> None:
        pass


def proxy_connector(replies: dict[str, bytes]) -> worker.Connector:
    def connect(host: str, port: int, timeout: float) -> socket.socket:
        if host == "proxy":
            return FakeSocket(replies)  # type: ignore[return-value]
        raise OSError("unreachable")

    return connect


def test_selftest_checks_the_proxy(tmp_path: Path) -> None:
    good = proxy_connector(
        {
            "example.com": b"HTTP/1.1 403 Forbidden\r\n\r\n",
            "huggingface.co": b"HTTP/1.1 200 OK\r\n\r\n",
        }
    )
    results = selftest(tmp_path, proxy="http://proxy:3128", connect=good)
    assert results["proxy-refuses-others"].ok
    assert results["proxy-reaches-hub"].ok

    leaky = proxy_connector(
        {"example.com": b"HTTP/1.1 200 OK\r\n\r\n", "huggingface.co": b"HTTP/1.1 200 OK\r\n\r\n"}
    )
    (tmp_path / "again").mkdir()
    results = selftest(tmp_path / "again", proxy="http://proxy:3128", connect=leaky)
    assert not results["proxy-refuses-others"].ok


def test_selftest_fails_when_the_proxy_is_unreachable(tmp_path: Path) -> None:
    results = selftest(tmp_path, proxy="http://proxy:3128")
    assert not results["proxy-reaches-hub"].ok


BODY = b"hello weights"


def spec(path: str = "model.safetensors", size: int = len(BODY)) -> dict[str, object]:
    return {"path": path, "size": size, "url": f"https://huggingface.co/r/resolve/c/{path}"}


def transport(body: bytes = BODY, status: int = 200) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(status, content=body))


class Interrupted(httpx.SyncByteStream):
    def __iter__(self) -> Iterator[bytes]:
        yield BODY[:5]
        raise httpx.ReadError("dropped connection")


@pytest.mark.parametrize("interrupt", [True, False])
def test_resume_pinned_download(tmp_path: Path, interrupt: bool) -> None:
    requests = []

    def send(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.headers["accept-encoding"] == "identity"
        if len(requests) == 1:
            assert "range" not in request.headers
            stream = Interrupted() if interrupt else httpx.ByteStream(BODY[:5])
            return httpx.Response(200, stream=stream, headers={"ETag": '"v1"'})
        assert request.headers["range"] == "bytes=5-"
        assert request.headers["if-range"] == '"v1"'
        return httpx.Response(206, content=BODY[5:], headers={"Content-Range": "bytes 5-12/13"})

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert result.ok and result.bytes == len(BODY)
    assert len(requests) == 2
    assert (tmp_path / "files/model.safetensors").read_bytes() == BODY
    assert result.sha256 == hashlib.sha256(BODY).hexdigest()
    assert result.blob_sha1 == hashlib.sha1(b"blob 13\0" + BODY, usedforsecurity=False).hexdigest()


def test_resume_range_ignored_starts_over(tmp_path: Path) -> None:
    def send(request: httpx.Request) -> httpx.Response:
        if "range" not in request.headers:
            return httpx.Response(200, content=b"stale", headers={"ETag": 'W/"weak"'})
        assert "if-range" not in request.headers
        return httpx.Response(200, content=BODY)

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert result.ok and result.sha256 == hashlib.sha256(BODY).hexdigest()
    assert result.blob_sha1 == hashlib.sha1(b"blob 13\0" + BODY, usedforsecurity=False).hexdigest()
    assert (tmp_path / "files/model.safetensors").read_bytes() == BODY


@pytest.mark.parametrize(
    ("headers", "suffix"),
    [
        ({}, BODY[5:]),
        ({"Content-Range": "bytes 4-12/13"}, BODY[5:]),
        ({"Content-Range": "bytes 5-12/14"}, BODY[5:]),
        ({"Content-Range": "bytes 5-11/13"}, BODY[5:]),
        ({"Content-Range": "bytes 5-12/13", "ETag": '"v2"'}, BODY[5:]),
        ({"Content-Range": "bytes 5-12/13", "Content-Encoding": "br"}, BODY[5:]),
        ({"Content-Range": "bytes 5-12/13"}, BODY[5:-1]),
        ({"Content-Range": "bytes 5-12/13"}, BODY[5:] + b"x"),
    ],
)
def test_bad_resume_removes_partial_file(
    tmp_path: Path, headers: dict[str, str], suffix: bytes
) -> None:
    def send(request: httpx.Request) -> httpx.Response:
        if "range" not in request.headers:
            return httpx.Response(200, stream=Interrupted(), headers={"ETag": '"v1"'})
        return httpx.Response(206, stream=httpx.ByteStream(suffix), headers=headers)

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert not result.ok
    assert not (tmp_path / "files/model.safetensors").exists()


def test_resume_follows_redirect_without_validator(tmp_path: Path) -> None:
    offsets = []

    def send(request: httpx.Request) -> httpx.Response:
        if request.url.host == "huggingface.co":
            return httpx.Response(302, headers={"Location": "https://cdn.example.com/object"})
        offsets.append(request.headers.get("range"))
        assert "if-range" not in request.headers
        if len(offsets) == 1:
            return httpx.Response(200, stream=Interrupted())
        return httpx.Response(206, content=BODY[5:], headers={"Content-Range": "bytes 5-12/13"})

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert offsets == [None, "bytes=5-"]
    assert result.ok and result.sha256 == hashlib.sha256(BODY).hexdigest()


def test_interrupted_retry_is_bounded_and_cleaned_up(tmp_path: Path) -> None:
    offsets = []

    def send(request: httpx.Request) -> httpx.Response:
        offsets.append(request.headers.get("range"))
        if len(offsets) == 1:
            return httpx.Response(200, stream=Interrupted())
        return httpx.Response(206, stream=Interrupted(), headers={"Content-Range": "bytes 5-12/13"})

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert offsets == [None, "bytes=5-"]
    assert not result.ok and "ReadError" in result.error
    assert not (tmp_path / "files/model.safetensors").exists()


def test_download_does_not_resume_previous_job(tmp_path: Path) -> None:
    target = tmp_path / "files/model.safetensors"
    target.parent.mkdir()
    target.write_bytes(BODY[:5])

    def send(request: httpx.Request) -> httpx.Response:
        assert "range" not in request.headers
        return httpx.Response(200, content=BODY)

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(send))
    assert result.ok and target.read_bytes() == BODY


def test_download_streams_and_hashes(tmp_path: Path) -> None:
    [result] = worker.download([spec("sub/model.safetensors")], None, tmp_path, transport())
    assert result.ok
    assert result.bytes == len(BODY)
    assert result.sha256 == hashlib.sha256(BODY).hexdigest()
    git_blob = hashlib.sha1(f"blob {len(BODY)}\0".encode() + BODY, usedforsecurity=False)
    assert result.blob_sha1 == git_blob.hexdigest()
    assert (tmp_path / "files" / "sub" / "model.safetensors").read_bytes() == BODY


def test_download_stops_at_the_pinned_size(tmp_path: Path) -> None:
    [result] = worker.download([spec(size=4)], None, tmp_path, transport())
    assert not result.ok
    assert "larger than" in result.error
    assert not (tmp_path / "files" / "model.safetensors").exists()


def test_download_http_error(tmp_path: Path) -> None:
    [result] = worker.download([spec()], None, tmp_path, transport(status=404))
    assert not result.ok
    assert result.error == "HTTP 404"


def test_download_network_error_is_retried_then_fails(tmp_path: Path) -> None:
    calls = []

    def fail(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("refused")

    [result] = worker.download([spec()], None, tmp_path, httpx.MockTransport(fail))
    assert not result.ok
    assert result.error == "network error: ConnectError"
    assert len(calls) == worker.DOWNLOAD_ATTEMPTS


def test_download_refuses_paths_that_leave_quarantine(tmp_path: Path) -> None:
    [result] = worker.download([spec("../../escape")], None, tmp_path / "q", transport())
    assert not result.ok
    assert not (tmp_path / "escape").exists()


def test_main_writes_one_json_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"task": "nope"}), encoding="utf-8")
    assert worker.main([str(job)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output == {"task": "nope", "ok": False, "error": "unknown task 'nope'"}
