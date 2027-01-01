"""Base class for ASR engines that stream audio to their provider over a websocket."""

import asyncio
import contextlib
import json
from http import HTTPStatus
from typing import Any, AsyncIterator, ClassVar, Dict, List, Optional, Union

import aiohttp
import structlog
from aiohttp import ClientTimeout

from rasa.api.voice._websocket_client import (
    WebSocketClosed,
    create_ssl_client_session,
    handshake_response_header,
    open_websocket,
    receive,
    send_message,
)
from rasa.api.voice.asr.v1.base.engine import ASREngine, T
from rasa.api.voice.asr.v1.events import ASREvent
from rasa.api.voice.asr.v1.exceptions import ASRError
from rasa.api.voice.reconnect._constants import (
    RECONNECT_CAUSE_CONNECTION_DROPPED,
)
from rasa.api.voice.reconnect._retry import reconnect_with_backoff
from rasa.api.voice.v1.audio import AudioFormat, RasaAudioBytes, silence_byte
from rasa.tracing import voice as voice_tracing
from rasa.tracing.voice.recorders.asr.span_attributes import (
    engine_attributes as asr_engine_attributes,
)

structlogger = structlog.get_logger()

# Errors that mean the websocket is closed or the connection is gone.
_CONNECTION_ERRORS = (aiohttp.ClientConnectionError, ConnectionResetError)
# Handshake statuses with which providers reject the API key. Some answer 403
# rather than 401 for a key that is wrong rather than missing.
_REJECTED_KEY_STATUSES = frozenset({HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN})


