"""Base class for TTS engines that talk to their provider over one websocket."""

import asyncio
import json
from contextlib import asynccontextmanager, suppress
from typing import (
    Any,
    AsyncGenerator,
    AsyncIterator,
    Awaitable,
    Callable,
    ClassVar,
    Dict,
    List,
    Optional,
    Union,
)

import aiohttp
import structlog
from aiohttp import ClientTimeout, ClientWSTimeout, WSMsgType

from rasa.api.voice._speech_api_key import REJECTED_API_KEY_STATUSES
from rasa.api.voice._websocket_client import create_ssl_client_session
from rasa.api.voice.tts.v1.base.engine import T, TTSEngine
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.v1.audio import AudioFormat
from rasa.tracing import voice as voice_tracing

structlogger = structlog.get_logger()

# aiohttp frame types that end the socket's message stream.
CLOSE_MESSAGE_TYPES = (WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED)


class WebSocketTTSEngine(TTSEngine[T]):
    """A TTS engine that streams text in and audio out over one websocket.

    The base class owns the connection: opening and closing it, sending
    messages, and reading frames. An engine provides the URL and headers,
    writes its provider's messages with ``send_messages`` and reads the
    replies with ``read_messages`` or ``read_json_messages``.
    """

    streaming_input = True
    # On: the voice and language are usually in the URL.
    reconnect_on_language_change: ClassVar[bool] = True
    # Seconds between aiohttp pings; None sends none.
    heartbeat: ClassVar[Optional[float]] = None
    # Seconds between ``keep_alive_message`` sends, for providers that close
    # an idle socket; None sends none.
    keep_alive_interval: ClassVar[Optional[float]] = None
    keep_alive_message: ClassVar[Optional[Dict[str, Any]]] = None

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[T] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self._keep_alive_task: Optional[asyncio.Task[None]] = None

    def get_websocket_url(self) -> str:
        """Return the URL to open the websocket on."""
        raise NotImplementedError

    def get_request_headers(self) -> Dict[str, str]:
        """Return the headers sent when the websocket is opened."""
        raise NotImplementedError

    def get_session_timeout(self) -> ClientTimeout:
        """Return the timeout for the HTTP session the websocket opens on."""
        return ClientTimeout(total=self.config.timeout)

    def _refused_connection_message(
        self, error: aiohttp.WSServerHandshakeError
    ) -> Optional[str]:
        """Return the error message for a refused websocket handshake.

        Override this when the provider says in the refusal why it refused,
        for example in a response header. By default the provider gives no
        reason, so a 401 or 403 is reported as a rejected API key.

        Args:
            error: The refused handshake. Its ``headers`` hold the
                provider's response headers.

        Returns:
            The message, or None to use the default one for the status.
        """
        return None

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Run the provider's opening handshake on a freshly opened websocket.

        The engine's ``ws`` is set only after this returns, so an engine that
        needs a handshake sends on ``websocket`` directly, not with
        ``send_messages``.
        """

    @voice_tracing.traced_tts_connect
    async def connect(self, config: Optional[T] = None) -> None:
        """Open the websocket and its HTTP session, unless already open.

        Raises:
            TTSError: If the websocket could not be opened (the transport
                error is chained as the cause, so reconnect can tell a
                rejected key from a temporary failure).
        """
        if self.is_connected():
            return
        url = self.get_websocket_url()
        headers = self.get_request_headers()
        if self.session is None or self.session.closed:
            self.session = create_ssl_client_session(self.get_session_timeout())
        websocket: Optional[aiohttp.ClientWebSocketResponse] = None
        opened = False
        try:
            websocket = await self.session.ws_connect(
                url,
                headers=headers,
                timeout=ClientWSTimeout(ws_close=float(self.config.timeout)),
                heartbeat=self.heartbeat,
            )
            await self.initialize_websocket(websocket)
            opened = True
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            status = getattr(error, "status", None)
            structlogger.error(
                f"tts.{self.name()}.connection_failed",
                status_code=status,
                error_type=type(error).__name__,
            )
            if isinstance(error, aiohttp.WSServerHandshakeError):
                message = self._refused_connection_message(error)
                if message is not None:
                    raise TTSError(message) from error
            if status in REJECTED_API_KEY_STATUSES:
                raise TTSError(
                    self._rejected_api_key_message(f"HTTP {status}")
                ) from error
            raise TTSError(f"{self.name()} TTS connection failed: {error}") from error
        finally:
            if not opened:
                await self._discard_failed_connect(websocket)
        self.ws = websocket
        self._start_keep_alive()

    @voice_tracing.traced_tts_disconnect
    async def close_connection(self) -> None:
        """Close the websocket and its HTTP session."""
        await self.stop_keep_alive()
        # Cleared before closing, so a reply still reading this socket can
        # tell that we closed it, and a connect that starts meanwhile opens a
        # new session instead of reusing the one being closed.
        websocket, self.ws = self.ws, None
        session, self.session = self.session, None
        try:
            if websocket is not None and not websocket.closed:
                await websocket.close()
        finally:
            await _close_session(session)

    async def _discard_failed_connect(
        self, websocket: Optional[aiohttp.ClientWebSocketResponse]
    ) -> None:
        """Close the websocket and session that failed connection.

        Args:
            websocket: The socket the connect opened, or None if it opened none.
        """
        session: Optional[aiohttp.ClientSession] = None
        if self.ws is None:
            session, self.session = self.session, None
        try:
            if websocket is not None:
                # Don't let a failing close hide why the connection failed.
                with suppress(Exception):
                    await websocket.close()
        finally:
            await _close_session(session)

    def is_connected(self) -> bool:
        """Return whether the websocket is open."""
        return self.ws is not None and not self.ws.closed

    async def send_messages(self, *messages: Dict[str, Any]) -> None:
        """Send JSON messages to the provider, in order, under the engine lock.

        Raises:
            TTSError: If the websocket is not open or the send failed.
        """
        async with self.sending() as send:
            await send(*messages)

    @asynccontextmanager
    async def sending(
        self,
    ) -> AsyncGenerator[Callable[..., Awaitable[None]], None]:
        """Hold the engine lock and yield a function that sends JSON messages.

        Use it instead of ``send_messages`` when the messages depend on state a
        reconnect resets: a reconnect holds the same lock, so messages built
        inside the block can't go out on a socket that has replaced the one
        they were built for.

        Raises:
            TTSError: If the websocket is not open or a send failed.
        """
        async with self.get_engine_lock():
            websocket = self.ws
            if websocket is None or websocket.closed:
                raise TTSError(f"{self.name()} TTS websocket is not connected")

            async def send(*messages: Dict[str, Any]) -> None:
                try:
                    for message in messages:
                        await websocket.send_json(message)
                except (aiohttp.ClientError, RuntimeError) as error:
                    raise TTSError(f"{self.name()} TTS send failed: {error}") from error

            yield send

    async def read_messages(self) -> AsyncIterator[Union[bytes, Dict[str, Any]]]:
        """Yield the provider's binary frames as bytes and JSON objects as dicts.

        The engine stops reading once its provider marks the end of the reply.
        Once we closed the socket ourselves (interrupt, hang-up, language
        switch), the read ends quietly, whatever the socket does next.

        Raises:
            TTSError: If the websocket is not open, reports an error, sends
                anything but a JSON object as text, or closes before the reply
                finished.
        """
        websocket = self.ws
        if websocket is None or websocket.closed:
            raise TTSError(f"{self.name()} TTS websocket is not connected")

        try:
            async for message in websocket:
                if message.type == WSMsgType.BINARY:
                    yield message.data
                elif message.type == WSMsgType.TEXT:
                    data = json.loads(message.data)
                    if not isinstance(data, dict):
                        raise TTSError(
                            f"{self.name()} TTS sent a message that is not a JSON "
                            "object"
                        )
                    yield data
                elif message.type in CLOSE_MESSAGE_TYPES:
                    break
                elif message.type == WSMsgType.ERROR:
                    raise TTSError(f"{self.name()} TTS websocket error: {message.data}")
        except TTSError:
            raise
        except Exception as error:
            if self.ws is not websocket:
                return
            structlogger.error(
                f"tts.{self.name()}.receive_failed", error_type=type(error).__name__
            )
            raise TTSError(f"{self.name()} TTS stream failed: {error}") from error

        self._raise_if_cut_off(websocket, self.ws)

    async def read_json_messages(self) -> AsyncIterator[Dict[str, Any]]:
        """Yield the provider's JSON messages, skipping binary frames.

        For providers that send everything, audio included, as JSON.
        """
        async for message in self.read_messages():
            if isinstance(message, dict):
                yield message

    async def stop_keep_alive(self) -> None:
        """Stop sending keep-alive messages until the next connect.

        For providers that must not get anything more once the reply's text is
        done, e.g. ElevenLabs after ``close_socket``. ``close_connection`` stops
        it too.
        """
        task, self._keep_alive_task = self._keep_alive_task, None
        if task is not None and task is not asyncio.current_task():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    def _start_keep_alive(self) -> None:
        """Start sending keep-alive messages, if the engine needs them."""
        if self.keep_alive_interval is None:
            return
        if self._keep_alive_task is None or self._keep_alive_task.done():
            self._keep_alive_task = asyncio.create_task(self._send_keep_alive())

    async def _send_keep_alive(self) -> None:
        """Send ``keep_alive_message`` every ``keep_alive_interval`` seconds.

        Ends when the websocket closes. A failed send is logged, not raised:
        the next reply finds the dead socket and reconnects.
        """
        if self.keep_alive_interval is None or self.keep_alive_message is None:
            return
        try:
            while True:
                await asyncio.sleep(self.keep_alive_interval)
                async with self.get_engine_lock():
                    websocket = self.ws
                    if websocket is None or websocket.closed:
                        return
                    await websocket.send_json(self.keep_alive_message)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            structlogger.warning(f"tts.{self.name()}.keep_alive_failed")


async def _close_session(session: Optional[aiohttp.ClientSession]) -> None:
    """Close an HTTP session the engine no longer holds, if it is open."""
    if session is not None and not session.closed:
        await session.close()
