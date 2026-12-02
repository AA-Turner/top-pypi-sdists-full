"""Audio transcription — converts voice messages to text.

Backend priority:
  1. OpenAI Whisper API (cloud, best latency, needs API key)
  2. LiteLLM transcription (routes to configured provider)
  3. faster-whisper (local, CPU-friendly, ~100MB, no PyTorch)
  4. openai-whisper (local, heavier, requires PyTorch)

**Privacy gate (threat-model §5.8 / §9.18):** steps 1-2 send the audio to a
cloud provider (OpenAI/whisper-1). When the user's privacy mode is ``local``
(``llm.mode == "local"``), those two steps are SKIPPED at the ``transcribe_audio``
chokepoint — the local backends are the only ones used, so "local means local"
holds regardless of what any caller passes for ``api_key`` or what
``OPENAI_API_KEY`` is in the environment. The gate lives here, at the single
entry point, deliberately — not in each caller — so a new caller cannot forget
it and silently leak audio off-device.

Provider-independent: the transcription result is just text.

Sentinel returned when no backend is installed/reachable:
``NO_BACKEND_AVAILABLE``. Distinguishes the "install a backend" case from
the "backend ran but produced no text" case (e.g. silent or non-speech audio).
"""

from __future__ import annotations

import asyncio
import base64
import logging
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

log = logging.getLogger(__name__)

NO_BACKEND_AVAILABLE = (
    "[Voice message received but could not be transcribed. "
    "No transcription service available.]"
)


@dataclass(frozen=True)
class TranscriptWord:
    """One word with its own timing (seconds) and the backend's probability.
    Only a word-level request fills these (VID1-01)."""

    start: float
    end: float
    text: str
    probability: float | None = None


@dataclass(frozen=True)
class TranscriptSegment:
    """One backend-emitted stretch of speech. ``start``/``end`` are seconds;
    both 0.0 when the backend reported no timing (see ``TranscriptionResult.timed``).
    ``words`` is empty unless the caller asked for word timestamps."""

    start: float
    end: float
    text: str
    words: tuple[TranscriptWord, ...] = ()


@dataclass
class TranscriptionResult:
    """Structured transcription output for callers that need timestamps.

    ``text`` is ALWAYS identical to what the string API (:func:`transcribe_file`)
    returns for the same input — both flow through the same backend chain and
    the same joining rule, so the two APIs can never disagree. ``timed`` is
    False when the segments carry no real timestamps (LiteLLM route, non-verbose
    cloud models, stand-in backends) — consumers must not render fabricated
    ``[00:00]`` stamps from an untimed result (Rule 16).
    """

    text: str
    segments: list[TranscriptSegment] = field(default_factory=list)
    language: str = ""
    backend: str = "none"
    timed: bool = False
    # WHICH engine did the work, for display/audit: "base@cpu" for
    # faster-whisper, the cloud model id for API routes. The stable enum
    # above drives logic; this is the human-readable half (a capability
    # claim is measured, not restated).
    backend_detail: str = ""


def _no_backend_result() -> TranscriptionResult:
    return TranscriptionResult(text=NO_BACKEND_AVAILABLE)


def _coerce_result(value: object, backend: str) -> TranscriptionResult:
    """Normalize a backend return into a :class:`TranscriptionResult`.

    The chain's backend slots are monkeypatch targets in tests and could in
    principle be swapped for plain-string implementations; a bare string is
    honestly representable as one untimed segment, so accept it rather than
    silently mis-typing.
    """
    if isinstance(value, TranscriptionResult):
        return value
    text = str(value)
    segments = [TranscriptSegment(0.0, 0.0, text)] if text else []
    return TranscriptionResult(text=text, segments=segments, backend=backend, timed=False)


def _cloud_stt_disabled() -> bool:
    """True when the privacy contract forbids sending audio off-device.

    Reads ``llm.mode`` — ``local`` means "all data stays on your computer"
    (the onboarding promise), so cloud STT (OpenAI Whisper API + LiteLLM's
    ``whisper-1`` route) must not fire. This is the mode-independent sibling
    of the chat provider's cloud/local switch: the main LLM provider is chosen
    by ``llm.mode`` at boot, but transcription is a SEPARATE outbound channel
    that never flowed through that switch (threat-model §9.18).

    Fail-soft: the positive ``mode == "local"`` signal is what carries the
    privacy guarantee, and it holds on every path where settings are readable
    (always, post-boot). Only an unreachable settings-read error lands in the
    ``except`` branch, and there we keep cloud STT available rather than
    hard-breaking all voice transcription on a settings hiccup — logged so it
    is never silent.
    """
    try:
        from agntspace.infra.config import get_settings

        return get_settings().llm.mode == "local"
    except Exception:
        log.warning(
            "transcribe: could not read llm.mode — leaving cloud STT enabled "
            "(privacy gate degraded this call only)",
            exc_info=True,
        )
        return False

