"""TTS provider abstraction — permissive-license providers only.

Provider tiers (first available wins, order is caller-configured):
  cloud neural — elevenlabs (xi-api-key, eleven_flash_v2_5, ~75ms),
                 openai (same Bearer key as the chat provider, gpt-4o-mini-tts)
  local neural — pocket (Kyutai Pocket TTS, MIT code + CC-BY-4.0 weights,
                 ~6x realtime on CPU, no key, no network),
                 piper-tts (legacy local, MIT @ ==1.2.0 ONLY — 1.3+ is GPL)
  last resort  — pyttsx3 (OS system voices, MPL-2.0, robotic)

Cloud providers use raw httpx (already a base dep) — no vendor SDKs, no new
license surface. Providers whose `api_key` field is empty are skipped
silently so a local-only install never makes a network call.

2026-04-28 cleanup: removed `edge-tts` (GPL-3.0) and `mutagen` (GPL-2.0+) per
the no-copyleft-deps policy in CLAUDE.md Rule 6. MP3 duration is now probed
via `ffprobe` (bundled with ffmpeg, which we already require as a system dep).
The `rate` parameter is silently ignored on this code path. 2026-06-12:
added elevenlabs / openai / pocket neural providers + the shared
``synthesize_with_chain`` walker so chat voice (/api/speak) and video
narration run the same engine with different YAML-driven chains.

All heavy imports are lazy; no-deps installation never crashes. Missing
providers are skipped silently and logged at INFO level.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)


@dataclass
class TTSResult:
    """One scene's audio output."""

    path: Path
    duration_seconds: float
    provider_used: str    # "elevenlabs" / "openai" / "pocket" / "piper-tts" / "pyttsx3" / "empty"


class TTSProviderUnavailable(RuntimeError):
    """All configured providers failed."""


# ── Public API ──────────────────────────────────────────────────

async def synthesize_scene(
    scene_id: str,
    text: str,
    *,
    voice: str,
    rate: str = "-5%",
    output_dir: Path,
    skill_loader: Any = None,
) -> TTSResult:
    """Generate a single scene's TTS clip.

    Walks the provider chain from styles.yaml (piper-tts → pyttsx3) and
    returns the first successful result. Returns an empty-path TTSResult
    (provider_used="empty") if text is empty after sanitization. Raises
    TTSProviderUnavailable only if all providers fail.
    """

    providers = _resolve_provider_chain(skill_loader)
    return await synthesize_with_chain(
        scene_id, text, voice=voice, providers=providers, output_dir=output_dir,
    )


