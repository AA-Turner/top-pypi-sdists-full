"""A stdio MCP server that relays each message to one Streamable HTTP MCP server.

The stdio MCP Host runs it in the sandbox for a plugin's Streamable HTTP server, so the call
leaves through the sandbox's network and follows its policy: the Worker never calls the server.
The Host passes this file's source to `python3 -I -S -c` when it starts the process (see
`bridge_launch`), so nothing is installed in the sandbox. It is stdlib-only for that reason, and
runs on Python 3.8 or later, as the sandbox helper does on the same `python3`.

Usage: `python3 streamable_http_bridge.py <url>`, with the headers to send as a JSON object in
the `MCP_BRIDGE_HEADERS` variable. stdin and stdout carry one JSON-RPC message per line, as
MCP's stdio transport does. Each message is POSTed to the URL; a JSON answer, or each message of
an SSE answer as it arrives, is written back as one line. Redirects are refused. The proxy and
CA settings come from the process's environment, which the process server takes from the
sandbox.

It speaks the `initialize` era of Streamable HTTP (MCP 2025-03-26 to 2025-11-25): it keeps the
server's `Mcp-Session-Id` and sends it back, with the protocol version once `initialize`
answered. When the server forgets the session (HTTP 404 to a request that carried it), the
bridge sends the first `initialize` again, then the request once more, so a server restarted
between two calls does not break the plugin's tools.

It is not a trust boundary: code in the sandbox can stop or replace it, as it can any process
there. The Host lists the tools from the plugin's manifest, and treats each answer as the
server's.
"""

# The sandbox's Python may be older than the Runtime's: annotations stay unevaluated.
from __future__ import annotations

import http.client
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import IO

HEADERS_ENV = "MCP_BRIDGE_HEADERS"
TIMEOUT_ENV = "MCP_BRIDGE_TIMEOUT_SECONDS"
"""How long to wait for the server, in seconds: the Host sets the source's tool timeout."""
_DEFAULT_TIMEOUT_SECONDS = 300.0
# The Host caps what reaches the model far below this; this cap only bounds the bridge's memory.
_MAX_ANSWER_BYTES = 8 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024
MAX_IN_FLIGHT_ENV = "MCP_BRIDGE_MAX_IN_FLIGHT"
"""How many messages the bridge relays at once: set from the Host's `bridge_max_in_flight`."""
_DEFAULT_MAX_IN_FLIGHT = 16
_SERVER_ERROR = -32000


class _SessionExpiredError(Exception):
    """The server answered 404 to a request that carried its session: it forgot the session."""

    def __init__(self, generation: int) -> None:
        super().__init__(generation)
        self.generation = generation


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: urllib would follow it to any host with the plugin's headers, its
    credentials included, and Streamable HTTP needs none. The 3xx comes back as an HTTPError."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        del args, kwargs


# The proxy and CA settings still come from the environment, as urllib's default opener's do.
_OPENER = urllib.request.build_opener(_NoRedirect())


