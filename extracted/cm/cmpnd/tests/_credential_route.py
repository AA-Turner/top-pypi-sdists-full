"""A local HTTP server that stands in for serve's credential routes: the seal,
``POST /api/v1/org/credentials``, and the default, ``PUT /api/v1/org/credentials/default``.

The tests that use it check what a test helper SENDS to those routes: the method, the
path, the API key header and the exact body. A real socket rather than a patched client,
so the request a test sees is the one ``httpx`` put on the wire.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


@dataclass
class RecordedRequest:
    method: str
    path: str
    api_key: str | None
    body: dict[str, Any]


@dataclass
class CredentialRoute:
    """The running server: where it listens, what it answers, and what it received.

    ``status`` and ``answer`` are the seal's. ``default_status`` and ``default_answer``
    are the default route's; a raw ``default_answer`` is sent as is.
    """

    endpoint: str
    status: int = 201
    answer: dict[str, Any] = field(default_factory=dict)
    default_status: int = 200
    default_answer: str = ""
    requests: list[RecordedRequest] = field(default_factory=list)


@contextmanager
def credential_route(
    status: int = 201,
    answer: dict[str, Any] | None = None,
    default_status: int = 200,
    default_answer: str = "",
) -> Generator[CredentialRoute]:
    """Serve the credential routes on a free loopback port for the length of the block."""
    route = CredentialRoute(
        endpoint="", status=status, answer=answer or {}, default_status=default_status, default_answer=default_answer
    )

    class Handler(BaseHTTPRequestHandler):
        def _record(self, method: str) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            route.requests.append(RecordedRequest(method, self.path, self.headers.get("X-API-Key"), body))
            return body

        def _answer(self, status: int, payload: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            """The platform's addresses, which a helper asks for first: this one server is all three."""
            here = route.endpoint
            payload = json.dumps({"app": here, "api": here, "ingest": here}).encode()
            self._answer(200, payload, "application/json")

        def do_POST(self) -> None:
            body = self._record("POST")
            payload = json.dumps(route.answer or {"target": body.get("target", "")}).encode()
            self._answer(route.status, payload, "application/json")

        def do_PUT(self) -> None:
            body = self._record("PUT")
            if route.default_answer:
                self._answer(route.default_status, route.default_answer.encode(), "text/plain; charset=utf-8")
                return
            payload = json.dumps({"default": body.get("name", "")}).encode()
            self._answer(route.default_status, payload, "application/json")

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    route.endpoint = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield route
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