# ── STT configuration (set once at startup from voice.yaml `stt:` block) ──
#
# Engine defaults below; strategy lives in the voice-conversation skill's
# voice.yaml (Rule 12). main.py calls set_transcribe_config() during
# lifespan startup.
#
# LATENCY (2026-06-13): transcription cost on this CPU is ~FIXED per pass
# (encoder/beam overhead), not scaled by clip length — measured small=2.1s,
# base=0.8s, tiny=0.4s for a 4s clip, all roughly flat from 2s..12s. And
# base matches small's accuracy (WER 0.05 vs 0.05) at a third the latency.
# So `model: auto` resolves to the fast-AND-accurate choice per device:
# `small` on a working CUDA GPU (~0.2s), `base` on CPU (~0.8s, == small's
# accuracy). An explicit model name in voice.yaml is always honored.
_DEFAULT_STT_CONFIG: dict = {  # arch:deterministic — degraded-mode fallback when voice.yaml is unreadable
    "model": "auto",   # auto -> small (GPU) / base (CPU); or an explicit size
    "device": "auto",  # auto -> cuda if the runtime libs load, else cpu
    "compute_type": "int8",  # CPU compute; the GPU path overrides to float16
    "language": "",  # empty = auto-detect per utterance
    # Which CLOUD model the two cloud steps use. Was hardcoded "whisper-1" in
    # both, so a user whose chat provider is Anthropic/Gemini/Mistral still had
    # their voice audio sent to OpenAI — a second outbound boundary that never
    # flowed through the provider choice (threat-model §9.18 aux-channel). It
    # is strategy, so it lives in voice.yaml (Rule 12); a LiteLLM-routable id
    # (e.g. "gemini/gemini-2.5-flash", "deepgram/nova-3") points cloud STT at
    # the user's own provider instead.
    "cloud_model": "whisper-1",
    # Reservation strategy for providers that bill cloud STT by audio minute.
    # 8 kbps is the conservative floor used to infer a maximum duration from
    # bytes without decoding user media before admission. Voice YAML can track
    # a provider's current price without changing this outbound boundary.
    "cloud_cost_per_minute": 0.01,
    "cloud_min_bytes_per_minute": 60000,
}
_stt_config: dict = dict(_DEFAULT_STT_CONFIG)

# auto-model resolution per resolved device. CPU gets `base` (same accuracy
# as `small`, ~3x faster); GPU gets `small` (fast there + best accuracy).
_AUTO_MODEL_CPU = "base"  # arch:deterministic — measured best speed/accuracy on CPU
_AUTO_MODEL_GPU = "small"  # arch:deterministic — GPU is fast enough for the accurate model

# Cached local model handles — loaded on first use (the model files
# are a few hundred MB and take seconds to load). faster-whisper cache is
# KEYED on (model, device, compute_type) so a config change at runtime
# (set_transcribe_config) takes effect on the next transcription instead
# of being pinned to whatever loaded first.
_faster_whisper_models: dict[tuple[str, str, str], object] = {}
_openai_whisper_model = None

# Cached backend resolution: (model, device, compute_type). Computed once
# (probes CUDA with a real test transcribe) and reused. set_transcribe_config
# clears it so a runtime config change re-probes on next use.
_resolved_backend: tuple[str, str, str] | None = None

# Guards _resolved_backend + _faster_whisper_models against the concurrent
# first-access race: _resolve_backend / warm_transcribe_backend run from the
# startup prewarm thread AND the WS handler's transcription thread (both via
# to_thread / a dedicated executor). Without it two threads could both miss
# the cache, both run the GPU probe, and write conflicting state. threading
# (not asyncio) Lock — these run in worker threads, not the event loop.
_backend_lock = threading.Lock()


def set_transcribe_config(cfg: dict | None) -> None:
    """Install STT preferences from the voice-conversation skill's voice.yaml.

    Accepts the ``stt:`` block (model / device / compute_type / language).
    Unknown keys are ignored; missing keys keep engine defaults. Total —
    never raises on malformed input (broken YAML = engine defaults).
    """
    global _stt_config, _resolved_backend
    merged = dict(_DEFAULT_STT_CONFIG)
    if isinstance(cfg, dict):
        for key in ("model", "device", "compute_type", "language", "cloud_model"):
            val = cfg.get(key)
            if isinstance(val, str) and val.strip():
                merged[key] = val.strip()
            elif key == "language" and isinstance(val, str):
                merged[key] = ""  # explicit empty = auto-detect
        for key in ("cloud_cost_per_minute", "cloud_min_bytes_per_minute"):
            try:
                value = float(cfg.get(key, merged[key]))
            except (TypeError, ValueError):
                continue
            if value > 0:
                merged[key] = value
    _stt_config = merged
    _resolved_backend = None  # re-probe device/model on next transcription
    _disclosed_cloud_models.clear()  # re-disclose after a config change
    log.info(
        "STT config: model=%s device=%s compute=%s language=%s cloud_model=%s",
        merged["model"], merged["device"], merged["compute_type"],
        merged["language"] or "auto", merged["cloud_model"],
    )


