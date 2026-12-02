"""Low-latency streaming TTS for the cosmic voice conversation loop.

This is the REAL-TIME voice path — deliberately separate from
``agntspace.video.tts`` (which writes MP3 files to disk via ffmpeg for the
video-narration pipeline). Borrowing that file pipeline for conversation was
the latency bug: per spoken clause it spawned ffmpeg (WAV→MP3) + ffprobe
(duration metadata the voice loop never uses) + temp-file write/read, adding
~1.5–3s of pure overhead on top of synthesis, with NO streaming.

Measured on CPU (warm Pocket model): ``generate_audio_stream`` yields its
FIRST 24 kHz audio chunk in ~80 ms and a full short clause in ~500 ms
(RTF ~0.28, i.e. ~3.5× realtime). The neural synthesis was never the
bottleneck — the file/ffmpeg tax was. This module exposes that streaming
engine directly as raw PCM, no subprocess, no disk.

Engine: Kyutai Pocket TTS (``pocket-tts``, MIT code + CC-BY-4.0 weights,
sentencepiece tokenization — NO espeak-ng/phonemizer GPL stack, the reason
the project chose it over Kokoro/Piper). torch is CPU-only here, so there is
no GPU contention with the local chat 14b.

``generate_audio_stream`` is NOT thread-safe (per its own docstring —
"separate model instances should be used for concurrent generation"), so all
generation is serialized through ``_VOICE_LOCK``. For a single-user voice
loop that's exactly right: one turn at a time. ``copy_state=True`` keeps the
cached voice state reusable across calls.

Two public surfaces:
  * ``stream_pcm(text, voice)`` — async iterator of raw PCM16-LE bytes, the
    real-time path for the streaming voice WebSocket (first audio ~80 ms).
  * ``synthesize_wav(text, voice)`` — complete in-memory WAV bytes (header +
    PCM), the drop-in fast replacement for /api/speak's MP3 (the browser
    plays WAV natively; no ffmpeg).
"""

from __future__ import annotations

import asyncio
import contextlib
import io
import logging
import threading
import wave
from collections.abc import AsyncIterator, Iterator
from typing import Any

from agntspace.video.tts import sanitize_for_tts

log = logging.getLogger(__name__)

# Pocket's native output rate. Read from the model at load time; this is the
# documented default and the fallback if the attribute is ever missing.
_DEFAULT_SAMPLE_RATE = 24000  # arch:deterministic — Kyutai Pocket TTS native 24 kHz mono output rate

# Default logical voice — matches the prewarm + voice.yaml `voices.pocket`.
_DEFAULT_VOICE = "alba"

# Generation is NOT thread-safe — serialize every synthesis. A single-user
# voice loop runs one turn at a time, so this never contends in practice.
_VOICE_LOCK = threading.Lock()
_VOICE_MODEL: Any = None
_VOICE_STATES: dict[str, Any] = {}
_VOICE_SAMPLE_RATE = _DEFAULT_SAMPLE_RATE


class VoiceTTSUnavailable(RuntimeError):
    """Raised when the local streaming voice engine can't be loaded.

    Callers (the streaming WS, /api/speak) map this to a graceful fallback —
    the legacy file/MP3 chain or a clear install hint — never a hard crash.
    """

    def __init__(self, message: str, *, install_hint: str = "") -> None:
        super().__init__(message)
        self.install_hint = install_hint


def is_available() -> bool:
    """True iff pocket-tts can be imported. Cheap probe — no model load."""
    try:
        import importlib.util  # noqa: PLC0415

        return importlib.util.find_spec("pocket_tts") is not None
    except Exception:  # noqa: BLE001
        return False


def sample_rate() -> int:
    """Output sample rate (Hz). 24000 until the model has been loaded once."""
    return _VOICE_SAMPLE_RATE