async def synthesize_with_chain(
    scene_id: str,
    text: str,
    *,
    voice: str,
    providers: list[dict[str, Any]],
    output_dir: Path,
) -> TTSResult:
    """Walk an explicit provider chain and return the first success.

    The shared engine behind BOTH video narration (chain from styles.yaml)
    and chat voice (/api/speak — chain from voice-conversation/voice.yaml).
    Each provider entry is a dict:

        {"id": "elevenlabs" | "openai" | "pocket" | "piper" | "piper-tts"
               | "pyttsx3",
         "enabled": bool (default True),
         "voice": str (single resolved voice — speak.py shape) OR
         "voices": {logical: provider_voice} (styles.yaml shape),
         "model": str (cloud model id, optional),
         "api_key": str (cloud providers — empty = skip silently)}

    Contract: a provider returning None or raising falls through to the
    next; cloud providers with no api_key are skipped without noise.
    Raises TTSProviderUnavailable only when EVERY provider fails.
    """

    output_dir.mkdir(parents=True, exist_ok=True)
    clean = sanitize_for_tts(text)
    if not clean.strip():
        return TTSResult(path=Path(), duration_seconds=0.0, provider_used="empty")

    last_err: Exception | None = None

    # Log the actual chain we're walking so silent fall-throughs are
    # visible in the server log (e.g. when a provider is configured but
    # disabled, or when a provider returns None without raising).
    log.info(
        "TTS scene=%s walking chain: %s",
        scene_id,
        " → ".join(p.get("id", "?") for p in providers if p.get("enabled", True)),
    )

    for provider_cfg in providers:
        pid = provider_cfg.get("id", "")
        if not provider_cfg.get("enabled", True):
            log.info("TTS scene=%s provider=%s SKIPPED (enabled=false)", scene_id, pid)
            continue

        voice_map = provider_cfg.get("voices", {}) or {}
        # speak.py passes a single pre-resolved voice; styles.yaml passes a
        # logical→provider voice map keyed by the caller's `voice` argument.
        cfg_voice = str(provider_cfg.get("voice") or "").strip()
        api_key = str(provider_cfg.get("api_key") or "").strip()
        try:
            result: TTSResult | None = None
            if pid == "edge-tts":
                # 2026-04-28: edge-tts removed per no-copyleft policy. Skip
                # any leftover entry in user vault styles.yaml so the chain
                # falls through without a hard error.
                log.info("TTS scene=%s skipping edge-tts (removed in 1.41.0 — GPL)", scene_id)
                continue
            elif pid == "elevenlabs":
                if not api_key:
                    log.info("TTS scene=%s elevenlabs SKIPPED (no API key)", scene_id)
                    continue
                log.info("TTS scene=%s trying elevenlabs", scene_id)
                result = await _try_elevenlabs(
                    scene_id, clean, voice=cfg_voice, api_key=api_key,
                    model=str(provider_cfg.get("model") or "eleven_flash_v2_5"),
                    output_dir=output_dir,
                    budget_cost_per_1000_chars=provider_cfg.get(
                        "budget_cost_per_1000_chars", 0.02,
                    ),
                )
            elif pid == "openai":
                if not api_key:
                    log.info("TTS scene=%s openai SKIPPED (no API key)", scene_id)
                    continue
                log.info("TTS scene=%s trying openai tts", scene_id)
                result = await _try_openai_tts(
                    scene_id, clean, voice=cfg_voice or "nova", api_key=api_key,
                    model=str(provider_cfg.get("model") or "gpt-4o-mini-tts"),
                    output_dir=output_dir,
                    budget_cost_per_1000_chars=provider_cfg.get(
                        "budget_cost_per_1000_chars", 0.02,
                    ),
                )
            elif pid == "pocket":
                log.info("TTS scene=%s trying pocket (local neural)", scene_id)
                result = await _try_pocket(
                    scene_id, clean, voice=cfg_voice or "alba", output_dir=output_dir,
                )
            elif pid in ("piper", "piper-tts"):
                resolved = cfg_voice or voice_map.get(voice) or "en_US-ryan-high"
                log.info("TTS scene=%s trying piper-tts voice=%s", scene_id, resolved)
                result = await _try_piper(scene_id, clean,
                                          voice=resolved, output_dir=output_dir)
            elif pid == "pyttsx3":
                log.info("TTS scene=%s trying pyttsx3 (last-resort robotic OS voice)", scene_id)
                result = await _try_pyttsx3(scene_id, clean, output_dir=output_dir)
            else:
                log.warning("TTS scene=%s unknown provider %r; skipping", scene_id, pid)
                continue

            if result is not None:
                log.info("TTS %s synthesized via %s (%.1fs)",
                         scene_id, result.provider_used, result.duration_seconds)
                return result
            # Silent None-return: provider imported + ran but produced no file.
            # WARN visibly so the chain's quality drift can be diagnosed.
            log.warning(
                "TTS scene=%s provider=%s returned None (likely empty audio "
                "or zero-byte output); falling through",
                scene_id, pid,
            )
        except Exception as exc:  # noqa: BLE001 — best-effort chain
            last_err = exc
            log.warning("TTS provider %s failed for %s: %s: %s",
                        pid, scene_id, type(exc).__name__, exc)
            continue

    raise TTSProviderUnavailable(
        f"All TTS providers failed for scene {scene_id!r}; last error: {last_err}"
    )