def get_transcribe_config() -> dict:
    """Current effective STT config (copy — mutate-safe)."""
    return dict(_stt_config)


# ── Cloud-STT accountability (threat-model §9.18 aux-channel) ──────────────
#
# The two cloud steps were a hole in TWO controls at once:
#
#   1. Provider choice — both hardcoded `whisper-1`, so voice audio went to
#      OpenAI no matter which provider the user picked for chat. Fixed by
#      `cloud_model` above; the disclosure below covers the residual case
#      where the default is still in force.
#   2. The §9.5 cloud-exposure ledger — STT calls bypass UniversalProvider,
#      which is where CostTracker.record() is invoked, so audio left the
#      machine without ever appearing in /api/privacy/exposure. Control #2
#      claimed to cover the outbound boundary while covering only chat.
#
# Set from main.py's lifespan, same seam as set_transcribe_config.
_cost_tracker: object | None = None
_disclosed_cloud_models: set[str] = set()


def set_transcribe_cost_tracker(tracker: object | None) -> None:
    """Install the CostTracker so cloud STT lands in the exposure ledger."""
    global _cost_tracker
    _cost_tracker = tracker


def set_transcribe_budget_admission(admission: object | None) -> None:
    """Install the shared task/project/account admission boundary for cloud STT."""
    from agntspace.llm.budget_ownership import set_shared_inference_budget_admission

    set_shared_inference_budget_admission(admission)  # type: ignore[arg-type]


def _cloud_stt_estimate(path: Path) -> Decimal:
    """Conservative cash hold from encoded bytes when duration is unavailable."""
    try:
        size = max(1, path.stat().st_size)
        bytes_per_minute = Decimal(str(_stt_config["cloud_min_bytes_per_minute"]))
        price_per_minute = Decimal(str(_stt_config["cloud_cost_per_minute"]))
        minutes = max(Decimal("1"), Decimal(size) / bytes_per_minute)
        return (minutes * price_per_minute).quantize(Decimal("0.000001"))
    except (OSError, KeyError, InvalidOperation, TypeError, ValueError):
        return Decimal("0.01")


async def _reserve_cloud_stt(path: Path) -> tuple[object | None, Decimal]:
    from agntspace.llm.budget_ownership import shared_inference_budget_admission

    estimate = _cloud_stt_estimate(path)
    admission = shared_inference_budget_admission()
    if admission is None:
        return None, estimate
    return await admission.reserve(estimate), estimate


async def _settle_cloud_stt(reservation: object | None, actual: Decimal) -> None:
    from agntspace.llm.budget_ownership import shared_inference_budget_admission

    admission = shared_inference_budget_admission()
    if admission is not None and reservation is not None:
        try:
            await admission.settle(reservation, actual)
        except Exception:
            # The provider already answered. Accounting failure must never
            # make the backend chain issue a duplicate paid transcription.
            log.debug("cloud STT reservation settlement failed", exc_info=True)


def _disclose_cloud_stt(model: str) -> None:
    """Say plainly, once per model, where the audio is about to go.

    Deliberately a WARNING, not INFO: for a user whose chat provider is not
    OpenAI, "your microphone audio is being uploaded to a third party you
    did not choose" is exactly the kind of thing that must not sit at a level
    people filter out. Once per model per process — a per-utterance warning
    would be noise, and noise is how a disclosure stops being read.
    """
    if model in _disclosed_cloud_models:
        return
    _disclosed_cloud_models.add(model)
    try:
        from agntspace.infra.config import get_settings
        chat_provider = str(getattr(get_settings().llm, "provider", "") or "unknown")
    except Exception:
        chat_provider = "unknown"
    log.warning(
        "cloud STT: sending audio off-device to '%s' (chat provider is '%s'). "
        "Set llm.mode=local to keep audio on this machine, or point "
        "voice.yaml stt.cloud_model at your own provider.",
        model, chat_provider,
    )


async def _record_cloud_stt(model: str, transcript: str) -> None:
    """Put one cloud STT call in the §9.5 exposure ledger.

    Tokens are recorded as ZERO on purpose, and that is not a placeholder:
    the input is audio and the ledger's token columns count TEXT tokens. A
    fabricated token estimate would be a lie in a privacy surface (Rule 16),
    and an invented per-minute cost would be a second one. What this row
    honestly carries is the fact of the call and the provider it went to —
    which is what `cloud_calls` / `providers_used` on
    /api/privacy/exposure report, and what was missing entirely.

    Never raises: accounting must not be able to break transcription.
    """
    tracker = _cost_tracker
    if tracker is None:
        return
    try:
        await tracker.record(
            model=model,
            input_tokens=0,
            output_tokens=0,
            action="transcribe_audio",
            data_categories=["voice_audio"],
        )
    except Exception:
        log.debug("cloud STT exposure recording failed", exc_info=True)


