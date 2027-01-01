"""One streaming response produced by a TTS engine."""

import asyncio
import enum
from typing import TYPE_CHECKING, AsyncIterator, Awaitable, Callable, List, Optional

import structlog

from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.types import TTSWordTimestamps
from rasa.api.voice.v1.audio import RasaAudioBytes

if TYPE_CHECKING:
    from rasa.api.voice.tts.v1.base.engine import TTSEngine

structlogger = structlog.get_logger()


class _TTSResponseState(enum.Enum):
    OPEN = "open"
    FINISHING = "finishing"
    INTERRUPTING = "interrupting"
    FINISHED = "finished"
    INTERRUPTED = "interrupted"


_AUDIO_STREAM_END = object()


class TTSResponse:
    """Represent one streaming response produced by a TTS engine.

    The engine owns the provider reader for the lifetime of the response. Cancelling
    a consumer therefore does not cancel or abandon the provider stream.
    """

    def __init__(self, engine: "TTSEngine", response_id: str) -> None:
        self._engine = engine
        self._response_id = response_id
        self._state = _TTSResponseState.OPEN
        self._audio_queue: asyncio.Queue[object] = asyncio.Queue()
        self._word_timestamps_queue: asyncio.Queue[TTSWordTimestamps] = asyncio.Queue()
        self._finished = asyncio.Event()
        self._reader_task: Optional[asyncio.Task[None]] = None
        self._interrupt_task: Optional[asyncio.Task[None]] = None
        self._word_timestamps_callback: Optional[
            Callable[[TTSWordTimestamps], None]
        ] = None
        self._error: Optional[Exception] = None
        self._audio_consumer_active = False

    @property
    def response_id(self) -> str:
        """Return the response identifier."""
        return self._response_id

    async def write(self, text: str) -> None:
        """Queue a text fragment for synthesis."""
        if self._state is not _TTSResponseState.OPEN:
            if self._error is not None:
                raise self._error
            raise TTSError(f"{self._engine.name()} TTS response no longer accepts text")
        await self._engine.send_text_chunk(text)
        if self._engine._records_text_when_chunk_returns():
            self._engine._note_sent_text(text)

    async def finish(self) -> None:
        """Signal that all text has been written without waiting for playback."""
        if self._state is _TTSResponseState.OPEN:
            self._state = _TTSResponseState.FINISHING
            await self._engine.signal_text_done()

    def interrupt(self) -> Awaitable[None]:
        """Stop synthesis and return when stale provider output is reconciled.

        Interruption begins synchronously: audio delivery is disabled and an
        engine-owned cleanup task is created before this method returns. The cleanup
        consequently survives cancellation of the caller awaiting the result.

        The returned awaitable does not raise provider failures. The caller wanted
        the audio stopped, and it is: a failure while interrupting is logged and the
        engine reconnects. A response that had already failed keeps its error for
        ``wait_until_finished`` and its audio consumer.
        """
        # Nothing left to stop, but callers always get something to await.
        if self._finished.is_set():
            completed: asyncio.Future[None] = asyncio.get_running_loop().create_future()
            completed.set_result(None)
            return completed

        # Audio stops here, before the provider is told. The cleanup is a shielded
        # task so it finishes even if the caller stops waiting; repeat calls join it.
        if self._interrupt_task is None:
            self._state = _TTSResponseState.INTERRUPTING
            self._discard_queued_audio()
            self._interrupt_task = asyncio.create_task(self._run_interrupt())
        return asyncio.shield(self._interrupt_task)

    async def wait_until_finished(self) -> None:
        """Wait until the provider stream reaches a response boundary."""
        await self._finished.wait()
        if self._error is not None:
            raise self._error

    def __aiter__(self) -> AsyncIterator[RasaAudioBytes]:
        """Iterate over audio that is still eligible for delivery."""
        return self._iterate_audio()

    def drain_word_timestamps(self) -> List[TTSWordTimestamps]:
        """Return all timestamp batches received without blocking."""
        batches: List[TTSWordTimestamps] = []
        while True:
            try:
                batches.append(self._word_timestamps_queue.get_nowait())
            except asyncio.QueueEmpty:
                return batches

    def set_word_timestamps_callback(
        self, callback: Callable[[TTSWordTimestamps], None]
    ) -> None:
        """Observe timestamp batches as they arrive from the provider."""
        self._word_timestamps_callback = callback
        for timestamp_batch in self.drain_word_timestamps():
            self._notify_word_timestamps_callback(timestamp_batch)

    def _start_reader(self) -> None:
        self._reader_task = asyncio.create_task(self._engine._read_response_audio(self))

    async def _run_interrupt(self) -> None:
        """Cancel the provider's output, replacing the connection if that fails.

        Nothing is raised: no caller can do more than the reconnect done here, and
        a failed reconnect is retried, with backoff, by the next response.
        """
        # Ask the provider to stop (if still connected), then wait until the reader
        # reaches its end-of-reply message, so no stale audio is left on the socket.
        try:
            if self._engine.is_connected():
                await self._engine.signal_interrupt()
            await asyncio.wait_for(
                asyncio.shield(self._finished.wait()),
                timeout=float(self._engine.config.timeout),
            )
            return
        except asyncio.CancelledError:
            raise
        except Exception as error:
            structlogger.warning(
                f"tts.{self._engine.name()}.interrupt_failed",
                response_id=self._response_id,
                error_type=type(error).__name__,
                error=str(error),
            )

        # Only after a failure: a new connection drops any stale audio. If even that
        # fails, the next response's ``ensure_connected`` retries with backoff.
        try:
            await self._engine._recover_interrupted_response(self)
        except Exception as error:
            structlogger.warning(
                f"tts.{self._engine.name()}.interrupt_recovery_failed",
                response_id=self._response_id,
                error_type=type(error).__name__,
                error=str(error),
            )

    async def _iterate_audio(self) -> AsyncIterator[RasaAudioBytes]:
        if self._audio_consumer_active:
            raise TTSError(
                f"{self._engine.name()} TTS response already has an audio consumer"
            )
        self._audio_consumer_active = True
        try:
            while True:
                item = await self._audio_queue.get()
                if item is _AUDIO_STREAM_END:
                    return
                if isinstance(item, Exception):
                    raise item
                if not isinstance(item, RasaAudioBytes):
                    raise TTSError(
                        f"{self._engine.name()} TTS returned an invalid audio item"
                    )
                yield item
        finally:
            self._audio_consumer_active = False

    def _accept_audio(self, audio: RasaAudioBytes) -> None:
        if self._state is not _TTSResponseState.INTERRUPTING:
            self._audio_queue.put_nowait(audio)

    def _accept_word_timestamps(self, timestamp_batch: TTSWordTimestamps) -> None:
        # A callback also receives timings that arrive while interrupting, so the
        # caller can align the heard prefix of the interrupted audio.
        if self._word_timestamps_callback is not None:
            self._notify_word_timestamps_callback(timestamp_batch)
        elif self._state is not _TTSResponseState.INTERRUPTING:
            self._word_timestamps_queue.put_nowait(timestamp_batch)

    def _notify_word_timestamps_callback(
        self, timestamp_batch: TTSWordTimestamps
    ) -> None:
        if self._word_timestamps_callback is None:
            return
        try:
            self._word_timestamps_callback(timestamp_batch)
        except Exception as error:
            structlogger.warning(
                "tts.response.word_timestamps_callback_failed",
                response_id=self._response_id,
                error_type=type(error).__name__,
            )

    def _complete(self, error: Optional[Exception] = None) -> None:
        if self._finished.is_set():
            return
        self._error = error
        if error is not None:
            self._audio_queue.put_nowait(error)
        self._audio_queue.put_nowait(_AUDIO_STREAM_END)
        self._state = (
            _TTSResponseState.INTERRUPTED
            if self._state is _TTSResponseState.INTERRUPTING
            else _TTSResponseState.FINISHED
        )
        self._finished.set()
        self._engine._response_finished(self)

    def _discard_queued_audio(self) -> None:
        while not self._audio_queue.empty():
            self._audio_queue.get_nowait()
        while not self._word_timestamps_queue.empty():
            self._word_timestamps_queue.get_nowait()
