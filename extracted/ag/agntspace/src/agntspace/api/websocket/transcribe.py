"""WebSocket handler for streaming (pseudo-real-time) voice transcription.

Protocol (bidirectional, one session = one utterance):

Client → server:
  - Binary frames: raw audio chunks from MediaRecorder, in the order
    produced. The first chunk MUST contain the container header (WebM
    EBML / MP4 moov atom) so that the accumulated buffer decodes as a
    valid media file — this is how MediaRecorder.start(timeslice) emits
    data and we rely on it.
  - Text frame ``{"type": "done"}`` — client stopped recording. Server
    runs one final transcription on the full buffer and sends a
    ``final`` message, then closes.
  - Text frame ``{"type": "cancel"}`` — discard buffer without
    transcribing.

Server → client:
  - ``{"type": "ready"}`` — after accept, indicates the handler is
    ready to receive audio.
  - ``{"type": "interim", "text": "..."}`` — partial transcription
    computed from the buffer so far. Sent at most every interim
    interval (default 0.6s; tunable via the voice-conversation skill's
    voice.yaml ``stt.interim_interval_seconds``).
  - ``{"type": "final",   "text": "..."}`` — last transcription after
    ``done`` was received. Always the last server message before close.
  - ``{"type": "error",   "detail": "..."}`` — fatal error; the socket
    is closed after sending.

Design:

- faster-whisper has NO streaming API — it's an utterance model. We
  simulate streaming by re-running the model on the GROWING buffer
  every interim interval. This wastes CPU (the head of the buffer is transcribed
  repeatedly) but is simple and produces monotonically improving
  interim text. For utterances under 30s (the realistic chat-input
  case) the waste is acceptable.
- We serialise transcription calls with an asyncio.Lock so multiple
  concurrent scheduler ticks don't stack up on top of each other.
- If the model isn't installed we send one error and close — there's
  no cloud fallback in the streaming path (OpenAI's API isn't cheap
  or fast enough to call once per second).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import WebSocket, WebSocketDisconnect

# Dedicated bounded pool for streaming transcription. Isolated from the global
# asyncio.to_thread pool because cancel-on-done abandons still-running CPU-bound
# whisper workers — bounding them to 2 keeps a rapid voice session from
# saturating the shared pool (which would stall ALL blocking ops app-wide).
# 2 = an in-flight interim + its superseding final can overlap; more isn't
# useful for a single utterance. Module-level so it's shared across sessions.
_STT_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="stt-stream")


class suppress_ws_errors(contextlib.suppress):
    """Suppress common errors when talking to an already-closed WebSocket."""

    def __init__(self) -> None:
        super().__init__(Exception)

log = logging.getLogger(__name__)

# Minimum wall-clock gap between interim model calls. Lower = fresher
# interim text but more CPU burn. 0.6s feels genuinely live during normal
# dictation; the asyncio.Lock guarantees we never stack ticks even if a
# single transcription pass takes longer than the interval. Engine default —
# overridable via voice.yaml `stt.interim_interval_seconds` (see
# _resolve_interim_interval).
_INTERIM_INTERVAL = 0.6  # arch:deterministic — engine fallback; strategy in voice.yaml


def _resolve_interim_interval(websocket: WebSocket) -> float:
    """Interim cadence from the voice-conversation skill's voice.yaml
    ``stt.interim_interval_seconds``, clamped to a sane [0.2, 5.0] window.
    Fail-soft: any error returns the engine default."""
    try:
        skills = getattr(websocket.app.state, "skills", None)
        if skills is None:
            return _INTERIM_INTERVAL
        data = skills.load_skill_config_file("voice-conversation", "voice.yaml")
        raw = ((data or {}).get("stt") or {}).get("interim_interval_seconds")
        if raw is None:
            return _INTERIM_INTERVAL
        return min(5.0, max(0.2, float(raw)))
    except Exception:  # noqa: BLE001 — config read is best-effort
        return _INTERIM_INTERVAL

# Hard cap on buffer size so a runaway client can't exhaust RAM.
_MAX_BUFFER_BYTES = 40 * 1024 * 1024  # 40 MB ~ ~60 min of Opus


async def ws_transcribe_handler(websocket: WebSocket) -> None:
    """Handle a streaming-transcription WebSocket session."""
    await websocket.accept()

    # Lazy import to avoid pulling faster-whisper at module load time
    try:
        from agntspace.llm.transcribe import transcribe_buffer_sync
    except Exception as exc:  # pragma: no cover
        log.exception("Failed to import transcribe module")
        await websocket.send_json({"type": "error", "detail": f"Import failed: {exc!s}"})
        await websocket.close()
        return

    # Sanity-check that a local backend is installed. Cheap — faster_whisper's
    # top-level module has no side effects on import.
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        await websocket.send_json({
            "type": "error",
            "detail": (
                "Streaming transcription requires a local Whisper backend. "
                "Install it with `pip install faster-whisper`."
            ),
        })
        await websocket.close()
        return

    await websocket.send_json({"type": "ready"})

    loop = asyncio.get_running_loop()
    buffer = bytearray()
    mimetype: str = "audio/webm"
    last_interim_at = 0.0
    last_sent_text = ""
    interim_interval = _resolve_interim_interval(websocket)
    transcribe_lock = asyncio.Lock()
    interim_task: asyncio.Task[None] | None = None
    closed = False

    def _suffix_for(mt: str) -> str:
        if "mp4" in mt:
            return ".m4a"
        if "ogg" in mt:
            return ".ogg"
        if "wav" in mt:
            return ".wav"
        return ".webm"

    async def _run_transcribe(final: bool) -> None:
        """Run faster-whisper on the current buffer and send a message.

        Serialised by ``transcribe_lock``. Safe to call from multiple
        call sites — only one actually runs at a time; queued callers
        are quietly dropped unless ``final`` is True.
        """
        nonlocal last_sent_text
        if not buffer:
            if final:
                with suppress_ws_errors():
                    await websocket.send_json({"type": "final", "text": ""})
            return
        # Non-final: skip if another tick is already running. Final: wait.
        if not final and transcribe_lock.locked():
            return
        async with transcribe_lock:
            snapshot = bytes(buffer)
            suffix = _suffix_for(mimetype)
            try:
                # Dedicated bounded executor (NOT the global to_thread pool):
                # a cancel-on-done abandons a still-running CPU-bound whisper
                # worker, so isolating these here means a rapid-turn voice
                # session can't saturate the default pool + stall every other
                # blocking op app-wide.
                text = await loop.run_in_executor(
                    _STT_EXECUTOR, transcribe_buffer_sync, snapshot, suffix
                )
            except Exception as exc:
                log.warning("Streaming transcribe tick failed: %s", exc)
                # A failed FINAL pass must still send a frame — otherwise the
                # client waits forever after `done` (UI stuck "transcribing").
                # Degrade to an empty final rather than hang.
                if final:
                    with suppress_ws_errors():
                        await websocket.send_json({"type": "final", "text": ""})
                return
            text = (text or "").strip()
            if final:
                last_sent_text = text
                with suppress_ws_errors():
                    await websocket.send_json({"type": "final", "text": text})
                return
            # Only emit an interim update if the text actually changed —
            # avoids jitter from the model re-transcribing the same audio.
            if text and text != last_sent_text:
                last_sent_text = text
                with suppress_ws_errors():
                    await websocket.send_json({"type": "interim", "text": text})

    def _maybe_schedule_interim() -> None:
        """Kick off an interim transcription tick if enough time has elapsed."""
        nonlocal last_interim_at, interim_task
        if closed:
            return
        now = time.monotonic()
        if now - last_interim_at < interim_interval:
            return
        if interim_task and not interim_task.done():
            return
        last_interim_at = now
        interim_task = asyncio.create_task(_run_transcribe(final=False))

    try:
        while True:
            msg = await websocket.receive()
            # Starlette delivers disconnect messages as a type, not an exception
            if msg.get("type") == "websocket.disconnect":
                break

            if "bytes" in msg and msg["bytes"] is not None:
                chunk: bytes = msg["bytes"]
                if len(buffer) + len(chunk) > _MAX_BUFFER_BYTES:
                    await websocket.send_json({
                        "type": "error",
                        "detail": "Audio buffer exceeded 40 MB limit.",
                    })
                    break
                buffer.extend(chunk)
                _maybe_schedule_interim()
                continue

            if "text" in msg and msg["text"] is not None:
                try:
                    payload = json.loads(msg["text"])
                except json.JSONDecodeError:
                    continue
                ptype = payload.get("type")
                if ptype == "mimetype":
                    candidate = payload.get("value")
                    if isinstance(candidate, str) and candidate:
                        mimetype = candidate
                elif ptype == "cancel":
                    buffer.clear()
                    with suppress_ws_errors():
                        await websocket.send_json({"type": "final", "text": ""})
                    break
                elif ptype == "done":
                    # CANCEL any in-flight interim — its result is about to be
                    # superseded by the final pass, and AWAITING it added up to
                    # ~2s of dead air (in-flight interim ~2s + final ~2s) right
                    # when the user is waiting for the agent to respond. One
                    # final pass on the full buffer is all the turn depends on.
                    if interim_task and not interim_task.done():
                        interim_task.cancel()
                        # Awaiting a CANCELLED task re-raises CancelledError
                        # (a BaseException — NOT caught by suppress(Exception)),
                        # so suppress both or a superseded interim leaks out.
                        with contextlib.suppress(asyncio.CancelledError, Exception):
                            await interim_task
                    await _run_transcribe(final=True)
                    break
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("Transcribe WS handler crashed")
        with suppress_ws_errors():
            await websocket.send_json({"type": "error", "detail": "Internal error"})
    finally:
        closed = True
        if interim_task and not interim_task.done():
            interim_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await interim_task
        with suppress_ws_errors():
            await websocket.close()
