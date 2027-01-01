import asyncio
from types import TracebackType
from typing import (
    Any,
    AsyncIterator,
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

import structlog

from rasa.api.voice._speech_api_key import (
    require_speech_api_key,
    speech_api_key_env_var,
    warn_if_speech_api_key_missing,
)
from rasa.api.voice.asr.v1.config import ASREngineConfig
from rasa.api.voice.asr.v1.events import ASREvent
from rasa.api.voice.asr.v1.exceptions import ASRConfigError
from rasa.api.voice.v1.audio import (
    AudioFormat,
    CurrentLanguageConfig,
    RasaAudioBytes,
    get_supported_audio_formats,
)
from rasa.shared.utils.common import validate_environment
from rasa.tracing import voice as voice_tracing
from rasa.tracing.voice_usage import record_asr_audio

T = TypeVar("T", bound=ASREngineConfig)
E = TypeVar("E", bound="ASREngine")
logger = structlog.get_logger(__name__)

# Keys of the dict returned by ``ASREngine.vendor_metadata``.
ASR_METADATA_PROVIDER_KEY = "provider"
ASR_METADATA_REQUEST_ID_KEY = "request_id"


class ASREngine(Generic[T]):
    """The contract every ASR engine implements, whatever its transport.

    An engine opens a connection to its provider (``connect``), forwards the
    caller's audio (``send_audio_chunks``) and yields what the provider
    recognized as ASR events (``stream_asr_events``). Engines that stream over
    one websocket subclass ``WebSocketASREngine``, which implements all of
    that; engines on another transport, such as a provider SDK, subclass this
    class directly.
    """

    config: T
    # Config model ``from_config_dict`` validates the raw settings with.
    config_class: ClassVar[Optional[Type[ASREngineConfig]]] = None
    required_env_vars: Tuple[str, ...] = ()
    required_packages: Tuple[str, ...] = ()
    default_api_key_env_var: str = ""
    # Provider's name for each supported audio format.
    audio_encodings: ClassVar[Optional[Mapping[AudioFormat, str]]] = None
    # Model used when the language map names none.
    default_model: ClassVar[Optional[str]] = None
    # Provider's ID for the current connection.
    request_id: Optional[str] = None

    # runtime language config
    current_language_config: CurrentLanguageConfig

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Reject engines that still override ``open_websocket_connection``.

        Engines written for Rasa Pro 3.22 and earlier opened their own
        websocket there. Nothing calls it any more, so such an engine would
        never connect; failing when the class is defined says why.

        Raises:
            TypeError: If the engine overrides ``open_websocket_connection``.
        """
        super().__init_subclass__(**kwargs)
        if "open_websocket_connection" in cls.__dict__:
            raise TypeError(
                f"{cls.__name__} overrides open_websocket_connection(), which was "
                "removed. Subclass WebSocketASREngine and override "
                "get_websocket_url() and get_request_headers() instead, and "
                "initialize_websocket() for an opening handshake."
            )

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
            raise ASRConfigError(
                f"{self.name()} ASR does not support the audio format {format}; "
                f"supported formats: {supported}"
            )
        self.audio_format = format
        self.config = self._resolve_config(config, rasa_language)
        self.config.validate_language_map_keys(rasa_language, additional_languages)
        warn_if_speech_api_key_missing(
            self.config.api_key,
            self.default_api_key_env_var,
            f"ASR Engine {self.__class__.__name__}",
        )
        # Serializes sending audio against replacing the connection.
        # Lazy so it binds to the running event loop on first use.
        self._engine_lock: Optional[asyncio.Lock] = None
        validate_environment(
            self.required_env_vars,
            self.required_packages,
            f"ASR Engine {self.__class__.__name__}",
        )
        self._set_current_language_config(rasa_language)
        logger.info(
            f"asr.{self.name()}.initialized",
            language=rasa_language,
            config=self.config.model_dump(exclude={"api_key"}),
        )

    @classmethod
    def from_config_dict(
        cls: Type[E],
        config: Dict,
        format: AudioFormat,
        rasa_language: str,
        additional_languages: Optional[List[str]] = None,
    ) -> E:
        """Build the engine from the ``asr:`` settings of a voice channel.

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

    @voice_tracing.traced_asr_connect
    async def connect(self) -> None:
        """Open the connection to the provider.

        Optional: the default does nothing. Engines that keep a connection,
        such as ``WebSocketASREngine``, override it.
        """
        return

    @voice_tracing.traced_asr_disconnect
    async def close_connection(self) -> None:
        """Close the connection to the provider.

        Optional: the default does nothing. Engines that keep a connection
        override it. It also runs at hang-up and on a language switch, so it
        must not raise when there is nothing to close.
        """
        return

    def is_connected(self) -> bool:
        """Return whether the provider connection is open.

        Optional: the default returns True. Engines that keep a connection
        override it.
        """
        return True

    def get_engine_lock(self) -> asyncio.Lock:
        """Return the lock that serializes sending audio against reconnecting.

        Hold it while sending to the provider, and while closing or reopening
        the connection, so no audio is sent on a connection being replaced.
        """
        if self._engine_lock is None:
            self._engine_lock = asyncio.Lock()
        return self._engine_lock

    async def __aenter__(self) -> "ASREngine[T]":
        """Connect when entering an ``async with`` block.

        Provided so callers can manage the engine lifecycle with
        ``async with asr_engine_from_config(...) as engine:`` instead of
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

    async def send_audio_chunks(self, chunk: RasaAudioBytes) -> None:
        """Send one chunk of the caller's audio to the provider."""
        raise NotImplementedError

    def rasa_audio_bytes_to_engine_bytes(self, chunk: RasaAudioBytes) -> bytes:
        """Convert RasaAudioBytes to bytes usable by this engine."""
        return chunk.data

    def stream_asr_events(self) -> AsyncIterator[ASREvent]:
        """Stream the events the provider returns as it is fed audio."""
        raise NotImplementedError

    def engine_event_to_asr_event(self, e: Any) -> Optional[ASREvent]:
        """Translate an engine event to a common ASREvent."""
        raise NotImplementedError

    async def send_keep_alive(self) -> None:
        """Send a keep-alive message to the ASR system if supported."""
        return

    async def set_language(self, rasa_language: str) -> None:
        """Update the ASR language for the current session.

        Called by the voice channel when the language slot changes. If the
        language is new, the connection is reopened so the provider uses the
        new settings. The reopen holds the engine lock, so no audio is sent
        while the connection is being replaced.

        Args:
            rasa_language: Value of Rasa's language slot.
        """
        if self.current_language_config.is_same_language(rasa_language):
            return

        old_language_config = self.current_language_config
        self._set_current_language_config(rasa_language)
        logger.info(
            f"asr.{self.name()}.language_changed",
            before=old_language_config,
            after=self.current_language_config,
        )
        await self._reconnect_with_lock()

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
            f"ASR Engine {self.__class__.__name__}",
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
        names none. Usage and traces report this model too.
        """
        return self.current_language_config.model or self.default_model

    def vendor_metadata(self) -> Dict[str, Any]:
        """Return provider identifiers for the current ASR connection.

        The voice channel attaches this to user turn metadata so a conversation
        can be correlated with the provider's own trace, e.g. for support
        requests. The identifiers can change when the connection is re-opened,
        so callers should read them per turn rather than once per call.

        Returns:
            Opaque, non-secret provider identifiers, or an empty dict when the
            engine exposes none or the connection has not been established.
        """
        if self.request_id is None:
            return {}
        return {
            ASR_METADATA_PROVIDER_KEY: self.name(),
            ASR_METADATA_REQUEST_ID_KEY: self.request_id,
        }

    def _rejected_api_key_message(self, reason: str) -> str:
        """Return the error message for a key the provider rejected.

        The message names the environment variable the key was read from, so
        the user knows what to fix, and never the key itself.

        Args:
            reason: How the provider rejected the key, e.g. ``HTTP 401``.
        """
        env_var = speech_api_key_env_var(
            self.config.api_key, self.default_api_key_env_var
        )
        source = f"the API key in {env_var}" if env_var else "the API key"
        return (
            f"{self.name()} ASR authentication failed ({reason}): the provider "
            f"rejected {source}. Check that it is a valid {self.name()} key for "
            "the configured endpoint."
        )

    def _resolve_config(self, config: Optional[T], rasa_language: str) -> T:
        """Build the final config by merging caller values onto the defaults."""
        merged = self.get_default_config(rasa_language).merge(config)
        return cast(T, merged.apply_deprecated_fields(rasa_language))

    def _note_sent_audio(self, chunk: RasaAudioBytes) -> None:
        """Count source audio that was accepted by the ASR vendor."""
        self._note_sent_audio_seconds(chunk.full_seconds())

    def _note_sent_audio_seconds(self, seconds: float) -> None:
        """Count seconds of audio the vendor accepted."""
        record_asr_audio(self.name(), self.get_model() or "", seconds)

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
                f"asr.{self.name()}.language_not_in_map",
                rasa_language=rasa_language,
                available_languages=list(language_map.keys()),
            )
            return

        self.current_language_config = CurrentLanguageConfig(
            rasa_language_key=rasa_language,
            engine_language_key=entry.language,
            model=entry.model,
        )

    async def _reconnect_with_lock(self) -> None:
        """Close and reopen the connection under the engine lock.

        Audio senders take the same lock, so they either run before the close
        or after the new connect, never against a half-replaced connection.
        ``close_connection`` and ``connect`` must not take the lock themselves.
        """
        async with self.get_engine_lock():
            await self.close_connection()
            await self.connect()