class WebSocketASREngine(ASREngine[T]):
    """An ASR engine that streams audio in and results out over one websocket.

    The base class owns the connection: opening it, sending the caller's
    audio, reading the provider's messages, and reconnecting when the
    connection drops mid-call. An engine provides the URL and headers, runs
    its provider's opening handshake in ``initialize_websocket`` if it needs
    one, and translates each provider message with ``engine_event_to_asr_event``.
    """

    # Shortest chunk the provider accepts, in ms; shorter frames are buffered,
    # and the last chunk is padded with silence to this length.
    minimum_audio_chunk_duration_ms: ClassVar[Optional[int]] = None
    # Audio buffered before each send, in ms; defaults to the minimum chunk.
    audio_batch_duration_ms: ClassVar[Optional[int]] = None
    # Sent to keep an idle connection open.
    keep_alive_message: ClassVar[Optional[Dict[str, Any]]] = None
    # Handshake response header with the provider's connection ID.
    request_id_header: ClassVar[Optional[str]] = None

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[T] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._validate_audio_chunk_durations()
        self.asr_socket: Optional[aiohttp.ClientWebSocketResponse] = None
        self._session: Optional[aiohttp.ClientSession] = None
        # Audio messages sent on the current connection.
        self.audio_messages_sent = 0
        self._audio_buffer = bytearray()
        self._buffered_audio_duration_seconds = 0.0

    def get_websocket_url(self) -> str:
        """Return the URL to open the websocket on."""
        raise NotImplementedError

    def get_request_headers(self) -> Dict[str, str]:
        """Return the headers sent when the websocket is opened."""
        raise NotImplementedError

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Send what the provider expects first on a new connection.

        The base class opens the websocket, handles connection errors, and
        closes the websocket if this method fails. Override this only to send
        the provider's opening messages, such as a setup message and waiting
        for its acknowledgement with ``receive_handshake_message``, or to reset
        per-connection state.

        It runs once per connection, including every reconnect. The engine's
        ``asr_socket`` is set only after it returns, so no audio is sent before
        the handshake finishes.

        The default does nothing, which suits providers that need only a URL
        and headers.
        """
        return

    @voice_tracing.traced_asr_connect
    async def connect(self) -> None:
        """Open the websocket, run the provider's handshake and keep the socket.

        Raises:
            ASRError: If the websocket could not be opened. The transport error
                is chained as the cause, so reconnect can tell a rejected key
                from a temporary failure.
        """
        # A failed (re)connect must not leave the previous connection's ID behind.
        self.request_id = None
        try:
            socket = await self._open_and_initialize()
        except BaseException:
            if self.asr_socket is None:
                # Nothing will call close_connection for a first connect that
                # failed, so the session must not outlive it. A reconnect keeps
                # it: the dead socket is still the engine's until replaced.
                await self._close_session()
            raise
        self.audio_messages_sent = 0
        self.asr_socket = socket
        structlogger.info(f"asr.{self.name()}.connected", request_id=self.request_id)

    async def receive_handshake_message(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> Union[str, bytes]:
        """Wait for the provider's next message during ``initialize_websocket``.

        Raises:
            aiohttp.ServerDisconnectedError: If the connection dropped. It is
                retried like any other failed connect.
            ASRError: If the provider closed the session cleanly instead of
                answering, which is not retried.
        """
        message = await receive(websocket)
        if not isinstance(message, WebSocketClosed):
            return message
        if message.is_clean:
            raise ASRError(
                f"{self.name()} ASR closed the session during setup "
                f"(code {message.code}, reason {message.reason!r})"
            )
        raise aiohttp.ServerDisconnectedError(
            f"connection closed during setup with code {message.code}"
        )

    @voice_tracing.traced_asr_disconnect
    async def close_connection(self) -> None:
        """End the provider session, then close the websocket.

        Buffered audio and the ``get_audio_done_message`` go out first, so the
        provider finishes the session cleanly. Takes no lock: ``set_language``
        calls it while holding the engine lock.
        """
        # Cleared before closing, so the reader can tell that we closed it.
        socket, self.asr_socket = self.asr_socket, None
        try:
            await self._end_audio_stream(socket)
            if socket is not None:
                await socket.close()
        finally:
            await self._close_session()

    def is_connected(self) -> bool:
        """Return whether the websocket is open."""
        return self.asr_socket is not None and not self.asr_socket.closed

    async def send_audio_chunks(self, chunk: RasaAudioBytes) -> None:
        """Send audio chunks to the ASR system via the websocket.

        Each chunk goes out as the message ``encode_audio_message`` builds. With
        ``minimum_audio_chunk_duration_ms`` or ``audio_batch_duration_ms`` set,
        chunks are buffered until they add up to the batch duration.

        If the engine is currently being reconnected (e.g. due to a mid-call
        language switch) or the socket has been closed by the remote end, the
        chunk is dropped silently rather than tearing down the call task.
        """
        async with self.get_engine_lock():
            socket = self.asr_socket
            if socket is None or socket.closed:
                self._clear_audio_buffer()
                structlogger.debug(
                    f"asr.{self.name()}.audio_skipped",
                    reason=self._skipped_audio_reason(socket),
                )
                return

            batch_duration_ms = self._get_audio_batch_duration_ms()
            if batch_duration_ms is None:
                await self._send_audio_payload(
                    socket,
                    self.rasa_audio_bytes_to_engine_bytes(chunk),
                    chunk.full_seconds(),
                )
                return

            self._audio_buffer.extend(chunk.data)
            self._buffered_audio_duration_seconds += chunk.full_seconds()
            if self._buffered_audio_duration_seconds * 1000 < batch_duration_ms:
                return
            await self._flush_minimum_duration_audio_buffer(socket)

    def encode_audio_message(self, engine_bytes: bytes) -> Union[bytes, str]:
        """Return the websocket message that carries one chunk of audio.

        The default sends the audio as a binary frame. Providers that expect
        audio inside a JSON message, e.g. base64-encoded, override this.
        """
        return engine_bytes

    def get_messages_after_audio(self) -> List[Dict[str, Any]]:
        """Return JSON messages to send right after each chunk of audio.

        They go out under the same lock, on the same connection. Not called
        when the audio is dropped. The default returns none.
        """
        return []

    def get_audio_done_message(self) -> Optional[Dict[str, Any]]:
        """Return the message that tells the provider no more audio is coming.

        ``close_connection`` sends it, after the buffered audio. None, the
        default, sends nothing; buffered audio is still flushed.
        """
        return None

    async def send_messages(self, *messages: Dict[str, Any]) -> None:
        """Send JSON messages to the provider, in order, under the engine lock.

        Messages that can't be sent because the websocket is closed or being
        replaced are dropped, like audio: the reader reconnects if the
        connection dropped.
        """
        async with self.get_engine_lock():
            await self._send_json_messages(self.asr_socket, *messages)

    async def stream_asr_events(self) -> AsyncIterator[ASREvent]:
        """Stream the events returned by the ASR system as it is fed audio bytes.

        The stream survives the provider connection being replaced:

        - If the connection drops abnormally (e.g. "no close frame received or
          sent"), events from ``drain_unfinalized_events`` are yielded, the
          engine reconnects with backoff, and streaming continues.
        - If ``set_language`` swapped the socket, streaming follows the new one.
        - A clean close, by us or by the provider, ends the stream.

        Raises:
            ASRError: If the engine is not connected.
            ReconnectAttemptsExhausted: If the connection dropped and every
                reconnect attempt failed.
            Exception: A non-retryable reconnect error, such as rejected
                credentials.
        """
        if self.asr_socket is None:
            raise ASRError(f"{self.name()} ASR websocket is not connected")

        while (socket := self.asr_socket) is not None:
            while not isinstance(message := await receive(socket), WebSocketClosed):
                asr_event = self.engine_event_to_asr_event(message)
                if asr_event:
                    yield asr_event

            # Read under the lock: set_language holds it while it swaps sockets.
            current_socket = await self._current_socket()
            if current_socket is None:
                structlogger.debug(f"asr.{self.name()}.stream_ended", reason="closed")
                return
            if current_socket is not socket:
                # Swapped for a new one (e.g., by set_language): follow it.
                continue
            if message.is_clean:
                self._record_closed_by_provider(message)
                return
            async for unfinalized_event in self._recover_from_drop(socket, message):
                yield unfinalized_event

    def parse_json_message(self, message: Any) -> Optional[Dict[str, Any]]:
        """Return a provider message as a JSON object, or None if it isn't one.

        Takes a text or binary frame as the websocket delivered it, or an
        already parsed dict. A frame that isn't a JSON object is logged and
        skipped: raising from the stream would end the call.
        """
        if isinstance(message, dict):
            return message
        try:
            data = json.loads(message)
        except (TypeError, ValueError):
            data = None
        if not isinstance(data, dict):
            structlogger.warning(
                f"asr.{self.name()}.invalid_message",
                message_type=type(message).__name__,
            )
            return None
        return data

    def drain_unfinalized_events(self) -> List[ASREvent]:
        """Return and clear events for speech the dropped session never finalized.

        Called after the connection drops abnormally and before reconnecting.
        A new provider session starts with no memory of the old one, so engines
        that buffer partial results should hand them over here instead of
        silently discarding the caller's words. The default has none.
        """
        return []

    async def send_keep_alive(self) -> None:
        """Send ``keep_alive_message``, if the engine has one.

        The voice channel calls this every ``keep_alive_interval`` seconds. A
        failed send is logged, not raised, so it doesn't end the call: the
        reader reconnects if the connection dropped.
        """
        if self.keep_alive_message is None:
            return
        try:
            async with self.get_engine_lock():
                await self._send_json_messages(self.asr_socket, self.keep_alive_message)
        except (aiohttp.ClientError, OSError) as error:
            structlogger.warning(
                f"asr.{self.name()}.keep_alive_failed", error_type=type(error).__name__
            )

    def _validate_audio_chunk_durations(self) -> None:
        """Reject chunk durations that are not positive or batch below the minimum.

        Raises:
            ValueError: If a duration is not positive, or the batch duration is
                shorter than the minimum chunk.
        """
        minimum = self.minimum_audio_chunk_duration_ms
        batch = self.audio_batch_duration_ms
        if minimum is not None and minimum <= 0:
            raise ValueError("minimum_audio_chunk_duration_ms must be positive")
        if batch is not None and batch <= 0:
            raise ValueError("audio_batch_duration_ms must be positive")
        if minimum is not None and batch is not None and batch < minimum:
            raise ValueError(
                "audio_batch_duration_ms must not be shorter than "
                "minimum_audio_chunk_duration_ms"
            )

    async def _open_and_initialize(self) -> aiohttp.ClientWebSocketResponse:
        """Open a websocket to the provider and run its opening handshake.

        Raises:
            ASRError: If the websocket could not be opened, with the transport
                error chained as the cause; or the handshake's own ASRError.
        """
        if self._session is None or self._session.closed:
            # The handshake has its own timeout; the session must not time out
            # a websocket that stays open for the whole call.
            self._session = create_ssl_client_session(ClientTimeout(total=None))
        websocket: Optional[aiohttp.ClientWebSocketResponse] = None
        opened = False
        try:
            websocket = await open_websocket(
                self._session, self.get_websocket_url(), self.get_request_headers()
            )
            self.request_id = handshake_response_header(
                websocket, self.request_id_header
            )
            await self.initialize_websocket(websocket)
            opened = True
        except (aiohttp.ClientError, OSError, asyncio.TimeoutError) as error:
            raise self._connection_error(error) from error
        finally:
            if not opened and websocket is not None:
                # Don't let a failing close hide why the connection failed.
                with contextlib.suppress(Exception):
                    await websocket.close()
        return websocket

    def _connection_error(self, error: BaseException) -> ASRError:
        """Log a failed connect and return the ASRError to raise for it."""
        status = (
            error.status if isinstance(error, aiohttp.ClientResponseError) else None
        )
        structlogger.error(
            f"asr.{self.name()}.connection_failed",
            status_code=status,
            error_type=type(error).__name__,
        )
        if status in _REJECTED_KEY_STATUSES:
            return ASRError(self._rejected_api_key_message(f"HTTP {status}"))
        return ASRError(f"{self.name()} ASR connection failed: {error}")

    async def _close_session(self) -> None:
        session, self._session = self._session, None
        if session is not None and not session.closed:
            await session.close()

    def _skipped_audio_reason(
        self, socket: Optional[aiohttp.ClientWebSocketResponse]
    ) -> str:
        if socket is None:
            return "socket_not_connected"
        return "socket_closed"

    def _get_audio_batch_duration_ms(self) -> Optional[int]:
        """Return how much audio to buffer before a send, or None to not buffer."""
        if self.audio_batch_duration_ms is not None:
            return self.audio_batch_duration_ms
        return self.minimum_audio_chunk_duration_ms

    async def _send_audio_payload(
        self,
        socket: aiohttp.ClientWebSocketResponse,
        engine_bytes: bytes,
        duration_seconds: float,
    ) -> None:
        try:
            await send_message(socket, self.encode_audio_message(engine_bytes))
        except _CONNECTION_ERRORS as error:
            self._clear_audio_buffer()
            structlogger.debug(
                f"asr.{self.name()}.send_failed",
                error=str(error),
            )
            return
        self.audio_messages_sent += 1
        self._note_sent_audio_seconds(duration_seconds)
        messages = self.get_messages_after_audio()
        if messages:
            await self._send_json_messages(socket, *messages)

    async def _flush_minimum_duration_audio_buffer(
        self, socket: Optional[aiohttp.ClientWebSocketResponse] = None
    ) -> None:
        if not self._audio_buffer:
            return
        if socket is None:
            socket = self.asr_socket
        if socket is None or socket.closed:
            self._clear_audio_buffer()
            return

        audio_chunk = RasaAudioBytes(self._padded_audio_buffer(), self.audio_format)
        # Usage counts the caller's audio, not the padding.
        duration_seconds = self._buffered_audio_duration_seconds
        self._clear_audio_buffer()
        await self._send_audio_payload(
            socket,
            self.rasa_audio_bytes_to_engine_bytes(audio_chunk),
            duration_seconds,
        )

    def _padded_audio_buffer(self) -> bytes:
        """Return the buffered audio, padded with silence to the minimum chunk.

        Only the last chunk of a stream can be shorter than the minimum: the
        send path flushes the buffer once it reaches the batch duration, which
        is never below the minimum.
        """
        audio = bytes(self._audio_buffer)
        if self.minimum_audio_chunk_duration_ms is None:
            return audio
        sample_width = self.audio_format.bit_depth // 8
        minimum_length = (
            self.audio_format.bytes_per_second
            * self.minimum_audio_chunk_duration_ms
            // 1000
        )
        minimum_length -= minimum_length % sample_width
        missing = minimum_length - len(audio)
        if missing <= 0:
            return audio
        return (
            audio + silence_byte(self.audio_format.encoding, default=b"\x00") * missing
        )

    def _clear_audio_buffer(self) -> None:
        self._audio_buffer.clear()
        self._buffered_audio_duration_seconds = 0.0

    async def _end_audio_stream(
        self, socket: Optional[aiohttp.ClientWebSocketResponse]
    ) -> None:
        """Flush the buffered audio and send the audio-done message on ``socket``.

        Takes no lock, so ``close_connection`` can call it under the engine
        lock.
        """
        if socket is None or socket.closed:
            self._clear_audio_buffer()
            return
        await self._flush_minimum_duration_audio_buffer(socket)
        message = self.get_audio_done_message()
        if message is not None:
            await self._send_json_messages(socket, message)

    async def _send_json_messages(
        self,
        socket: Optional[aiohttp.ClientWebSocketResponse],
        *messages: Dict[str, Any],
    ) -> bool:
        """Send JSON messages on ``socket`` without taking the engine lock.

        Returns:
            Whether every message was sent.
        """
        if socket is None or socket.closed:
            return False
        try:
            for message in messages:
                await socket.send_str(json.dumps(message))
        except _CONNECTION_ERRORS as error:
            structlogger.debug(
                f"asr.{self.name()}.send_failed",
                error=str(error),
            )
            return False
        return True

    def _record_closed_by_provider(self, closed: WebSocketClosed) -> None:
        """Log and trace the provider ending the session, which ends the call."""
        structlogger.warning(
            f"asr.{self.name()}.connection_closed_by_provider",
            close_code=closed.code,
            close_reason=closed.reason,
        )
        voice_tracing.record_asr_closed_by_provider(closed.code, closed.reason)

    async def _recover_from_drop(
        self,
        socket: aiohttp.ClientWebSocketResponse,
        drop: WebSocketClosed,
    ) -> AsyncIterator[ASREvent]:
        """Yield the words the dropped session never finalized, then reconnect.

        Raises:
            ReconnectAttemptsExhausted: If every reconnect attempt failed.
        """
        close_code = drop.code
        structlogger.warning(
            f"asr.{self.name()}.connection_lost",
            error_type=type(drop.error).__name__ if drop.error else None,
            error=str(drop.error) if drop.error else None,
            close_code=close_code,
            close_reason=drop.reason,
            reconnect_max_attempts=self.config.reconnect.max_attempts,
        )
        unfinalized_events = self.drain_unfinalized_events()
        if unfinalized_events:
            structlogger.info(
                f"asr.{self.name()}.unfinalized_events_found",
                message="Emitting them before reconnecting.",
                event_count=len(unfinalized_events),
            )
        for unfinalized_event in unfinalized_events:
            yield unfinalized_event

        reconnect = self.config.reconnect
        with voice_tracing.reconnect_span(
            voice_tracing.semconv.SPAN_NAME_RECONNECT_ASR,
            engine_attributes=asr_engine_attributes(self),
            max_attempts=reconnect.max_attempts,
            cause=RECONNECT_CAUSE_CONNECTION_DROPPED,
            close_code=close_code,
        ):
            try:
                await reconnect_with_backoff(
                    lambda: self._replace_dead_socket(socket),
                    max_attempts=reconnect.max_attempts,
                    initial_backoff=reconnect.initial_backoff,
                    max_backoff=reconnect.max_backoff,
                    attempt_timeout=reconnect.attempt_timeout,
                    component=f"asr.{self.name()}",
                )
            except BaseException:
                # The stream ends here, so its session must not outlive it;
                # a later connect() opens a new one.
                await self._close_session()
                raise

    async def _replace_dead_socket(
        self, dead_socket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Swap ``dead_socket`` for a fresh connection.

        Does nothing if, while waiting for the engine lock, ``set_language``
        replaced the socket or ``close_connection`` closed the engine. Holds
        the lock across close and connect, like ``set_language``, so audio
        producers never send on a half-replaced connection.
        """
        async with self.get_engine_lock():
            if self.asr_socket is dead_socket:
                with contextlib.suppress(Exception):
                    await dead_socket.close()
                # Keep it until connect() succeeds; None = closed on purpose.
                await self.connect()

    async def _current_socket(self) -> Optional[aiohttp.ClientWebSocketResponse]:
        """Return the engine's socket once no swap or reconnect is in progress."""
        async with self.get_engine_lock():
            return self.asr_socket