def _ensure_model() -> Any:
    """Lazy-load the Pocket model (CPU) under the lock. Module singleton.

    Raises VoiceTTSUnavailable wrapping the underlying ImportError when
    pocket-tts isn't installed, so callers get one typed failure to branch on.
    """
    global _VOICE_MODEL, _VOICE_SAMPLE_RATE  # noqa: PLW0603 — module-level singleton by design
    if _VOICE_MODEL is not None:
        return _VOICE_MODEL
    with _VOICE_LOCK:
        if _VOICE_MODEL is None:
            try:
                from pocket_tts import TTSModel  # noqa: PLC0415 — lazy heavy import (torch)
            except ImportError as exc:
                raise VoiceTTSUnavailable(
                    "Local voice synthesis unavailable — install the voice extra",
                    install_hint="pip install agntspace[voice]",
                ) from exc
            log.info("Voice TTS: loading Pocket model (one-time, ~700MB RSS, CPU)")
            model = TTSModel.load_model()
            # Pin to CPU defensively — if a CUDA torch build is ever installed
            # we must NOT fight the resident chat 14b for VRAM. CPU streaming
            # first-chunk is ~80 ms warm, which is already excellent.
            try:
                model = model.cpu()
            except Exception:  # noqa: BLE001 — .cpu() is a no-op on CPU builds
                pass
            _VOICE_MODEL = model
            _VOICE_SAMPLE_RATE = int(getattr(model, "sample_rate", _DEFAULT_SAMPLE_RATE))
    return _VOICE_MODEL


def _get_state(model: Any, voice: str) -> Any:
    """Cached per-voice prompt state. Building it is cheap but not free."""
    v = (voice or _DEFAULT_VOICE).strip() or _DEFAULT_VOICE
    state = _VOICE_STATES.get(v)
    if state is None:
        state = model.get_state_for_audio_prompt(v)
        _VOICE_STATES[v] = state
    return state


def _pcm16_bytes(chunk: Any) -> bytes:
    """torch float tensor (or numpy) [-1,1] → 16-bit signed LE PCM bytes."""
    import numpy as np  # noqa: PLC0415 — transitive dep of pocket-tts

    arr = chunk.detach().cpu().numpy().squeeze() if hasattr(chunk, "detach") else np.asarray(chunk).squeeze()
    if arr.size == 0:
        return b""
    pcm16 = (np.clip(arr, -1.0, 1.0) * 32767.0).astype("<i2")
    return pcm16.tobytes()


def stream_pcm_sync(
    text: str,
    voice: str = _DEFAULT_VOICE,
    *,
    cancel_event: threading.Event | None = None,
) -> Iterator[bytes]:
    """Synchronous generator of PCM16-LE byte chunks (24 kHz mono).

    Holds ``_VOICE_LOCK`` across the whole generation (NOT thread-safe) and
    releases it deterministically in ``finally`` — whether the loop completes,
    is broken early by ``cancel_event`` (barge-in), or the generator is
    closed by the consumer. Run this on a worker thread, never the event loop.
    """
    cleaned = sanitize_for_tts(text or "").strip()
    if not cleaned:
        return
    model = _ensure_model()
    state = _get_state(model, voice)
    _VOICE_LOCK.acquire()
    try:
        for chunk in model.generate_audio_stream(state, cleaned, copy_state=True):
            if cancel_event is not None and cancel_event.is_set():
                break
            pcm = _pcm16_bytes(chunk)
            if pcm:
                yield pcm
    finally:
        _VOICE_LOCK.release()


