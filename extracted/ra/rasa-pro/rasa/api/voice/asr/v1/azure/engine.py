"""Azure ASR engine implementation."""

import asyncio
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, AsyncIterator, ClassVar, List, Mapping, Optional

from rasa.api.voice.asr.v1.azure.config import AzureASRConfig
from rasa.api.voice.asr.v1.azure.constants import DEFAULT_LANGUAGE
from rasa.api.voice.asr.v1.base import ASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.asr.v1.exceptions import ASRConfigError, ASRError
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import AZURE_SPEECH_API_KEY_ENV_VAR
from rasa.tracing import voice as voice_tracing

if TYPE_CHECKING:
    from azure.cognitiveservices.speech import (
        SpeechRecognitionCanceledEventArgs,
        SpeechRecognitionEventArgs,
    )

# Names of the Speech SDK's ``CancellationErrorCode`` members for a key the
# service rejected.
_REJECTED_KEY_ERROR_CODES = frozenset({"AuthenticationFailure", "Forbidden"})


@dataclass(frozen=True)
class _RecognitionCanceled:
    """The Speech SDK stopped recognizing because of an error.

    Attributes:
        error_code: Name of the SDK's ``CancellationErrorCode``.
        error_details: The SDK's description of the error.
    """

    error_code: str
    error_details: str


