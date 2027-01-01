"""Azure TTS engine."""

import asyncio
import contextvars
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus
from typing import Any, AsyncIterator, ClassVar, List, Mapping, Optional, Union

import aiohttp
import azure.cognitiveservices.speech as speechsdk
import structlog
from aiohttp import ClientConnectorError, ClientTimeout

from rasa.api.voice._speech_api_key import REJECTED_API_KEY_STATUSES
from rasa.api.voice._websocket_client import (
    create_ssl_client_session,
)
from rasa.api.voice.tts.v1.azure.config import AzureTTSConfig
from rasa.api.voice.tts.v1.azure.constants import (
    DEFAULT_LANGUAGE,
    DEFAULT_REGION,
    DEFAULT_VOICE,
    REST_ENDPOINT_TEMPLATE,
    TICKS_PER_SECOND,
    WS_ENDPOINT_TEMPLATE,
)
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.api.voice.tts.v1.config import (
    StreamingConfig,
    TTSLanguageMapEntry,
)
from rasa.api.voice.tts.v1.exceptions import TTSConfigError, TTSError
from rasa.api.voice.tts.v1.types import (
    TTSStreamEvent,
    TTSWordTimestamp,
    TTSWordTimestamps,
)
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    CurrentLanguageConfig,
    RasaAudioBytes,
)
from rasa.shared.constants import AZURE_SPEECH_API_KEY_ENV_VAR
from rasa.tracing import voice as voice_tracing

structlogger = structlog.get_logger()

# Names of the Speech SDK's ``CancellationErrorCode`` members for a key the
# service rejected.
_REJECTED_KEY_ERROR_CODES = frozenset({"AuthenticationFailure", "Forbidden"})


@dataclass(frozen=True)
class _SynthesisCanceled:
    """The Speech SDK stopped synthesizing because of an error.

    Attributes:
        error_code: Name of the SDK's ``CancellationErrorCode``.
        error_details: The SDK's description of the error.
    """

    error_code: str
    error_details: str


def _synthesis_error(result: Any) -> Optional[_SynthesisCanceled]:
    """Return the error that canceled an SDK synthesis, if one did.

    A synthesis canceled by an interrupt (``CancelledByUser``) is not an error.

    Args:
        result: The ``SpeechSynthesisResult`` the SDK returned.
    """
    if result is None or result.reason != speechsdk.ResultReason.Canceled:
        return None
    details = result.cancellation_details
    if details.reason != speechsdk.CancellationReason.Error:
        return None
    return _SynthesisCanceled(details.error_code.name, details.error_details or "")


def word_boundary_to_timestamps(
    event: speechsdk.SpeechSynthesisWordBoundaryEventArgs,
) -> Optional[TTSWordTimestamps]:
    """Convert one Azure boundary event into a timestamp batch.

    Sentence boundaries repeat the spoken sentence, so they are skipped.
    Word and punctuation boundaries are passed through as their own tokens.
    """
    if event.boundary_type == speechsdk.SpeechSynthesisBoundaryType.Sentence:
        return None
    if not isinstance(event.text, str) or not event.text:
        return None
    if not isinstance(event.audio_offset, int):
        return None

    duration_seconds = _duration_seconds(event.duration)
    if duration_seconds is None:
        return None

    start_seconds = event.audio_offset / TICKS_PER_SECOND
    return TTSWordTimestamps(
        timestamps=[
            TTSWordTimestamp(
                word=event.text,
                start_seconds=start_seconds,
                end_seconds=start_seconds + duration_seconds,
            )
        ]
    )


def _duration_seconds(duration: Union[timedelta, int]) -> Optional[float]:
    if isinstance(duration, timedelta):
        return duration.total_seconds()
    if isinstance(duration, int) and not isinstance(duration, bool):
        return duration / TICKS_PER_SECOND
    return None