def sanitize_for_tts(text: str) -> str:
    """Strip TTS-hostile characters per styles.yaml validation rules.

    Pure function — em-dash → comma, ellipsis → period, AGNT → Agent.
    Safe to call before queuing TTS regardless of provider.
    """

    if not text:
        return ""
    out = text
    out = out.replace("—", ", ").replace("–", ", ").replace("…", ".")
    out = out.replace("’", "'").replace("‘", "'")
    out = out.replace("“", '"').replace("”", '"')
    out = out.replace("AgntSpace", "Agent Space").replace("AGNTSPACE", "Agent Space")
    out = out.replace("AGNT", "Agent")
    out = out.replace(" AI ", " A.I. ").replace(" AI.", " A.I.")
    return out


# ── Provider chain resolution ───────────────────────────────────

_FALLBACK_CHAIN = [
    {"id": "piper-tts", "enabled": True,
     "voices": {"liam": "en_US-ryan-high"}},
    {"id": "pyttsx3", "enabled": True, "voices": {}},
]


def _resolve_provider_chain(skill_loader: Any) -> list[dict[str, Any]]:
    """Load provider chain from styles.yaml, fall back to hardcoded defaults."""

    if skill_loader is None:
        return _FALLBACK_CHAIN
    try:
        data = skill_loader.load_skill_config_file("video-producer", "styles.yaml")
        if isinstance(data, dict):
            providers = (data.get("tts") or {}).get("providers") or []
            if providers:
                return providers
    except Exception as exc:  # noqa: BLE001
        log.debug("styles.yaml provider chain load failed: %s", exc)
    return _FALLBACK_CHAIN


# ── Helpers ─────────────────────────────────────────────────────


async def _probe_mp3_duration(path: Path) -> float:
    """Probe MP3 duration in seconds via ffprobe.

    2026-04-28 replacement for ``mutagen.mp3.MP3(...)`` (mutagen is GPL-2.0+,
    removed per CLAUDE.md Rule 6). ffprobe ships with ffmpeg, which is
    already a documented system dep for the [video] extra. Returns 0.0
    on any probe failure — duration is metadata; a missing value never
    breaks the synthesis pipeline.
    """
    from agntspace.infra.ffmpeg import ffprobe_bin as _ffprobe_bin  # noqa: PLC0415
    ffprobe_bin = _ffprobe_bin()
    if not ffprobe_bin:
        log.warning("ffprobe not on PATH — duration metadata will be 0.0")
        return 0.0
    try:
        proc = await asyncio.create_subprocess_exec(
            ffprobe_bin, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            **no_window_kwargs(),
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            log.warning("ffprobe %s failed: %s", path.name,
                        stderr.decode("utf-8", "replace").strip())
            return 0.0
        text = stdout.decode("utf-8", "replace").strip()
        if not text:
            return 0.0
        return round(float(text), 2)
    except Exception as exc:  # noqa: BLE001 — best-effort metadata
        log.warning("ffprobe probe of %s raised: %s", path.name, exc)
        return 0.0


# ── Provider implementations ────────────────────────────────────


# ElevenLabs voice id used when the YAML leaves `voices.elevenlabs` empty.
# "Rachel" — the canonical default premade voice present on every account.
_ELEVENLABS_DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # arch:deterministic — vendor's stable premade-voice id, not strategy
_CLOUD_TTS_TIMEOUT_SECONDS = 30.0  # arch:deterministic — network ceiling for one cloud synthesis call


def _cloud_tts_estimate(text: str, cost_per_1000_chars: object) -> Decimal:
    """Conservative configurable cash hold for a cloud speech attempt."""
    try:
        unit_cost = Decimal(str(cost_per_1000_chars))
        if unit_cost <= 0:
            raise InvalidOperation
    except (InvalidOperation, TypeError, ValueError):
        unit_cost = Decimal("0.02")
    units = max(Decimal("1"), Decimal(len(text)) / Decimal("1000"))
    return (units * unit_cost).quantize(Decimal("0.000001"))


async def _reserve_cloud_tts(
    text: str, cost_per_1000_chars: object,
) -> tuple[object | None, Decimal]:
    from agntspace.llm.budget_ownership import shared_inference_budget_admission

    estimate = _cloud_tts_estimate(text, cost_per_1000_chars)
    admission = shared_inference_budget_admission()
    if admission is None:
        return None, estimate
    return await admission.reserve(estimate), estimate


async def _settle_cloud_tts(reservation: object | None, estimate: Decimal) -> None:
    from agntspace.llm.budget_ownership import shared_inference_budget_admission

    admission = shared_inference_budget_admission()
    if admission is None or reservation is None:
        return
    try:
        await admission.settle(reservation, estimate)
    except Exception:
        # A completed provider response must not be repeated because audit
        # settlement failed after disclosure.
        log.debug("cloud TTS reservation settlement failed", exc_info=True)


async def _try_elevenlabs(
    scene_id: str,
    text: str,
    *,
    voice: str,
    api_key: str,
    model: str,
    output_dir: Path,
    budget_cost_per_1000_chars: object = 0.02,
) -> TTSResult | None:
    """Cloud neural — ElevenLabs. Raw httpx, no vendor SDK.

    POST /v1/text-to-speech/{voice_id}?output_format=mp3_44100_128 with the
    xi-api-key header. Default model eleven_flash_v2_5 (~75ms model latency,
    half-price vs multilingual v2). Response body is the MP3 bytes directly.
    """

    import httpx  # noqa: PLC0415 — lazy; base dep but keep the module import-light

    reservation, estimate = await _reserve_cloud_tts(
        text, budget_cost_per_1000_chars,
    )
    voice_id = voice or _ELEVENLABS_DEFAULT_VOICE_ID
    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        "?output_format=mp3_44100_128"
    )
    async with httpx.AsyncClient(timeout=_CLOUD_TTS_TIMEOUT_SECONDS) as client:
        resp = await client.post(
            url,
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": text, "model_id": model or "eleven_flash_v2_5"},
        )
    if resp.status_code != 200:
        # 401 bad key / 402 out of credits / 422 bad voice — all fall through.
        raise RuntimeError(
            f"elevenlabs HTTP {resp.status_code}: {resp.text[:200]}"
        )
    body = resp.content
    if not body:
        return None

    mp3_path = output_dir / f"{scene_id}.mp3"
    mp3_path.write_bytes(body)
    duration = await _probe_mp3_duration(mp3_path)
    await _settle_cloud_tts(reservation, estimate)
    return TTSResult(path=mp3_path, duration_seconds=duration, provider_used="elevenlabs")


