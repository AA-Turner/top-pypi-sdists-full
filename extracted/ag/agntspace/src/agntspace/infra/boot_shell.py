"""Answer on the port from the first second of a start.

Measured on the owner's machine, 2026-11-13: importing ``agntspace.main``
took 25.6 s on a warm disk, three processes did it at once, and the page
process then ran about 70 s of startup before uvicorn opened the port.
For two minutes after a computer start, a restart or an update the browser
showed a connection error, and nothing said the platform was starting.

uvicorn binds only after application startup has finished. So this module
binds the listening socket itself, answers on it from a plain thread while
the application imports and starts, and stops the moment the application
reports that startup is complete. uvicorn then serves on the SAME socket:
there is no gap in which the port is closed, and connections that arrive
during the hand-over wait in the socket's backlog.

Standard library only. Nothing here may import the application: the point
is to be answering before that import has begun.

What it answers while the application starts:

* ``GET /api/health``: 200 with ``ready: false``, ``starting: true`` and the
  current startup step, so a script or an open tab can tell "starting" from
  "gone".
* any other ``/api/``, ``/ws/`` or ``/mcp/`` path, and any file-like path:
  503 with ``Retry-After``.
* everything else (a page navigation): a small page that says AgntSpace is
  starting, shows the step, and reloads itself when the application answers.
"""

from __future__ import annotations

import json
import logging
import os
import select
import socket
import threading
import time
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

log = logging.getLogger(__name__)

_MAX_REQUEST_BYTES = 16_384  # arch:deterministic — request-head ceiling for a page that only reads the first line
_CLIENT_TIMEOUT_S = 5.0  # arch:deterministic — a slow client cannot hold a thread
_MAX_CLIENTS = 32  # arch:deterministic — concurrent connections the shell will serve
_ACCEPT_POLL_S = 0.1  # arch:deterministic — how quickly the accept thread sees stop()
_RETRY_AFTER_S = 2  # arch:deterministic — Retry-After on every 503

Scope = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]

# One process, one start. The lifespan's own progress helper reports here.
_progress: dict[str, Any] = {"step": "loading", "since": time.monotonic()}


def report_step(step: str) -> None:
    """Record the startup step the application has reached. Never raises.

    Called from ``main.lifespan``'s ``_step`` with the same short token it
    writes to ``app.state.boot_phase``. A no-op in effect when no shell is
    running: the value is simply never read.
    """
    text = str(step or "").strip()
    if text:
        _progress["step"] = text[:80]


def current_step() -> str:
    return str(_progress.get("step") or "loading")


def starting_seconds() -> int:
    return int(time.monotonic() - float(_progress.get("since") or time.monotonic()))


def open_listening_socket(host: str, port: int, *, backlog: int = 2048) -> socket.socket:
    """Bind and listen the way asyncio's ``create_server`` would have.

    ``SO_REUSEADDR`` only on POSIX, as asyncio does: on Windows that option
    lets a second process bind a port that is already served, and a second
    instance must keep failing its bind (the supervisor reads that as rc=3).
    Raises ``OSError`` when the port cannot be bound.
    """
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        if os.name == "posix":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, port))
        sock.listen(backlog)
        sock.setblocking(False)
    except OSError:
        sock.close()
        raise
    return sock


# The page is served before the application (and its i18n) is importable, so
# its few sentences live here, in the three languages the UI ships.
_TEXT = {
    "en": {
        "title": "AgntSpace is starting",
        "body": "This page opens by itself when it is ready.",
        "step": "Now",
        "elapsed": "Started",
        "ago": "s ago",
    },
    "sv": {
        "title": "AgntSpace startar",
        "body": "Den här sidan öppnas av sig själv när den är klar.",
        "step": "Nu",
        "elapsed": "Startade för",
        "ago": "s sedan",
    },
    "de": {
        "title": "AgntSpace startet",
        "body": "Diese Seite öffnet sich von selbst, sobald alles bereit ist.",
        "step": "Jetzt",
        "elapsed": "Gestartet vor",
        "ago": "s",
    },
}