class AzureASR(ASREngine[AzureASRConfig]):
    """Azure Cognitive Services STT engine.

    Wraps the Azure Speech SDK's push-stream / continuous-recognition API and
    exposes it through the common :class:`~asr_engine.ASREngine` interface.
    """

    default_api_key_env_var = AZURE_SPEECH_API_KEY_ENV_VAR
    config_class = AzureASRConfig
    required_packages = ("azure.cognitiveservices.speech",)
    # Names of the Speech SDK's ``AudioStreamWaveFormat`` members.
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: "MULAW",
        L16_16KHZ: "PCM",
        L16_24KHZ: "PCM",
        L16_48KHZ: "PCM",
    }

    @classmethod
    def name(cls) -> str:
        return "azure"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[AzureASRConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ):
        super().__init__(rasa_language, format, config, additional_languages)

        import azure.cognitiveservices.speech as speechsdk

        self.speech_recognizer: Optional[speechsdk.SpeechRecognizer] = None
        self.stream: Optional[speechsdk.audio.PushAudioInputStream] = None
        self.is_recognizing = False
        self.queue: asyncio.Queue[speechsdk.SpeechRecognitionEventArgs] = (
            asyncio.Queue()
        )
        self.main_loop = asyncio.get_running_loop()

    @staticmethod
    def get_default_config(rasa_language: str) -> AzureASRConfig:
        """Return the default config for *rasa_language*."""
        return AzureASRConfig(
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language=DEFAULT_LANGUAGE,
                ),
            }
        )

    @voice_tracing.traced_asr_connect
    async def connect(self) -> None:
        """Connect to Azure ASR service and set up callbacks."""
        import azure.cognitiveservices.speech as speechsdk

        if not (
            self.config.speech_region or self.config.speech_host or self.config.endpoint
        ):
            raise ASRConfigError(
                f"Azure ASR config requires at least one of speech_region "
                f"({self.config.speech_region}), "
                f"speech_host ({self.config.speech_host}), "
                f"or endpoint ({self.config.endpoint}) to be set."
            )

        wave_format = getattr(
            speechsdk.audio.AudioStreamWaveFormat, self.get_audio_encoding()
        )
        speech_config = speechsdk.SpeechConfig(
            subscription=self.get_api_key(),
            region=self.config.speech_region,
            endpoint=self.config.endpoint,
            host=self.config.speech_host,
        )
        audio_format = speechsdk.audio.AudioStreamFormat(
            samples_per_second=self.audio_format.sample_rate,
            bits_per_sample=self.audio_format.bit_depth,
            channels=self.audio_format.channels,
            wave_stream_format=wave_format,
        )
        self.stream = speechsdk.audio.PushAudioInputStream(stream_format=audio_format)
        audio_config = speechsdk.audio.AudioConfig(stream=self.stream)
        self.speech_recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            language=self.current_language_config.engine_language_key,
            audio_config=audio_config,
        )
        self.speech_recognizer.recognized.connect(self.fill_queue)
        self.speech_recognizer.recognizing.connect(self.signal_user_is_speaking)
        self.speech_recognizer.canceled.connect(self.signal_canceled)
        self.speech_recognizer.start_continuous_recognition_async()
        self.is_recognizing = True

    @voice_tracing.traced_asr_disconnect
    async def close_connection(self) -> None:
        """Stop continuous recognition and release SDK resources."""
        if self.speech_recognizer is None:
            raise ASRError(f"{self.name()} ASR is not connected")
        self.speech_recognizer.stop_continuous_recognition_async()

    def is_connected(self) -> bool:
        """Return whether a speech recognizer has been set up."""
        return self.speech_recognizer is not None

    async def send_audio_chunks(self, chunk: RasaAudioBytes) -> None:
        """Send audio chunks to the ASR system via the push stream."""
        if self.speech_recognizer is None or self.stream is None:
            raise ASRError(f"{self.name()} ASR is not connected")
        engine_bytes = self.rasa_audio_bytes_to_engine_bytes(chunk)
        self.stream.write(engine_bytes)
        self._note_sent_audio(chunk)

    async def stream_asr_events(self) -> AsyncIterator[ASREvent]:
        """Stream the events returned by the ASR system as it is fed audio bytes.

        Raises:
            ASRError: If the Speech SDK stopped recognizing because of an
                error, e.g. the service rejected the API key.
        """
        if self.speech_recognizer is None:
            raise ASRError(f"{self.name()} ASR is not connected")
        while self.is_recognizing or not self.queue.empty():
            try:
                message = await asyncio.wait_for(self.queue.get(), timeout=2)
                if isinstance(message, _RecognitionCanceled):
                    self.is_recognizing = False
                    raise ASRError(self._canceled_message(message))
                asr_event = self.engine_event_to_asr_event(message)
                if asr_event:
                    yield asr_event
            except asyncio.TimeoutError:
                pass

    def fill_queue(self, event: Any) -> None:
        """Put an event onto the queue from any thread.

        The Azure Speech SDK fires callbacks on separate threads.  To wake up
        the coroutine blocked on ``queue.get``, the put must be scheduled on
        the event loop that owns the queue.
        """
        self.main_loop.call_soon_threadsafe(self.queue.put_nowait, event)

    def signal_user_is_speaking(self, event: "SpeechRecognitionEventArgs") -> None:
        """Translate an Azure recognizing event into a ``UserIsSpeaking`` event."""
        self.fill_queue(UserIsSpeaking(event.result.text))

    def signal_canceled(self, event: "SpeechRecognitionCanceledEventArgs") -> None:
        """Hand a recognition the SDK canceled with an error to the event stream.

        A cancellation at the end of the stream is not an error and is ignored.
        """
        import azure.cognitiveservices.speech as speechsdk

        if event.reason != speechsdk.CancellationReason.Error:
            return
        self.fill_queue(
            _RecognitionCanceled(event.error_code.name, event.error_details or "")
        )

    def engine_event_to_asr_event(self, e: Any) -> Optional[ASREvent]:
        """Translate an engine event to a common ASREvent."""
        import azure.cognitiveservices.speech as speechsdk

        if isinstance(e, speechsdk.SpeechRecognitionEventArgs) and isinstance(
            e.result, speechsdk.SpeechRecognitionResult
        ):
            return NewTranscript(e.result.text)
        if isinstance(e, ASREvent):
            return e

        return None

    def _canceled_message(self, canceled: _RecognitionCanceled) -> str:
        if canceled.error_code in _REJECTED_KEY_ERROR_CODES:
            return self._rejected_api_key_message(canceled.error_code)
        return (
            f"{self.name()} ASR recognition failed ({canceled.error_code}): "
            f"{canceled.error_details}"
        )