async def _try_openai_tts(
    scene_id: str,
    text: str,
    *,
    voice: str,
    api_key: str,
    model: str,
    output_dir: Path,
    budget_cost_per_1000_chars: object = 0.02,
) -> TTSResult | None:
    """Cloud neural — OpenAI ``/v1/audio/speech``. Raw httpx, no vendor SDK.

    Reuses the SAME Bearer key as the OpenAI chat provider — if cloud chat
    works, this works with zero extra setup. gpt-4o-mini-tts at ~$0.015/min.
    """

    import httpx  # noqa: PLC0415

    reservation, estimate = await _reserve_cloud_tts(
        text, budget_cost_per_1000_chars,
    )
    async with httpx.AsyncClient(timeout=_CLOUD_TTS_TIMEOUT_SECONDS) as client:
        resp = await client.post(
            "https://api.openai.com/v1/audio/speech",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model or "gpt-4o-mini-tts",
                "voice": voice or "nova",
                "input": text,
                "response_format": "mp3",
            },
        )
    if resp.status_code != 200:
        raise RuntimeError(
            f"openai tts HTTP {resp.status_code}: {resp.text[:200]}"
        )
    body = resp.content
    if not body:
        return None

    mp3_path = output_dir / f"{scene_id}.mp3"
    mp3_path.write_bytes(body)
    duration = await _probe_mp3_duration(mp3_path)
    await _settle_cloud_tts(reservation, estimate)
    return TTSResult(path=mp3_path, duration_seconds=duration, provider_used="openai")


# Pocket TTS model + per-voice prompt-state caches. The model load is the
# expensive step (~seconds cold, ~700MB RSS); generation after that runs
# ~6x realtime on 2 CPU cores. Module-level singletons guarded by a lock
# because synthesis runs in asyncio.to_thread worker threads.
_POCKET_LOCK = threading.Lock()
_POCKET_MODEL: Any = None
_POCKET_VOICE_STATES: dict[str, Any] = {}


