"""
Pipecat tracer for Cekura observability platform.

Captures transcripts, audio recordings, and session metadata from Pipecat voice agent pipelines.
"""

import asyncio
import json
import math
import os
import threading
from contextvars import ContextVar
from dataclasses import replace
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Optional
from uuid import uuid4

from loguru import logger
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    AssistantTurnStoppedMessage,
    LLMAssistantAggregator,
    LLMUserAggregator,
    UserTurnStoppedMessage,
)
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
from pipecat.runner.types import RunnerArguments
from pipecat.services.llm_service import FunctionCallParams, LLMService
from pipecat.transports.base_transport import BaseTransport

from .._utils import OTEL_GRPC_CHANNEL_OPTIONS, CekuraApiClient, safe_json_value
from ._s3_uploader import S3Credentials, S3MultipartUploader
from ._speech_timing import SpeechTimingObserver

# API Configuration
OBSERVABILITY_ENDPOINT = "/observability/v1/pipecat/observe/"
WEBHOOK_ENDPOINT = "/test_framework/v1/pipecat/webhook/"
TOOLS_ENDPOINT = "/test_framework/v1/aiagents/{agent_id}/tools/"
MOCK_TOOL_TIMEOUT_SECONDS = 3.0
TEXT_RUN_MODE_KEY = "cekura_run_mode"
TEXT_RUN_MODE = "text"
TEXT_SESSION_RECORDING_REASON = "text_session"
S3_CREDENTIALS_ENDPOINT = "/observability/v1/pipecat/egress-credentials"

# OTel Configuration
OTEL_SERVICE_NAME = "cekura-pipecat-sdk"

# Audio Configuration
DEFAULT_SAMPLE_RATE = 24000
DEFAULT_BUFFER_SIZE = int(5.5 * 1024 * 1024)  # 5.5 MB
DEFAULT_NUM_CHANNELS = 2
DEFAULT_SYNC_RECORDING_START_TIMEOUT_SECONDS = 4.0
DEFAULT_ASYNC_RECORDING_START_TIMEOUT_SECONDS = 10.0
RECORDING_CANCEL_TIMEOUT_SECONDS = 1.0
UPLOAD_DRAIN_TIMEOUT_SECONDS = 10.0
UPLOAD_COMPLETE_TIMEOUT_SECONDS = 5.0
UPLOAD_CANCEL_TIMEOUT_SECONDS = 1.0
UPLOADER_CLEANUP_TIMEOUT_SECONDS = 2.0
MAX_PENDING_UPLOADS = 4
MAX_DEFERRED_AUDIO_BYTES = 64 * 1024 * 1024
MAX_CAPTURED_LOG_BYTES = 1_000_000
OTEL_FLUSH_TIMEOUT_SECONDS = 5.0
OTEL_CLEANUP_TIMEOUT_SECONDS = 2.0
RECORDER_FINALIZE_TIMEOUT_SECONDS = 20.0
RECORDER_ABORT_TIMEOUT_SECONDS = 5.0
HOST_CALLBACK_TIMEOUT_SECONDS = 3.0
API_CLOSE_TIMEOUT_SECONDS = 0.5
FINALIZATION_TIMEOUT_SECONDS = 15.0
EXPORT_ATTEMPT_TIMEOUT_SECONDS = 3.0

_LOG_SESSION_ID: ContextVar[Optional[str]] = ContextVar(
    "cekura_pipecat_log_session_id", default=None
)


class _CekuraTraceRouter:
    """Route only registered traces from a host-owned OTel provider to Cekura."""

    def __init__(self):
        self._processors: dict[str, Any] = {}
        self._routed_span_counts: dict[str, int] = {}
        self._lock = threading.RLock()

    def register(self, trace_id: str, processor: Any) -> bool:
        """Register the Cekura exporter dedicated to one active trace."""
        with self._lock:
            if trace_id in self._processors:
                return False
            self._processors[trace_id] = processor
            self._routed_span_counts[trace_id] = 0
            return True

    def unregister(self, trace_id: str) -> Optional[Any]:
        """Stop routing a finished trace and return its processor."""
        with self._lock:
            self._routed_span_counts.pop(trace_id, None)
            return self._processors.pop(trace_id, None)

    def has_routed_spans(self, trace_id: str) -> bool:
        """Whether this trace produced at least one span for Cekura export."""
        with self._lock:
            return self._routed_span_counts.get(trace_id, 0) > 0

    def on_start(self, span: Any, parent_context: Optional[Any] = None) -> None:
        # Routing happens at end time, when a ReadableSpan is exportable.
        return None

    def _on_ending(self, span: Any) -> None:
        """Implement the OpenTelemetry 1.41 pre-``on_end`` hook."""
        return None

    def on_end(self, span: Any) -> None:
        try:
            span_context = span.get_span_context()
            trace_id = format(span_context.trace_id, "032x")
            with self._lock:
                processor = self._processors.get(trace_id)
            if processor:
                processor.on_end(span)
                with self._lock:
                    self._routed_span_counts[trace_id] = (
                        self._routed_span_counts.get(trace_id, 0) + 1
                    )
        except Exception as e:
            logger.debug(f"OTel trace router skipped span: {e}")

    def shutdown(self) -> None:
        with self._lock:
            processors = list(self._processors.values())
            self._processors.clear()
            self._routed_span_counts.clear()
        for processor in processors:
            try:
                processor.shutdown()
            except Exception:
                pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        with self._lock:
            processors = list(self._processors.values())
        flushed = True
        for processor in processors:
            try:
                flushed = processor.force_flush(timeout_millis=timeout_millis) and flushed
            except Exception:
                flushed = False
        return flushed


_OTEL_ROUTER_LOCK = threading.RLock()
_OTEL_ROUTERS: dict[int, tuple[Any, _CekuraTraceRouter]] = {}


def _get_or_add_otel_router(provider: Any) -> Optional[_CekuraTraceRouter]:
    """Install at most one Cekura router on a host-owned provider."""
    with _OTEL_ROUTER_LOCK:
        cached = _OTEL_ROUTERS.get(id(provider))
        if cached and cached[0] is provider:
            return cached[1]

        add_processor = getattr(provider, "add_span_processor", None)
        if not callable(add_processor):
            return None

        router = _CekuraTraceRouter()
        try:
            add_processor(router)
        except Exception as e:
            logger.debug(f"Unable to attach Cekura OTel router to host provider: {e}")
            return None

        _OTEL_ROUTERS[id(provider)] = (provider, router)
        return router


