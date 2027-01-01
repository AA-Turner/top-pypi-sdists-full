import asyncio
import base64
from types import TracebackType
from typing import (
    AsyncIterator,
    Awaitable,
    Callable,
    ClassVar,
    Dict,
    Generic,
    List,
    Mapping,
    Optional,
    Tuple,
    Type,
    TypeVar,
    cast,
)
from uuid import uuid4

import aiohttp
import structlog

from rasa.api.voice._speech_api_key import (
    require_speech_api_key,
    speech_api_key_env_var,
    warn_if_speech_api_key_missing,
)
from rasa.api.voice.reconnect._constants import (
    RECONNECT_CAUSE_PREVIOUS_RESPONSE_FAILED,
    RECONNECT_CAUSE_SOCKET_CLOSED,
)
from rasa.api.voice.reconnect._retry import reconnect_with_backoff
from rasa.api.voice.tts.v1.config import StreamingConfig, TTSEngineConfig
from rasa.api.voice.tts.v1.exceptions import (
    TTS_PROVIDER_FAILURES,
    TTSConfigError,
    TTSError,
)
from rasa.api.voice.tts.v1.response import TTSResponse
from rasa.api.voice.tts.v1.types import StreamState, TTSStreamEvent, TTSWordTimestamps
from rasa.api.voice.v1.audio import (
    AudioFormat,
    CurrentLanguageConfig,
    RasaAudioBytes,
    get_supported_audio_formats,
)
from rasa.shared.utils.common import validate_environment
from rasa.tracing import voice as voice_tracing
from rasa.tracing.voice.recorders.tts.span_attributes import (
    engine_attributes as tts_engine_attributes,
)
from rasa.tracing.voice_usage import (
    record_tts_audio,
    record_tts_cache_hit,
    record_tts_text,
)

logger = structlog.get_logger(__name__)


T = TypeVar("T", bound=TTSEngineConfig)
E = TypeVar("E", bound="TTSEngine")