_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AgntSpace</title>
<style>
:root { color-scheme: dark light; --bg: #0a0a0f; --fg: #e5e7eb; --muted: #9ca3af; --accent: #818cf8; --line: #1f2937; }
@media (prefers-color-scheme: light) { :root { --bg: #ffffff; --fg: #111827; --muted: #4b5563; --accent: #6366f1; --line: #e5e7eb; } }
html, body { height: 100%; margin: 0; background: var(--bg); color: var(--fg);
  font: 16px/1.5 "Segoe UI Variable Text", system-ui, -apple-system, "Segoe UI", sans-serif; }
main { min-height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 12px; padding: 24px 16px; box-sizing: border-box; text-align: center; }
h1 { font-size: 22px; font-weight: 600; margin: 0; }
p { margin: 0; max-width: 34em; color: var(--muted); }
dl { margin: 8px 0 0; display: grid; grid-template-columns: auto auto; gap: 4px 12px; font-size: 14px; text-align: left; }
dt { color: var(--muted); } dd { margin: 0; font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; }
.bar { width: 160px; height: 3px; border-radius: 2px; background: var(--line); overflow: hidden; }
.bar i { display: block; width: 40%; height: 100%; background: var(--accent); animation: slide 1.4s ease-in-out infinite; }
@keyframes slide { 0% { transform: translateX(-100%); } 100% { transform: translateX(250%); } }
@media (prefers-reduced-motion: reduce) { .bar i { animation: none; width: 100%; opacity: .5; } }
</style>
</head>
<body>
<main role="status" aria-live="polite">
<div class="bar" aria-hidden="true"><i></i></div>
<h1 id="t">AgntSpace is starting</h1>
<p id="b">This page opens by itself when it is ready.</p>
<dl><dt id="ls">Now</dt><dd id="step">__STEP__</dd><dt id="le">Started</dt><dd><span id="sec">__SECONDS__</span> <span id="ago">s ago</span></dd></dl>
</main>
<script>
(function () {
  var text = __TEXT__;
  var lang = (navigator.language || "en").slice(0, 2).toLowerCase();
  var s = text[lang] || text.en;
  document.documentElement.lang = text[lang] ? lang : "en";
  document.getElementById("t").textContent = s.title;
  document.getElementById("b").textContent = s.body;
  document.getElementById("ls").textContent = s.step;
  document.getElementById("le").textContent = s.elapsed;
  document.getElementById("ago").textContent = s.ago;
  function poll() {
    fetch("/api/health", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (h) {
      if (h && h.starting !== true) { location.reload(); return; }
      document.getElementById("step").textContent = h.boot_phase || "";
      document.getElementById("sec").textContent = String(h.starting_seconds || 0);
    }).catch(function () {}).then(function () { setTimeout(poll, 1500); });
  }
  setTimeout(poll, 1500);
})();
</script>
</body>
</html>
"""


def starting_page(step: str, seconds: int) -> bytes:
    """The page a browser gets while the application is starting."""
    safe_step = "".join(ch for ch in step if ch.isalnum() or ch in " -_:/.")[:80]
    html = (
        _PAGE.replace("__TEXT__", json.dumps(_TEXT, ensure_ascii=True))
        .replace("__STEP__", safe_step)
        .replace("__SECONDS__", str(int(seconds)))
    )
    return html.encode("utf-8")


def health_body(*, version: str, process_mode: str) -> dict[str, Any]:
    """What ``/api/health`` says before the application can answer it.

    Same keys as the application's own answer where a reader depends on
    them (``status``, ``version``, ``ready``, ``boot_phase``), plus
    ``starting: true`` — the one field that tells this answer apart.
    """
    return {
        "status": "ok",
        "version": version,
        "setup_mode": False,
        "ready": False,
        "starting": True,
        "boot_phase": current_step(),
        "starting_seconds": starting_seconds(),
        "graph_progress": None,
        "process_mode": process_mode,
    }


def _wants_page(method: str, path: str) -> bool:
    """A browser navigation, as far as one request line can tell."""
    if method not in {"GET", "HEAD"}:
        return False
    clean = path.split("?", 1)[0]
    if clean.startswith(("/api/", "/ws/", "/mcp/")):
        return False
    last = clean.rsplit("/", 1)[-1]
    return "." not in last or last.endswith(".html")


def respond(method: str, path: str, *, version: str, process_mode: str) -> tuple[int, str, bytes]:
    """Status, content type and body for one request. Pure, for tests."""
    clean = path.split("?", 1)[0]
    if clean == "/api/health" and method in {"GET", "HEAD"}:
        body = json.dumps(health_body(version=version, process_mode=process_mode)).encode("utf-8")
        return 200, "application/json", body
    if _wants_page(method, path):
        return 503, "text/html; charset=utf-8", starting_page(current_step(), starting_seconds())
    detail = {"detail": "AgntSpace is starting", "starting": True, "boot_phase": current_step()}
    return 503, "application/json", json.dumps(detail).encode("utf-8")


_REASONS = {200: "OK", 400: "Bad Request", 503: "Service Unavailable"}


def _http_response(status: int, content_type: str, body: bytes, *, head: bool) -> bytes:
    lines = [
        f"HTTP/1.1 {status} {_REASONS.get(status, 'OK')}",
        f"Content-Type: {content_type}",
        f"Content-Length: {len(body)}",
        "Cache-Control: no-store",
        "Connection: close",
    ]
    if status == 503:
        lines.append(f"Retry-After: {_RETRY_AFTER_S}")
    payload = ("\r\n".join(lines) + "\r\n\r\n").encode("ascii")
    return payload if head else payload + body


class BootShell:
    """Serve the listening socket from a thread until the application is up."""

    def __init__(self, sock: socket.socket, *, version: str, process_mode: str = "web") -> None:
        self._sock = sock
        self._version = version
        self._mode = process_mode
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._slots = threading.BoundedSemaphore(_MAX_CLIENTS)
        self.served = 0

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self._thread is not None:
            return
        _progress["since"] = time.monotonic()
        self._thread = threading.Thread(target=self._accept_loop, name="agnt-boot-shell", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 3.0) -> None:
        """Stop accepting. After this returns the thread never touches the
        socket again, so the event loop can take it over. Idempotent."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout)

    def _accept_loop(self) -> None:
        while not self._stop.is_set():
            try:
                readable, _, _ = select.select([self._sock], [], [], _ACCEPT_POLL_S)
            except (OSError, ValueError):
                return
            if not readable or self._stop.is_set():
                continue
            try:
                conn, _addr = self._sock.accept()
            except (BlockingIOError, InterruptedError):
                continue
            except OSError:
                return
            if not self._slots.acquire(blocking=False):
                conn.close()
                continue
            threading.Thread(target=self._serve, args=(conn,), name="agnt-boot-shell-client", daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(_CLIENT_TIMEOUT_S)
            data = b""
            while b"\r\n\r\n" not in data and len(data) < _MAX_REQUEST_BYTES:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
            first = data.split(b"\r\n", 1)[0].decode("latin-1", "replace").split()
            if len(first) < 2:
                conn.sendall(_http_response(400, "text/plain", b"bad request", head=False))
                return
            method, path = first[0].upper(), first[1]
            status, ctype, body = respond(method, path, version=self._version, process_mode=self._mode)
            conn.sendall(_http_response(status, ctype, body, head=method == "HEAD"))
            self.served += 1
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass
            self._slots.release()


class StartingApp:
    """The ASGI application uvicorn runs while the real one is still loading.

    uvicorn is given this object, so it starts in a second. On the lifespan
    startup message this imports and builds the real application (the slow
    part), runs ITS startup, and stops the shell when the real application
    reports that startup is complete or failed. Every later request goes to
    the real application.
    """

    def __init__(self, load_app: Callable[[], ASGIApp], shell: BootShell | None = None) -> None:
        self._load_app = load_app
        self._shell = shell
        self._app: ASGIApp | None = None

    def attach(self, shell: BootShell) -> None:
        self._shell = shell

    def _stop_shell(self) -> None:
        if self._shell is not None:
            self._shell.stop()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "lifespan":
            app = self._app
            if app is None:
                raise RuntimeError("request reached the application before it was loaded")
            await app(scope, receive, send)
            return
        try:
            report_step("loading")
            self._app = self._load_app()
        except Exception as exc:
            # uvicorn must see a failed startup, not "lifespan unsupported":
            # the supervisor counts on a server that never started.
            log.exception("AgntSpace could not be loaded")
            await receive()
            self._stop_shell()
            await send({"type": "lifespan.startup.failed", "message": f"{type(exc).__name__}: {exc}"})
            return

        async def relay(message: MutableMapping[str, Any]) -> None:
            if message.get("type") == "lifespan.startup.failed":
                # The application's own startup failed. Its message (for a
                # Starlette app, the traceback) is otherwise only on
                # uvicorn's stderr logger, which a pythonw service lacks.
                log.error("AgntSpace startup failed: %s", message.get("message") or "no reason given")
            if message.get("type") in {"lifespan.startup.complete", "lifespan.startup.failed"}:
                self._stop_shell()
            await send(message)

        try:
            await self._app(scope, receive, relay)
        finally:
            self._stop_shell()