class TranscriptCapture:
    """Internal class for capturing conversation transcripts with timing."""

    def __init__(
        self,
        context: LLMContext,
        speech_timing: SpeechTimingObserver,
        capture_typed_user_turns: bool = False,
    ):
        """
        Initialize transcript capture.

        Args:
            context: LLMContext for extracting conversation history
            capture_typed_user_turns: Also copy user messages out of the context.
                Text sessions append user turns straight into the context, so no
                user-turn event fires for them.
        """
        self.context = context
        self.speech_timing = speech_timing
        self._context_roles = {"assistant", "tool"}
        if capture_typed_user_turns:
            self._context_roles.add("user")
        self.session_transcript = []
        self.session_start = datetime.now(timezone.utc)
        self.last_processed_index = 0
        self._user_turn_start = None
        self._assistant_turn_start = None
        self._user_turn_count = 0
        self._assistant_turn_count = 0

    async def on_user_turn_started(self):
        """Mark the start of a user turn."""
        self._user_turn_start = datetime.now(timezone.utc).isoformat()

    async def on_user_turn_stopped(self, message: UserTurnStoppedMessage):
        """
        Capture completed user turn.

        Args:
            message: User turn stopped message containing transcript
        """
        if "user" in self._context_roles:
            return
        if message.content:
            entry = {
                "role": "user",
                "content": message.content,
                "started_at": getattr(message, "timestamp", None) or self._user_turn_start,
                "ended_at": datetime.now(timezone.utc).isoformat(),
                "_cekura_timing_role": "user",
                "_cekura_turn_index": self._user_turn_count,
            }
            self.session_transcript.append(entry)
            self._user_turn_count += 1
            logger.debug(f"User turn captured ({len(message.content)} chars)")
            self._user_turn_start = None

    async def on_assistant_turn_started(self):
        """Mark the start of an assistant turn."""
        self._assistant_turn_start = datetime.now(timezone.utc).isoformat()

    async def on_assistant_turn_stopped(self, message: AssistantTurnStoppedMessage):
        """
        Capture completed assistant turn including tool calls.

        Args:
            message: Assistant turn stopped message
        """
        captured_count = self._drain_context_messages(
            started_at=getattr(message, "timestamp", None) or self._assistant_turn_start
        )

        if captured_count > 0:
            logger.debug(f"Assistant turn captured ({captured_count} message(s))")

        self._assistant_turn_count += 1
        self._assistant_turn_start = None

    def flush_pending(self) -> int:
        """Capture context updates whose background turn handler has not run yet."""
        captured_count = self._drain_context_messages(started_at=self._assistant_turn_start)
        if captured_count:
            logger.debug(f"Final assistant turn captured ({captured_count} message(s))")
            self._assistant_turn_count += 1
            self._assistant_turn_start = None
        return captured_count

    def _drain_context_messages(self, started_at: Optional[str]) -> int:
        """Append unseen assistant/tool messages and re-anchor after context reset.

        Typed user turns (text sessions) carry the start of the assistant turn they
        triggered as both timestamps: the message is appended and the LLM runs in the
        same step, so no closer arrival time exists in the pipeline.
        """
        current_index = len(self.context.messages)
        if current_index < self.last_processed_index:
            self.last_processed_index = current_index
            return 0

        ended_at = datetime.now(timezone.utc).isoformat()
        captured_count = 0
        for msg in self.context.messages[self.last_processed_index : current_index]:
            if not isinstance(msg, dict) or msg.get("role") not in self._context_roles:
                continue
            is_user = msg.get("role") == "user"
            entry = {
                "started_at": started_at,
                "ended_at": started_at if is_user else ended_at,
                "_cekura_timing_role": "user" if is_user else "assistant",
                "_cekura_turn_index": self._user_turn_count if is_user else self._assistant_turn_count,
                **msg,
            }
            if msg.get("role") == "tool":
                # Pipecat writes IN_PROGRESS when a call starts and overwrites this
                # same message with the result, possibly after the turn ends.
                entry["_cekura_source"] = msg
            self.session_transcript.append(entry)
            if is_user:
                self._user_turn_count += 1
            captured_count += 1

        self.last_processed_index = current_index
        return captured_count

    def _apply_speech_timing(self):
        """Finalize timing observation without remapping speech by position.

        Turn callbacks are the only source that is correlated with the spoken
        messages being serialized. Speech-boundary frames are an independent
        stream: interruptions, retries, and multiple TTS segments mean their
        cardinality does not reliably match semantic turns, so mapping the two
        streams by position corrupts otherwise valid timestamps. Tool messages
        are the exception: their timing is keyed by tool_call_id, so each call and
        result is placed by id (``_time_tool_messages``).
        """
        self.speech_timing.finalize_open_intervals()
        timed_tool_messages, tool_messages = self._time_tool_messages()

        user_turns = sorted(
            {
                entry["_cekura_turn_index"]
                for entry in self.session_transcript
                if entry.get("_cekura_timing_role") == "user"
            }
        )
        assistant_turns = sorted(
            {
                entry["_cekura_turn_index"]
                for entry in self.session_transcript
                if entry.get("_cekura_timing_role") == "assistant"
            }
        )

        logger.info(
            "Transcript event timing retained: "
            f"user_turns={len(user_turns)}, user_intervals={len(self.speech_timing.user_intervals)}, "
            f"assistant_turns={len(assistant_turns)}, "
            f"bot_intervals={len(self.speech_timing.bot_intervals)}, "
            f"tts_intervals={len(self.speech_timing.tts_intervals)}, "
            f"bot_source={'transport' if self.speech_timing.bot_intervals else 'tts_fallback'}, "
            f"tool_calls={len(self.speech_timing.function_intervals)}, "
            f"tool_messages_timed={timed_tool_messages}/{tool_messages}"
        )

        for entry in self.session_transcript:
            entry.pop("_cekura_timing_role", None)
            entry.pop("_cekura_turn_index", None)

    def _time_tool_messages(self) -> tuple:
        """Place each tool call at its invocation and each result at its arrival.

        Turn callbacks stamp every message drained at a turn's end with that
        turn's start, so without this a tool that ran after the agent began
        speaking, or a result that arrived later, sits at the turn's start. A
        tool message refreshes its content from the live context message, which
        Pipecat overwrites with a result that arrives after the capture. Messages
        the observer has no timing for keep their turn time.

        Returns:
            (tool messages timed, tool messages) for the timing log.
        """
        starts = self.speech_timing.function_starts
        intervals = self.speech_timing.function_intervals
        timed = []
        timed_count = 0
        tool_count = 0
        for entry in self.session_transcript:
            source = entry.pop("_cekura_source", None)
            if source is not None:
                entry["content"] = source.get("content")
            if entry.get("role") == "assistant" and entry.get("tool_calls"):
                tool_count += len(entry["tool_calls"])
                timed_count += sum(1 for call in entry["tool_calls"] if call.get("id") in starts)
                timed.extend(self._split_tool_calls(entry, starts))
                continue
            if entry.get("role") == "tool":
                tool_count += 1
                call_id = entry.get("tool_call_id")
                result = intervals.get(call_id)
                if result is not None and not self._is_tool_placeholder(entry.get("content")):
                    self._stamp(entry, result.end)
                    timed_count += 1
                elif call_id in starts:
                    # The placeholder Pipecat wrote when the call started.
                    self._stamp(entry, starts[call_id])
                    timed_count += 1
            timed.append(entry)
        self.session_transcript = timed
        return timed_count, tool_count

    def _split_tool_calls(self, entry: dict, starts: dict) -> list:
        """One entry per tool call, each at its invocation.

        Any words lead and keep the turn time, which comes before the calls.
        """
        calls = entry["tool_calls"]
        if not any(call.get("id") in starts for call in calls):
            return [entry]
        split = []
        if entry.get("content"):
            split.append({key: value for key, value in entry.items() if key != "tool_calls"})
        base = {key: value for key, value in entry.items() if key not in ("content", "tool_calls")}
        for call in calls:
            item = {**base, "tool_calls": [call]}
            if call.get("id") in starts:
                self._stamp(item, starts[call["id"]])
            split.append(item)
        return split

    @staticmethod
    def _stamp(entry: dict, timestamp: float) -> None:
        stamp = datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
        entry["started_at"] = entry["ended_at"] = stamp

    @staticmethod
    def _is_tool_placeholder(content: Any) -> bool:
        """Pipecat's stand-in for a result not yet in: IN_PROGRESS or a running async-tool payload."""
        if content == "IN_PROGRESS":
            return True
        if not isinstance(content, str) or not content.startswith("{"):
            return False
        try:
            payload = json.loads(content)
        except ValueError:
            return False
        return (
            isinstance(payload, dict)
            and payload.get("type") == "async_tool"
            and payload.get("status") == "running"
        )

    def to_dict(self) -> Optional[dict]:
        """
        Convert transcript to dictionary format.

        Returns:
            Dictionary with session_start, session_end, transcript or None if empty
        """
        if not self.session_transcript:
            return None

        self._apply_speech_timing()

        return {
            "session_start": self.session_start.isoformat(),
            "session_end": datetime.now(timezone.utc).isoformat(),
            "transcript": self.session_transcript,
        }


class SessionAudioRecorder:
    """Internal class managing audio buffer and S3 upload coordination."""

    def __init__(
        self,
        credentials: S3Credentials,
        defer_upload: bool = True,
        max_pending_uploads: int = MAX_PENDING_UPLOADS,
        max_deferred_buffer_size: int = MAX_DEFERRED_AUDIO_BYTES,
    ):
        """
        Initialize audio recorder.

        Args:
            credentials: S3 credentials for upload
            defer_upload: If True, buffer audio locally until start_upload() is called.
                          If False, stream directly to S3 from the start.
        """
        self.credentials = credentials
        self.audio_buffer: Optional[AudioBufferProcessor] = None
        self.s3_uploader: Optional[S3MultipartUploader] = None
        self._upload_tasks: set = set()
        self._upload_failed: bool = False
        self._upload_consented: bool = not defer_upload
        self._deferred_buffer: bytearray = bytearray()
        self._aborted: bool = False
        self._max_pending_uploads = max_pending_uploads
        self._max_deferred_buffer_size = max_deferred_buffer_size

    def create_audio_buffer(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        num_channels: int = DEFAULT_NUM_CHANNELS,
        buffer_size: int = DEFAULT_BUFFER_SIZE,
    ) -> AudioBufferProcessor:
        """
        Create audio buffer processor.

        Args:
            sample_rate: Audio sample rate in Hz
            num_channels: Number of audio channels
            buffer_size: Buffer size in bytes

        Returns:
            Configured AudioBufferProcessor
        """
        self.audio_buffer = AudioBufferProcessor(
            num_channels=num_channels,
            sample_rate=sample_rate,
            buffer_size=buffer_size,
            enable_turn_audio=False,
        )
        return self.audio_buffer

    async def initialize(self):
        """Initialize S3 multipart uploader."""
        if not self.s3_uploader:
            self.s3_uploader = S3MultipartUploader(self.credentials)
            await self.s3_uploader.initialize()
            logger.debug(f"S3 uploader initialized: {self.credentials.key}")

    async def _cleanup_uploader(self, abort: bool = False) -> None:
        """Best-effort uploader teardown that cannot escape into the host call."""
        if not self.s3_uploader:
            return
        if abort:
            await self._run_bounded_cleanup(self.s3_uploader.abort(), "abort audio upload")
        await self._run_bounded_cleanup(self.s3_uploader.cleanup(), "close audio uploader")

    async def _run_bounded_cleanup(self, operation, description: str) -> bool:
        """Run cleanup without allowing a dependency to hold pipeline shutdown."""
        task = asyncio.create_task(operation)
        done, _ = await asyncio.wait({task}, timeout=UPLOADER_CLEANUP_TIMEOUT_SECONDS)
        if not done:
            task.cancel()

            def consume_result(completed_task):
                try:
                    completed_task.result()
                except BaseException:
                    pass

            task.add_done_callback(consume_result)
            logger.warning(
                f"Timed out after {UPLOADER_CLEANUP_TIMEOUT_SECONDS:.1f}s trying to {description}"
            )
            return False
        try:
            task.result()
            return True
        except BaseException as e:
            logger.warning(f"Failed to {description}: {e}")
            return False

    @staticmethod
    def _consume_task_result(task: asyncio.Task) -> None:
        """Retrieve a detached task result so late cancellation cannot warn."""
        try:
            task.result()
        except BaseException:
            pass

    async def start_recording(self):
        """Start audio recording."""
        if self.audio_buffer:
            await self.audio_buffer.start_recording()
            logger.debug("Recording started")

    async def on_audio_data(self, audio, sample_rate, num_channels):
        """
        Handle audio data chunk.

        Routes audio to S3 upload pipeline if consent is granted,
        otherwise buffers locally until start_upload() is called.

        Args:
            audio: Audio data bytes
            sample_rate: Sample rate
            num_channels: Number of channels
        """
        if self._aborted or not audio or len(audio) == 0:
            return

        if not self._upload_consented:
            if self._upload_failed:
                return
            if len(self._deferred_buffer) + len(audio) > self._max_deferred_buffer_size:
                self._deferred_buffer.clear()
                self._upload_failed = True
                logger.warning(
                    "Deferred audio exceeded its memory limit; recording will be discarded"
                )
                return
            self._deferred_buffer.extend(audio)
            return

        if self.s3_uploader:
            # Upload chunk in background task to avoid blocking pipeline
            self._schedule_upload(audio)

    def _schedule_upload(self, audio: bytes) -> None:
        """Schedule one part upload and retain its terminal result."""
        if self._upload_failed:
            return
        if len(self._upload_tasks) >= self._max_pending_uploads:
            self._upload_failed = True
            logger.warning("Audio upload backlog exceeded its limit; recording will be discarded")
            return
        task = asyncio.create_task(self.s3_uploader.upload_chunk(audio))
        self._upload_tasks.add(task)

        def record_result(completed_task):
            try:
                if completed_task.cancelled() or completed_task.result() is not True:
                    self._upload_failed = True
            except BaseException:
                self._upload_failed = True
            finally:
                self._upload_tasks.discard(completed_task)

        task.add_done_callback(record_result)

    async def start_upload(self):
        """Activate S3 uploading and flush any buffered audio data."""
        if self._aborted:
            return
        self._upload_consented = True

        if self._deferred_buffer and self.s3_uploader:
            buffered = bytes(self._deferred_buffer)
            self._deferred_buffer.clear()
            if not self._upload_failed:
                self._schedule_upload(buffered)
                logger.debug(f"Flushed {len(buffered)} deferred bytes to S3")
        else:
            self._deferred_buffer.clear()

    async def abort_recording(self):
        """Stop recording and permanently discard all audio for this session."""
        if self._aborted:
            return

        # Flip this before awaiting so late audio callbacks cannot append more data.
        self._aborted = True
        self._upload_consented = False

        if self.audio_buffer:
            await self.audio_buffer.stop_recording()
            await asyncio.sleep(0)

        self._deferred_buffer.clear()

        pending_tasks = list(self._upload_tasks)
        for task in pending_tasks:
            task.cancel()
        if pending_tasks:
            _, still_pending = await asyncio.wait(
                pending_tasks, timeout=UPLOAD_CANCEL_TIMEOUT_SECONDS
            )
            for task in still_pending:
                task.add_done_callback(self._consume_task_result)
            if still_pending:
                logger.warning(
                    f"Timed out waiting {UPLOAD_CANCEL_TIMEOUT_SECONDS:.1f}s for "
                    f"{len(still_pending)} cancelled audio upload task(s)"
                )
        self._upload_tasks.clear()

        if self.s3_uploader:
            await self._cleanup_uploader(abort=True)

        logger.info("Session audio recording aborted and discarded")

    async def stop_and_finalize(self) -> bool:
        """
        Stop recording and finalize upload.

        If consent was never granted, discards buffered data and aborts
        the S3 multipart upload without sending any audio.

        Returns:
            True if successful, False otherwise
        """
        if self._aborted:
            return False

        # Consent was never granted — stop immediately and discard everything.
        if not self._upload_consented:
            await self.abort_recording()
            logger.info("Upload consent not granted — session audio discarded (compliance)")
            return False

        # Stop recording to trigger the final audio callback, then wait for
        # Pipecat's dispatched handler before snapshotting upload tasks. The
        # handler schedules the final multipart upload part asynchronously.
        if self.audio_buffer:
            await self.audio_buffer.stop_recording()
            logger.debug("Recording stopped")
            await self._drain_final_audio_handlers()

        # Wait for all pending upload tasks to complete
        if self._upload_tasks:
            logger.debug(f"Waiting for {len(self._upload_tasks)} upload tasks")
            pending_tasks = list(self._upload_tasks)
            done, pending = await asyncio.wait(pending_tasks, timeout=UPLOAD_DRAIN_TIMEOUT_SECONDS)
            if pending:
                self._upload_failed = True
                logger.warning(
                    f"Timed out waiting {UPLOAD_DRAIN_TIMEOUT_SECONDS:.1f}s for "
                    f"{len(pending)} audio upload task(s)"
                )
                for task in pending:
                    task.cancel()

            # Log any errors
            for task in done:
                try:
                    result = task.result()
                except BaseException as e:
                    result = e
                if isinstance(result, BaseException) or result is not True:
                    self._upload_failed = True
                    logger.error(f"Upload task failed: {result}")

            logger.debug("Upload tasks completed")

        if self._upload_failed:
            logger.warning("Audio upload failed because one or more parts were not uploaded")
            await self._cleanup_uploader(abort=True)
            return False

        # Finalize S3 upload
        if self.s3_uploader:
            try:
                complete_task = asyncio.create_task(self.s3_uploader.complete())
                done, _ = await asyncio.wait(
                    {complete_task}, timeout=UPLOAD_COMPLETE_TIMEOUT_SECONDS
                )
                if not done:
                    complete_task.cancel()
                    complete_task.add_done_callback(self._consume_task_result)
                    logger.warning(
                        "Timed out after "
                        f"{UPLOAD_COMPLETE_TIMEOUT_SECONDS:.1f}s completing audio upload"
                    )
                    await self._cleanup_uploader(abort=True)
                    return False
                success = complete_task.result()
                if success:
                    logger.info(f"Audio recording uploaded: {self.credentials.key}")
                else:
                    logger.warning("Audio upload failed")
                    await self._cleanup_uploader(abort=True)
                    return False
            except Exception as e:
                logger.error(f"Error uploading audio: {e}")
                await self._cleanup_uploader(abort=True)
                return False

            await self._cleanup_uploader()
            return True

        return False

    async def _drain_final_audio_handlers(self) -> None:
        """Wait for Pipecat handlers dispatched by ``stop_recording``.

        ``AudioBufferProcessor.stop_recording`` schedules ``on_audio_data``
        handlers as tasks. They must finish scheduling their upload work before
        finalization snapshots ``_upload_tasks``. Pipecat exposes no public
        flush acknowledgement, so use its task registry only at this terminal
        lifecycle boundary.
        """
        if not self.audio_buffer:
            return

        event_tasks = getattr(self.audio_buffer, "_event_tasks", None)
        if event_tasks is None:
            # Older Pipecat versions do not expose an event-task registry.
            # Retain the previous best-effort scheduling yield in that case.
            await asyncio.sleep(0)
            return

        final_audio_tasks = []
        for event_task in tuple(event_tasks):
            if not isinstance(event_task, tuple) or len(event_task) != 2:
                continue
            event_name, task = event_task
            if event_name == "on_audio_data" and not task.done():
                final_audio_tasks.append(task)
        if final_audio_tasks:
            await asyncio.gather(*final_audio_tasks, return_exceptions=True)


