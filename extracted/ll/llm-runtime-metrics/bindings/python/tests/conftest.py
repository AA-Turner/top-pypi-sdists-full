from __future__ import annotations

import os
import ssl
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue
from threading import Thread

import pytest


@dataclass
class S3Log:
    options: dict[str, str | bool]
    uploads: Queue[bytes]

    def read_batches(self, count: int) -> list[bytes]:
        return [self.uploads.get(timeout=5) for _ in range(count)]


@pytest.fixture(scope="session")
def s3_certificate(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    directory = tmp_path_factory.mktemp("s3-certificate")
    cert = directory / "cert.pem"
    key = directory / "key.pem"
    command = "openssl req -x509 -newkey rsa:2048 -nodes -days 1".split()
    command += ["-config", os.devnull, "-subj", "/CN=127.0.0.1"]
    command += ["-addext", "subjectAltName=IP:127.0.0.1"]
    command += ["-keyout", str(key), "-out", str(cert)]
    subprocess.run(command, check=True, capture_output=True)
    return cert, key


@pytest.fixture
def s3_log(
    monkeypatch: pytest.MonkeyPatch, s3_certificate: tuple[Path, Path]
) -> Iterator[S3Log]:
    cert, key = s3_certificate
    monkeypatch.setenv("SSL_CERT_FILE", str(cert))
    uploads: Queue[bytes] = Queue()

    class Handler(BaseHTTPRequestHandler):
        def do_PUT(self) -> None:
            uploads.put(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.send_header("ETag", '"test"')
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield S3Log(
                {
                    "s3": True,
                    "s3_bucket": "request-logs",
                    "s3_endpoint": f"https://127.0.0.1:{server.server_port}",
                    "s3_access_key_id": "test-key",
                    "s3_secret_access_key": "test-secret",
                },
                uploads,
            )
        finally:
            server.shutdown()
            thread.join()