def _cuda_device_count() -> int:
    """Number of CUDA devices ctranslate2 can see (0 = none / unavailable)."""
    try:
        import ctranslate2
        return int(ctranslate2.get_cuda_device_count())
    except Exception:  # noqa: BLE001 — no ctranslate2 / no driver = 0
        return 0


def _gpu_backend_works(model_name: str) -> bool:
    """True iff a CUDA whisper model loads AND a real transcribe succeeds.

    A visible CUDA device is NOT enough — the cuBLAS/cuDNN runtime DLLs must
    load (e.g. cublas64_12.dll). The only reliable probe is a tiny real
    transcribe; constructing the model can succeed while transcribe later
    raises 'Library cublas64_12.dll is not found'. On success it STORES the
    warm GPU model in _faster_whisper_models so it isn't reloaded — the caller
    (_resolve_backend) holds _backend_lock, so this write is already guarded.
    """
    try:
        import numpy as np
        from faster_whisper import WhisperModel

        m = WhisperModel(model_name, device="cuda", compute_type="float16")
        probe = np.zeros(16000, dtype=np.float32)  # 1s of silence
        list(m.transcribe(probe, beam_size=1, vad_filter=False)[0])
        # keep the warm GPU model in the shared cache so we don't reload it
        _faster_whisper_models[(model_name, "cuda", "float16")] = m
        return True
    except Exception as exc:  # noqa: BLE001 — any failure = fall back to CPU
        log.info("CUDA whisper unavailable, using CPU: %s", str(exc)[:120])
        return False


def _resolve_backend() -> tuple[str, str, str]:
    """Resolve (model, device, compute_type) from config + hardware probe.

    `device: auto` tries CUDA (with a real test transcribe) and falls back to
    CPU. `model: auto` maps to `small` on a working GPU, `base` on CPU — same
    accuracy as `small` there at a third the latency. Explicit device/model
    names are honored (an explicit `cuda` that fails still falls back to CPU
    rather than hard-failing voice). Cached after first call.
    """
    global _resolved_backend
    if _resolved_backend is not None:
        return _resolved_backend

    # Guard the whole probe-and-set under the lock (double-checked): the
    # startup prewarm thread and the first WS transcription thread can race
    # here, and the GPU probe is an expensive real transcribe we run once.
    with _backend_lock:
        if _resolved_backend is not None:  # another thread resolved first
            return _resolved_backend

        cfg = _stt_config
        req_model = str(cfg.get("model") or "auto").strip().lower()
        req_device = str(cfg.get("device") or "auto").strip().lower()
        req_compute = str(cfg.get("compute_type") or "int8").strip().lower()

        want_gpu = req_device == "cuda" or (
            req_device in ("", "auto") and _cuda_device_count() > 0
        )
        if want_gpu:
            gpu_model = _AUTO_MODEL_GPU if req_model in ("", "auto") else req_model
            if _gpu_backend_works(gpu_model):  # caches the warm model (lock held)
                _resolved_backend = (gpu_model, "cuda", "float16")
                log.info("STT backend resolved: %s on cuda/float16", gpu_model)
                return _resolved_backend
            # GPU requested/available but unusable → fall through to CPU

        cpu_model = _AUTO_MODEL_CPU if req_model in ("", "auto") else req_model
        # float16 is a GPU-only compute type; force it to int8 on CPU.
        cpu_compute = (
            "int8" if req_compute in ("", "auto", "float16") else req_compute
        )  # arch:deterministic — float16 unavailable on CPU
        _resolved_backend = (cpu_model, "cpu", cpu_compute)
        log.info("STT backend resolved: %s on cpu/%s", cpu_model, cpu_compute)
        return _resolved_backend


def _get_or_load_model(key: tuple[str, str, str]) -> object:
    """Return the cached WhisperModel for ``key``, loading it under the lock
    if absent. Holding _backend_lock across the (slow, one-time) load stops two
    first-callers double-loading the same model; cache hits acquire+release
    instantly. Construction can raise — callers handle that."""
    from faster_whisper import WhisperModel

    with _backend_lock:
        model = _faster_whisper_models.get(key)
        if model is None:
            model = WhisperModel(key[0], device=key[1], compute_type=key[2])
            _faster_whisper_models[key] = model
            log.info("Loaded faster-whisper model (%s, %s, %s)", *key)
        return model


def _invalidate_backend(failed_key: tuple[str, str, str]) -> None:
    """Drop the cached resolution + the failed model so the next _resolve_backend
    re-probes. Used when a GPU that worked at startup dies mid-session (cuBLAS
    unload, OOM, driver reset) — re-resolving falls back to CPU."""
    global _resolved_backend
    with _backend_lock:
        _resolved_backend = None
        _faster_whisper_models.pop(failed_key, None)