class _Bridge:
    def __init__(self, url: str, headers: dict[str, str], timeout: float) -> None:
        self._url = url
        self._headers = headers
        self._timeout = timeout
        self._session_id: str | None = None
        self._protocol_version: str | None = None
        # How many times `initialize` answered: a request that found its session expired starts
        # a new one only if no other request did since it was sent.
        self._generation = 0
        self._initialize: bytes | None = None
        self._state = threading.Lock()
        # Held while a new session starts. Reentrant: starting it posts through `_post`.
        self._reinitializing = threading.RLock()
        self._out = threading.Lock()

    def write(self, message: object) -> None:
        line = json.dumps(message, separators=(",", ":"))
        with self._out:
            sys.stdout.write(line + "\n")
            sys.stdout.flush()

    def relay(self, raw: str) -> None:
        try:
            message = json.loads(raw)
        except ValueError:
            self.write(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            )
            return
        request_id = message.get("id") if isinstance(message, dict) else None
        method = message.get("method") if isinstance(message, dict) else None
        body = raw.encode()
        if method == "initialize":
            with self._state:
                self._initialize = body
        # One deadline for the whole call, a session restart included: the Host's tool timeout.
        deadline = time.monotonic() + self._timeout
        try:
            try:
                answered = self._relay_answers(body, request_id, method, deadline)
            except _SessionExpiredError as expired:
                # The 404 comes before any answer, so nothing was written for this request yet.
                self._initialize_again(expired.generation, deadline)
                answered = self._relay_answers(body, request_id, method, deadline)
            if request_id is not None and not answered:
                # A server may accept a request (202) and answer it on its GET stream, which the
                # bridge does not open: fail the call now rather than at the Host's timeout.
                raise ConnectionError(
                    "the MCP server sent no response to the request in its answer"
                )
        except Exception as error:  # noqa: BLE001 - any failure is the request's error
            if request_id is not None:
                self.write(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {"code": _SERVER_ERROR, "message": _failure_text(error)},
                    }
                )

    def _relay_answers(
        self, body: bytes, request_id: object, method: object, deadline: float
    ) -> bool:
        """Write the server's answers to one message as they arrive; whether one answered
        the request `request_id`."""

        answered = False
        for answer in self._post(body, request_id, deadline, initialize=method == "initialize"):
            answered = answered or _answers(answer, request_id)
            self.write(answer)
        return answered

    def _initialize_again(self, expired_generation: int, deadline: float) -> None:
        """Start a new session in place of the one of `expired_generation`, once: concurrent
        requests that found it expired wait here, then retry on the new one. Until a new
        `initialize` answers, the old session stays, so a failed attempt is tried again by the
        next request that finds it expired."""

        with self._reinitializing:
            with self._state:
                if self._generation != expired_generation:
                    # Another request already started the new session.
                    return
                initialize = self._initialize
            # `relay` stores `initialize` before posting it, and only its answer starts a session.
            assert initialize is not None
            answers = list(
                self._post(initialize, json.loads(initialize).get("id"), deadline, initialize=True)
            )
            with self._state:
                started = self._generation != expired_generation
            if not started:
                # No new session: retrying would go on the dead one. The call fails with why.
                errors = [
                    answer["error"]
                    for answer in answers
                    if isinstance(answer, dict) and isinstance(answer.get("error"), dict)
                ]
                reason = str(errors[0].get("message")) if errors else "no initialize result"
                raise ConnectionError(f"the MCP server did not start a new session: {reason}")
            initialized = {"jsonrpc": "2.0", "method": "notifications/initialized"}
            for _ in self._post(json.dumps(initialized).encode(), None, deadline):
                pass

    def _post(
        self, body: bytes, request_id: object, deadline: float, *, initialize: bool = False
    ) -> Iterator[object]:
        """The server's answers to one message, as they arrive. An SSE stream ends at the
        request's own answer, even when the server keeps it open, and the whole call at
        `deadline`: the server's keep-alives do not extend it.

        `initialize`: the message starts a session. It goes without the current session's
        headers, and only its answer sets the session ID and protocol version, so a late
        answer of an old session never replaces a new one."""

        if time.monotonic() > deadline:
            raise TimeoutError("the MCP server did not answer within the tool timeout")
        headers = {
            **self._headers,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        # A request waits while another one starts a new session, rather than use the old one.
        with self._reinitializing, self._state:
            session_id = None if initialize else self._session_id
            generation = self._generation
            if session_id is not None:
                headers["Mcp-Session-Id"] = session_id
            if self._protocol_version is not None and not initialize:
                headers["MCP-Protocol-Version"] = self._protocol_version
        request = urllib.request.Request(self._url, data=body, headers=headers, method="POST")  # noqa: S310
        try:
            # What is left of the call's deadline, so a late request does not wait a full timeout.
            response = _OPENER.open(request, timeout=max(deadline - time.monotonic(), 0.001))
        except urllib.error.HTTPError as error:
            if error.code == 404 and session_id is not None:
                raise _SessionExpiredError(generation) from error
            raise
        with response:
            new_session_id = response.headers.get("Mcp-Session-Id") or None
            for answer in _read_answers(response, request_id, deadline):
                if (
                    initialize
                    and isinstance(answer, dict)
                    and _answers(answer, request_id)
                    and "result" in answer
                ):
                    # Set before the answer is written: the next message the Host sends after
                    # it, `notifications/initialized`, already goes on this session.
                    result = answer["result"]
                    version = result.get("protocolVersion") if isinstance(result, dict) else None
                    with self._state:
                        self._session_id = new_session_id
                        self._protocol_version = version if isinstance(version, str) else None
                        self._generation += 1
                yield answer


def _read_answers(
    response: http.client.HTTPResponse, request_id: object, deadline: float
) -> Iterator[object]:
    """The messages of one HTTP answer: a JSON body (one message or a batch), or an SSE
    stream up to the response to `request_id`."""

    content_type = (response.headers.get("Content-Type") or "").lower()
    if response.status == 202 or not content_type.startswith("text/event-stream"):
        # Read in chunks: a server that trickles its body resets the socket timeout at each byte,
        # so only the deadline bounds the whole read, as in `_events`.
        chunks: list[bytes] = []
        read = 0
        while chunk := response.read1(_READ_CHUNK_BYTES):
            if time.monotonic() > deadline:
                raise TimeoutError("the MCP server did not answer within the tool timeout")
            read += len(chunk)
            if read > _MAX_ANSWER_BYTES:
                raise ValueError(f"the answer is larger than {_MAX_ANSWER_BYTES} bytes")
            chunks.append(chunk)
        text = b"".join(chunks).decode("utf-8")
        if text.strip():
            answer = json.loads(text)
            # A batch answer is several messages.
            yield from answer if isinstance(answer, list) else [answer]
        return
    yield from _events(response, request_id, deadline)


def _events(response: IO[bytes], request_id: object, deadline: float) -> Iterator[object]:
    """The messages of an SSE answer, up to the response to `request_id`, until `deadline`."""

    read = 0
    data: list[str] = []
    while line := response.readline(_MAX_ANSWER_BYTES + 1):
        if time.monotonic() > deadline:
            raise TimeoutError("the MCP server did not answer within the tool timeout")
        read += len(line)
        if read > _MAX_ANSWER_BYTES:
            raise ValueError(f"the answer is larger than {_MAX_ANSWER_BYTES} bytes")
        text = line.decode("utf-8").rstrip("\r\n")
        if text.startswith("data:"):
            value = text[5:]
            data.append(value[1:] if value.startswith(" ") else value)
            continue
        if text:
            # Another field (`event:`, `id:`), a comment or a keep-alive.
            continue
        payload, data = "\n".join(data), []
        if not payload:
            # An empty event, such as the priming event the MCP SDK sends first on an SSE
            # answer when the server can resume streams: SSE dispatches nothing for it.
            continue
        answer = json.loads(payload)
        yield answer
        if _answers(answer, request_id):
            return
    if data and (payload := "\n".join(data)):
        yield json.loads(payload)


def _answers(message: object, request_id: object) -> bool:
    """Whether `message` is the response to the request `request_id`: its result or its error."""

    return (
        request_id is not None
        and isinstance(message, dict)
        and message.get("id") == request_id
        and ("result" in message or "error" in message)
    )


def _failure_text(error: Exception) -> str:
    if isinstance(error, _SessionExpiredError):
        text = "the MCP server forgot its session again right after a new one started"
    elif isinstance(error, urllib.error.HTTPError) and 300 <= error.code < 400:
        where = error.headers.get("Location") if error.headers is not None else None
        text = f"the MCP server redirected the request (HTTP {error.code}"
        text += f" to {where})" if where else ")"
        text += ", which the bridge refuses: set the plugin's URL to where the server answers"
    elif isinstance(error, urllib.error.HTTPError):
        detail = error.read(500).decode("utf-8", errors="replace").strip()
        text = f"the MCP server answered HTTP {error.code}" + (f": {detail}" if detail else "")
    elif isinstance(error, urllib.error.URLError):
        text = f"the MCP server could not be reached from the sandbox: {error.reason}"
    else:
        text = f"the call to the MCP server failed: {type(error).__name__}: {error}"
    return text[:1000]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.stderr.write("usage: streamable_http_bridge <url>\n")
        return 2
    headers = json.loads(os.environ.get(HEADERS_ENV) or "{}")
    if not isinstance(headers, dict):
        sys.stderr.write(f"{HEADERS_ENV} must be a JSON object\n")
        return 2
    timeout = float(os.environ.get(TIMEOUT_ENV) or _DEFAULT_TIMEOUT_SECONDS)
    bridge = _Bridge(argv[0], {str(name): str(value) for name, value in headers.items()}, timeout)
    # A slow call does not hold the others: each message is relayed on its own thread, at most
    # this many at once. Each ends by the timeout, so a stuck server frees its slot.
    slots = threading.BoundedSemaphore(
        int(os.environ.get(MAX_IN_FLIGHT_ENV) or _DEFAULT_MAX_IN_FLIGHT)
    )

    def relay(raw: str) -> None:
        try:
            bridge.relay(raw)
        finally:
            slots.release()

    workers: list[threading.Thread] = []
    for raw in sys.stdin:
        if not raw.strip():
            continue
        slots.acquire()
        worker = threading.Thread(target=relay, args=(raw.strip(),), daemon=True)
        worker.start()
        workers = [*(alive for alive in workers if alive.is_alive()), worker]
    # At the end of stdin, the relays still running write their answers before the bridge
    # exits; each ends by the timeout. The Host usually ends the bridge with a signal instead,
    # and leaves the server's session to expire, as Streamable HTTP lets a server do.
    for worker in workers:
        worker.join()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
