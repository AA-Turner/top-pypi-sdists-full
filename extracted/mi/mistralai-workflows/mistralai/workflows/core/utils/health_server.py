import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn


class _HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass  # Suppress health check request logging


class HealthServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def __init__(self, host: str, port: int):
        super().__init__((host, port), _HealthCheckHandler)
        self._lock = threading.Lock()
        self._serve_started = False
        self._shutdown = False

    async def run(self) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self.serve_forever)

    def serve_forever(self, poll_interval: float = 0.5) -> None:
        with self._lock:
            if self._shutdown:
                return
            self._serve_started = True
        super().serve_forever(poll_interval)

    def shutdown(self) -> None:
        # BaseServer.shutdown() waits for serve_forever() to return; a stop in the startup window arrives before
        # serve_forever() started, and that wait would block forever, so only close the socket.
        with self._lock:
            if not self._serve_started:
                self._shutdown = True
                self.server_close()
                return
        super().shutdown()
