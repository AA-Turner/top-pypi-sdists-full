"""Run a fork or sender scenario in a fresh interpreter, away from the suite's threads.

A test that forks inside the pytest process forks beside every thread the suite
has left running, such as exporter senders and HTTP servers from earlier tests.
On macOS a child forked from a multi-threaded process can crash on state those
threads left behind, so the test would fail for a reason it does not test. A
fresh interpreter holds only the threads the scenario starts itself.

:data:`PRELUDE` gives a scenario a loopback ingest server that counts what
arrives, a minimal exporter config, and the records of a named trace to send. It
imports only ``cmpnd_ingest``, as the transport does.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap

PRELUDE = '''
import gzip, json, os, sys, threading, time

# A negative control points this at another tree's cmpnd_ingest, such as main's.
if os.environ.get("CMPND_SCENARIO_INGEST_PATH"):
    sys.path.insert(0, os.environ["CMPND_SCENARIO_INGEST_PATH"])

# The loopback server stands for a platform that serves its API and ingest on
# its one address, so the scenario answers the SDK's address lookup itself.
try:
    from cmpnd_ingest import endpoints as _platform_endpoints
except ImportError:  # a tree from before the SDK asked
    pass
else:
    _platform_endpoints._discover = lambda app, api_key: _platform_endpoints.Addresses(app=app, api=app, ingest=app)
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socketserver


class _LoopbackServer(ThreadingHTTPServer):
    """A ThreadingHTTPServer that skips the reverse DNS lookup of its own address.

    HTTPServer.server_bind names itself with socket.getfqdn(host), and on a macOS
    CI runner that lookup of 127.0.0.1 can stall for half a minute.
    """

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class IngestServer:
    """A loopback server that answers 200 and keeps each request's path and pid header."""

    def __init__(self, tls=None):
        self.paths = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                if self.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                server.paths.append(_named_path(self.path))
                body = b'{"status": "ok", "program_id": "p_scenario0001"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_POST = do_PUT = do_PATCH = _answer

            def log_message(self, *args):
                pass

        self.httpd = _LoopbackServer(("127.0.0.1", 0), Handler)
        scheme = "http"
        if tls is not None:
            # tls is (certificate, key): the server answers HTTPS with them.
            import ssl
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(*tls)
            self.httpd.socket = context.wrap_socket(self.httpd.socket, server_side=True)
            scheme = "https"
        self.url = f"{scheme}://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def wait_for(self, count, timeout=10.0, prefix="/api/v1/traces/"):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if sum(1 for p in self.paths if p.startswith(prefix)) >= count:
                return True
            time.sleep(0.01)
        return False


@dataclass
class Config:
    endpoint: str
    api_key: str = "test-key"
    batch_size: int = 10
    flush_interval_seconds: float = 0.05
    max_queue_size: int = 64
    max_export_workers: int = 2


import uuid
from datetime import datetime, timezone

from cmpnd_ingest.span_context import ExportContext, SpanContext
from cmpnd_ingest.trace_facts import CompletionFact, StartedFact
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace, SpanContent, SpanDetail, TraceStart

_AT = datetime(2026, 1, 1, tzinfo=timezone.utc)


def trace_id(name):
    """The id of the trace a scenario calls ``name``, at most 16 ASCII characters.

    The name is the id's bytes, so every process of a scenario derives the same id,
    and the server's paths show the name.
    """
    return uuid.UUID(bytes=name.encode("ascii").ljust(16, b"\\0"))


def _named_path(path):
    parts = path.split("/")
    for i, part in enumerate(parts):
        try:
            raw = uuid.UUID(part).bytes.rstrip(b"\\0")
            if raw and all(32 < b < 127 for b in raw):
                parts[i] = raw.decode("ascii")
        except ValueError:
            pass
    return "/".join(parts)


def Span(trace, **detail):
    """A closed span of the trace named ``trace``, with ``detail`` captured."""
    content = SpanContent(
        span_id=uuid.uuid4(),
        trace_id=trace_id(trace),
        parent_span_id=None,
        name="span",
        span_type="unknown",
        start_time=_AT,
        detail=SpanDetail(**detail),
        context=SpanContext(),
        export_context=ExportContext(resolved=True),
    )
    return ClosedSpan(content, end_time=_AT, outcome="ok")


def _started():
    return StartedFact(
        start_time=_AT.isoformat(),
        signature_name=None,
        signature_summary=None,
        signature_input_fields=(),
        signature_output_fields=(),
        signature_input_field_types=(),
        signature_output_field_types=(),
        component_signatures_json="[]",
        deployment_id=None,
        eval_run_id=None,
        optimization_run_id=None,
        compiled_from_run_id=None,
        root_span_type=None,
    )


def Start(trace):
    """The start of the trace named ``trace``."""
    return TraceStart(trace_id(trace), _started(), (), ExportContext(resolved=True))


def Trace(trace, spans=(), streaming=False):
    """The trace named ``trace``, ended with ``spans``."""
    completion = CompletionFact(
        producer_sequence=1, end_time=_AT.isoformat(), status="ok", error_message="", duration_ns=0
    )
    decided = ExportContext(resolved=True)
    return CompletedTrace(trace_id(trace), _started(), completion, (), tuple(spans), streaming, decided)
'''


def loopback_certificate(folder: str) -> tuple[str, str] | None:
    """A self-signed certificate for 127.0.0.1 and its key, written to ``folder``.

    Made with the ``openssl`` command at test time, so no key is checked in. None when
    the command is missing or fails.
    """
    import shutil

    tool = shutil.which("openssl")
    if tool is None:
        return None
    certificate, key = os.path.join(folder, "cert.pem"), os.path.join(folder, "key.pem")
    made = subprocess.run(
        [
            tool, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
            "-keyout", key, "-out", certificate, "-subj", "/CN=127.0.0.1",
            "-addext", "subjectAltName=IP:127.0.0.1",
        ],
        capture_output=True,
        check=False,
    )  # fmt: skip
    return (certificate, key) if made.returncode == 0 else None


def run(
    script: str, *, timeout: float = 60.0, prelude: bool = True, args: tuple[str, ...] = ()
) -> subprocess.CompletedProcess[str]:
    """Run ``script`` with this interpreter, after :data:`PRELUDE`, and return what it did.

    The script runs from a file of its own, so a ``multiprocessing`` spawn child can
    import its ``__main__``. ``-I`` keeps the caller's working directory and
    ``PYTHON*`` variables out of the interpreter, so it imports the installed packages.
    """
    source = (PRELUDE if prelude else "") + textwrap.dedent(script)
    with tempfile.TemporaryDirectory(prefix="cmpnd-scenario-") as folder:
        path = os.path.join(folder, "scenario.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(source)
        return subprocess.run(
            [sys.executable, "-I", path, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=folder,
        )