def warm_transcribe_backend() -> None:
    """Resolve + preload the local STT model. Safe to call from a thread at
    startup (main.py lifespan). Never raises — a failed warm just defers the
    cold-load to the first real transcription."""
    try:
        key = _resolve_backend()
        _get_or_load_model(key)
        log.info("Pre-warmed faster-whisper (%s, %s, %s)", *key)
    except Exception as exc:  # noqa: BLE001 — best-effort prewarm
        log.debug("STT backend prewarm failed: %s", exc)


async def transcribe_audio(
    audio_base64: str,
    mimetype: str = "audio/ogg",
    api_key: str | None = None,
) -> str:
    """Transcribe base64-encoded audio to text.

    Tries OpenAI Whisper API first, falls back to local whisper — UNLESS the
    user's privacy mode is ``local``, in which case the two cloud steps are
    skipped entirely and only the on-device backends run (see
    ``_cloud_stt_disabled`` and threat-model §9.18). Returns the transcribed
    text, or an error message.
    """
    # Decode audio
    audio_bytes = base64.b64decode(audio_base64)

    # Determine file extension from mimetype
    ext_map = {
        "audio/ogg": ".ogg",
        "audio/ogg; codecs=opus": ".ogg",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
        "audio/wav": ".wav",
        "audio/webm": ".webm",
    }
    ext = ext_map.get(mimetype, ".ogg")

    # Write to temp file (APIs need a file)
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
        f.write(audio_bytes)
        temp_path = Path(f.name)

    try:
        return await _transcribe_path(temp_path, api_key=api_key)
    finally:
        temp_path.unlink(missing_ok=True)


async def transcribe_file(path: Path | str, api_key: str | None = None) -> str:
    """Transcribe an audio OR video file that is already on disk.

    The KB ingest pipeline hands us a real file, so this skips the base64
    round-trip + temp-file copy that ``transcribe_audio`` needs for callers who
    only have bytes. Same backend chain and the same §9.18 privacy gate: in
    local mode only on-device whisper runs. ``faster-whisper`` / ``openai-whisper``
    both invoke ffmpeg, so a video container (mp4/mov/webm) transcribes its
    audio track directly.

    Returns the transcript, or ``NO_BACKEND_AVAILABLE`` when no backend is
    installed / reachable (or the path is missing).
    """
    p = Path(path)
    if not p.is_file():
        log.debug("transcribe_file: no such file %s", p)
        return NO_BACKEND_AVAILABLE
    return await _transcribe_path(p, api_key=api_key)


class TranscriptionCancelled(Exception):
    """Raised inside a word-level transcription when ``on_segment`` asks to stop."""


async def transcribe_file_segments(
    path: Path | str,
    api_key: str | None = None,
    *,
    word_timestamps: bool = False,
    language: str | None = None,
    model: str | None = None,
    on_segment: Callable[[float], bool | None] | None = None,
) -> TranscriptionResult:
    """Transcribe a file and return segments with timestamps where available.

    Same backend chain, same fallback order, and the same §9.18 privacy gate as
    :func:`transcribe_file` — both are thin entries into
    :func:`_transcribe_path_result`, so a caller can never reach a backend the
    string API would not have reached. The extra information is the per-segment
    ``start``/``end`` (faster-whisper / openai-whisper / whisper-1 verbose_json)
    plus the detected language and which backend answered. When no backend is
    installed, ``result.backend == "none"`` and ``result.text`` carries the
    ``NO_BACKEND_AVAILABLE`` sentinel.
    """
    p = Path(path)
    if not p.is_file():
        log.debug("transcribe_file_segments: no such file %s", p)
        return _no_backend_result()
    if word_timestamps:
        return await _transcribe_words_result(p, api_key=api_key, language=language, model=model, on_segment=on_segment)
    return await _transcribe_path_result(p, api_key=api_key)


async def _transcribe_words_result(
    path: Path,
    *,
    api_key: str | None,
    language: str | None,
    model: str | None,
    on_segment: Callable[[float], bool | None] | None,
) -> TranscriptionResult:
    """The word-level chain (VID1-01). Same privacy gate as the text chain:
    in ``local`` mode only local backends run. A backend that cannot give
    word times (LiteLLM, openai-whisper, a cloud model other than whisper-1)
    is SKIPPED, never asked: a word-level request must not silently get
    segment-level data. When nothing can serve it the result is
    ``backend == "none"`` and the caller fails with
    ``stt_word_timing_unavailable``. ``on_segment(end_seconds)`` is called
    from the transcription thread after each segment; returning True stops
    it (``TranscriptionCancelled``)."""
    if not _cloud_stt_disabled() and api_key:
        cloud_model = str(_stt_config.get("cloud_model") or "whisper-1")
        if cloud_model == "whisper-1":
            try:
                return await _transcribe_openai_words(path, api_key, language=language)
            except Exception as e:  # noqa: BLE001
                log.warning("OpenAI word-level transcription failed: %s", e)
        else:
            log.info("transcribe: cloud model %s gives no word timing, skipped for a word-level request", cloud_model)
    try:
        return await asyncio.to_thread(
            _transcribe_faster_whisper_words, path, language=language, model=model, on_segment=on_segment,
        )
    except TranscriptionCancelled:
        raise
    except ImportError:
        log.debug("faster-whisper not installed, no local word timing")
    except Exception as e:  # noqa: BLE001
        log.warning("faster-whisper word-level transcription failed: %s", e)
    return _no_backend_result()