def _pocket_generate_sync(text: str, voice: str) -> tuple[Any, int]:
    """Load (cached) Pocket model + voice state and synthesize. Sync; run
    via asyncio.to_thread. Returns (1-D float numpy array, sample_rate).
    Raises ImportError when pocket-tts isn't installed."""

    global _POCKET_MODEL  # noqa: PLW0603 — module-level model singleton by design

    with _POCKET_LOCK:
        if _POCKET_MODEL is None:
            from pocket_tts import TTSModel  # noqa: PLC0415 — lazy heavy import (torch)
            log.info("Pocket TTS: loading model (one-time, ~700MB RSS)")
            _POCKET_MODEL = TTSModel.load_model()
        model = _POCKET_MODEL
        state = _POCKET_VOICE_STATES.get(voice)
        if state is None:
            state = model.get_state_for_audio_prompt(voice)
            _POCKET_VOICE_STATES[voice] = state
        audio = model.generate_audio(state, text)

    audio_np = audio.detach().cpu().numpy().squeeze() if hasattr(audio, "detach") else audio
    return audio_np, int(model.sample_rate)


def prewarm_pocket(voice: str = "alba") -> bool:
    """Load the Pocket model + one voice state ahead of the first request.

    Called from a background thread at server startup (speak.prewarm_local_tts)
    so the user's first spoken turn doesn't pay the cold-load cost. Returns
    True when warmed, False when pocket-tts isn't installed or load failed.
    Never raises.
    """

    try:
        _pocket_generate_sync("Hi.", voice)
        log.info("Pocket TTS pre-warmed (voice=%s)", voice)
        return True
    except ImportError:
        log.info("Pocket TTS not installed — prewarm skipped (pip install agntspace[voice])")
        return False
    except Exception as exc:  # noqa: BLE001 — prewarm is best-effort
        log.warning("Pocket TTS prewarm failed: %s: %s", type(exc).__name__, exc)
        return False


async def _try_pocket(
    scene_id: str,
    text: str,
    *,
    voice: str,
    output_dir: Path,
) -> TTSResult | None:
    """Local neural — Kyutai Pocket TTS (MIT code, CC-BY-4.0 weights).

    100M params, sentencepiece tokenization (NO espeak/phonemizer GPL
    stack), ~6x realtime on 2 CPU cores. Synthesis runs in a worker thread;
    the float waveform is written as 16-bit WAV (stdlib wave + numpy — both
    guaranteed in the dep chain) then converted to MP3 via ffmpeg, matching
    every other provider's output contract.
    """

    import wave  # noqa: PLC0415

    from agntspace.infra.ffmpeg import ffmpeg_bin as _ffmpeg_bin  # noqa: PLC0415

    ffmpeg_bin = _ffmpeg_bin()
    if not ffmpeg_bin:
        raise ImportError("ffmpeg not on PATH; needed for pocket→mp3 conversion")

    audio_np, sample_rate = await asyncio.to_thread(_pocket_generate_sync, text, voice)
    if audio_np is None or getattr(audio_np, "size", 0) == 0:
        return None

    import numpy as np  # noqa: PLC0415 — transitive dep of pocket-tts

    pcm16 = (np.clip(audio_np, -1.0, 1.0) * 32767.0).astype("<i2")
    wav_path = output_dir / f"{scene_id}.wav"
    mp3_path = output_dir / f"{scene_id}.mp3"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())

    ff = await asyncio.create_subprocess_exec(
        ffmpeg_bin, "-y", "-i", str(wav_path),
        "-codec:a", "libmp3lame", "-qscale:a", "4", str(mp3_path),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        **no_window_kwargs(),
    )
    _, ff_err = await ff.communicate()
    wav_path.unlink(missing_ok=True)
    if ff.returncode != 0:
        raise RuntimeError(f"ffmpeg pocket→mp3 failed: {ff_err.decode('utf-8', 'replace')}")

    duration = await _probe_mp3_duration(mp3_path)
    return TTSResult(path=mp3_path, duration_seconds=duration, provider_used="pocket")