async def stream_pcm(
    text: str,
    voice: str = _DEFAULT_VOICE,
    *,
    cancel_event: threading.Event | None = None,
) -> AsyncIterator[bytes]:
    """Async iterator of PCM16-LE byte chunks for the streaming voice WS.

    Bridges the sync ``generate_audio_stream`` (driven on a worker thread) to
    the asyncio event loop via a bounded queue. The producer thread always
    drains the sync generator to completion (or to ``cancel_event``), so the
    lock in ``stream_pcm_sync.finally`` is released deterministically. A
    producer exception is re-raised on the async side.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=64)
    sentinel = object()

    def _producer() -> None:
        try:
            for pcm in stream_pcm_sync(text, voice, cancel_event=cancel_event):
                loop.call_soon_threadsafe(queue.put_nowait, pcm)
        except Exception as exc:  # noqa: BLE001 — surface to the async consumer
            loop.call_soon_threadsafe(queue.put_nowait, exc)
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, sentinel)

    fut = loop.run_in_executor(None, _producer)
    try:
        while True:
            item = await queue.get()
            if item is sentinel:
                break
            if isinstance(item, Exception):
                raise item
            yield item
    finally:
        # Ensure the producer thread has finished before we return so the
        # synthesis lock is fully released (the generator's finally ran).
        if cancel_event is not None:
            cancel_event.set()
        with contextlib.suppress(Exception):
            await fut


def synthesize_wav(text: str, voice: str = _DEFAULT_VOICE) -> bytes:
    """Synthesize ``text`` to complete in-memory WAV bytes (header + PCM).

    Drop-in fast replacement for the MP3 path on /api/speak: no ffmpeg, no
    ffprobe, no temp file. The browser plays WAV natively with ~zero decode
    latency. Returns empty bytes for empty/blank text. Raises
    VoiceTTSUnavailable when pocket-tts isn't installed. Synchronous — run via
    ``asyncio.to_thread`` from an async caller.
    """
    pcm_parts: list[bytes] = []
    for pcm in stream_pcm_sync(text, voice):
        pcm_parts.append(pcm)
    pcm_data = b"".join(pcm_parts)
    if not pcm_data:
        return b""
    return wrap_pcm_as_wav(pcm_data, _VOICE_SAMPLE_RATE)


def wrap_pcm_as_wav(pcm_data: bytes, rate: int = _DEFAULT_SAMPLE_RATE) -> bytes:
    """Wrap raw PCM16-LE mono bytes in a WAV container, in memory."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(rate) or _DEFAULT_SAMPLE_RATE)
        wf.writeframes(pcm_data)
    return buf.getvalue()


# Streaming WAV: the RIFF + data chunk sizes are unknown when we send the
# header (we haven't synthesized the PCM yet), so we write a "streaming"
# sentinel size. Browsers' HTMLAudioElement media stack reads the 44-byte
# header, sees the max/streaming length, and plays each PCM frame as it
# arrives over the chunked HTTP body — playing until the connection closes.
# This is the only way to realize the ~83ms first-audio chunk in the browser
# while staying on an HTMLAudioElement (AEC-safe), instead of waiting for the
# full clause WAV (~600-900ms per-call). 0xFFFFFFFF is the conventional
# "unknown length" sentinel for streaming WAV (icecast/shoutcast style).
_WAV_STREAM_SIZE = 0xFFFFFFFF  # arch:deterministic — RIFF/data "unknown length" sentinel for streaming


def streaming_wav_header(rate: int = _DEFAULT_SAMPLE_RATE) -> bytes:
    """44-byte canonical WAV header for a PCM16-LE mono *stream* of unknown
    length. Emit this first, then stream raw PCM frames; the browser plays
    progressively until the body closes. Mono / 16-bit / ``rate`` Hz.
    """
    import struct  # noqa: PLC0415 — tiny stdlib, only the streaming path needs it

    sr = int(rate) or _DEFAULT_SAMPLE_RATE
    channels = 1
    bits = 16
    byte_rate = sr * channels * bits // 8
    block_align = channels * bits // 8
    return b"".join(
        (
            b"RIFF",
            struct.pack("<I", _WAV_STREAM_SIZE),  # RIFF chunk size (streaming)
            b"WAVE",
            b"fmt ",
            struct.pack("<I", 16),  # fmt chunk size (PCM)
            struct.pack("<H", 1),  # audio format = PCM
            struct.pack("<H", channels),
            struct.pack("<I", sr),
            struct.pack("<I", byte_rate),
            struct.pack("<H", block_align),
            struct.pack("<H", bits),
            b"data",
            struct.pack("<I", _WAV_STREAM_SIZE),  # data chunk size (streaming)
        )
    )


def prewarm() -> bool:
    """Load the model + a voice state + JIT the streaming path before the
    first real turn. Run in a worker thread from the lifespan. Never raises;
    returns True when warmed, False when pocket-tts is missing or load failed.
    """
    try:
        consumed = 0
        for _ in stream_pcm_sync("Hi there.", _DEFAULT_VOICE):
            consumed += 1
        log.info("Voice TTS pre-warmed (voice=%s, %d chunks)", _DEFAULT_VOICE, consumed)
        return True
    except VoiceTTSUnavailable:
        log.info("Voice TTS not installed — prewarm skipped (pip install agntspace[voice])")
        return False
    except Exception as exc:  # noqa: BLE001 — prewarm is best-effort
        log.warning("Voice TTS prewarm failed: %s: %s", type(exc).__name__, exc)
        return False