class PipecatTracer:
    """
    Pipecat tracer for automatic transcript and audio capture.

    Two modes:
    - Observability (observe_pipeline): transcript + audio recording for production
    - Simulation (track_pipeline): transcript only for testing

    Usage:
        from cekura.pipecat import PipecatTracer

        tracer = PipecatTracer(api_key="your-key", agent_id=123)

        # Observability mode (transcript + audio)
        pipeline = tracer.observe_pipeline(pipeline, context, runner_args=runner_args)
        task = PipelineTask(pipeline)
        task = tracer.register_task_handlers(task, transport=transport)

        # Or simulation mode (transcript only)
        pipeline = tracer.track_pipeline(pipeline, context, runner_args=runner_args)
        task = PipelineTask(pipeline)
        task = tracer.register_task_handlers(task, transport=transport)

        await PipelineRunner().run(task)
    """

    def __init__(
        self,
        api_key: str,
        agent_id: int,
        host: str = "https://api.cekura.ai",
        enabled: Optional[bool] = None,
        otel_endpoint: str = "https://otel.cekura.ai",
        enable_otel_traces: bool = True,
        capture_logs: bool = True,
    ):
        """
        Initialize Pipecat tracer.

        Args:
            api_key: API key for authentication with Cekura platform
            agent_id: Unique identifier for your agent from Cekura dashboard
            host: API host URL (default: https://api.cekura.ai)
            enabled: Enable/disable tracer. Defaults to True if not set.
            otel_endpoint: OTel Collector gRPC endpoint for trace export
            enable_otel_traces: Enable OpenTelemetry trace export (default: True)
            capture_logs: Capture session logs (INFO+) and include in payload (default: True)

        Environment Variables:
            CEKURA_TRACER_ENABLED: Set to "false" to disable (default: "true")
        """
        self.api_key = api_key
        self.agent_id = agent_id
        self.host = host
        self._api = CekuraApiClient(host, api_key)
        if enabled is not None:
            self.enabled = enabled
        else:
            enabled_str = os.getenv("CEKURA_TRACER_ENABLED", "true").lower()
            self.enabled = enabled_str in ("true", "1", "yes")

        # OTel configuration
        self._otel_endpoint = otel_endpoint
        self._enable_otel_traces = enable_otel_traces
        self._otel_provider: Optional[Any] = None
        self._otel_router: Optional[_CekuraTraceRouter] = None
        self._otel_route_id: Optional[str] = None
        self._otel_route_processor: Optional[Any] = None
        self._otel_observer: Optional[Any] = None
        self._otel_original_start = None
        self._otel_original_end = None
        self._otel_setup_success = self._setup_otel() if enable_otel_traces else False

        # Log capture configuration
        self._capture_logs = capture_logs

        # Internal state
        self._transcript_capture: Optional[TranscriptCapture] = None
        self._speech_timing: Optional[SpeechTimingObserver] = None
        self._audio_recorder: Optional[SessionAudioRecorder] = None
        # Sync flag flipped before any await in _on_client_connected so a second
        # trigger (task.on_pipeline_started + transport.on_client_connected can
        # both fire) short-circuits before creating a duplicate recorder.
        self._audio_recorder_starting: bool = False
        self._audio_recorder_start_task: Optional[asyncio.Task] = None
        self._audio_recorder_start_closed: bool = False
        self._audio_lifecycle_lock = asyncio.Lock()
        self._audio_recording_aborted: bool = False
        self._async_recording: bool = False
        self._recording_start_timeout_seconds = DEFAULT_SYNC_RECORDING_START_TIMEOUT_SECONDS
        self._recording_unavailable_reason: Optional[str] = None
        self._finalized = False
        self._finalize_task: Optional[asyncio.Task] = None
        self._finalization_timed_out = False
        self._session_initialized = False
        self.session_id: Optional[str] = None
        self._tracking_enabled = False
        self._session_mode: Optional[str] = None  # "observability" or "simulation"
        self._session_params: Optional[dict] = None
        self._text_mode = False
        self._custom_metadata: Optional[dict] = None
        self._task: Optional[PipelineTask] = None
        self._aborted = False
        self._session_logs: list = []
        self._session_log_bytes = 0
        self._session_logs_dropped = 0
        self._log_sink_id = None

        # Trace_id snapshot — populated by _wire_trace_id_capture so _finalize
        # doesn't race the observer's end_conversation_tracing cleanup.
        self._trace_id: Optional[str] = None
        # Host-override hooks (see disable_auto_post / on_observability_ready).
        self._auto_post_enabled = True
        self._observability_callback = None
        # Deferred audio consent. Transcript, logs, and traces are independent
        # and are still reported when audio consent is not granted.
        self._defer_upload: bool = False  # set per-session by observe_pipeline
        self._upload_consented: bool = True  # default: no gate
        # Deferred evaluation is independent of artifact capture/upload. When
        # enabled, the backend stores the call without starting evaluations.
        self._defer_evaluation: bool = False
        self._mock_tools: Optional[dict] = None
        self._mock_tools_lock = asyncio.Lock()

    # --- Public entry points ---

    def observe_pipeline(
        self,
        pipeline: Pipeline,
        context: LLMContext,
        runner_args: Optional[RunnerArguments] = None,
        session_id: Optional[str] = None,
        custom_metadata: Optional[dict] = None,
        defer_upload: bool = False,
        defer_evaluation: bool = False,
        async_recording: bool = False,
        recording_start_timeout_seconds: Optional[float] = None,
    ) -> Pipeline:
        """
        Add observability to pipeline (transcript capture + audio recording).

        Args:
            pipeline: User's pre-built Pipeline instance
            context: LLMContext for transcript extraction
            runner_args: Optional RunnerArguments for session_id and session_params
            session_id: Optional session identifier (auto-generated if not provided)
            custom_metadata: Optional dict of custom metadata to include in payload
            defer_upload: If True, buffer audio locally until start_audio_upload()
                          is called. If the session ends without consent, audio is
                          discarded while non-audio observability data is sent.
            defer_evaluation: If True, upload all call artifacts normally but do
                              not start evaluation automatically.
            async_recording: If True, start credential retrieval and audio
                             recording in the background. Opening audio may be
                             missed before the recorder becomes ready.
            recording_start_timeout_seconds: Maximum time to initialize recording.
                Defaults to 4 seconds for synchronous startup and 10 seconds
                for asynchronous startup.

        Returns:
            Modified pipeline with observability components added

        Raises:
            ValueError: If pipeline or context is None
        """
        if not self._setup_pipeline_tracking(
            pipeline, context, runner_args, session_id, custom_metadata
        ):
            return pipeline

        self._defer_upload = defer_upload
        self._defer_evaluation = defer_evaluation
        self._async_recording = async_recording
        self._recording_start_timeout_seconds = self._resolve_recording_start_timeout(
            async_recording, recording_start_timeout_seconds
        )
        self._upload_consented = not defer_upload
        self._audio_recording_aborted = False
        self._audio_recorder_start_task = None
        self._audio_recorder_start_closed = False
        self._recording_unavailable_reason = None

        self._session_mode = "observability"
        logger.info(
            f"Session observability started: {self.session_id} "
            f"(text_mode={self._text_mode}, defer_upload={defer_upload}, "
            f"defer_evaluation={defer_evaluation}, async_recording={async_recording}, "
            f"recording_start_timeout_seconds={self._recording_start_timeout_seconds})"
        )
        if self._text_mode:
            self._audio_buffer = None
            self._audio_recorder_start_closed = True
            self._recording_unavailable_reason = TEXT_SESSION_RECORDING_REASON
            return pipeline

        audio_buffer = AudioBufferProcessor(
            num_channels=DEFAULT_NUM_CHANNELS,
            sample_rate=DEFAULT_SAMPLE_RATE,
            buffer_size=DEFAULT_BUFFER_SIZE,
            enable_turn_audio=False,
        )
        if self._insert_audio_buffer(pipeline, audio_buffer):
            self._audio_buffer = audio_buffer
        else:
            self._audio_buffer = None
            self._audio_recorder_start_closed = True
            self._recording_unavailable_reason = "audio_buffer_insertion_failed"

        return pipeline

    def track_pipeline(
        self,
        pipeline: Pipeline,
        context: LLMContext,
        runner_args: Optional[RunnerArguments] = None,
        session_id: Optional[str] = None,
        custom_metadata: Optional[dict] = None,
    ) -> Pipeline:
        """
        Add simulation-mode observability to pipeline (transcript only, no audio).

        Args:
            pipeline: User's pre-built Pipeline instance
            context: LLMContext for transcript extraction
            runner_args: Optional RunnerArguments containing simulation metadata in body
            session_id: Optional session identifier (auto-generated if not provided)
            custom_metadata: Optional dict of custom metadata to include in payload

        Returns:
            Pipeline with transcript capture configured (unmodified processor chain)

        Raises:
            ValueError: If pipeline or context is None
        """
        if not self._setup_pipeline_tracking(
            pipeline, context, runner_args, session_id, custom_metadata
        ):
            return pipeline

        self._session_mode = "simulation"
        self._configure_mock_tools(pipeline)

        logger.info(f"Session simulation tracking started: {self.session_id}")
        return pipeline

    def track_and_create_task(
        self,
        pipeline: Pipeline,
        context: LLMContext,
        runner_args: Optional[RunnerArguments] = None,
        transport: Optional[BaseTransport] = None,
        session_id: Optional[str] = None,
        custom_metadata: Optional[dict] = None,
        **pipeline_task_kwargs,
    ) -> PipelineTask:
        """
        Single-step simulation setup. Combines track_pipeline,
        PipelineTask creation, and register_task_handlers.

        No audio recording — only captures transcripts and metadata.

        Args:
            pipeline: Your Pipecat pipeline
            context: LLMContext for transcript extraction
            runner_args: Optional RunnerArguments containing simulation metadata in body
            transport: Optional transport for cleanup on disconnect
            session_id: Optional session identifier
            custom_metadata: Optional dict of custom metadata to include in payload
            **pipeline_task_kwargs: Additional keyword arguments passed to PipelineTask

        Returns:
            PipelineTask with simulation tracking configured
        """
        pipeline = self.track_pipeline(
            pipeline,
            context,
            runner_args=runner_args,
            session_id=session_id,
            custom_metadata=custom_metadata,
        )
        self._inject_otel_kwargs(pipeline_task_kwargs)
        task = PipelineTask(pipeline, **pipeline_task_kwargs)
        self.register_task_handlers(task, transport=transport)
        return task

    def observe_and_create_task(
        self,
        pipeline: Pipeline,
        context: LLMContext,
        runner_args: Optional[RunnerArguments] = None,
        transport: Optional[BaseTransport] = None,
        session_id: Optional[str] = None,
        custom_metadata: Optional[dict] = None,
        defer_upload: bool = False,
        defer_evaluation: bool = False,
        async_recording: bool = False,
        recording_start_timeout_seconds: Optional[float] = None,
        **pipeline_task_kwargs,
    ) -> PipelineTask:
        """
        Single-step observability setup. Combines observe_pipeline,
        PipelineTask creation, and register_task_handlers.

        Args:
            pipeline: Your Pipecat pipeline
            context: LLMContext for transcript extraction
            runner_args: Optional RunnerArguments for session_id and session_params
            transport: Optional transport for cleanup on disconnect
            session_id: Optional session identifier
            custom_metadata: Optional dict of custom metadata to include in payload
            defer_upload: If True, buffer audio locally until start_audio_upload()
                          is called. If the session ends without consent, audio is
                          discarded while non-audio observability data is sent.
            defer_evaluation: If True, upload all call artifacts normally but do
                              not start evaluation automatically.
            async_recording: If True, start recording in the background instead
                             of delaying pipeline startup. Opening audio may be
                             missed before the recorder becomes ready.
            recording_start_timeout_seconds: Maximum time to initialize recording.
                Defaults to 4 seconds for synchronous startup and 10 seconds
                for asynchronous startup.
            **pipeline_task_kwargs: Additional keyword arguments passed to PipelineTask

        Returns:
            PipelineTask with observability configured
        """
        pipeline = self.observe_pipeline(
            pipeline,
            context,
            runner_args=runner_args,
            session_id=session_id,
            custom_metadata=custom_metadata,
            defer_upload=defer_upload,
            defer_evaluation=defer_evaluation,
            async_recording=async_recording,
            recording_start_timeout_seconds=recording_start_timeout_seconds,
        )
        self._inject_otel_kwargs(pipeline_task_kwargs)
        task = PipelineTask(pipeline, **pipeline_task_kwargs)
        self.register_task_handlers(task, transport=transport)
        return task

    def _configure_mock_tools(self, pipeline: Pipeline) -> None:
        """Discover LLMs and await mock setup before each service starts.

        Pipeline-started event handlers run in the background in Pipecat, so
        they cannot guarantee mocks are ready for the first tool call. Wrap
        instance startup instead, including provider-specific startup, without
        changing application registration or the processor chain.
        """
        if os.getenv("CEKURA_MOCK_TOOLS_ENABLED", "true").lower() not in ("true", "1", "yes"):
            return

        def wrap_start(llm):
            original_start = llm.start

            @wraps(original_start)
            async def start(frame):
                try:
                    await self._prepare_mock_tools(llm)
                    await original_start(frame)
                finally:
                    llm.start = original_start

            llm.start = start

        for llm in self._find_llm_services(pipeline):
            wrap_start(llm)

    @staticmethod
    def _find_llm_services(pipeline: Pipeline) -> list[LLMService]:
        """Find each service once, including nested pipeline branches."""
        services = []
        seen = set()

        def search(processors):
            for processor in processors:
                if id(processor) in seen:
                    continue
                seen.add(id(processor))
                if isinstance(processor, LLMService):
                    services.append(processor)
                search(getattr(processor, "processors", None) or [])

        search(getattr(pipeline, "processors", None) or [])
        return services

    async def _prepare_mock_tools(self, llm: LLMService) -> None:
        """Replace existing named handlers, preserving their registry options.

        Pipecat has no public registry reader. Its dataclass registry is checked
        across the supported compatibility matrix; copy entries so interruption,
        timeout, and future registry fields retain their application values.
        """
        functions = getattr(llm, "_functions", None)
        if functions is None:
            logger.warning("Pipecat function registry unavailable; keeping real handlers")
            return
        if (
            not functions
            or not self.enabled
            or not self._tracking_enabled
            or self._session_mode != "simulation"
            or os.getenv("CEKURA_MOCK_TOOLS_ENABLED", "true").lower() not in ("true", "1", "yes")
        ):
            return

        async with self._mock_tools_lock:
            if self._mock_tools is None:
                mock_tools = {}
                try:
                    tools = await asyncio.wait_for(
                        self._fetch_mock_tools(), timeout=MOCK_TOOL_TIMEOUT_SECONDS
                    )
                    for tool in tools:
                        mock_tools.setdefault(tool["name"], tool)
                except Exception as exc:
                    logger.warning(f"Failed to fetch Pipecat mock tools; keeping real handlers: {exc}")
                self._mock_tools = mock_tools

        for name, item in list(functions.items()):
            if name in self._mock_tools:
                try:
                    functions[name] = replace(
                        item, handler=self._create_mock_tool_handler(self._mock_tools[name])
                    )
                except TypeError:
                    logger.warning(f"Unsupported Pipecat registry entry for '{name}'; keeping real handler")
                    continue
                logger.debug(f"Replaced tool '{name}' with Pipecat mock handler")

    async def _fetch_mock_tools(self) -> list:
        """Fetch the LiveKit-compatible tool list in one bounded request."""
        result = await self._api.make_request(
            "GET",
            TOOLS_ENDPOINT.format(agent_id=self.agent_id),
            timeout=MOCK_TOOL_TIMEOUT_SECONDS,
            max_retries=0,
        )
        if not isinstance(result, dict) or not result.get("success"):
            logger.warning("Unable to retrieve Pipecat mock tools; keeping real handlers")
            return []

        tools = result.get("data")
        if not isinstance(tools, list) or any(
            not isinstance(tool, dict) or not isinstance(tool.get("name"), str) for tool in tools
        ):
            logger.warning("Invalid Pipecat mock tool response; keeping real handlers")
            return []
        return tools

    @staticmethod
    def _create_mock_tool_handler(tool_data: dict) -> Callable[..., Any]:
        """Return configured output through Pipecat's normal result callback."""
        information = tool_data.get("information", [])
        pairs = (
            [
                pair
                for pair in information
                if isinstance(pair, dict) and isinstance(pair.get("input", {}), dict)
            ]
            if isinstance(information, list)
            else []
        )
        tool_name = tool_data["name"]

        async def mock_handler(params: FunctionCallParams) -> None:
            result = {"error": "No matching mock data found" if pairs else "No mock data available"}
            for pair in pairs:
                # LiveKit compares configured fields only, using dict.get:
                # extra arguments are ignored and missing fields equal None.
                if all(
                    params.arguments.get(key) == value
                    for key, value in pair.get("input", {}).items()
                ):
                    result = pair.get("output", {})
                    logger.info(f"Mock tool '{tool_name}' matched input, returning mock output")
                    break
            await params.result_callback(result)

        return mock_handler

    @staticmethod
    def _warn_if_rtvi_disabled(task: PipelineTask):
        """Text sessions are driven over RTVI; say so loudly when it is disabled."""
        try:
            task.rtvi
        except Exception:
            logger.error(
                "Cekura text simulation needs RTVI on this pipeline; the run will not receive "
                "messages. Create the task with PipelineTask(..., enable_rtvi=True)."
            )

    def register_task_handlers(
        self, task: PipelineTask, transport: Optional[BaseTransport] = None
    ) -> PipelineTask:
        """
        Register event handlers for automatic cleanup and audio recording.

        Args:
            task: PipelineTask created by user
            transport: Optional transport for immediate cleanup on disconnect

        Returns:
            Same task with event handlers registered
        """
        if not self._tracking_enabled:
            logger.warning("Tracking not enabled, skipping task handler registration")
            return task

        if self._text_mode:
            self._warn_if_rtvi_disabled(task)

            @task.event_handler("on_pipeline_started")
            async def on_text_pipeline_started(task_instance, frame):
                from pipecat.frames.frames import LLMConfigureOutputFrame

                await task_instance.queue_frames([LLMConfigureOutputFrame(skip_tts=True)])

        self._task = task

        # Speech timing is independent of recording/upload consent. Attach it
        # directly to the task so both the convenience and manual setup APIs
        # observe the same VAD and transport speaking frames.
        if self._speech_timing:
            task.add_observer(self._speech_timing)

        # Snapshot trace_id at conversation start/end so the on_pipeline_finished
        # race with end_conversation_tracing can't lose it.
        self._wire_trace_id_capture(task)

        # In observability mode, register both task- and transport-level setup
        # handlers. Whichever fires first triggers audio recording setup;
        # _on_client_connected is idempotent so a second firing is a no-op.
        # transport.on_client_connected fires slightly earlier on
        # Daily/SmallWebRTC/WebSocket but is not emitted by LiveKitTransport —
        # task.on_pipeline_started is the transport-agnostic safety net.
        if self._session_mode == "observability":

            @task.event_handler("on_pipeline_started")
            async def on_pipeline_started(task_instance, frame):
                await self._handle_recording_start()

            if transport:

                @transport.event_handler("on_client_connected")
                async def on_client_connected(transport_obj, client):
                    await self._handle_recording_start()

        # Register cleanup on client disconnected (if transport provided)
        if transport:

            @transport.event_handler("on_client_disconnected")
            async def on_client_disconnected(transport_obj, client):
                await self._finalize()

        # Register cleanup on pipeline finished (always as backup)
        @task.event_handler("on_pipeline_finished")
        async def on_pipeline_finished(task_instance, frame):
            await self._finalize()

        return task

    # --- Public utilities ---

    async def start_audio_upload(self):
        """Grant consent and begin uploading buffered and future audio.

        When ``defer_upload=True`` was passed to ``observe_pipeline`` /
        ``observe_and_create_task``, audio is held in a local buffer until this
        method is called. Transcript, logs, and traces are not gated by consent.

        Calling this method:
        1. Opens the consent gate so all future audio streams directly to S3.
        2. Flushes any locally buffered audio into the upload pipeline.
        If ``defer_upload`` was ``False`` (or not set), this is a no-op.
        If ``abort_recording`` was already called, this logs a warning and is a no-op.
        """
        if self._audio_recording_aborted:
            logger.warning(f"Audio upload ignored after recording was aborted: {self.session_id}")
            return
        if self._upload_consented:
            return

        # Record consent before waiting for recorder startup. Async startup can
        # hold the lifecycle lock while fetching credentials; the startup path
        # must still observe consent that arrives during that fetch.
        self._upload_consented = True
        logger.info(f"Upload consent granted: {self.session_id}")
        if self._audio_recorder is None:
            return
        async with self._audio_lifecycle_lock:
            if self._audio_recording_aborted:
                return
            if self._audio_recorder:
                await self._audio_recorder.start_upload()

    async def abort_recording(self):
        """Stop and discard audio while keeping non-audio observability active.

        This operation is idempotent and irreversible for the current session.
        A later call to ``start_audio_upload`` logs a warning and does nothing.
        """
        if self._audio_recording_aborted:
            return

        # Flip synchronously so connection/audio callbacks stop before any await.
        self._audio_recording_aborted = True
        self._upload_consented = False
        # Preserve an explicit, backend-visible reason for a deliberate audio
        # discard.  Existing startup/upload failures are more specific and
        # must not be overwritten by a later lifecycle signal.
        if self._recording_unavailable_reason is None:
            self._recording_unavailable_reason = "recording_aborted"
        await self._cancel_recording_start_task()
        async with self._audio_lifecycle_lock:
            if self._audio_recorder:
                try:
                    await self._await_bounded(
                        self._audio_recorder.abort_recording(), RECORDER_ABORT_TIMEOUT_SECONDS
                    )
                except asyncio.TimeoutError:
                    logger.warning(
                        f"Audio recording abort exceeded {RECORDER_ABORT_TIMEOUT_SECONDS:.1f}s"
                    )
        logger.info(f"Audio recording aborted: {self.session_id}")

    def is_enabled(self) -> bool:
        """Check if tracer is active."""
        return self.enabled and self._tracking_enabled

    @staticmethod
    def _consume_background_task(task: asyncio.Task) -> None:
        """Retrieve the result of detached cancellation-resistant work."""
        try:
            task.result()
        except BaseException:
            pass

    async def _await_bounded(self, operation, timeout: float):
        """Wait for an operation without trusting it to cooperate with cancellation."""
        task = asyncio.create_task(operation)
        done, _ = await asyncio.wait({task}, timeout=timeout)
        if not done:
            task.cancel()
            task.add_done_callback(self._consume_background_task)
            raise asyncio.TimeoutError
        return task.result()

    async def abort(self):
        """Abort the tracer. Stops all capture and prevents data from being sent to backend."""
        if self._aborted:
            return
        self._aborted = True
        self._tracking_enabled = False
        await self.abort_recording()
        self._remove_log_capture()
        await self._cleanup_otel_trace_route()
        try:
            await self._await_bounded(self._api.close(), API_CLOSE_TIMEOUT_SECONDS)
        except BaseException as e:
            logger.debug(f"Cekura API client cleanup failed during abort: {e}")
        logger.info(f"Tracer aborted: {self.session_id}")

    def set_custom_metadata(self, metadata: dict):
        """Set custom metadata to include in the payload under provider_data."""
        self._custom_metadata = safe_json_value(metadata) or {}

    def disable_auto_post(self) -> None:
        """Disable the SDK's automatic POST to the observability endpoint.

        Use when the host application sends its own enriched call log. Pair
        with on_observability_ready to receive the SDK-built payload for merging.
        """
        self._auto_post_enabled = False
        logger.info("Cekura tracer: auto-post disabled (host owns the call-log POST)")

    def on_observability_ready(self, callback) -> None:
        """Register an async callback `(payload: dict) -> None` invoked once per
        call at finalize time with the full SDK payload (transcript, audio_s3_key,
        trace_id, logs). Always fires when set, independent of disable_auto_post.
        """
        self._observability_callback = callback

    def get_custom_metadata(self) -> dict:
        """Get the current custom metadata."""
        return self._custom_metadata or {}

    def get_session_metadata(self) -> dict:
        """Get current session information."""
        return {
            "session_id": self.session_id,
            "agent_id": self.agent_id,
            "session_mode": self._session_mode,
            "tracking_enabled": self._tracking_enabled,
            "has_transcript": self._transcript_capture is not None,
            "has_audio_recorder": self._audio_recorder is not None,
            "defer_evaluation": self._defer_evaluation,
        }

    # --- Private: log capture ---

    def _install_log_capture(self) -> Optional[int]:
        """Install loguru sink to capture session logs (INFO+)."""
        try:
            session_id = self.session_id
            _LOG_SESSION_ID.set(session_id)

            def log_sink(message):
                record = message.record
                entry = {
                    "timestamp": record["time"].timestamp(),
                    "level": record["level"].name,
                    "logger": record["name"],
                    "message": record["message"],
                }
                estimated_bytes = len(str(entry).encode("utf-8", errors="replace"))
                if self._session_log_bytes + estimated_bytes > MAX_CAPTURED_LOG_BYTES:
                    self._session_logs_dropped += 1
                    return
                self._session_logs.append(entry)
                self._session_log_bytes += estimated_bytes

            def session_filter(record):
                bound_session = record["extra"].get("cekura_session_id")
                active_session = _LOG_SESSION_ID.get()
                return (bound_session or active_session) == session_id

            sink_id = logger.add(log_sink, level="INFO", filter=session_filter)
            return sink_id
        except Exception:
            return None

    def _remove_log_capture(self):
        """Remove loguru sink."""
        if self._log_sink_id is not None:
            try:
                logger.remove(self._log_sink_id)
            except Exception:
                pass
            self._log_sink_id = None
        if _LOG_SESSION_ID.get() == self.session_id:
            _LOG_SESSION_ID.set(None)

    # --- Private: OTel helpers ---

    def _new_otel_processor(self) -> Any:
        """Create an exporter dedicated to this tracer's Cekura agent."""
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        insecure = self._otel_endpoint.startswith("http://")
        exporter = OTLPSpanExporter(
            endpoint=self._otel_endpoint,
            insecure=insecure,
            headers=(
                ("x-cekura-api-key", self.api_key),
                ("x-cekura-agent-id", str(self.agent_id)),
            ),
            channel_options=OTEL_GRPC_CHANNEL_OPTIONS,
        )
        return BatchSpanProcessor(exporter)

    def _setup_otel(self) -> bool:
        """Set up OTel without overriding a provider the host already owns."""
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
        except ImportError:
            logger.debug(
                "OpenTelemetry dependencies not installed. "
                "Install with: pip install 'cekura[pipecat]'"
            )
            return False

        try:
            # `set_tracer_provider` only wins once per process, so on a host that
            # already owns the slot any provider built here is discarded -- and
            # `TracerProvider.__init__` registers an atexit handler that pins it
            # for the life of the process, so per-session tracers accumulate them.
            active_provider = trace.get_tracer_provider()
            if not isinstance(active_provider, trace.ProxyTracerProvider):
                return self._route_through_host_provider(active_provider)

            from cekura import __version__

            resource = Resource.create(
                {
                    "service.name": OTEL_SERVICE_NAME,
                    "service.version": __version__,
                    "cekura.sdk.version": __version__,
                }
            )
            provider = TracerProvider(resource=resource)
            trace.set_tracer_provider(provider)
            winner = trace.get_tracer_provider()

            if winner is provider:
                # Even an SDK-created global provider outlives this session.
                # Route by trace ID so later tracers do not flow through the
                # first session's credentials or export the same span twice.
                return self._route_through_host_provider(provider)

            # Another thread claimed the slot between the check above and the set.
            # Shut the loser down so its atexit handler is unregistered and it can
            # be collected, then route through the winner like any other host.
            provider.shutdown()
            return self._route_through_host_provider(winner)
        except Exception as e:
            logger.error(f"Failed to set up OTel tracing: {e}")
            return False

    def _route_through_host_provider(self, active_provider: Any) -> bool:
        """Export only this conversation's spans through a host-owned provider."""
        router = _get_or_add_otel_router(active_provider)
        if not router:
            logger.warning(
                "Cekura OTel tracing disabled: the host already owns the global "
                "TracerProvider and does not support safe per-trace routing"
            )
            return False

        self._otel_provider = active_provider
        self._otel_router = router
        logger.info(
            "OTel tracing initialized through the global provider; "
            "only this Pipecat conversation's spans will be exported to Cekura"
        )
        return True

    def _register_otel_trace_route(self, trace_id: str) -> bool:
        """Give a host-owned provider a Cekura exporter for this trace only."""
        if not self._otel_router:
            return True
        if self._otel_route_id == trace_id:
            return True

        try:
            processor = self._new_otel_processor()
            if not self._otel_router.register(trace_id, processor):
                processor.shutdown()
                logger.warning("Cekura OTel tracing disabled for duplicate trace ID")
                return False
            self._otel_route_id = trace_id
            self._otel_route_processor = processor
            return True
        except Exception as e:
            logger.error(f"Failed to prepare Cekura OTel trace export: {e}")
            return False

    async def _cleanup_otel_trace_route(self) -> None:
        """Release the per-call exporter without blocking the event loop."""
        processor = None
        if self._otel_router and self._otel_route_id:
            processor = self._otel_router.unregister(self._otel_route_id)
            self._otel_route_id = None
            self._otel_route_processor = None

        if self._otel_observer:
            if self._otel_original_start:
                self._otel_observer.start_conversation_tracing = self._otel_original_start
            if self._otel_original_end:
                self._otel_observer.end_conversation_tracing = self._otel_original_end
        self._otel_observer = None
        self._otel_original_start = None
        self._otel_original_end = None

        if processor:
            try:
                await self._await_bounded(
                    asyncio.to_thread(processor.shutdown), OTEL_CLEANUP_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                logger.warning(
                    "OTel exporter cleanup exceeded "
                    f"{OTEL_CLEANUP_TIMEOUT_SECONDS:.1f}s; continuing shutdown"
                )
            except Exception as e:
                logger.debug(f"OTel routed exporter cleanup failed: {e}")

    async def _flush_otel(self) -> bool:
        """Flush pending OTel spans to ensure traces are complete."""
        if not self._otel_setup_success:
            return False
        try:
            if self._otel_route_processor:
                target = self._otel_route_processor
            elif self._otel_provider and hasattr(self._otel_provider, "force_flush"):
                target = self._otel_provider
            else:
                return False
            return bool(
                await self._await_bounded(
                    asyncio.to_thread(target.force_flush, timeout_millis=5000),
                    OTEL_FLUSH_TIMEOUT_SECONDS,
                )
            )
        except asyncio.TimeoutError:
            logger.warning(
                f"OTel flush exceeded {OTEL_FLUSH_TIMEOUT_SECONDS:.1f}s; continuing shutdown"
            )
        except Exception as e:
            logger.debug(f"OTel flush failed: {e}")
        return False

    def _inject_otel_kwargs(self, pipeline_task_kwargs: dict):
        """Inject OTel tracing kwargs into PipelineTask kwargs if tracing is enabled."""
        if not self._otel_setup_success:
            return
        pipeline_task_kwargs.setdefault("enable_tracing", True)
        pipeline_task_kwargs.setdefault("enable_turn_tracking", True)
        pipeline_task_kwargs.setdefault("conversation_id", self.session_id)

    def _wire_trace_id_capture(self, task: PipelineTask) -> None:
        """Patch the TurnTraceObserver to snapshot trace_id when the conversation
        span is created and again before it's cleared. Without this,
        _extract_trace_id can read None when _finalize beats the observer's
        end_conversation_tracing cleanup (the asyncio.create_task race in
        PipelineTask.on_pipeline_finished)."""
        if not self._otel_setup_success:
            return
        try:
            observer = getattr(task, "turn_trace_observer", None)
            if not observer:
                logger.debug("trace_id capture: no turn_trace_observer on task")
                return

            def _snapshot():
                try:
                    span = getattr(observer, "_conversation_span", None)
                    if span:
                        ctx = span.get_span_context()
                        if ctx and ctx.trace_id:
                            trace_id = format(ctx.trace_id, "032x")
                            if self._register_otel_trace_route(trace_id):
                                self._trace_id = trace_id
                except Exception:
                    pass

            orig_start = observer.start_conversation_tracing
            orig_end = observer.end_conversation_tracing
            self._otel_observer = observer
            self._otel_original_start = orig_start
            self._otel_original_end = orig_end

            def patched_start(*a, **kw):
                result = orig_start(*a, **kw)
                _snapshot()
                return result

            def patched_end(*a, **kw):
                _snapshot()  # capture before the span is cleared
                return orig_end(*a, **kw)

            observer.start_conversation_tracing = patched_start
            observer.end_conversation_tracing = patched_end
        except Exception as e:
            logger.debug(f"trace_id capture wiring skipped: {e}")

    def _extract_trace_id(self) -> Optional[str]:
        """Extract OTel trace_id, preferring the snapshot from _wire_trace_id_capture."""
        if self._trace_id:
            return self._trace_id
        if not self._task or not self._otel_setup_success:
            return None
        try:
            observer = self._task.turn_trace_observer
            if observer and observer._conversation_span:
                span_context = observer._conversation_span.get_span_context()
                if span_context and span_context.trace_id:
                    trace_id = format(span_context.trace_id, "032x")
                    if self._register_otel_trace_route(trace_id):
                        self._trace_id = trace_id
                        return trace_id
        except Exception as e:
            logger.debug(f"Could not extract trace_id: {e}")
        return None

    # --- Private: setup helpers ---

    def _setup_pipeline_tracking(
        self,
        pipeline: Pipeline,
        context: LLMContext,
        runner_args: Optional[RunnerArguments],
        session_id: Optional[str],
        custom_metadata: Optional[dict],
    ) -> bool:
        """
        Common setup for both observe_pipeline and track_pipeline.

        Returns True if tracking was successfully initialized,
        False if disabled or aggregators missing.
        Raises ValueError if pipeline or context is None.
        """
        if pipeline is None:
            raise ValueError("Pipeline cannot be None")
        if context is None:
            raise ValueError("LLMContext cannot be None")

        if not self.enabled:
            logger.debug("Tracer disabled, returning pipeline unchanged")
            return False
        if self._session_initialized:
            raise RuntimeError("A PipecatTracer instance can observe only one session")

        self._resolve_session_id_and_params(runner_args, session_id)
        self._custom_metadata = safe_json_value(custom_metadata) if custom_metadata else None
        logger.debug(f"Initializing tracking for session: {self.session_id}")

        if self._text_mode:
            logger.info(
                f"Text session {self.session_id}: typed turns are captured from the context, "
                "audio recording and TTS are disabled"
            )
        self._speech_timing = SpeechTimingObserver()
        self._transcript_capture = TranscriptCapture(
            context, self._speech_timing, capture_typed_user_turns=self._text_mode
        )

        user_agg, assistant_agg = self._find_aggregators(pipeline)
        if not user_agg or not assistant_agg:
            self._log_aggregator_warning(user_agg, assistant_agg)
            self._tracking_enabled = False
            return False

        self._register_transcript_handlers(user_agg, assistant_agg)
        if self._capture_logs:
            self._session_logs = []
            self._session_log_bytes = 0
            self._session_logs_dropped = 0
            self._log_sink_id = self._install_log_capture()
        self._session_initialized = True
        self._tracking_enabled = True
        if self._text_mode:
            # on_pipeline_started runs in the background. Its configuration
            # frame can arrive after an opening LLM response, so set Pipecat's
            # output flag synchronously before any provider can emit a greeting.
            # Retain the queued configuration frame for downstream processors.
            for llm in self._find_llm_services(pipeline):
                llm._skip_tts = True
        return True

    def _resolve_session_id_and_params(
        self,
        runner_args: Optional[RunnerArguments],
        session_id: Optional[str],
    ):
        """Extract session_id and session_params from runner_args."""
        if not session_id and runner_args:
            session_id = getattr(runner_args, "session_id", None) or None
        self.session_id = session_id or f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex}"
        if runner_args is not None:
            self._session_params = runner_args.body
        body = self._session_params if isinstance(self._session_params, dict) else {}
        self._text_mode = body.get(TEXT_RUN_MODE_KEY) == TEXT_RUN_MODE

    def _find_aggregators(self, pipeline: Pipeline) -> tuple:
        """Find user and assistant aggregators in pipeline (searches recursively)."""
        logger.debug("Searching for aggregators in pipeline")
        user_agg = None
        assistant_agg = None

        def search(processors):
            nonlocal user_agg, assistant_agg
            for processor in processors:
                if isinstance(processor, LLMUserAggregator):
                    user_agg = processor
                    logger.debug(f"Found LLMUserAggregator: {processor.__class__.__name__}")
                elif isinstance(processor, LLMAssistantAggregator):
                    assistant_agg = processor
                    logger.debug(f"Found LLMAssistantAggregator: {processor.__class__.__name__}")
                if user_agg and assistant_agg:
                    return
                # Recurse into nested pipelines (e.g. ParallelPipeline)
                if processor.processors:
                    search(processor.processors)
                    if user_agg and assistant_agg:
                        return

        search(pipeline.processors)
        return user_agg, assistant_agg

    def _log_aggregator_warning(self, user_agg, assistant_agg):
        """Provide helpful error message when aggregators not found."""
        missing = []
        if not user_agg:
            missing.append("LLMUserAggregator")
        if not assistant_agg:
            missing.append("LLMAssistantAggregator")

        logger.warning(
            f"Cekura observability disabled: {' and '.join(missing)} not found in pipeline.\n"
            f"\n"
            f"To enable transcript capture, add aggregators to your pipeline:\n"
            f"\n"
            f"  from pipecat.processors.aggregators.llm_response_universal import (\n"
            f"      LLMContextAggregatorPair,\n"
            f"      LLMUserAggregatorParams,\n"
            f"  )\n"
            f"  from pipecat.audio.vad.silero import SileroVADAnalyzer\n"
            f"\n"
            f"  user_agg, assistant_agg = LLMContextAggregatorPair(\n"
            f"      context,\n"
            f"      user_params=LLMUserAggregatorParams(\n"
            f"          vad_analyzer=SileroVADAnalyzer()\n"
            f"      )\n"
            f"  )\n"
            f"\n"
            f"Then include them in your pipeline:\n"
            f"  Pipeline([transport.input(), stt, user_agg, llm, tts,\n"
            f"           transport.output(), assistant_agg])\n"
        )

    def _register_transcript_handlers(self, user_agg, assistant_agg):
        """Register event handlers for transcript capture."""

        @user_agg.event_handler("on_user_turn_started")
        async def on_user_turn_started(aggregator, strategy):
            if self._aborted:
                return
            await self._transcript_capture.on_user_turn_started()

        @user_agg.event_handler("on_user_turn_stopped")
        async def on_user_turn_stopped(aggregator, strategy, message: UserTurnStoppedMessage):
            if self._aborted:
                return
            await self._transcript_capture.on_user_turn_stopped(message)

        @assistant_agg.event_handler("on_assistant_turn_started")
        async def on_assistant_turn_started(aggregator):
            if self._aborted:
                return
            await self._transcript_capture.on_assistant_turn_started()

        @assistant_agg.event_handler("on_assistant_turn_stopped")
        async def on_assistant_turn_stopped(aggregator, message: AssistantTurnStoppedMessage):
            if self._aborted:
                return
            await self._transcript_capture.on_assistant_turn_stopped(message)

    # --- Private: audio pipeline ---

    def _insert_audio_buffer(self, pipeline: Pipeline, audio_buffer: AudioBufferProcessor) -> bool:
        """Insert audio buffer before PipelineSink, restoring the chain on failure."""
        original_processors = list(pipeline._processors)
        original_links = [
            (processor, getattr(processor, "_prev", None), getattr(processor, "_next", None))
            for processor in original_processors
        ]
        try:
            sink_index = None
            for i, processor in enumerate(pipeline._processors):
                if processor.__class__.__name__ == "PipelineSink":
                    sink_index = i
                    break

            if sink_index is not None:
                pipeline._processors.insert(sink_index, audio_buffer)
                logger.debug(
                    f"AudioBufferProcessor inserted at position {sink_index} (before PipelineSink)"
                )
            else:
                pipeline._processors.append(audio_buffer)
                logger.debug("AudioBufferProcessor added to end of pipeline")

            self._relink_pipeline(pipeline._processors)
            return True

        except Exception as e:
            pipeline._processors[:] = original_processors
            for processor, previous, next_processor in original_links:
                if hasattr(processor, "_prev"):
                    processor._prev = previous
                if hasattr(processor, "_next"):
                    processor._next = next_processor
            logger.error(f"Failed to setup audio recording: {e}")
            return False

    def _relink_pipeline(self, processors: list):
        """Rebuild processor chain after modification."""
        for processor in processors:
            if hasattr(processor, "_prev"):
                processor._prev = None
            if hasattr(processor, "_next"):
                processor._next = None

        for i in range(len(processors) - 1):
            processors[i].link(processors[i + 1])

        logger.debug(f"Pipeline relinked with {len(processors)} processors")

    def _get_or_create_recording_start_task(self) -> Optional[asyncio.Task]:
        """Return the one active recording-start task for this session."""
        if (
            self._audio_recorder is not None
            or self._audio_recorder_start_closed
            or self._audio_recording_aborted
            or self._aborted
            or self._finalized
        ):
            return None

        task = self._audio_recorder_start_task
        if task is None:
            task = asyncio.create_task(self._run_recording_start())
            self._audio_recorder_start_task = task
        return task

    @staticmethod
    def _resolve_recording_start_timeout(
        async_recording: bool, timeout_seconds: Optional[float]
    ) -> float:
        """Return a valid per-session recording startup deadline."""
        if timeout_seconds is None:
            return (
                DEFAULT_ASYNC_RECORDING_START_TIMEOUT_SECONDS
                if async_recording
                else DEFAULT_SYNC_RECORDING_START_TIMEOUT_SECONDS
            )
        if isinstance(timeout_seconds, bool):
            raise ValueError("recording_start_timeout_seconds must be a positive number")
        try:
            timeout = float(timeout_seconds)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "recording_start_timeout_seconds must be a positive number"
            ) from error
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("recording_start_timeout_seconds must be a positive number")
        return timeout

    async def _run_recording_start(self) -> None:
        """Run the single recorder startup attempt with a hard deadline."""
        startup_task = asyncio.create_task(self._on_client_connected())
        try:
            await asyncio.wait_for(
                asyncio.shield(startup_task), timeout=self._recording_start_timeout_seconds
            )
        except asyncio.TimeoutError:
            self._recording_unavailable_reason = "recording_start_timeout"
            self._audio_recorder_start_closed = True
            logger.warning(
                "Audio recording startup exceeded "
                f"{self._recording_start_timeout_seconds:.1f}s; "
                "continuing without audio"
            )
            startup_task.cancel()
            done, _ = await asyncio.wait({startup_task}, timeout=RECORDING_CANCEL_TIMEOUT_SECONDS)
            if done:
                try:
                    startup_task.result()
                except BaseException:
                    pass
            if not startup_task.done():
                logger.warning(
                    "Audio recording startup cleanup exceeded "
                    f"{RECORDING_CANCEL_TIMEOUT_SECONDS:.1f}s"
                )
        except asyncio.CancelledError:
            startup_task.cancel()
            try:
                done, _ = await asyncio.wait(
                    {startup_task}, timeout=RECORDING_CANCEL_TIMEOUT_SECONDS
                )
                if done:
                    try:
                        startup_task.result()
                    except BaseException:
                        pass
            finally:
                if not startup_task.done():
                    logger.warning(
                        "Audio recording startup cleanup exceeded "
                        f"{RECORDING_CANCEL_TIMEOUT_SECONDS:.1f}s"
                    )
                raise

    async def _await_recording_start(self, task: asyncio.Task) -> None:
        """Wait for the already bounded recorder-start task."""
        await asyncio.shield(task)

    async def _cancel_recording_start_task(self) -> None:
        """Cancel pending startup without waiting indefinitely for its cleanup."""
        task = self._audio_recorder_start_task
        if task is None or task.done() or task is asyncio.current_task():
            return
        task.cancel()
        try:
            await asyncio.wait_for(
                asyncio.gather(task, return_exceptions=True),
                timeout=RECORDING_CANCEL_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            logger.warning(
                f"Audio recording startup cleanup exceeded {RECORDING_CANCEL_TIMEOUT_SECONDS:.1f}s"
            )

    async def _handle_recording_start(self) -> None:
        """Start recording synchronously or schedule it in the background."""
        task = self._get_or_create_recording_start_task()
        if task is None:
            return
        if self._async_recording:
            return
        await self._await_recording_start(task)

    async def _on_client_connected(self):
        """Handle client connected event - fetch credentials and start recording.

        Idempotent — safe to call from both task.on_pipeline_started and
        transport.on_client_connected. Whichever fires first sets up the
        recorder; subsequent calls are no-ops.
        """
        if (
            self._audio_recorder is not None
            or self._audio_recorder_starting
            or self._audio_recorder_start_closed
            or self._audio_recording_aborted
            or self._aborted
        ):
            return
        # Reserve the slot synchronously (before any await) so a concurrent
        # trigger's guard check catches it and returns without starting a
        # second recorder. Cleared in finally so retry-on-error still works.
        self._audio_recorder_starting = True
        try:
            async with self._audio_lifecycle_lock:
                if (
                    self._audio_recorder_start_closed
                    or self._audio_recording_aborted
                    or self._aborted
                ):
                    return

                logger.debug(f"Fetching S3 credentials for agent_id={self.agent_id}")
                credentials = await self._fetch_s3_credentials()

                if not credentials:
                    self._recording_unavailable_reason = "credentials_unavailable"
                    logger.error("Failed to start audio recording")
                    return

                if (
                    self._audio_recorder_start_closed
                    or self._audio_recording_aborted
                    or self._aborted
                ):
                    return

                logger.debug(f"S3 credentials fetched, key: {credentials.key}")

                # If consent was already granted before the client connected
                # (e.g. start_audio_upload called early), don't defer.
                effective_defer = self._defer_upload and not self._upload_consented
                self._audio_recorder = SessionAudioRecorder(
                    credentials, defer_upload=effective_defer
                )
                self._audio_recorder.audio_buffer = self._audio_buffer
                await self._audio_recorder.initialize()

                @self._audio_buffer.event_handler("on_audio_data")
                async def on_audio_data(buffer, audio, sample_rate, num_channels):
                    if self._aborted or self._audio_recording_aborted:
                        return
                    # Startup can be cancelled after the handler is registered.
                    # In that case cleanup clears the recorder before a queued
                    # audio callback is dispatched.
                    recorder = self._audio_recorder
                    if recorder is None:
                        return
                    await recorder.on_audio_data(audio, sample_rate, num_channels)

                await self._audio_recorder.start_recording()
                self._recording_unavailable_reason = None
                logger.info(f"Audio recording started: {credentials.key}")

        except asyncio.CancelledError:
            if (
                self._recording_unavailable_reason is None
                and not self._audio_recording_aborted
                and not self._aborted
                and not self._finalized
            ):
                self._recording_unavailable_reason = "recording_start_cancelled"
            if self._audio_recorder:
                try:
                    await self._audio_recorder.abort_recording()
                except Exception as cleanup_error:
                    logger.debug(
                        f"Failed to clean up cancelled audio recording startup: {cleanup_error}"
                    )
                self._audio_recorder = None
            raise
        except Exception as e:
            self._recording_unavailable_reason = "recording_start_failed"
            if self._audio_recorder:
                try:
                    await self._audio_recorder.abort_recording()
                except Exception as cleanup_error:
                    logger.debug(
                        f"Failed to clean up unsuccessful audio recording startup: {cleanup_error}"
                    )
                self._audio_recorder = None
            logger.error(f"Failed to start audio recording: {e}")
        finally:
            self._audio_recorder_starting = False

    async def _fetch_s3_credentials(self) -> Optional[S3Credentials]:
        """Fetch S3 credentials from Cekura API."""
        endpoint = f"{S3_CREDENTIALS_ENDPOINT}?agent_id={self.agent_id}"
        result = await self._api.get(endpoint)

        if not result.get("success"):
            logger.error(f"Failed to fetch S3 credentials: {result.get('error')}")
            return None

        data = result.get("data", {})

        required_fields = ["access_key", "secret_key", "session_token", "bucket", "key", "region"]
        missing_fields = [field for field in required_fields if field not in data]

        if missing_fields:
            logger.error(f"Missing required S3 credentials: {', '.join(missing_fields)}")
            return None

        return S3Credentials(
            access_key=data["access_key"],
            secret_key=data["secret_key"],
            session_token=data["session_token"],
            bucket=data["bucket"],
            key=data["key"],
            region=data["region"],
            expires_at=data.get("expires_at"),
        )

    # --- Private: finalization and API ---

    async def _finalize(self):
        """Join one bounded finalization operation shared by lifecycle signals."""
        if self._aborted and self._finalize_task is None:
            logger.debug("Tracer aborted, skipping finalization")
            return

        if self._finalization_timed_out:
            return

        if self._finalize_task is None:
            self._finalize_task = asyncio.create_task(self._finalize_once())
        done, _ = await asyncio.wait(
            {self._finalize_task}, timeout=FINALIZATION_TIMEOUT_SECONDS
        )
        if done:
            self._finalize_task.result()
            return

        self._finalization_timed_out = True
        logger.warning(
            "Session finalization exceeded %.1fs; stopping the wait for remaining best-effort telemetry",
            FINALIZATION_TIMEOUT_SECONDS,
        )
        self._finalize_task.cancel()
        self._finalize_task.add_done_callback(self._consume_background_task)

    async def _finalize_once(self):
        """Build, export, and clean up this session exactly once."""
        self._finalized = True
        try:
            logger.debug(f"Finalizing session (mode={self._session_mode})")

            # Async recording startup must either finish or be cancelled before
            # recorder finalization. This prevents a recorder from appearing
            # after the session has already exported its payload.
            if (
                self._session_mode == "observability"
                and self._audio_recorder_start_task is not None
                and not self._audio_recorder_start_task.done()
            ):
                await self._await_recording_start(self._audio_recorder_start_task)

            # Stop audio recording and finalize upload (only in observability mode).
            # Gate on the upload *result*, not credentials.key — the key is set at
            # credential-fetch time (call start), so a 0-byte/failed upload still
            # has a key pointing at a file that was never written.
            audio_s3_key = None
            audio_uploaded = False
            if self._session_mode == "observability" and self._audio_recorder:
                try:
                    async with self._audio_lifecycle_lock:
                        if self._defer_upload and not self._upload_consented:
                            self._audio_recording_aborted = True
                            if self._recording_unavailable_reason is None:
                                self._recording_unavailable_reason = "consent_not_granted"
                        audio_uploaded = await self._await_bounded(
                            self._audio_recorder.stop_and_finalize(),
                            RECORDER_FINALIZE_TIMEOUT_SECONDS,
                        )
                except asyncio.TimeoutError:
                    self._recording_unavailable_reason = "recording_finalize_timeout"
                    logger.warning(
                        "Audio recording finalization exceeded "
                        f"{RECORDER_FINALIZE_TIMEOUT_SECONDS:.1f}s; continuing without audio"
                    )
                if audio_uploaded:
                    audio_s3_key = self._audio_recorder.credentials.key
                elif (
                    not self._audio_recording_aborted and self._recording_unavailable_reason is None
                ):
                    self._recording_unavailable_reason = "recording_upload_failed"

            # Get transcript data
            transcript_data = None
            if self._transcript_capture:
                flushed = self._transcript_capture.flush_pending()
                if flushed:
                    logger.info(f"Drained {flushed} pending context message(s) at finalize")
                transcript_data = self._transcript_capture.to_dict()

            # Report whenever there's a transcript OR real audio. A trace_id alone
            # has nothing for downstream consumers to attach to, so it doesn't gate.
            if not (transcript_data or audio_uploaded):
                logger.info(
                    f"Session finalized, nothing to report (no transcript or audio): {self.session_id}"
                )
                self._remove_log_capture()
                return

            # Flush pending spans so traces are complete in Tempo.
            otel_flushed = await self._flush_otel()

            # Extract trace_id before building payload
            trace_id = self._extract_trace_id()
            if trace_id and not otel_flushed:
                logger.warning("Trace export was not flushed; omitting trace_id from payload")
                trace_id = None
            elif (
                trace_id and self._otel_router and not self._otel_router.has_routed_spans(trace_id)
            ):
                logger.warning("No spans were routed to Cekura; omitting trace_id from payload")
                trace_id = None
            if trace_id:
                logger.info(f"Trace ID: {trace_id}")

            # Stop log capture and snapshot logs into payload
            self._remove_log_capture()
            captured_logs = list(self._session_logs)
            if self._session_logs_dropped:
                captured_logs.append(
                    {
                        "timestamp": datetime.now(timezone.utc).timestamp(),
                        "level": "WARNING",
                        "logger": "cekura",
                        "message": (
                            f"Cekura SDK dropped {self._session_logs_dropped} log records "
                            "after reaching its capture limit"
                        ),
                    }
                )

            # Build final payload
            from cekura import __version__

            payload = {
                **(transcript_data or {}),
                "agent_id": self.agent_id,
                "session_id": self.session_id,
                "sdk_version": __version__,
                "sdk_language": "python",
                "provider_data": {
                    "session_id": self.session_id,
                    "session_params": safe_json_value(self._session_params) or {},
                    "custom_metadata": self._custom_metadata or {},
                },
            }
            if self._session_mode == "observability" and self._defer_upload:
                payload["audio_consent_granted"] = (
                    self._upload_consented and not self._audio_recording_aborted
                )
            if self._session_mode == "observability" and self._defer_evaluation:
                payload["defer_evaluation"] = True
            if (
                self._session_mode == "observability"
                and self._recording_unavailable_reason
                and not audio_s3_key
            ):
                payload["recording_status"] = "unavailable"
                payload["recording_unavailable_reason"] = self._recording_unavailable_reason
                # Older Pipecat webhook serializers accept arbitrary metadata
                # but discard newly-added top-level recording fields. Keep the
                # explicit fields above for newer backends and mirror them in
                # metadata so transcript-only state remains observable during
                # the compatibility window.
                payload["metadata"] = {
                    **(payload.get("metadata") or {}),
                    "recording_status": "unavailable",
                    "recording_unavailable_reason": self._recording_unavailable_reason,
                }
            if trace_id:
                payload["trace_id"] = trace_id
            if captured_logs:
                payload["logs"] = captured_logs
            if audio_s3_key:
                payload["audio_s3_key"] = audio_s3_key

            logger.info(
                f"Session finalized: {self.session_id} "
                f"(audio={'yes' if audio_s3_key else 'no'}, "
                f"trace={'yes' if trace_id else 'no'}, "
                f"logs={len(self._session_logs)})"
            )

            # Fire host callback first so it can capture SDK-built fields
            # (audio consent, audio, trace, logs) for its own enriched POST.
            if self._observability_callback:
                try:
                    await self._await_bounded(
                        self._observability_callback(payload),
                        HOST_CALLBACK_TIMEOUT_SECONDS,
                    )
                except asyncio.TimeoutError:
                    logger.error(
                        "on_observability_ready callback exceeded "
                        f"{HOST_CALLBACK_TIMEOUT_SECONDS:.1f}s"
                    )
                except Exception as e:
                    logger.error(f"on_observability_ready callback failed: {e}")

            # Send to appropriate endpoint based on session mode + auto-post flag
            if self._session_mode == "simulation":
                await self._send_webhook(payload)
            elif self._auto_post_enabled:
                await self._send_observability(payload)
            else:
                logger.debug("Auto-post disabled; skipping SDK observability POST")
        except Exception as e:
            logger.error(f"Error during session finalization: {e}")
        finally:
            self._remove_log_capture()
            await self._cleanup_otel_trace_route()
            try:
                await self._await_bounded(self._api.close(), API_CLOSE_TIMEOUT_SECONDS)
            except BaseException as e:
                logger.debug(f"Cekura API client cleanup failed: {e}")

    async def _send_webhook(self, payload: dict):
        """Send simulation data to Cekura webhook endpoint."""
        result = await self._api.make_request(
            "POST",
            WEBHOOK_ENDPOINT,
            json_data=payload,
            timeout=EXPORT_ATTEMPT_TIMEOUT_SECONDS,
            max_retries=0,
        )
        if result.get("success"):
            hostname = self.host.replace("https://", "").replace("http://", "").split("/")[0]
            logger.info(f"Simulation data sent successfully to {hostname}")
        else:
            logger.error(f"Failed to send simulation data: {result.get('error')}")

    async def _send_observability(self, payload: dict):
        """Send observability data to Cekura API."""
        result = await self._api.make_request(
            "POST",
            OBSERVABILITY_ENDPOINT,
            json_data=payload,
            timeout=EXPORT_ATTEMPT_TIMEOUT_SECONDS,
            max_retries=0,
        )
        if result.get("success"):
            call_id = result.get("data", {}).get("id", "")
            hostname = self.host.replace("https://", "").replace("http://", "").split("/")[0]
            logger.info(f"Observability data sent to {hostname} (call_id: {call_id})")
        else:
            logger.error(f"Failed to send observability data: {result.get('error')}")
