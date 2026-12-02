"""Chat-facing text-to-speech synthesis.

Audio-output path for the chat UI's "play this reply" button AND the
dashboard cosmic voice conversation loop (per-sentence streaming TTS).

Routes through :func:`agntspace.video.tts.synthesize_with_chain` with a
provider chain built from the ``voice-conversation`` skill's voice.yaml
``tts:`` block (Rule 12 — strategy in YAML):

    elevenlabs → openai → pocket → piper → pyttsx3

Cloud providers resolve API keys env-var-first, then the encrypted
credential store (Rule 7 — keys NEVER live in YAML). Providers without a
key are skipped silently, so a local-only install never makes a network
call and lands on Pocket TTS (Kyutai, MIT) — the license-clean local
neural voice — before the legacy piper / pyttsx3 fallbacks.

2026-04-28 cleanup: removed the direct ``edge_tts`` (GPL-3.0) dependency.
2026-06-12: rewired from the hardcoded styles.yaml fallback chain (which
in practice bottomed out at pyttsx3 = robotic Windows SAPI) to the
voice.yaml-driven neural chain above.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import uuid
from typing import Any

from agntspace.infra.config import get_settings
from agntspace.video.tts import (
    TTSProviderUnavailable,
    prewarm_pocket,
    sanitize_for_tts,
    synthesize_with_chain,
)

log = logging.getLogger(__name__)

# Synthesis hard cap. ~4 KB of text is already ~30 seconds of audio —
# anything bigger is almost always a pasted document, not a chat reply,
# and we'd rather refuse fast than burn time generating audio nobody
# listens to all the way through.
MAX_TEXT_CHARS = 4000

# Per-call ceiling. Cloud neural replies in <2s and warmed Pocket in <3s,
# but a COLD Pocket load (first call after boot when prewarm hasn't
# finished) legitimately needs model-load time on top of synthesis.
SYNTHESIS_TIMEOUT_SECONDS = 60.0

# Default logical voice — resolved per-provider by the voice.yaml `voices:`
# map (or each provider's own default when the map leaves it empty).
DEFAULT_VOICE = "liam"

# Engine fallback when voice.yaml is missing/malformed. Local-only — never
# defaults to a cloud call without explicit YAML configuration.
_FALLBACK_TTS_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode safety net when voice.yaml is unreadable
    "provider_order": ["pocket", "piper", "pyttsx3"],
    "voices": {"pocket": "alba", "piper": "", "openai": "nova", "elevenlabs": ""},
    "elevenlabs_model": "eleven_flash_v2_5",
    "openai_model": "gpt-4o-mini-tts",
    "elevenlabs_budget_cost_per_1000_chars": 0.02,
    "openai_budget_cost_per_1000_chars": 0.02,
}

# Cloud provider id → (env var, credential-store service name). Env wins —
# same precedence the LLM factory uses (factory.py credential resolution).
_PROVIDER_KEY_SOURCES: dict[str, tuple[str, str]] = {  # arch:deterministic — vendor env-var names + store service keys, not strategy
    "elevenlabs": ("ELEVENLABS_API_KEY", "elevenlabs"),
    "openai": ("OPENAI_API_KEY", "openai"),
}


class TTSUnavailable(RuntimeError):
    """Raised when no TTS provider can satisfy the request.

    The route handler maps this to a 503 with a concrete remediation hint
    (e.g. ``pip install agntspace[voice]`` for Pocket TTS).
    """

    def __init__(self, message: str, *, install_hint: str = "") -> None:
        super().__init__(message)
        self.install_hint = install_hint


def prewarm_local_tts() -> None:
    """Fire-and-forget Pocket model prewarm at server startup.

    Synchronous body designed to run inside ``asyncio.to_thread`` (or any
    worker thread) from the lifespan. Never raises — a failed prewarm just
    means the first spoken turn pays the cold-load cost.
    """
    prewarm_pocket("alba")


def _resolve_tts_config(skill_loader: Any) -> dict[str, Any]:
    """Load the ``tts:`` block from voice-conversation/voice.yaml.

    NOTE: ``load_skill_config_file`` (reads config/*.yaml) — NOT
    ``get_skill_config`` (reads SKILL.md frontmatter). Confusing the two is
    the documented silent no-op bug class (feedback_skill_loader_api).
    Falls back to the deterministic local-only chain on any failure.
    """
    if skill_loader is None:
        return _FALLBACK_TTS_CONFIG
    try:
        data = skill_loader.load_skill_config_file("voice-conversation", "voice.yaml")
        if isinstance(data, dict):
            tts = data.get("tts")
            if isinstance(tts, dict) and tts.get("provider_order"):
                return tts
    except Exception as exc:  # noqa: BLE001 — config load is best-effort
        log.debug("voice.yaml tts config load failed: %s", exc)
    return _FALLBACK_TTS_CONFIG


def _resolve_api_key(provider: str, credential_store: Any) -> str:
    """Env-var first, then the encrypted credential store. Empty = no key."""
    sources = _PROVIDER_KEY_SOURCES.get(provider)
    if sources is None:
        return ""
    env_name, service = sources
    env_val = (os.environ.get(env_name) or "").strip()
    if env_val:
        return env_val
    if credential_store is None:
        return ""
    try:
        creds = credential_store.get(service) or {}
        return str(creds.get("api_key") or "").strip()
    except Exception as exc:  # noqa: BLE001 — broken store = no key, never crash TTS
        log.debug("credential lookup for %s failed: %s", provider, exc)
        return ""


def _local_mode_active() -> bool:
    """True when the LLM runs in pure-local mode — the user's privacy
    posture. Fail-open to False (cloud allowed) only when settings are
    unreadable, which never happens on a booted server."""
    try:
        return str(get_settings().llm.mode or "").strip().lower() == "local"
    except Exception:  # noqa: BLE001
        return False


def _build_provider_chain(
    cfg: dict[str, Any], credential_store: Any,
) -> list[dict[str, Any]]:
    """Translate the voice.yaml ``tts:`` block into synthesize_with_chain
    provider entries, resolving cloud API keys along the way.

    PRIVACY GATE: in pure-local LLM mode the reply text must not leave the
    machine just to be spoken — cloud TTS providers are dropped from the
    chain even when an API key is on file, unless the user explicitly opts
    in via voice.yaml ``allow_cloud_in_local_mode: true``. Mirrors the
    exposure-dashboard posture (LINDDUN unawareness): no silent cloud
    egress the user didn't choose.
    """
    order = cfg.get("provider_order") or _FALLBACK_TTS_CONFIG["provider_order"]
    voices = cfg.get("voices") if isinstance(cfg.get("voices"), dict) else {}
    block_cloud = _local_mode_active() and not bool(cfg.get("allow_cloud_in_local_mode"))
    chain: list[dict[str, Any]] = []
    for raw in order:
        pid = str(raw or "").strip().lower()
        if not pid:
            continue
        if block_cloud and pid in _PROVIDER_KEY_SOURCES:
            log.debug("TTS provider %s skipped — pure-local mode privacy gate", pid)
            continue
        entry: dict[str, Any] = {
            "id": pid,
            "enabled": True,
            "voice": str((voices or {}).get(pid) or "").strip(),
        }
        if pid in _PROVIDER_KEY_SOURCES:
            entry["api_key"] = _resolve_api_key(pid, credential_store)
            entry["model"] = str(
                cfg.get(f"{pid}_model")
                or _FALLBACK_TTS_CONFIG.get(f"{pid}_model")
                or ""
            ).strip()
            entry["budget_cost_per_1000_chars"] = cfg.get(
                f"{pid}_budget_cost_per_1000_chars",
                _FALLBACK_TTS_CONFIG.get(f"{pid}_budget_cost_per_1000_chars", 0.02),
            )
        chain.append(entry)
    return chain


def resolve_pocket_stream(
    skill_loader: Any = None,
    credential_store: Any = None,
) -> tuple[bool, str]:
    """Return ``(streamable, pocket_voice)``.

    ``streamable`` is True only when the resolved provider chain head (after
    the privacy gate) is Pocket AND the local streaming engine is installed —
    i.e. the chunked-WAV streaming endpoint is a strict win over the full-clause
    path. The same decision :func:`synthesize_speech` uses for its fast WAV
    path, factored out so ``GET /api/speak/stream`` can gate on it without
    re-implementing the chain logic. Never raises — any failure means "not
    streamable", and the caller falls back to the full POST ``/api/speak``.
    """
    head_id = ""
    head_voice = ""
    try:
        chain = _build_provider_chain(_resolve_tts_config(skill_loader), credential_store)
        if chain:
            head_id = str(chain[0].get("id") or "").strip().lower()
            head_voice = str(chain[0].get("voice") or "").strip()
    except Exception as exc:  # noqa: BLE001 — resolution must never break TTS
        log.debug("pocket-stream chain resolution failed: %s", exc)
        return False, ""
    if head_id != "pocket":
        return False, ""
    try:
        from agntspace.llm import voice_tts  # noqa: PLC0415 — optional heavy import (torch)

        if not voice_tts.is_available():
            return False, ""
    except Exception:  # noqa: BLE001 — extra not importable
        return False, ""
    return True, (head_voice or "alba")


async def synthesize_speech(
    text: str,
    *,
    voice: str = DEFAULT_VOICE,
    skill_loader: Any = None,
    credential_store: Any = None,
) -> tuple[bytes, str]:
    """Synthesize ``text`` and return ``(audio_bytes, media_type)``.

    FAST LOCAL PATH (the per-clause latency win for the cosmic voice loop):
    when the resolved provider chain would pick Pocket TTS *first* — pure-local
    mode, or any mode with no cloud TTS key on file — AND the streaming voice
    engine is installed, synthesize straight to in-memory WAV via
    :mod:`agntspace.llm.voice_tts`. NO ffmpeg, NO ffprobe, NO temp file: the
    old file pipeline spawned two subprocesses + disk I/O + an MP3 encode per
    spoken clause (~1.5–3s overhead). The browser plays WAV natively, so the
    same Pocket engine + voice now answers in ~0.2s warm.

    Otherwise (a cloud voice is selected, or the voice extra isn't installed)
    fall through to the legacy MP3 chain so ElevenLabs/OpenAI's better voices
    still win. Same failure surface as :func:`synthesize` (TTSUnavailable).
    """
    cleaned = sanitize_for_tts(text or "").strip()
    if not cleaned:
        raise TTSUnavailable("Empty text after sanitization")
    if len(cleaned) > MAX_TEXT_CHARS:
        cleaned = cleaned[:MAX_TEXT_CHARS]

    # Resolve what the chain WOULD pick first (after the privacy gate drops
    # cloud providers in pure-local mode). If that head is Pocket, the fast
    # streaming-WAV surface is a strict improvement over the file pipeline —
    # identical engine + voice, just no ffmpeg/file tax.
    head_id = ""
    head_voice = ""
    try:
        chain = _build_provider_chain(_resolve_tts_config(skill_loader), credential_store)
        if chain:
            head_id = str(chain[0].get("id") or "").strip().lower()
            head_voice = str(chain[0].get("voice") or "").strip()
    except Exception as exc:  # noqa: BLE001 — chain resolution must never break TTS
        log.debug("fast-path chain resolution failed: %s", exc)

    if head_id == "pocket":
        from agntspace.llm import voice_tts  # noqa: PLC0415 — optional heavy import (torch)

        if voice_tts.is_available():
            pocket_voice = head_voice or "alba"
            try:
                wav = await asyncio.wait_for(
                    asyncio.to_thread(voice_tts.synthesize_wav, cleaned, pocket_voice),
                    timeout=SYNTHESIS_TIMEOUT_SECONDS,
                )
            except voice_tts.VoiceTTSUnavailable:
                wav = b""  # extra not actually loadable → fall through to chain
            except TimeoutError as exc:
                raise TTSUnavailable("TTS synthesis timed out") from exc
            except Exception as exc:  # noqa: BLE001 — any engine miss → legacy chain
                log.debug("fast WAV path failed (%s) — falling back to chain", exc)
                wav = b""
            if wav:
                return wav, "audio/wav"

    # Legacy MP3 chain (cloud voices, or Pocket via the file pipeline when the
    # fast engine is absent). ``cleaned`` is already sanitized + capped, so the
    # re-sanitization inside synthesize() is an idempotent no-op.
    audio = await synthesize(
        cleaned,
        voice=voice,
        skill_loader=skill_loader,
        credential_store=credential_store,
    )
    return audio, "audio/mpeg"


async def synthesize(
    text: str,
    *,
    voice: str = DEFAULT_VOICE,
    skill_loader: Any = None,
    credential_store: Any = None,
) -> bytes:
    """Synthesize ``text`` to MP3 bytes using the first available provider.

    Returns the full MP3 payload as bytes (callers can stream it). Raises
    :class:`TTSUnavailable` when no provider can produce audio. Sanitization
    (em-dash, AGNT, AI → A.I., …) is applied before the provider sees the
    text. ``skill_loader`` + ``credential_store`` come from app.state via
    the route handler; both optional so legacy callers keep working (they
    just get the local-only fallback chain).
    """
    cleaned = sanitize_for_tts(text or "").strip()
    if not cleaned:
        raise TTSUnavailable("Empty text after sanitization")
    if len(cleaned) > MAX_TEXT_CHARS:
        cleaned = cleaned[:MAX_TEXT_CHARS]
    try:
        return await asyncio.wait_for(
            _synthesize_via_chain(
                cleaned,
                voice=voice,
                skill_loader=skill_loader,
                credential_store=credential_store,
            ),
            timeout=SYNTHESIS_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        raise TTSUnavailable("TTS synthesis timed out") from exc


async def _synthesize_via_chain(
    text: str,
    *,
    voice: str,
    skill_loader: Any,
    credential_store: Any,
) -> bytes:
    """Run text through the voice.yaml provider chain to a temp dir, return
    the MP3 bytes. Cleans up the temp tree regardless of outcome."""
    cfg = _resolve_tts_config(skill_loader)
    providers = _build_provider_chain(cfg, credential_store)

    # Per-call temp dir under the app cache so concurrent requests don't
    # clobber each other. UUID4 keeps collisions effectively impossible.
    cache_root = get_settings().app_dir / "cache" / "tts"
    scene_dir = cache_root / uuid.uuid4().hex
    try:
        result = await synthesize_with_chain(
            scene_id="chat",
            text=text,
            voice=voice,
            providers=providers,
            output_dir=scene_dir,
        )
    except TTSProviderUnavailable as exc:
        raise TTSUnavailable(
            "TTS unavailable — install 'pip install agntspace[voice]' for the "
            "local neural voice (Pocket TTS), or add an ElevenLabs/OpenAI key",
            install_hint="pip install agntspace[voice]",
        ) from exc
    except Exception as exc:
        # Map every other failure to TTSUnavailable so the route handler
        # returns a single shape — "TTS failed: <reason>" — that the UI
        # can render as a single error path.
        raise TTSUnavailable(f"TTS synthesis failed: {exc}") from exc

    if result.provider_used == "empty" or not result.path or not result.path.exists():
        # Chain returns an empty result for empty text (we already rejected
        # above) or a None-path provider miss. Either way: no audio.
        raise TTSUnavailable("TTS synthesis produced no audio")

    try:
        return result.path.read_bytes()
    finally:
        # Best-effort cleanup. Failures here are benign — the whole tree
        # is in the app cache and will be reaped on next boot.
        try:
            if scene_dir.exists():
                shutil.rmtree(scene_dir, ignore_errors=True)
        except Exception:
            log.debug("temp-dir cleanup failed for %s", scene_dir, exc_info=True)