def _word_field(w: object, key: str) -> object:
    return w.get(key) if isinstance(w, dict) else getattr(w, key, None)


def _words_from_api(raw: object) -> tuple[TranscriptWord, ...]:
    out: list[TranscriptWord] = []
    for w in raw or []:  # type: ignore[union-attr]
        text = str(_word_field(w, "word") or _word_field(w, "text") or "").strip()
        if not text:
            continue
        try:
            prob = _word_field(w, "probability")
            out.append(TranscriptWord(
                float(_word_field(w, "start") or 0.0), float(_word_field(w, "end") or 0.0), text,
                float(prob) if prob is not None else None,
            ))
        except (TypeError, ValueError):
            continue
    return tuple(out)


def _assign_words(segments: list[TranscriptSegment], words: tuple[TranscriptWord, ...]) -> list[TranscriptSegment]:
    """The OpenAI API returns words beside segments, not inside them: place
    each word in the segment whose span contains its midpoint (else the
    last one), so every word keeps a segment index."""
    if not segments:
        if not words:
            return []
        return [TranscriptSegment(words[0].start, words[-1].end, " ".join(w.text for w in words), words)]
    buckets: list[list[TranscriptWord]] = [[] for _ in segments]
    for w in words:
        mid = (w.start + w.end) / 2
        idx = next((i for i, seg in enumerate(segments) if mid < seg.end), len(segments) - 1)
        buckets[idx].append(w)
    return [TranscriptSegment(seg.start, seg.end, seg.text, tuple(b)) for seg, b in zip(segments, buckets, strict=True)]


async def _transcribe_openai_words(path: Path, api_key: str, *, language: str | None) -> TranscriptionResult:
    """whisper-1 with ``timestamp_granularities=["word", "segment"]``."""
    from openai import AsyncOpenAI

    model = "whisper-1"
    _disclose_cloud_stt(model)
    client = AsyncOpenAI(api_key=api_key)
    kwargs: dict = {"model": model, "response_format": "verbose_json", "timestamp_granularities": ["word", "segment"]}
    if language:
        kwargs["language"] = language
    with open(path, "rb") as f:
        response = await client.audio.transcriptions.create(file=f, **kwargs)
    text = str(getattr(response, "text", "") or "").strip()
    await _record_cloud_stt(model, text)
    words = _words_from_api(getattr(response, "words", None))
    if not words:
        raise RuntimeError("the API returned no word timing")
    segments = _assign_words(_segments_from_api(getattr(response, "segments", None)), words)
    return TranscriptionResult(text=text, segments=segments, language=str(getattr(response, "language", "") or ""),
                               backend="openai_api", timed=True, backend_detail=model)


def _transcribe_faster_whisper_words(
    path: Path,
    *,
    language: str | None,
    model: str | None,
    on_segment: Callable[[float], bool | None] | None,
) -> TranscriptionResult:
    """faster-whisper with ``word_timestamps=True``. ``model`` (from the
    video-ingest language map) overrides the voice setting's model; device
    and compute type stay the resolved ones."""
    key = _resolve_backend()
    if model and model.strip().lower() not in ("", "auto"):
        key = (model.strip(), key[1], key[2])
    whisper = _get_or_load_model(key)
    lang = language or _stt_config.get("language") or None
    segments, info = whisper.transcribe(
        str(path), beam_size=5, vad_filter=True, language=lang, word_timestamps=True,
    )
    out: list[TranscriptSegment] = []
    for seg in segments:  # a generator: decoding happens as we iterate
        end = float(getattr(seg, "end", 0.0) or 0.0)
        words = _words_from_api(getattr(seg, "words", None) or [])
        out.append(TranscriptSegment(float(getattr(seg, "start", 0.0) or 0.0), end,
                                     str(getattr(seg, "text", "") or "").strip(), words))
        if on_segment is not None and on_segment(end):
            raise TranscriptionCancelled()
    text = " ".join(seg.text for seg in out).strip()
    return TranscriptionResult(text=text, segments=out, language=str(getattr(info, "language", "") or ""),
                               backend="faster_whisper", timed=_timed(out), backend_detail=f"{key[0]}@{key[1]}")


async def _transcribe_path(path: Path, api_key: str | None = None) -> str:
    """Run one file at ``path`` through the transcription backend chain.

    The shared core of ``transcribe_audio`` (which writes bytes to a temp file
    first) and ``transcribe_file`` (which hands us a file directly). Thin
    ``.text`` view of :func:`_transcribe_path_result` — the chain, the privacy
    gate and the fallback order live THERE, once, so the string and segments
    APIs cannot drift. Returns the transcript or ``NO_BACKEND_AVAILABLE``.
    Never raises.
    """
    return (await _transcribe_path_result(path, api_key=api_key)).text