async def _try_piper(
    scene_id: str,
    text: str,
    *,
    voice: str,
    output_dir: Path,
) -> TTSResult | None:
    """Local — piper-tts. Auto-downloads ~80MB voice model on first use.

    piper-tts is invoked via subprocess (piper CLI) rather than Python
    bindings because the PyPI package has unstable native bindings
    across platforms. Output is wav; we convert to mp3 via ffmpeg.
    """

    import shutil  # noqa: PLC0415

    from agntspace.infra.ffmpeg import ffmpeg_bin as _ffmpeg_bin  # noqa: PLC0415

    piper_bin = shutil.which("piper")
    ffmpeg_bin = _ffmpeg_bin()
    if not piper_bin:
        raise ImportError("piper CLI not on PATH; install piper-tts")
    if not ffmpeg_bin:
        raise ImportError("ffmpeg not on PATH; needed for piper→mp3 conversion")

    wav_path = output_dir / f"{scene_id}.wav"
    mp3_path = output_dir / f"{scene_id}.mp3"

    proc = await asyncio.create_subprocess_exec(
        piper_bin, "--model", voice, "--output_file", str(wav_path),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        **no_window_kwargs(),
    )
    stdout, stderr = await proc.communicate(input=text.encode("utf-8"))
    if proc.returncode != 0:
        raise RuntimeError(f"piper exited {proc.returncode}: {stderr.decode('utf-8', 'replace')}")
    if not wav_path.exists() or wav_path.stat().st_size == 0:
        return None

    # Convert wav → mp3 via ffmpeg
    ff = await asyncio.create_subprocess_exec(
        ffmpeg_bin, "-y", "-i", str(wav_path),
        "-codec:a", "libmp3lame", "-qscale:a", "4", str(mp3_path),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        **no_window_kwargs(),
    )
    _, ff_err = await ff.communicate()
    wav_path.unlink(missing_ok=True)
    if ff.returncode != 0:
        raise RuntimeError(f"ffmpeg piper→mp3 failed: {ff_err.decode('utf-8', 'replace')}")

    duration = await _probe_mp3_duration(mp3_path)
    return TTSResult(
        path=mp3_path,
        duration_seconds=duration,
        provider_used="piper-tts",
    )


async def _try_pyttsx3(
    scene_id: str,
    text: str,
    *,
    output_dir: Path,
) -> TTSResult | None:
    """System voices — last resort. SAPI / NSSpeech / espeak. Lazy import.

    pyttsx3 is sync — we run it in a thread pool to avoid blocking the
    event loop. Saves wav, then converts to mp3 via ffmpeg (same as piper).
    """

    from agntspace.infra.ffmpeg import ffmpeg_bin as _ffmpeg_bin  # noqa: PLC0415
    ffmpeg_bin = _ffmpeg_bin()
    if not ffmpeg_bin:
        raise ImportError("ffmpeg not on PATH; needed for pyttsx3→mp3 conversion")

    try:
        import pyttsx3  # noqa: PLC0415
    except ImportError as exc:
        raise ImportError(f"pyttsx3 not available: {exc}") from exc

    wav_path = output_dir / f"{scene_id}.wav"
    mp3_path = output_dir / f"{scene_id}.mp3"

    def _run_sync() -> None:
        engine = pyttsx3.init()
        engine.save_to_file(text, str(wav_path))
        engine.runAndWait()
        engine.stop()

    await asyncio.to_thread(_run_sync)
    if not wav_path.exists() or wav_path.stat().st_size == 0:
        return None

    ff = await asyncio.create_subprocess_exec(
        ffmpeg_bin, "-y", "-i", str(wav_path),
        "-codec:a", "libmp3lame", "-qscale:a", "4", str(mp3_path),
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        **no_window_kwargs(),
    )
    _, ff_err = await ff.communicate()
    wav_path.unlink(missing_ok=True)
    if ff.returncode != 0:
        raise RuntimeError(f"ffmpeg pyttsx3→mp3 failed: {ff_err.decode('utf-8', 'replace')}")

    duration = await _probe_mp3_duration(mp3_path)
    return TTSResult(
        path=mp3_path,
        duration_seconds=duration,
        provider_used="pyttsx3",
    )
