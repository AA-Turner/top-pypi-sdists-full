"""JSON-RPC 2.0 over a Unix socket, one request per connection.

The framing of `agents app-server` and of the environment socket a caller serves to it, which is
Vibe's ``--agent-socket`` framing: the client connects, writes one request as compact JSON and
``\\n``, reads one reply line, and closes the connection. Concurrent requests use concurrent
connections. The client keeps the connection open, both ways, until it has the reply: once it
closes or resets it, it no longer waits, and the server cancels the request.
"""

import asyncio
import contextlib
import itertools
import json
from collections.abc import Awaitable, Callable, Coroutine
from pathlib import Path
from typing import Any

from pydantic import JsonValue

# One line carries a whole request or reply: a file's content or a batch of events.
LINE_LIMIT_BYTES = 64 * 1024 * 1024

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
# The generic server error code for a request the server could not complete.
SERVER_ERROR = -32000

_REQUEST_IDS = itertools.count(1)

type Handler = Callable[[str, JsonValue], Awaitable[JsonValue]]
"""Answers one request: called with its method and params, returns its result or raises."""


class JsonRpcError(Exception):
    """A JSON-RPC error: raised by a handler to answer with it, and by `call` when the server did."""

    def __init__(self, code: int, message: str, data: JsonValue = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


async def call(
    path: str | Path,
    method: str,
    params: JsonValue,
    *,
    timeout_seconds: float | None = None,
) -> JsonValue:
    """Send one request to the server at ``path`` and return its result.

    Raises `JsonRpcError` when the server answers with an error, `TimeoutError` when it does not
    answer in time, and `ConnectionError` when the connection fails, closes without a reply, or the
    reply is not a JSON-RPC 2.0 answer to the request.
    """

    request_id = next(_REQUEST_IDS)
    request: dict[str, JsonValue] = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    async with asyncio.timeout(timeout_seconds):
        reader, writer = await asyncio.open_unix_connection(str(path), limit=LINE_LIMIT_BYTES)
        try:
            writer.write(_encode(request))
            await writer.drain()
            try:
                line = await reader.readline()
            except ValueError as overrun:
                # A reply line over the limit.
                raise ConnectionError(f"{path} sent a reply to {method!r} over {LINE_LIMIT_BYTES} bytes") from overrun
        finally:
            writer.close()
            with contextlib.suppress(ConnectionError):
                await writer.wait_closed()
    if not line:
        raise ConnectionError(f"{path} closed the connection without answering {method!r}")
    try:
        reply = json.loads(line)
    except ValueError as decode_error:
        raise ConnectionError(f"{path} sent a reply to {method!r} that is not JSON: {line[:200]!r}") from decode_error
    if not isinstance(reply, dict) or reply.get("id") != request_id:
        raise ConnectionError(f"{path} sent a reply that does not answer {method!r}: {line[:200]!r}")
    # A JSON-RPC 2.0 reply carries exactly one of `result` and `error`.
    if reply.get("jsonrpc") != "2.0" or ("result" in reply) == ("error" in reply):
        raise ConnectionError(f"{path} sent a malformed JSON-RPC reply to {method!r}: {line[:200]!r}")
    if "error" in reply:
        error = reply["error"]
        code = error.get("code") if isinstance(error, dict) else None
        message = error.get("message") if isinstance(error, dict) else None
        if not isinstance(code, int) or isinstance(code, bool) or not isinstance(message, str):
            raise ConnectionError(f"{path} sent a malformed error for {method!r}: {error!r}")
        raise JsonRpcError(code, message, error.get("data"))
    return reply["result"]


async def serve_connection(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    handler: Handler,
) -> None:
    """Answer the one request of a connection with ``handler``, cancelling it if the client leaves first."""

    try:
        try:
            line = await reader.readline()
        except ValueError:
            # A request line over the limit: no reply, as the request could not be read whole.
            return
        if not line:
            return
        reply = await _unless_closed(reader, _reply_to(line, handler))
        if reply is None:
            return
        writer.write(_encode(reply))
        await writer.drain()
    except ConnectionError:
        # The client closed the connection: no one reads a reply.
        return
    finally:
        writer.close()
        with contextlib.suppress(ConnectionError):
            await writer.wait_closed()


async def _reply_to(line: bytes, handler: Handler) -> dict[str, JsonValue]:
    request_id: JsonValue = None
    try:
        try:
            request = json.loads(line)
        except ValueError as error:
            raise JsonRpcError(PARSE_ERROR, f"not a JSON line: {error}") from error
        if not isinstance(request, dict):
            raise JsonRpcError(INVALID_REQUEST, "a request must be a JSON object")
        if not isinstance(request.get("id"), str | int) or isinstance(request.get("id"), bool):
            # A notification has no ID and gets no reply; this transport answers every request.
            raise JsonRpcError(INVALID_REQUEST, "a request must have a string or integer id")
        request_id = request["id"]
        if request.get("jsonrpc") != "2.0":
            raise JsonRpcError(INVALID_REQUEST, 'a request must say "jsonrpc": "2.0"')
        method = request.get("method")
        if not isinstance(method, str):
            raise JsonRpcError(INVALID_REQUEST, "a request must name its method")
        try:
            result = await handler(method, request.get("params"))
        except JsonRpcError:
            raise
        except Exception as error:
            # A handler that did not turn its error into a JSON-RPC one still gets the request answered.
            raise JsonRpcError(SERVER_ERROR, f"{type(error).__name__}: {error}") from error
    except JsonRpcError as error:
        body: dict[str, JsonValue] = {"code": error.code, "message": error.message}
        if error.data is not None:
            body["data"] = error.data
        return {"jsonrpc": "2.0", "id": request_id, "error": body}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


async def _unless_closed[T](reader: asyncio.StreamReader, answer: Coroutine[Any, Any, T]) -> T | None:
    """Await ``answer``, unless the client disconnects first: then cancel it, and return None."""

    answering = asyncio.ensure_future(answer)
    closed = asyncio.ensure_future(_disconnected(reader))
    try:
        await asyncio.wait((answering, closed), return_when=asyncio.FIRST_COMPLETED)
        if answering.done():
            return answering.result()
        answering.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await answering
        return None
    finally:
        for task in (answering, closed):
            if not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, ConnectionError):
                    await task


async def _disconnected(reader: asyncio.StreamReader) -> None:
    """Return once the peer closes or resets the connection. Bytes it sends after its request are ignored."""

    with contextlib.suppress(ConnectionError):
        while await reader.read(65536):
            pass


def _encode(message: dict[str, JsonValue]) -> bytes:
    return json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"


__all__ = [
    "INVALID_PARAMS",
    "INVALID_REQUEST",
    "LINE_LIMIT_BYTES",
    "METHOD_NOT_FOUND",
    "PARSE_ERROR",
    "SERVER_ERROR",
    "Handler",
    "JsonRpcError",
    "call",
    "serve_connection",
]