async def _transcribe_path_result(
    path: Path, api_key: str | None = None
) -> TranscriptionResult:
    """The single transcription chain (§9.18 privacy chokepoint).

    Applies the privacy gate — in ``local`` mode the two cloud steps are skipped
    so the audio never leaves the machine, regardless of ``api_key`` /
    ``OPENAI_API_KEY``. Returns a :class:`TranscriptionResult`; never raises.
    """
    if _cloud_stt_disabled():
        log.info(
            "transcribe: privacy mode is local — skipping cloud STT, "
            "using on-device whisper only"
        )
    else:
        # Try OpenAI Whisper API
        if api_key:
            try:
                return _coerce_result(
                    await _transcribe_openai_result(path, api_key), "openai_api"
                )
            except Exception as e:
                log.warning("OpenAI transcription failed: %s", e)

        # Try LiteLLM transcription (supports multiple providers)
        try:
            return _coerce_result(await _transcribe_litellm_result(path), "litellm")
        except Exception as e:
            log.debug("LiteLLM transcription failed: %s", e)

    # Try faster-whisper (preferred local backend — smaller, faster)
    try:
        return _coerce_result(
            await asyncio.to_thread(_transcribe_faster_whisper_result, path),
            "faster_whisper",
        )
    except ImportError:
        log.debug("faster-whisper not installed")
    except Exception as e:
        log.warning("faster-whisper failed: %s", e)

    # Try openai-whisper (heavier fallback)
    try:
        return _coerce_result(
            await asyncio.to_thread(_transcribe_local_result, path), "openai_whisper"
        )
    except ImportError:
        pass
    except Exception as e:
        log.warning("Local whisper failed: %s", e)

    return _no_backend_result()


def _segments_from_api(raw: object) -> list[TranscriptSegment]:
    """Materialize API-shaped segments (objects or dicts) defensively.

    Missing timing attributes become 0.0 rather than raising — a stand-in or a
    model that omits them yields an untimed result, never a dead transcription.
    """
    out: list[TranscriptSegment] = []
    for seg in raw or []:  # type: ignore[union-attr]
        if isinstance(seg, dict):
            start, end, text = seg.get("start", 0.0), seg.get("end", 0.0), seg.get("text", "")
        else:
            start = getattr(seg, "start", 0.0)
            end = getattr(seg, "end", 0.0)
            text = getattr(seg, "text", "")
        try:
            out.append(TranscriptSegment(float(start or 0.0), float(end or 0.0), str(text).strip()))
        except (TypeError, ValueError):
            out.append(TranscriptSegment(0.0, 0.0, str(text).strip()))
    return out


def _timed(segments: list[TranscriptSegment]) -> bool:
    """True only when at least one segment carries a real (non-zero) timing —
    the honest gate against rendering fabricated ``[00:00]`` stamps (Rule 16)."""
    return any(s.end > 0.0 or s.start > 0.0 for s in segments)


async def _transcribe_openai(path: Path, api_key: str) -> str:
    """Transcribe using the OpenAI transcription API (string view)."""
    return (await _transcribe_openai_result(path, api_key)).text


async def _transcribe_openai_result(path: Path, api_key: str) -> TranscriptionResult:
    """Transcribe using the OpenAI transcription API."""
    from openai import AsyncOpenAI

    model = str(_stt_config.get("cloud_model") or "whisper-1")
    reservation, estimate = await _reserve_cloud_stt(path)
    _disclose_cloud_stt(model)
    client = AsyncOpenAI(api_key=api_key)
    # verbose_json exposes per-segment timestamps but is a whisper-1 feature —
    # the gpt-4o-transcribe family rejects the format, so those models get the
    # default text response (untimed single segment).
    verbose = model == "whisper-1"
    with open(path, "rb") as f:
        if verbose:
            response = await client.audio.transcriptions.create(
                model=model,
                file=f,
                response_format="verbose_json",
            )
        else:
            response = await client.audio.transcriptions.create(
                model=model,
                file=f,
            )
    text = response.text.strip()
    log.info("Transcribed %s via OpenAI %s (%d chars)", path.suffix, model, len(text))
    await _record_cloud_stt(model, text)
    await _settle_cloud_stt(reservation, estimate)
    segments = _segments_from_api(getattr(response, "segments", None))
    if not segments and text:
        segments = [TranscriptSegment(0.0, 0.0, text)]
    return TranscriptionResult(
        text=text,
        segments=segments,
        language=str(getattr(response, "language", "") or ""),
        backend="openai_api",
        timed=_timed(segments),
        backend_detail=model,
    )


async def _transcribe_litellm(path: Path) -> str:
    """Transcribe using LiteLLM (string view)."""
    return (await _transcribe_litellm_result(path)).text