class _AudioOutputCallback(speechsdk.audio.PushAudioOutputStreamCallback):
    """Bridge Azure Speech SDK audio output to an asyncio queue.

    Azure Speech SDK uses a separate thread to handle audio streaming. So
    in order to push audio bytes back to the async loop in which Azure TTS
    is running we need to encapsulate that loop and queue into one object
    for easier handling and maintenance.
    """

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        queue: asyncio.Queue,
        audio_format: AudioFormat,
    ) -> None:
        super().__init__()
        self._loop = loop
        self.queue = queue  # mutable: swapped per response
        self.audio_format = audio_format

    def write(self, audio_buffer: memoryview) -> int:
        """Write audio buffer to the audio queue.

        Because audio queue is an asyncio.Queue,
        it must be used in the same async loop it was created in.

        We use `call_soon_threadsafe` from the async loop
        (in which async queue was created in) to call
        `put_nowait` method from async queue to put data into the queue.
        """
        audio_bytes = RasaAudioBytes(bytes(audio_buffer), self.audio_format)
        self._loop.call_soon_threadsafe(self.queue.put_nowait, audio_bytes)
        return len(audio_buffer)

    def close(self) -> None:
        # Needed to implement from `PushAudioOutputStreamCallback`.
        pass


class AzureTTS(TTSEngine[AzureTTSConfig]):
    session: Optional[aiohttp.ClientSession] = None
    default_api_key_env_var = AZURE_SPEECH_API_KEY_ENV_VAR
    config_class = AzureTTSConfig
    reconnect_on_language_change = True
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "raw-16khz-16bit-mono-pcm",
        L16_24KHZ: "raw-24khz-16bit-mono-pcm",
        L16_48KHZ: "raw-48khz-16bit-mono-pcm",
        MULAW_8KHZ: "raw-8khz-8bit-mono-mulaw",
    }
    streaming_input: bool = True

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "azure"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[AzureTTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ):
        super().__init__(rasa_language, format, config, additional_languages)
        timeout = ClientTimeout(total=self.config.timeout)
        if self.__class__.session is None or self.__class__.session.closed:
            self.__class__.session = create_ssl_client_session(timeout)

        self._use_streaming: bool = False
        self._text_buffer: List[str] = []
        self._audio_queue: asyncio.Queue = asyncio.Queue()

        # SDK objects (initialized in connect())

        self._speech_config: Optional[speechsdk.SpeechConfig] = None
        self._synthesizer: Optional[speechsdk.SpeechSynthesizer] = None
        self._callback: Optional[_AudioOutputCallback] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        # Per-response streaming state
        self._tts_request: Optional[speechsdk.SpeechSynthesisRequest] = None
        self._tts_future: Optional[Any] = None
        self._stop_future: Optional[Any] = None

    # ── Lifecycle ────────────────────────────────────────────────────

    @staticmethod
    def get_default_config(rasa_language: str) -> AzureTTSConfig:
        return AzureTTSConfig(
            language_map={
                rasa_language: TTSLanguageMapEntry(
                    language=DEFAULT_LANGUAGE,
                    voice=DEFAULT_VOICE,
                ),
            },
            speech_region=DEFAULT_REGION,
            endpoint=None,
            ws_endpoint=None,
        )

    async def prepare_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> None:
        """Set per-response mode based on SSML content and SDK availability."""
        config = streaming_config or StreamingConfig()
        self._audio_queue = asyncio.Queue()
        if self._callback is not None:
            self._callback.queue = self._audio_queue
        sdk_available = self._synthesizer is not None
        self._use_streaming = not config.response_text_contains_ssml and sdk_available
        self._text_buffer.clear()
        self._tts_request = None
        self._tts_future = None
        self._stop_future = None

        if self._use_streaming:
            self._tts_request = speechsdk.SpeechSynthesisRequest(
                input_type=speechsdk.SpeechSynthesisRequestInputType.TextStream
            )
            self._tts_future = (
                self._synthesizer.speak_async(self._tts_request)
                if self._synthesizer
                else None
            )

        structlogger.debug(
            f"tts.{self.name()}.prepare_response",
            use_streaming=self._use_streaming,
            response_text_contains_ssml=config.response_text_contains_ssml,
            sdk_available=sdk_available,
        )

    @voice_tracing.traced_tts_connect
    async def connect(self, config: Optional[AzureTTSConfig] = None) -> None:
        """Initialize the Azure Speech SDK synthesizer."""
        self._loop = asyncio.get_running_loop()
        cfg = self.config

        endpoint = cfg.ws_endpoint or WS_ENDPOINT_TEMPLATE.format(
            region=cfg.speech_region
        )

        if not self.current_language_config.voice:
            structlogger.warning(
                f"tts.{self.name()}.connect_skipped_missing_voice",
                language=self.current_language_config.rasa_language_key,
                hint="Add 'voice' to the language_map entry in your TTS config.",
            )
            return

        try:
            self._speech_config = speechsdk.SpeechConfig(
                subscription=self.get_api_key(),
                endpoint=endpoint,
            )
            self._speech_config.speech_synthesis_voice_name = (
                self.current_language_config.voice
            )
            self._speech_config.set_speech_synthesis_output_format(
                self._get_azure_audio_format()
            )

            self._callback = _AudioOutputCallback(
                self._loop, self._audio_queue, self.audio_format
            )
            push_stream = speechsdk.audio.PushAudioOutputStream(self._callback)
            audio_config = speechsdk.audio.AudioOutputConfig(stream=push_stream)
            self._synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self._speech_config, audio_config=audio_config
            )
            self._synthesizer.synthesis_word_boundary.connect(self._on_word_boundary)
            structlogger.info(
                f"tts.{self.name()}.connected",
                endpoint=endpoint,
                voice=self.current_language_config.voice,
            )
        except Exception as e:
            structlogger.warning(f"tts.{self.name()}.connect_failed", error=str(e))
            self._synthesizer = None

    @voice_tracing.traced_tts_disconnect
    async def close_connection(self) -> None:
        """Release SDK resources."""
        self._synthesizer = None
        self._speech_config = None
        self._callback = None

    # ── Streaming pipeline (SDK TextStream) ───────────────────────────

    async def send_text_chunk(self, text: str) -> None:
        """Send text to TTS engine.

        In streaming mode: writes text directly to the SDK TextStream.
        The SDK buffers internally and maintains natural prosody.
        In non-streaming mode: buffers text for later REST synthesis.
        """
        async with self.get_engine_lock():
            if self._use_streaming and self._tts_request:
                structlogger.debug(f"tts.{self.name()}.streaming_text_sent", text=text)
                self._tts_request.input_stream.write(text)
            else:
                self._text_buffer.append(text)

    async def signal_text_done(self) -> None:
        """Signal that no more text chunks will be sent."""
        async with self.get_engine_lock():
            if self._use_streaming:
                structlogger.debug(f"tts.{self.name()}.streaming_text_done")
                self._signal_streaming_done()
            else:
                await self._synthesize_buffered_text()

    async def signal_interrupt(self) -> None:
        """Stop in-flight SDK synthesis and close the current audio stream."""
        structlogger.debug(f"tts.{self.name()}.interrupt")
        async with self.get_engine_lock():
            await self._wait_until_stopped()

    async def stream_audio(self) -> AsyncIterator[RasaAudioBytes]:
        """Yield audio chunks until a None sentinel signals completion."""
        async for event in self.stream_audio_events():
            if isinstance(event, RasaAudioBytes):
                yield event

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Yield audio and word timestamps until a None sentinel.

        Raises:
            TTSError: If the Speech SDK stopped synthesizing because of an
                error, e.g. the service rejected the API key.
        """
        while True:
            event = await self._audio_queue.get()
            if event is None:
                return
            if isinstance(event, _SynthesisCanceled):
                raise TTSError(self._canceled_message(event))
            yield event

    # ── Non-streaming template responses (send_text_message path) ────

    async def synthesize(
        self, text: str, config: Optional[AzureTTSConfig] = None
    ) -> AsyncIterator[RasaAudioBytes]:
        """Generate speech from text via REST API."""
        async for chunk in self._synthesize_rest(text, config):
            yield chunk

    # ── REST synthesis ────────────────────────────────────────────────

    def get_request_headers(self) -> dict[str, str]:
        return {
            "Ocp-Apim-Subscription-Key": self.get_api_key(),
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": self.get_audio_encoding(),
        }

    @staticmethod
    def get_tts_endpoint(config: AzureTTSConfig) -> str:
        if config.endpoint is not None:
            return config.endpoint
        else:
            return REST_ENDPOINT_TEMPLATE.format(region=config.speech_region)

    @staticmethod
    def create_request_body(text: str, lang_model: CurrentLanguageConfig) -> str:
        return f"""
        <speak
            version='1.0'
            xml:lang='{lang_model.engine_language_key}'
            xmlns:mstts='http://www.w3.org/2001/mstts'
            xmlns='http://www.w3.org/2001/10/synthesis'
        >
            <voice xml:lang='{lang_model.engine_language_key}'
            name='{lang_model.voice}'>
                {text}
            </voice>
        </speak>"""

    def _rest_error_message(
        self, status: int, reason: Optional[str], response_text: str
    ) -> str:
        """Return the error message for a failed REST synthesis request.

        Azure answers an unknown voice with an empty 400, so when it gives no
        details the message names the voice and language that were sent.

        Args:
            status: The HTTP status of the response.
            reason: The HTTP reason phrase, e.g. ``Bad Request``.
            response_text: The response body; empty when Azure says nothing.
        """
        if response_text:
            return f"{self.name()} TTS error {status}: {response_text}"
        message = f"{self.name()} TTS error {status} ({reason}): Azure gave no details."
        if status == HTTPStatus.BAD_REQUEST:
            language_config = self.current_language_config
            message += (
                f" Check that the voice '{language_config.voice}' exists for the "
                f"language '{language_config.engine_language_key}'."
            )
        return message

    @staticmethod
    def _rejected_key_hint(region: str, custom_endpoint: Optional[str]) -> str:
        """Return what to check when Azure rejects the key.

        Azure also answers 401 for a valid key from another region, so the hint
        names the region the request went to, or the endpoint when one is set.

        Args:
            region: The configured ``speech_region``.
            custom_endpoint: The endpoint set for this path, if any: ``ws_endpoint``
                for the SDK, ``endpoint`` for REST.
        """
        if custom_endpoint:
            return (
                f"Check that it is a valid azure key for the endpoint "
                f"'{custom_endpoint}'."
            )
        hint = (
            f"Check that it is a key for an Azure Speech resource in region "
            f"'{region}'."
        )
        if region == DEFAULT_REGION:
            hint += (
                f" '{DEFAULT_REGION}' is the default; set 'speech_region' if your "
                "resource is in another region."
            )
        return hint

    def _canceled_message(self, canceled: _SynthesisCanceled) -> str:
        if canceled.error_code in _REJECTED_KEY_ERROR_CODES:
            return self._rejected_api_key_message(
                canceled.error_code,
                self._rejected_key_hint(
                    self.config.speech_region, self.config.ws_endpoint
                ),
            )
        return (
            f"{self.name()} TTS synthesis failed ({canceled.error_code}): "
            f"{canceled.error_details}"
        )

    def _records_text_when_chunk_returns(self) -> bool:
        """Streaming writes reach the SDK immediately. The buffer does not."""
        return bool(self._use_streaming and self._tts_request)

    def _signal_streaming_done(self) -> None:
        """Close the SDK input stream and await synthesis completion.

        Runs future.get() in a thread pool so the event loop isn't blocked.
        Pushes a None sentinel to the audio queue when synthesis finishes.
        """
        self._tts_request.input_stream.close() if self._tts_request else None
        future = self._tts_future
        loop = self._loop
        audio_queue = self._audio_queue
        if not future:
            return

        def _wait_and_signal() -> None:
            try:
                canceled = _synthesis_error(future.get())
                if canceled is not None and loop:
                    structlogger.error(
                        f"tts.{self.name()}.streaming_synthesis_canceled",
                        error_code=canceled.error_code,
                        error_details=canceled.error_details,
                    )
                    loop.call_soon_threadsafe(audio_queue.put_nowait, canceled)
            except Exception as e:
                structlogger.error(
                    f"tts.{self.name()}.streaming_synthesis_failed",
                    error=str(e),
                )
            finally:
                loop.call_soon_threadsafe(
                    audio_queue.put_nowait, None
                ) if loop else None

        if loop:
            context = contextvars.copy_context()
            loop.run_in_executor(None, context.run, _wait_and_signal)

    async def _synthesize_buffered_text(self) -> None:
        """Synthesize all buffered text via REST and push to audio queue."""
        full_text = "".join(self._text_buffer)
        structlogger.debug(
            f"tts.{self.name()}.buffered_text_synthesizing", text=full_text
        )
        self._text_buffer.clear()
        if not full_text:
            await self._audio_queue.put(None)
            return
        try:
            # The response reader counts this audio. Text is counted on the
            # REST call because send_text_chunk only buffered it.
            async for chunk in self._synthesize_rest(
                full_text, record_text=True, record_audio=False
            ):
                await self._audio_queue.put(chunk)
        except Exception as e:
            structlogger.error(
                f"tts.{self.name()}.buffered_synthesis_failed", error=str(e)
            )
        finally:
            await self._audio_queue.put(None)

    def _on_word_boundary(
        self, event: speechsdk.SpeechSynthesisWordBoundaryEventArgs
    ) -> None:
        """Queue a word timestamp from the SDK thread."""
        timestamps = word_boundary_to_timestamps(event)
        loop = self._loop
        if timestamps is None or loop is None:
            return
        queue = (
            self._callback.queue if self._callback is not None else self._audio_queue
        )
        loop.call_soon_threadsafe(queue.put_nowait, timestamps)

    async def _synthesize_rest(
        self,
        text: str,
        config: Optional[AzureTTSConfig] = None,
        *,
        record_text: bool = True,
        record_audio: bool = True,
    ) -> AsyncIterator[RasaAudioBytes]:
        """Generate speech via REST API with SSML wrapping."""
        config = self.config.merge(config)
        if not self.current_language_config.voice:
            raise TTSError(
                f"{self.name()} TTS has no voice for language "
                f"'{self.current_language_config.rasa_language_key}'; add 'voice' "
                "to its language_map entry"
            )
        azure_speech_url = self.get_tts_endpoint(config)
        headers = self.get_request_headers()
        body = self.create_request_body(text, self.current_language_config)
        if self.session is None:
            raise TTSError(f"{self.name()} TTS client session is not initialized")
        try:
            async with self.session.post(
                azure_speech_url, headers=headers, data=body, chunked=True
            ) as response:
                if 200 <= response.status < 300:
                    if record_text:
                        self._note_sent_text(text)
                    async for data in response.content.iter_chunked(1024):
                        audio = self.engine_bytes_to_rasa_audio_bytes(data)
                        if record_audio:
                            self._note_returned_audio(audio)
                        yield audio
                    return
                elif response.status in REJECTED_API_KEY_STATUSES:
                    raise TTSError(
                        self._rejected_api_key_message(
                            f"HTTP {response.status}",
                            self._rejected_key_hint(
                                config.speech_region, config.endpoint
                            ),
                        )
                    )
                else:
                    response_text = await response.text()
                    raise TTSError(
                        self._rest_error_message(
                            response.status, response.reason, response_text
                        )
                    )
        except (ClientConnectorError, TimeoutError) as error:
            raise TTSError(f"{self.name()} TTS request failed: {error}") from error

    def _request_stop_speaking(self) -> Optional[Any]:
        if self._synthesizer and self._stop_future is None:
            structlogger.debug(f"tts.{self.name()}.stop_speaking")
            self._stop_future = self._synthesizer.stop_speaking_async()
        return self._stop_future

    async def _wait_until_stopped(self) -> None:
        stop_future = self._request_stop_speaking()
        if stop_future is not None:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, stop_future.get)
        await self._audio_queue.put(None)

    def _get_azure_audio_format(self) -> "speechsdk.SpeechSynthesisOutputFormat":
        from azure.cognitiveservices.speech import SpeechSynthesisOutputFormat

        if self.audio_format == MULAW_8KHZ:
            return SpeechSynthesisOutputFormat.Raw8Khz8BitMonoMULaw
        elif self.audio_format == L16_16KHZ:
            return SpeechSynthesisOutputFormat.Raw16Khz16BitMonoPcm
        elif self.audio_format == L16_24KHZ:
            return SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm
        elif self.audio_format == L16_48KHZ:
            return SpeechSynthesisOutputFormat.Raw48Khz16BitMonoPcm

        raise TTSConfigError(
            f"{self.name()} TTS does not support the audio format {self.audio_format}"
        )
