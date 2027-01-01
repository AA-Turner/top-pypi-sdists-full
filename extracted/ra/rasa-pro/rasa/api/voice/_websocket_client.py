"""Open and read provider websockets with aiohttp.

ASR engines, TTS engines and speech models all connect to their provider the
same way, so the connection defaults live here once. The defaults are set
explicitly rather than taken from aiohttp, because a silent change to them
(no keepalive, no handshake timeout) only shows up as dropped calls.
"""

import asyncio
import ssl
from dataclasses import dataclass
from typing import Mapping, Optional, Union

import aiohttp
from aiohttp import ClientTimeout, ClientWSTimeout, WSMsgType

# Seconds between keepalive pings. A provider that stops answering for one
# interval is treated as gone (aiohttp closes the socket with code 1006), so
# a call with a long silence does not hang on a dead connection.
DEFAULT_HEARTBEAT = 20.0
# Seconds the opening handshake may take, including DNS and TLS.
DEFAULT_HANDSHAKE_TIMEOUT = 10.0
# Seconds to wait for the provider to answer our close frame.
DEFAULT_CLOSE_TIMEOUT = 10.0
# Largest message we accept. Provider messages are transcripts, events or
# short audio chunks, far below this; a larger one means something is wrong.
DEFAULT_MAX_MESSAGE_SIZE = 2**20

# Close codes for a session that ended on purpose (RFC 6455 section 7.4.1):
# 1000 normal closure, 1001 going away, and 1005 for a close frame without a
# code, which some providers (e.g. Deepgram Flux) send when a session ends.
# Any other code is a drop; 1006 means the connection was lost without a
# close frame.
NO_STATUS_CLOSE_CODE = 1005
CLEAN_CLOSE_CODES = frozenset({1000, 1001, NO_STATUS_CLOSE_CODE})


def create_ssl_client_session(timeout: ClientTimeout) -> aiohttp.ClientSession:
    """Create an HTTP client session using the current certificate environment.

    ``trust_env`` makes the session honour ``HTTPS_PROXY``/``NO_PROXY`` and
    ``.netrc``, so deployments behind a corporate proxy can reach providers.
    """
    connector = aiohttp.TCPConnector(ssl=ssl.create_default_context())
    return aiohttp.ClientSession(timeout=timeout, connector=connector, trust_env=True)


async def open_websocket(
    session: aiohttp.ClientSession,
    url: str,
    headers: Optional[Mapping[str, str]] = None,
    *,
    heartbeat: Optional[float] = DEFAULT_HEARTBEAT,
    handshake_timeout: float = DEFAULT_HANDSHAKE_TIMEOUT,
    close_timeout: float = DEFAULT_CLOSE_TIMEOUT,
    max_message_size: int = DEFAULT_MAX_MESSAGE_SIZE,
) -> aiohttp.ClientWebSocketResponse:
    """Open a websocket on ``session`` with the voice defaults.

    Compression is off: audio barely compresses, so deflating it only costs
    CPU on every frame.

    Raises:
        aiohttp.WSServerHandshakeError: If the provider rejected the upgrade;
            its ``status`` is the HTTP status (e.g. 401 for a bad API key).
        aiohttp.ClientError: If the connection could not be made.
        TimeoutError: If the handshake took longer than ``handshake_timeout``.
    """
    async with asyncio.timeout(handshake_timeout):
        return await session.ws_connect(
            url,
            headers=dict(headers) if headers else None,
            heartbeat=heartbeat,
            timeout=ClientWSTimeout(ws_close=close_timeout),
            max_msg_size=max_message_size,
            compress=0,
        )


@dataclass(frozen=True)
class WebSocketClosed:
    """The websocket stopped delivering messages.

    Attributes:
        code: The close code. 1006 when the connection dropped without a
            close frame (transport lost or keepalive timed out).
        reason: The reason the provider sent with its close frame, if any.
        error: The transport error behind the close, if any.
    """

    code: Optional[int]
    reason: Optional[str] = None
    error: Optional[BaseException] = None

    @property
    def is_clean(self) -> bool:
        """Return whether the session ended on purpose rather than dropped."""
        return self.code in CLEAN_CLOSE_CODES


async def receive(
    websocket: aiohttp.ClientWebSocketResponse,
) -> Union[str, bytes, WebSocketClosed]:
    """Wait for the next text or binary message.

    Returns:
        The message's payload, or ``WebSocketClosed`` once the socket closed.
        Every later call returns ``WebSocketClosed`` again.
    """
    while True:
        message = await websocket.receive()
        if message.type in (WSMsgType.TEXT, WSMsgType.BINARY):
            return message.data
        if message.type == WSMsgType.CLOSE:
            # aiohttp reports a close frame without a code as 0.
            code = int(message.data) or NO_STATUS_CLOSE_CODE
            return WebSocketClosed(code, message.extra or None)
        if message.type == WSMsgType.ERROR:
            return WebSocketClosed(_close_code(websocket), error=message.data)
        if message.type in (WSMsgType.CLOSING, WSMsgType.CLOSED):
            return WebSocketClosed(_close_code(websocket), error=websocket.exception())
        # PING and PONG are answered by aiohttp; nothing to hand on.


async def send_message(
    websocket: aiohttp.ClientWebSocketResponse, message: Union[str, bytes]
) -> None:
    """Send ``message`` as a text frame if it is a string, else as binary.

    Raises:
        aiohttp.ClientConnectionError: If the websocket is closed.
    """
    if isinstance(message, str):
        await websocket.send_str(message)
    else:
        await websocket.send_bytes(message)


def handshake_response_header(
    websocket: aiohttp.ClientWebSocketResponse, name: Optional[str]
) -> Optional[str]:
    """Return a header of the provider's handshake response, if present.

    Providers such as Deepgram return their connection ID this way. aiohttp
    keeps the response only on a private attribute, so it is read in this one
    place, and a missing response gives None rather than an error.
    """
    if name is None:
        return None
    response = getattr(websocket, "_response", None)
    headers = getattr(response, "headers", None)
    value = headers.get(name) if headers is not None else None
    return value if isinstance(value, str) else None


def _close_code(websocket: aiohttp.ClientWebSocketResponse) -> Optional[int]:
    """Return the socket's close code as a plain int, for logs and spans."""
    code = websocket.close_code
    return None if code is None else int(code)