async def _transcribe_litellm_result(path: Path) -> TranscriptionResult:
    """Transcribe using LiteLLM (routes to the configured provider).

    LiteLLM's transcription response is text-only across providers, so the
    result is a single untimed segment — honest about carrying no timestamps.
    """
    import litellm

    model = str(_stt_config.get("cloud_model") or "whisper-1")
    reservation, estimate = await _reserve_cloud_stt(path)
    _disclose_cloud_stt(model)
    with open(path, "rb") as f:
        response = await litellm.atranscription(
            model=model,
            file=f,
        )
    text = response.text.strip()
    log.info("Transcribed %s via LiteLLM %s (%d chars)", path.suffix, model, len(text))
    await _record_cloud_stt(model, text)
    await _settle_cloud_stt(reservation, estimate)
    return TranscriptionResult(
        text=text,
        segments=[TranscriptSegment(0.0, 0.0, text)] if text else [],
        language=str(getattr(response, "language", "") or ""),
        backend="litellm",
        timed=False,
        backend_detail=model,
    )


def transcribe_buffer_sync(audio_bytes: bytes, suffix: str = ".webm") -> str:
    """Synchronously transcribe a raw audio buffer with the cached local model.

    Used by the streaming WebSocket handler, which re-runs the model on a
    growing buffer every ~1s. Blocking — callers MUST offload to a thread
    via ``asyncio.to_thread``. Returns empty string if faster-whisper
    isn't installed (streaming has no cloud fallback — it would be too
    slow and too expensive to call the OpenAI API every second).
    """
    try:
        from faster_whisper import WhisperModel  # noqa: F401
    except ImportError:
        return ""

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(audio_bytes)
        temp_path = Path(f.name)
    try:
        return _transcribe_faster_whisper(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)


def _transcribe_faster_whisper(path: Path, _retry: bool = True) -> str:
    """Transcribe using the faster-whisper library (string view)."""
    return _transcribe_faster_whisper_result(path, _retry=_retry).text


def _transcribe_faster_whisper_result(
    path: Path, _retry: bool = True
) -> TranscriptionResult:
    """Transcribe using the faster-whisper library (CTranslate2 backend).

    Preferred local backend: ~4x faster than openai-whisper on CPU, ~100MB
    install vs. ~1GB for the openai-whisper + PyTorch stack. Model / device /
    compute_type are resolved by :func:`_resolve_backend` (GPU if its runtime
    libs load, else CPU ``base``); language comes from the voice.yaml ``stt:``
    block via :func:`set_transcribe_config`.

    If a GPU that resolved at startup dies mid-session, the CUDA transcribe
    raises; we invalidate the backend (re-resolve → CPU) and retry ONCE so
    voice never hard-fails on a dead GPU. ``_retry`` is the internal guard
    against an infinite loop.
    """
    key = _resolve_backend()  # (model, device, compute_type) — probes GPU once
    model = _get_or_load_model(key)

    language = _stt_config.get("language") or None  # None = auto-detect
    try:
        segments, info = model.transcribe(
            str(path), beam_size=5, vad_filter=True, language=language,
        )
        # Materialize in ONE pass (the generator is consumable once) — the
        # joined text keeps the exact legacy rule so the string API's output
        # is byte-identical to what it produced before segments existed.
        segs = _segments_from_api(segments)
        text = " ".join(s.text for s in segs).strip()
    except Exception:
        if _retry and key[1] == "cuda":
            log.warning(
                "CUDA whisper failed mid-session — re-resolving to CPU + retry"
            )
            _invalidate_backend(key)
            return _transcribe_faster_whisper_result(path, _retry=False)  # CPU now
        raise
    log.info(
        "Transcribed %s via faster-whisper (%s, %.1fs audio, %d chars)",
        path.suffix, getattr(info, "language", ""), getattr(info, "duration", 0.0),
        len(text),
    )
    return TranscriptionResult(
        text=text,
        segments=segs,
        language=str(getattr(info, "language", "") or ""),
        backend="faster_whisper",
        timed=_timed(segs),
        backend_detail=f"{key[0]}@{key[1]}",
    )


def _transcribe_local(path: Path) -> str:
    """Transcribe using the openai-whisper library (string view)."""
    return _transcribe_local_result(path).text


def _transcribe_local_result(path: Path) -> TranscriptionResult:
    """Transcribe using the openai-whisper library (heavier fallback)."""
    global _openai_whisper_model
    import whisper

    if _openai_whisper_model is None:
        _openai_whisper_model = whisper.load_model("base")
    result = _openai_whisper_model.transcribe(str(path))
    text = result["text"].strip()
    log.info("Transcribed %s locally via whisper (%d chars)", path.suffix, len(text))
    segs = _segments_from_api(result.get("segments"))
    return TranscriptionResult(
        text=text,
        segments=segs if segs else ([TranscriptSegment(0.0, 0.0, text)] if text else []),
        language=str(result.get("language") or ""),
        backend="openai_whisper",
        timed=_timed(segs),
        backend_detail="base",
    )
