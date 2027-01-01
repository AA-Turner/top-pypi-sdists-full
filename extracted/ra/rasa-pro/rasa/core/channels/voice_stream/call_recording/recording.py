from __future__ import annotations

import asyncio
import bisect
import contextvars
import struct
import tempfile
import time
import uuid
from array import array
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import IO, Any, Dict, Iterator, List, Literal, Optional, Set, Tuple

import numpy as np
import structlog

from rasa.core.brokers.broker import EventBroker
from rasa.core.channels.voice_ready.utils import CallParameters
from rasa.core.channels.voice_stream.audio_bytes import (
    AudioEncoding,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.core.channels.voice_stream.call_recording.recording_encoder import (
    RECORDING_FILE_EXTENSION,
    RecordingEncoder,
)
from rasa.core.channels.voice_stream.call_recording.storages import (
    create_recording_storage,
)
from rasa.core.channels.voice_stream.call_recording.storages.base import (
    RecordingReference,
)
from rasa.core.config.available_endpoints import RecordingConfig
from rasa.events.v1.broker_event_mapper import recording_broker_event_dict
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION

logger = structlog.get_logger(__name__)

RECORDING_STARTED_EVENT = "call_recording_started"
RECORDING_AVAILABLE_EVENT = "call_recording_available"
RECORDING_FAILED_EVENT = "call_recording_failed"
RECORDING_SKIPPED_EVENT = "call_recording_skipped"

PCM16_DTYPE = "<i2"
_CHANNEL_COLUMNS: Dict[str, int] = {"user": 0, "bot": 1}
_CHANNEL_FROM_COLUMN: Dict[int, Literal["user", "bot"]] = {0: "user", 1: "bot"}
_CHUNK_HEADER = struct.Struct("<BdI")
# Finalize tasks still storing or publishing; see ``CallRecordingSession.finalize``.
_FINALIZE_TASKS: Set[asyncio.Task[None]] = set()

# Recordings are mixed and uploaded on a pool of their own, one at a time. The
# default pool also serves live-call work (barge-in detection, background audio,
# TTS), which must not wait behind recordings. One worker also keeps memory at
# one mix (about 19 MB of WAV for a 5-minute call) however many calls end at
# once. A recording that waits its turn only arrives later.
_RECORDING_WORKER_COUNT = 1
_RECORDING_EXECUTOR = ThreadPoolExecutor(
    max_workers=_RECORDING_WORKER_COUNT, thread_name_prefix="call-recording"
)


@dataclass
class _RecordedChunk:
    channel: Literal["user", "bot"]
    offset_seconds: float
    audio: RasaAudioBytes


class _PlacementTable:
    """Where each kept spool payload belongs on the stereo timeline.

    Stores one typed array per field instead of one object per chunk. A long
    call has tens of thousands of chunks, and that many Python objects alive
    during the mix trigger garbage collections, which pause every thread on the
    worker, live calls included. Typed arrays store values as plain machine
    integers rather than Python objects, so the table is six tracked objects
    however long the call is, and it takes a fraction of the memory.
    """

    def __init__(self) -> None:
        self.starts = array("q")
        self.n_samples = array("q")
        self.columns = array("B")
        self.payload_offsets = array("q")
        self.payload_nbytes = array("q")
        self.total_samples = 0

    def __len__(self) -> int:
        return len(self.starts)

    def __iter__(self) -> Iterator[Tuple[int, int, int, int, int]]:
        """Yield start, sample count, column, payload offset, and payload size."""
        return zip(
            self.starts,
            self.n_samples,
            self.columns,
            self.payload_offsets,
            self.payload_nbytes,
        )

    def add(
        self,
        start: int,
        n_samples: int,
        column: int,
        payload_offset: int,
        payload_nbytes: int,
    ) -> None:
        self.starts.append(start)
        self.n_samples.append(n_samples)
        self.columns.append(column)
        self.payload_offsets.append(payload_offset)
        self.payload_nbytes.append(payload_nbytes)
        self.total_samples = max(self.total_samples, start + n_samples)


@dataclass
class _FinalizeOutcome:
    """Result of storing a recording, published afterwards on the event loop.

    Exactly one of ``reference``, ``error``, or ``skipped`` describes the outcome.
    """

    reference: Optional[RecordingReference] = None
    error: Optional[str] = None
    skipped: bool = False


class CallRecordingSession:
    """Collect, store, and publish one voice call recording.

    The start and the terminal outcomes are published straight to the event
    broker. A Mantle broker receives a ``BrokerEvent`` envelope. Any other
    broker receives the classic flat event. Spool and storage failures are
    logged and do not propagate, so a recording problem cannot end the live
    call.
    """

    def __init__(
        self,
        config: RecordingConfig,
        conversation_id: str,
        assistant_id: Optional[str],
        call_parameters: CallParameters,
        audio_format: AudioFormat,
        event_broker: Optional[EventBroker] = None,
    ) -> None:
        self.config = config
        self.conversation_id = conversation_id
        self.assistant_id = assistant_id or ""
        self.call_parameters = call_parameters
        self.audio_format = audio_format
        self.event_broker = event_broker
        self._session_id: Optional[str] = None
        self._recording_started_event_published = False
        self.started_at = time.monotonic()
        self.timestamp_utc = datetime.now(timezone.utc)
        self._chunk_count = 0
        self._capture_error: Optional[OSError] = None
        self._chunks_file: IO[bytes] = tempfile.NamedTemporaryFile(
            mode="w+b", prefix="rasa-recording-chunks-", delete=True
        )
        self._bot_playback_stops: List[float] = []
        self._call_ended = False

    @property
    def _publishes_broker_events(self) -> bool:
        return (
            self.event_broker is not None
            and self.event_broker.engine_version == MANTLE_ENGINE_VERSION
        )

    def start(self) -> None:
        """Publish that recording is enabled for this call.

        A Mantle broker event needs the tracker's session id, which only exists
        once the agent starts its session. For that broker the start is
        published by `attach_session` instead.
        """
        if not self._publishes_broker_events:
            self._publish_recording_started()

    def attach_session(self, session_id: str) -> None:
        """Adopt the tracker session this call was recorded in.

        Only the first session counts, so every recording event of a call
        names the same session even if the conversation later starts another.
        """
        if self._session_id is not None:
            return
        self._session_id = session_id
        if self._publishes_broker_events:
            self._publish_recording_started()

    def _session_id_for_event(self) -> str:
        """Return the call's session id, minting one if none was attached.

        Without a session nothing else can name one, and a fresh id keeps the
        field set on the terminal event. It matches no tracker events.
        """
        if self._session_id is None:
            self._session_id = uuid.uuid4().hex
        return self._session_id

    def record_user_audio(self, audio: RasaAudioBytes) -> None:
        self._record("user", audio)

    def record_bot_audio(self, audio: RasaAudioBytes) -> None:
        self._record("bot", audio)

    def mark_bot_playback_stopped(self) -> None:
        """Note that bot audio the channel still had buffered was never heard.

        Bot audio is handed to the channel faster than it plays. On barge-in and
        at call teardown the channel drops whatever is left in its buffer, so the
        recording must end the bot leg here instead of at the end of the
        utterance we produced.
        """
        self._bot_playback_stops.append(time.monotonic() - self.started_at)

    def mark_call_ended(self) -> None:
        """End the recording at the moment the caller left the call.

        The agent keeps running for a shutdown grace period and can finish an
        utterance the caller is no longer connected to, so audio produced from
        here on is ignored rather than appended.
        """
        self.mark_bot_playback_stopped()
        self._call_ended = True

    async def finalize(self) -> None:
        """Store the recording and publish its terminal outcome.

        Mixing and uploading a long call blocks for hundreds of milliseconds,
        so it runs on the recording thread pool and other calls on this worker
        keep streaming. Recordings take turns there, so this can wait for
        recordings of calls that ended earlier. Publishing stays on the event
        loop because some brokers (HTTP, Pika) schedule their work on the
        running loop.

        Audio recorded after this starts is ignored, so nothing writes to the
        spool file while the recording thread reads it.

        Encode, upload, and spool errors are logged and do not propagate. A
        spool write that already failed during the call is published as failed
        without a second log.

        The terminal event is published even if the calling task is cancelled
        while the recording is stored, for example during server shutdown. The
        cancellation still reaches the caller.
        """
        self._call_ended = True
        store_and_publish = asyncio.create_task(self._store_and_publish())
        # The loop keeps only a weak reference to a task, so hold this one until
        # it ends; a cancelled caller no longer awaits it.
        _FINALIZE_TASKS.add(store_and_publish)
        store_and_publish.add_done_callback(_FINALIZE_TASKS.discard)
        await asyncio.shield(store_and_publish)

    async def _store_and_publish(self) -> None:
        """Store the recording on the recording thread pool, then publish it."""
        # Like ``asyncio.to_thread``, run in a copy of this context so the
        # call's log fields and tracing span reach the recording thread.
        context = contextvars.copy_context()
        try:
            outcome = await asyncio.get_running_loop().run_in_executor(
                _RECORDING_EXECUTOR, context.run, self._store_recording
            )
        except Exception as exc:
            self._log_recording_error("voice_recording.finalize.failed", exc)
            outcome = _FinalizeOutcome(error=str(exc))
        self._publish_outcome(outcome)

    def _store_recording(self) -> _FinalizeOutcome:
        """Mix and upload the recording. Runs on the recording pool; never raises."""
        try:
            if self._capture_error is not None:
                return _FinalizeOutcome(error=str(self._capture_error))

            if self._chunks_file.tell() == 0:
                logger.info(
                    "voice_recording.finalize.skipped_empty",
                    call_id=self.call_parameters.call_id,
                    conversation_id=self.conversation_id,
                )
                return _FinalizeOutcome(skipped=True)

            try:
                return _FinalizeOutcome(reference=self._encode_and_upload())
            except Exception as exc:
                self._log_recording_error("voice_recording.finalize.failed", exc)
                return _FinalizeOutcome(error=str(exc))
        finally:
            self._close_chunks_file()

    def _publish_outcome(self, outcome: _FinalizeOutcome) -> None:
        """Publish the terminal recording event that matches ``outcome``."""
        if outcome.reference is not None:
            self._publish_recording_available(outcome.reference)
        elif outcome.skipped:
            self._publish_recording_skipped()
        else:
            self._publish_recording_failed(outcome.error or "")

    def _encode_and_upload(self) -> RecordingReference:
        """Mix stereo audio into a WAV on disk and upload it to configured storage."""
        with tempfile.TemporaryDirectory() as directory:
            encoded_path = Path(directory) / f"recording.{RECORDING_FILE_EXTENSION}"
            self._write_stereo_wav(encoded_path)
            return create_recording_storage(self.config).upload(
                encoded_path, started_at=self.timestamp_utc
            )

    def _record(self, channel: Literal["user", "bot"], audio: RasaAudioBytes) -> None:
        if self._call_ended or self._capture_error is not None:
            return
        if audio.format != self.audio_format:
            logger.warning(
                "voice_recording.audio_format_mismatch",
                expected_format=self.audio_format,
                actual_format=audio.format,
            )
            return
        try:
            self._write_chunk(
                _RecordedChunk(
                    channel=channel,
                    offset_seconds=time.monotonic() - self.started_at,
                    audio=audio,
                )
            )
        except OSError as exc:
            self._capture_error = exc
            self._log_recording_error("voice_recording.capture_failed", exc)

    def _close_chunks_file(self) -> None:
        try:
            self._chunks_file.close()
        except OSError as exc:
            self._log_recording_error("voice_recording.finalize.close_failed", exc)

    def _log_recording_error(self, event: str, exc: Exception) -> None:
        """Log a recording failure for this call. ``event`` names the failure."""
        logger.error(
            event,
            call_id=self.call_parameters.call_id,
            conversation_id=self.conversation_id,
            error=str(exc),
        )

    def _write_chunk(self, chunk: _RecordedChunk) -> None:
        """Append one recorded chunk to the session spool file."""
        payload = chunk.audio.data
        self._chunks_file.write(
            _CHUNK_HEADER.pack(
                _CHANNEL_COLUMNS[chunk.channel],
                chunk.offset_seconds,
                len(payload),
            )
        )
        self._chunks_file.write(payload)
        self._chunk_count += 1

    def _iter_spool_index(
        self,
    ) -> Iterator[Tuple[Literal["user", "bot"], float, int, int]]:
        """Yield channel, arrival time, payload file offset, and payload size."""
        self._chunks_file.flush()
        self._chunks_file.seek(0)
        while True:
            header = self._chunks_file.read(_CHUNK_HEADER.size)
            if len(header) < _CHUNK_HEADER.size:
                break
            channel_id, offset_seconds, nbytes = _CHUNK_HEADER.unpack(header)
            payload_offset = self._chunks_file.tell()
            self._chunks_file.seek(payload_offset + nbytes)
            yield (
                _CHANNEL_FROM_COLUMN[channel_id],
                offset_seconds,
                payload_offset,
                nbytes,
            )

    def _write_stereo_wav(self, wav_path: Path) -> None:
        """Mix both call legs into a stereo WAV without loading the call into RAM."""
        placements = self._plan_placements()
        encoder = RecordingEncoder()
        encoder.prepare_file(
            wav_path, self.audio_format.sample_rate, placements.total_samples
        )
        self._mix_into_memmap(wav_path, placements)

    def _mix_into_memmap(self, path: Path, placements: _PlacementTable) -> None:
        """Write placements into a file-backed stereo buffer, one chunk at a time."""
        if placements.total_samples == 0:
            return

        stereo = np.memmap(
            path,
            dtype=PCM16_DTYPE,
            mode="r+",
            offset=RecordingEncoder.DATA_OFFSET,
            shape=(placements.total_samples, 2),
        )
        try:
            for start, n_samples, column, payload_offset, payload_nbytes in placements:
                samples = self._read_payload_samples(payload_offset, payload_nbytes)
                stereo[start : start + n_samples, column] = samples[:n_samples]
            stereo.flush()
        finally:
            # Windows cannot reopen the WAV for upload while this mapping exists.
            del stereo

    def _read_payload_samples(
        self, payload_offset: int, payload_nbytes: int
    ) -> np.ndarray:
        """Load one spool payload and convert it to PCM16 samples."""
        self._chunks_file.seek(payload_offset)
        payload = self._chunks_file.read(payload_nbytes)
        return np.frombuffer(
            RasaAudioBytes(payload, self.audio_format).to_pcm16(),
            dtype=PCM16_DTYPE,
        )

    def _plan_placements(self) -> _PlacementTable:
        """Place chunks without overlapping audio from the same call leg.

        Chunks can arrive faster than they play. Append each chunk after the
        previous one on its leg, while preserving real gaps between bursts. Bot
        audio that never reached the caller is cut off. Sample arrays are not
        loaded here so peak RAM stays one chunk during the later mix pass.

        Returns:
            Placements of start sample, kept length, stereo column, and spool
            payload location.
        """
        next_free_sample = dict.fromkeys(_CHANNEL_COLUMNS, 0)
        placements = _PlacementTable()

        for channel, offset_seconds, payload_offset, nbytes in self._iter_spool_index():
            n_samples = self._payload_sample_count(nbytes)
            arrival_sample = round(offset_seconds * self.audio_format.sample_rate)
            start = max(arrival_sample, next_free_sample[channel])
            end = start + n_samples

            stop = self._playback_stop_sample(channel, offset_seconds)
            if stop is not None and stop < end:
                end = max(start, stop)

            next_free_sample[channel] = end
            if end > start:
                placements.add(
                    start=start,
                    n_samples=end - start,
                    column=_CHANNEL_COLUMNS[channel],
                    payload_offset=payload_offset,
                    payload_nbytes=nbytes,
                )

        return placements

    def _payload_sample_count(self, nbytes: int) -> int:
        """Return PCM16 sample count for a spool payload of ``nbytes``."""
        if self.audio_format.encoding == AudioEncoding.MULAW:
            return nbytes
        if (
            self.audio_format.encoding == AudioEncoding.LINEAR
            and self.audio_format.bit_depth == 16
        ):
            return (nbytes + 1) // 2
        raise ValueError(f"Unsupported recording audio format: {self.audio_format}")

    def _playback_stop_sample(
        self, channel: Literal["user", "bot"], offset_seconds: float
    ) -> Optional[int]:
        """Sample at which playback of a bot chunk was cut short, if it was.

        The caller hears a bot chunk only up to the first playback stop that
        happens after we handed the chunk to the channel. Stops recorded before
        that belong to an earlier utterance.
        """
        if channel != "bot":
            return None
        index = bisect.bisect_left(self._bot_playback_stops, offset_seconds)
        if index == len(self._bot_playback_stops):
            return None
        return round(self._bot_playback_stops[index] * self.audio_format.sample_rate)

    def _publish_recording_started(self) -> None:
        """Publish that recording is enabled for this call.

        A broker failure must not stop the call from starting.
        """
        self._publish_recording_event(
            RECORDING_STARTED_EVENT,
            status="started",
            publish_error_event="voice_recording.started.publish_failed",
        )

    def _publish_recording_available(self, reference: RecordingReference) -> None:
        """Publish that the recording was stored.

        A broker failure is logged and does not remove the file already stored.
        """
        self._publish_recording_event(
            RECORDING_AVAILABLE_EVENT,
            status=reference.status,
            publish_error_event="voice_recording.finalize.publish_failed",
            reference=reference,
        )

    def _publish_recording_failed(self, error: str) -> None:
        """Publish that recording could not be encoded or uploaded."""
        self._publish_recording_event(
            RECORDING_FAILED_EVENT,
            status="failed",
            publish_error_event="voice_recording.failed.publish_failed",
            error=error,
        )

    def _publish_recording_skipped(self) -> None:
        """Publish that recording was enabled but no audio was captured."""
        self._publish_recording_event(
            RECORDING_SKIPPED_EVENT,
            status="skipped",
            publish_error_event="voice_recording.skipped.publish_failed",
        )

    def _publish_recording_event(
        self,
        event_name: str,
        status: str,
        publish_error_event: str,
        error: Optional[str] = None,
        reference: Optional[RecordingReference] = None,
    ) -> None:
        """Publish one recording outcome to the event broker."""
        broker = self.event_broker
        if broker is None:
            return

        if event_name == RECORDING_STARTED_EVENT:
            self._recording_started_event_published = True
        elif (
            self._publishes_broker_events
            and not self._recording_started_event_published
        ):
            # A Mantle start waits for the tracker session. A call that ends
            # first would otherwise publish an outcome with no start before it.
            self._publish_recording_started()

        try:
            broker.publish(
                self._recording_event_body(event_name, status, error, reference)
            )
        except Exception as exc:
            log_kwargs: Dict[str, Any] = {
                "call_id": self.call_parameters.call_id,
                "conversation_id": self.conversation_id,
                "error": str(exc),
            }
            if reference is not None:
                log_kwargs["recording_uri"] = reference.uri
            logger.error(publish_error_event, **log_kwargs)

    def _recording_event_body(
        self,
        event_name: str,
        status: str,
        error: Optional[str],
        reference: Optional[RecordingReference],
    ) -> Dict[str, Any]:
        """Build the broker body for one recording outcome."""
        call_id = self.call_parameters.call_id
        if self._publishes_broker_events:
            params: Dict[str, str] = {}
            if error is not None:
                params["error"] = error
            if reference is not None:
                params.update(
                    {
                        "provider": reference.provider,
                        "bucket": reference.bucket,
                        "key": reference.key,
                        "uri": reference.uri,
                        "content_type": reference.content_type,
                    }
                )
            return recording_broker_event_dict(
                self.conversation_id,
                event_name,
                call_id,
                session_id=self._session_id_for_event(),
                assistant_id=self.assistant_id,
                **params,
            )

        recording: Dict[str, Any] = {"status": status}
        if reference is not None:
            recording.update(
                {
                    "provider": reference.provider,
                    "bucket": reference.bucket,
                    "key": reference.key,
                    "uri": reference.uri,
                    "content_type": reference.content_type,
                }
            )
        payload: Dict[str, Any] = {
            "event": event_name,
            "version": "1.0",
            "sender_id": self.conversation_id,
            "conversation_id": self.conversation_id,
            "assistant_id": self.assistant_id,
            "call_id": call_id,
            "recording": recording,
        }
        if error is not None:
            payload["error"] = error
        return payload


def create_call_recording_session(
    config: Optional[RecordingConfig],
    conversation_id: str,
    assistant_id: Optional[str],
    call_parameters: CallParameters,
    audio_format: AudioFormat,
    event_broker: Optional[EventBroker] = None,
) -> Optional[CallRecordingSession]:
    if config is None or not config.enabled:
        return None
    try:
        session = CallRecordingSession(
            config=config,
            conversation_id=conversation_id,
            assistant_id=assistant_id,
            call_parameters=call_parameters,
            audio_format=audio_format,
            event_broker=event_broker,
        )
    except OSError as exc:
        logger.error(
            "voice_recording.session_create_failed",
            call_id=call_parameters.call_id,
            conversation_id=conversation_id,
            error=str(exc),
        )
        return None
    session.start()
    return session
