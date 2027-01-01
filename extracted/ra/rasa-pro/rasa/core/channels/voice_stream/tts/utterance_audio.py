"""TTS audio for one utterance, kept from taking the call down when TTS fails."""

from typing import AsyncIterable, AsyncIterator, Optional

import structlog

from rasa.api.voice.tts.v1.exceptions import TTS_PROVIDER_FAILURES
from rasa.api.voice.v1.audio import AudioFormat, RasaAudioBytes
from rasa.core.channels.voice_stream.util import chunk_audio, generate_silence
from rasa.tracing import voice as voice_tracing

logger = structlog.get_logger(__name__)


class UtteranceAudio:
    """The audio of one utterance, as produced by the TTS engine.

    If the provider fails partway, the stream ends instead of raising, so the
    call goes on: the caller hears the audio produced so far, or silence if
    there was none. The request and any failure are recorded on the
    utterance's synthesis span.

    Wraps either source of TTS audio: ``TTSEngine.synthesize_utterance`` for a
    whole message, or a ``TTSResponse`` for a streamed one. Both make the
    engine reconnect before its next response after a failure.
    """

    def __init__(
        self,
        audio_stream: AsyncIterable[RasaAudioBytes],
        audio_format: AudioFormat,
        utterance_id: Optional[str],
    ) -> None:
        self._audio_stream = audio_stream
        self._audio_format = audio_format
        self._utterance_id = utterance_id
        # Set when the provider failed. The audio is then partial or silence,
        # so callers must not cache it.
        self.failed = False

    async def stream(self) -> AsyncIterator[RasaAudioBytes]:
        """Yield the utterance's audio, or silence if the provider failed first."""
        voice_tracing.get_current_synthesize_speech_recorder().record_request()
        produced_audio = False
        try:
            async for chunk in self._audio_stream:
                produced_audio = True
                yield chunk
        except TTS_PROVIDER_FAILURES as error:
            self.failed = True
            self._record_failure(error, produced_audio)
            if not produced_audio:
                # TODO: add message that works without tts, e.g. loading from disc
                async for chunk in chunk_audio(generate_silence(self._audio_format)):
                    yield chunk

    def _record_failure(self, error: Exception, produced_audio: bool) -> None:
        """Log the failure and record it on the synthesis span."""
        logger.error(
            "voice_channel.tts_synthesis_error",
            error_type=type(error).__name__,
            error=str(error),
            caller_heard="partial_audio" if produced_audio else "silence",
            utterance_id=self._utterance_id,
        )
        voice_tracing.get_current_synthesize_speech_recorder().record_error(error)