class TTSEngine(Generic[T]):
    required_env_vars: Tuple[str, ...] = ()
    required_packages: Tuple[str, ...] = ()
    default_api_key_env_var: str = ""
    # Config model ``from_config_dict`` validates the raw settings with.
    config_class: ClassVar[Optional[Type[TTSEngineConfig]]] = None
    stream_state: StreamState = StreamState.NO_STREAMING
    # If TTS supports input text streaming
    streaming_input: bool = False
    # Reopen the connection on a language switch. Off, so custom set_language
    # overrides keep working.
    reconnect_on_language_change: ClassVar[bool] = False
    # The provider's name for each audio format the engine can deliver, e.g.
    # ``{MULAW_8KHZ: "mulaw"}``. Keys come from get_supported_audio_formats().
    # None means the engine handles formats itself.
    audio_encodings: ClassVar[Optional[Mapping[AudioFormat, str]]] = None
    # The model requested when the language map names none; None requests none.
    default_model: ClassVar[Optional[str]] = None

    # Runtime language/model state
    current_language_config: CurrentLanguageConfig
    # Set when a response or synthesis failed on the provider connection, so
    # the next response reconnects even if the socket still looks open.
    _connection_lost: bool = False

    @classmethod
    def name(cls) -> str:
        raise NotImplementedError(
            "Subclasses must implement name() method to return engine name."
        )

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[T] = None,
        additional_languages: Optional[List[str]] = None,
    ):
        if self.audio_encodings is not None and format not in self.audio_encodings:
            supported = ", ".join(map(str, self.audio_encodings))
            raise TTSConfigError(
                f"{self.name()} TTS does not support the audio format {format}; "
                f"supported formats: {supported}"
            )
        self.audio_format = format
        self.config = self.get_default_config(rasa_language).merge(config)
        self.config = cast(T, self.config.apply_deprecated_fields(rasa_language))
        self.config.validate_language_map_keys(rasa_language, additional_languages)
        warn_if_speech_api_key_missing(
            self.config.api_key,
            self.default_api_key_env_var,
            f"TTS Engine {self.__class__.__name__}",
        )
        validate_environment(
            self.required_env_vars,
            self.required_packages,
            f"TTS Engine {self.__class__.__name__}",
        )
        self._set_current_language_config(rasa_language)
        self.stop_streaming_output_audio_chunks = False
        # Serializes engine writes (send_text_chunk / signal_text_done /
        # signal_interrupt) against the close+reopen in ``set_language``.
        # Lazy so it binds to the running event loop on first use.
        self._engine_lock: Optional[asyncio.Lock] = None
        self._initialize_response_runtime()

    def _initialize_response_runtime(self) -> None:
        self._response_lock: Optional[asyncio.Lock] = None
        self._active_response: Optional[TTSResponse] = None

    @classmethod
    def from_config_dict(
        cls: Type[E],
        config: Dict,
        format: AudioFormat,
        rasa_language: str,
        additional_languages: Optional[List[str]] = None,
    ) -> E:
        """Build the engine from the ``tts:`` settings of a voice channel.

        Validates ``config`` with ``config_class`` and passes the result to the
        constructor. Set ``config_class`` on the engine class, or override this
        method when the engine needs more than that.
        """
        if cls.config_class is None:
            raise NotImplementedError(
                f"{cls.__name__} must set config_class or override "
                "from_config_dict()."
            )
        return cls(
            rasa_language=rasa_language,
            format=format,
            config=cls.config_class.model_validate(config or {}),
            additional_languages=additional_languages,
        )

    @staticmethod
    def get_default_config(rasa_language: str) -> T:
        """Get the default config for this component."""
        raise NotImplementedError

    @classmethod
    def supported_audio_formats(cls) -> Tuple[AudioFormat, ...]:
        """Return the audio formats this class declares in ``audio_encodings``.

        A channel must use one of them, or building the engine fails. The list
        only reports what the class declares: a subclass of a built-in engine
        inherits its parent's list, so override ``audio_encodings`` if your
        service supports other formats.

        An engine that declares no ``audio_encodings`` is built for any format
        voice channels support, so this returns all of them. Such an engine
        must convert the audio for each of them itself.
        """
        if cls.audio_encodings is None:
            return get_supported_audio_formats()
        return tuple(cls.audio_encodings)

    @voice_tracing.traced_tts_connect
    async def connect(self, config: Optional[T] = None) -> None:
        """Establish connection to the TTS engine if necessary."""
        return

    @voice_tracing.traced_tts_disconnect
    async def close_connection(self) -> None:
        """Cleanup the connection if necessary."""
        return

    def is_connected(self) -> bool:
        """Return whether the provider connection can serve a new response.

        Engines that keep a persistent provider connection override this.
        Engines without one (request-per-response) are always connected.
        """
        return True

    async def ensure_connected(self) -> None:
        """Reconnect to the provider if the previous connection was lost.

        The response that hit the failure is not retried, since it may already
        have played in part; only later responses benefit.

        Raises:
            TTSError: If every reconnect attempt failed, or an attempt failed
                with a non-retryable error such as rejected credentials (the
                original error is chained as the cause).
        """
        if not self._connection_lost and self.is_connected():
            return
        cause = (
            RECONNECT_CAUSE_PREVIOUS_RESPONSE_FAILED
            if self._connection_lost
            else RECONNECT_CAUSE_SOCKET_CLOSED
        )
        logger.warning(
            f"tts.{self.name()}.connection_lost",
            cause=cause,
            reconnect_max_attempts=self.config.reconnect.max_attempts,
        )
        await self._reconnect(cause)
        self._connection_lost = False

    def get_engine_lock(self) -> asyncio.Lock:
        """Return the lock that serializes sends against replacing the connection.

        Hold it while closing or reopening the connection, so no text is sent on
        a socket that is being torn down.
        """
        if self._engine_lock is None:
            self._engine_lock = asyncio.Lock()
        return self._engine_lock

    async def __aenter__(self) -> "TTSEngine[T]":
        """Connect when entering an ``async with`` block.

        Provided so callers can manage the engine lifecycle with
        ``async with tts_engine_from_config(...) as engine:`` instead of
        pairing ``connect()`` / ``close_connection()`` by hand. The manual
        methods remain available and unchanged, so this is fully
        backward-compatible.
        """
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> bool:
        """Close the connection when leaving the block, even on exceptions.

        Returns ``False`` so any exception raised inside the block continues
        to propagate after cleanup.
        """
        await self.close_connection()
        return False

    async def prepare_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> None:
        """Called before a streaming response begins.

        Engines can override to adjust per-response behavior
        (e.g., switching between streaming and non-streaming modes).
        """
        pass

    async def start_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> TTSResponse:
        """Start a response using the engine's streaming provider primitives.

        Subclasses only need to implement ``send_text_chunk``,
        ``signal_text_done``, ``signal_interrupt``, and ``stream_audio``. The base
        class owns reader lifetime, interruption draining, and response isolation.
        """
        if self._response_lock is None:
            self._response_lock = asyncio.Lock()

        async with self._response_lock:
            if self._active_response is not None:
                await self._active_response.interrupt()

            await self.ensure_connected()
            await self.prepare_response(streaming_config)
            response = TTSResponse(self, uuid4().hex)
            self._active_response = response
            response._start_reader()
            return response

    def get_active_response_id(self) -> str:
        """Return the id of the response being synthesized.

        Engines whose provider handles several replies on one connection tag
        their messages with it, and ignore provider messages for other ids.

        Raises:
            TTSError: If no response is active.
        """
        if self._active_response is None:
            raise TTSError(f"{self.name()} TTS has no active response")
        return self._active_response.response_id

    def interrupt(self) -> Awaitable[None]:
        """Interrupt the active response and reconcile its provider stream."""
        self.stop_streaming_output_audio_chunks = True
        self.stream_state = StreamState.INTERRUPTED
        if self._active_response is not None:
            return self._active_response.interrupt()

        completed: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        completed.set_result(None)
        return completed

    async def send_text_chunk(self, text: str) -> None:
        """Send text chunks to the TTS system.

        This method sends text to the TTS engine but does not return audio.
        Audio should be retrieved via stream_audio().

        Subclasses should implement this to send text to their specific engine.
        """
        pass

    async def signal_text_done(self) -> None:
        """Signal TTS engine to process any remaining buffered text.

        This tells the TTS engine that all text has been sent and to finish
        processing and prepare to end the stream.

        Returns:
            bool: Whether the engine supports streaming responses.
        """
        pass

    async def signal_interrupt(self) -> None:
        """Cancel the TTS engine buffer."""
        pass

    async def stream_audio(self) -> AsyncIterator[RasaAudioBytes]:
        """Stream audio output from the TTS engine.

        This continuously yields audio chunks as they are produced by the engine.
        Used in conjunction with send_text_chunk() for streaming responses.
        """
        yield RasaAudioBytes(b"", format=self.audio_format)

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Stream audio and optional provider timing events.

        The default preserves compatibility with audio-only engines.
        """
        async for audio in self.stream_audio():
            yield audio

    def engine_bytes_to_rasa_audio_bytes(self, chunk: bytes) -> RasaAudioBytes:
        """Convert the generated TTS audio bytes into rasa audio bytes."""
        return RasaAudioBytes(chunk, format=self.audio_format)

    def decode_base64_audio(self, data: str) -> RasaAudioBytes:
        """Decode the base64 audio a provider sent as text.

        Raises:
            TTSError: If ``data`` is not valid base64. Decoding without this
                check drops invalid characters and plays the rest as noise.
        """
        try:
            audio = base64.b64decode(data, validate=True)
        except ValueError as error:
            raise TTSError(f"{self.name()} TTS returned invalid audio data") from error
        return self.engine_bytes_to_rasa_audio_bytes(audio)

    async def synthesize(
        self, text: str, config: Optional[T] = None
    ) -> AsyncIterator[RasaAudioBytes]:
        """Generate speech from text using a remote TTS system."""
        response = await self.start_response()
        await response.write(text)
        await response.finish()
        async for audio in response:
            yield audio

    async def synthesize_utterance(
        self,
        text: str,
        on_word_timestamps: Optional[Callable[[TTSWordTimestamps], None]] = None,
    ) -> AsyncIterator[RasaAudioBytes]:
        """Synthesize one whole message, reconnecting to the provider if needed.

        Callers use this rather than ``synthesize``, which each engine
        implements, so every engine gets the same connection handling: a
        closed or lost connection is replaced first, and a provider failure
        marks the connection lost so the next response reconnects.

        Raises:
            TTSError: If the connection could not be replaced, or synthesis
                failed. A dead transport can also surface as
                ``aiohttp.ClientError``, ``OSError`` or ``ConnectionException``.

        Args:
            text: Complete text to synthesize as one utterance.
            on_word_timestamps: Optional callback for provider word boundaries.
                Boundaries received while an interrupted response drains are
                delivered too, so callers can align the heard prefix. Engines
                that implement only ``synthesize`` never call it.
        """
        try:
            await self.ensure_connected()
            if on_word_timestamps is None or not self._streams_audio():
                async for chunk in self.synthesize(text):
                    yield chunk
            else:
                response = await self.start_response()
                response.set_word_timestamps_callback(on_word_timestamps)
                await response.write(text)
                await response.finish()
                async for chunk in response:
                    yield chunk
        except TTS_PROVIDER_FAILURES:
            self._connection_lost = True
            raise

    async def set_language(self, rasa_language: str) -> bool:
        """Switch to the voice and model configured for a Rasa language.

        The voice channel calls this when the language slot changes. If the
        language is new and ``reconnect_on_language_change`` is True, the
        connection is reopened, so the provider uses the new settings from the
        next text on. The reopen holds the engine lock, so no text can be sent
        while the connection is being replaced.

        Args:
            rasa_language: Value of Rasa's language slot.

        Returns:
            True if the language changed, False if it was already active.
        """
        if self.current_language_config.is_same_language(rasa_language):
            return False

        old_language_config = self.current_language_config
        self._set_current_language_config(rasa_language)
        logger.info(
            f"tts.{self.name()}.language_changed",
            before=old_language_config,
            after=self.current_language_config,
        )
        if self.reconnect_on_language_change:
            await self._reconnect_with_lock()
        return True

    def get_api_key(self) -> str:
        """Return the provider API key for opening a connection.

        When the config sets ``api_key`` (``${ENV_VAR}``), only that variable is
        read; otherwise ``default_api_key_env_var`` is. Callers must not log the
        key.

        Raises:
            ConnectionException: If the variable to read is not set.
            InvalidConfigException: If ``api_key`` is set but is not ``${ENV_VAR}``.
        """
        return require_speech_api_key(
            self.config.api_key,
            self.default_api_key_env_var,
            f"TTS Engine {self.__class__.__name__}",
        )

    def _rejected_api_key_message(self, reason: str, hint: Optional[str] = None) -> str:
        """Return the error message for a key the provider rejected.

        The message names the environment variable the key was read from, so
        the user knows what to fix, and never the key itself.

        Args:
            reason: How the provider rejected the key, e.g. ``HTTP 401``.
            hint: What to check, for an engine that knows more than the generic
                advice, e.g. which region the key was sent to.
        """
        env_var = speech_api_key_env_var(
            self.config.api_key, self.default_api_key_env_var
        )
        source = f"the API key in {env_var}" if env_var else "the API key"
        hint = hint or (
            f"Check that it is a valid {self.name()} key for the configured "
            "endpoint."
        )
        return (
            f"{self.name()} TTS authentication failed ({reason}): the provider "
            f"rejected {source}. {hint}"
        )

    def get_audio_encoding(self) -> str:
        """Return the provider's name for the channel's audio format.

        The format was checked against ``audio_encodings`` when the engine was
        built, so the lookup cannot miss.

        Raises:
            NotImplementedError: If the engine declares no ``audio_encodings``.
        """
        if self.audio_encodings is None:
            raise NotImplementedError(
                f"{self.__class__.__name__} declares no audio_encodings"
            )
        return self.audio_encodings[self.audio_format]

    def get_model(self) -> Optional[str]:
        """Return the model the provider is asked for in the current language.

        The language map's model wins, and ``default_model`` fills in when it
        names none. Usage and traces report this model too, so an engine that
        takes its model from elsewhere overrides this method.
        """
        return self.current_language_config.model or self.default_model

    def _streams_audio(self) -> bool:
        """Whether the engine implements ``stream_audio`` or ``stream_audio_events``.

        A custom engine may implement only ``synthesize``. The base streaming
        methods yield no audio, so such an engine must not be read through a
        streamed response.
        """
        engine_class = type(self)
        return (
            engine_class.stream_audio is not TTSEngine.stream_audio
            or engine_class.stream_audio_events is not TTSEngine.stream_audio_events
        )

    async def _read_response_audio(self, response: TTSResponse) -> None:
        error: Optional[Exception] = None
        try:
            async for event in self.stream_audio_events():
                if isinstance(event, TTSWordTimestamps):
                    response._accept_word_timestamps(event)
                elif isinstance(event, RasaAudioBytes):
                    self._note_returned_audio(event)
                    response._accept_audio(event)
                else:
                    raise TTSError(f"{self.name()} TTS returned an invalid audio item")
        except asyncio.CancelledError:
            raise
        except Exception as caught_error:
            error = caught_error
            logger.warning(
                f"tts.{self.name()}.response_stream_failed",
                response_id=response.response_id,
                error_type=type(caught_error).__name__,
                error=str(caught_error),
            )
            self._connection_lost = True
        finally:
            response._complete(error)

    async def _recover_interrupted_response(self, response: TTSResponse) -> None:
        try:
            await self.close_connection()
        finally:
            if response._reader_task is not None and not response._reader_task.done():
                response._reader_task.cancel()
                await asyncio.gather(response._reader_task, return_exceptions=True)
            response._complete()
        await self.connect()

    def _response_finished(self, response: TTSResponse) -> None:
        if response is self._active_response:
            self._active_response = None

    def _raise_if_cut_off(
        self,
        websocket: aiohttp.ClientWebSocketResponse,
        current_websocket: Optional[aiohttp.ClientWebSocketResponse],
    ) -> None:
        """Raise if ``websocket`` closed before the reply finished.

        Call it once the engine's read loop has ended. After a normal finish
        the socket is still open, so a closed socket means the reply was cut
        off, unless we closed it: ``close_connection`` clears the engine's
        socket before closing it, so the engine no longer holds ``websocket``.

        Raises:
            TTSError: If the reply was cut off.
        """
        if current_websocket is websocket and websocket.closed:
            raise TTSError(
                f"{self.name()} TTS closed the connection before the response "
                f"finished (close code {websocket.close_code})"
            )

    def _records_text_when_chunk_returns(self) -> bool:
        """Whether ``send_text_chunk`` handed this text to the vendor.

        Azure's non-streaming path only appends to a buffer, and the REST call
        records the text once the vendor accepts it.
        """
        return True

    def _note_sent_text(self, text: str) -> None:
        """Count text the TTS vendor accepted."""
        record_tts_text(
            self.name(),
            self.get_model() or "",
            self.current_language_config.voice,
            len(text),
        )

    def _note_returned_audio(self, audio: RasaAudioBytes) -> None:
        """Count audio the TTS vendor returned."""
        record_tts_audio(
            self.name(),
            self.get_model() or "",
            self.current_language_config.voice,
            audio.full_seconds(),
        )

    def _note_cache_hit(self, text: str) -> None:
        """Count text served from the cache instead of the vendor."""
        record_tts_cache_hit(
            self.name(),
            self.get_model() or "",
            self.current_language_config.voice,
            len(text),
        )

    def _set_current_language_config(self, rasa_language: str) -> None:
        """Helper method to set the current language configuration.

        A language missing from the ``language_map`` is logged and the current
        one is kept, since raising here would end the call.
        """
        # Validated in __init__; an empty map only guards the type.
        language_map = self.config.language_map or {}
        try:
            entry = language_map[rasa_language]
        except KeyError:
            logger.error(
                f"tts.{self.name()}.language_not_in_map",
                language=rasa_language,
                available_languages=list(language_map.keys()),
            )
            return
        self.current_language_config = CurrentLanguageConfig(
            rasa_language_key=rasa_language,
            engine_language_key=entry.language,
            voice=entry.voice,
            model=entry.model,
        )

    async def _reconnect(self, cause: str) -> None:
        """Replace the provider connection, retrying with backoff.

        Raises:
            TTSError: If the connection could not be replaced. Engine callers
                expect ``TTSError``, so the underlying error is wrapped and
                chained as the cause.
        """
        try:
            reconnect = self.config.reconnect
            with voice_tracing.reconnect_span(
                voice_tracing.semconv.SPAN_NAME_RECONNECT_TTS,
                engine_attributes=tts_engine_attributes(self),
                max_attempts=reconnect.max_attempts,
                cause=cause,
            ):
                await reconnect_with_backoff(
                    self._reconnect_with_lock,
                    max_attempts=reconnect.max_attempts,
                    initial_backoff=reconnect.initial_backoff,
                    max_backoff=reconnect.max_backoff,
                    attempt_timeout=reconnect.attempt_timeout,
                    component=f"tts.{self.name()}",
                )
        except Exception as error:
            raise TTSError(f"{self.name()} TTS reconnect failed: {error}") from error

    async def _reconnect_with_lock(self) -> None:
        async with self.get_engine_lock():
            await self.close_connection()
            await self.connect()
