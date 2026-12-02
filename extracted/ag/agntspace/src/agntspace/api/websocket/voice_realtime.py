"""WebSocket bridge: browser ↔ OpenAI Realtime API (native speech-to-speech).

This is the cloud sub-1s voice path — an alternative to the local STT→LLM→TTS
cascade. The browser streams raw mic PCM to us, we proxy it to OpenAI's Realtime
model, and stream the model's voice audio back. ~700ms voice-to-voice, with
OpenAI's server-side VAD handling turn-taking.

The backend is a transparent audio proxy that ALSO owns the session config
(personality + voice + server-VAD) and — once RT2 lands — executes AgntSpace
tools via the Realtime function-calling protocol, so the voice agent keeps
AgntSpace's tools/memory/identity rather than being a black-box voice. The
OpenAI API key NEVER reaches the browser (Rule 7): it lives in the encrypted
CredentialStore and is read here, server-side.

Privacy posture: this path sends the user's mic audio to OpenAI. It is OPT-IN —
``voice.yaml`` ``realtime.enabled`` defaults to false. When disabled, or when no
OpenAI key is on file, the bridge sends ``{"type":"error"}`` so the client falls
back to the fully-local cascade.

Protocol (browser ↔ /ws/voice-realtime):

Client → server:
  - Binary frames: raw PCM16 mono 24kHz mic audio (in order).
  - ``{"type": "cancel_response"}`` — barge-in: cancel the in-flight agent turn.
  - ``{"type": "commit"}`` — force a turn end (server-VAD usually handles this).

Server → client:
  - ``{"type": "ready", "voice": "...", "model": "..."}`` — bridge connected +
    session configured; the client may start streaming mic audio.
  - Binary frames: raw PCM16 mono 24kHz agent audio (response deltas).
  - ``{"type": "speech_started"}`` — server-VAD heard the user (duck playback).
  - ``{"type": "response_started"}`` / ``{"type": "response_done"}`` — agent
    turn boundaries (orb thinking → speaking → idle).
  - ``{"type": "transcript", "role": "user"|"assistant", "text": "...",
       "final": bool}`` — live transcripts for the caption.
  - ``{"type": "error", "detail": "..."}`` — fatal; the socket closes and the
    client falls back to the cascade.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import logging
import time
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

log = logging.getLogger(__name__)

# ── engine fallbacks (strategy lives in voice.yaml — Rule 12) ─────────────
# GA Realtime schema (session.audio.input/output, session.type:"realtime") — the
# legacy beta flat shape is rejected on GA-shape accounts (beta_api_shape_disabled,
# observed live 2026-06-15). Model is overridable in voice.yaml so users can point
# at whichever GA id their account exposes (gpt-realtime / gpt-realtime-2 / …).
_DEFAULT_MODEL = "gpt-realtime"  # arch:deterministic — engine fallback (GA model)
_DEFAULT_VOICE = "alloy"  # arch:deterministic — engine fallback (OpenAI voice id)
_PCM_RATE = 24000  # arch:deterministic — Realtime audio sample rate (Hz)
# GA format type is "audio/pcm" (the beta "pcm16" is rejected — verified live;
# supported: audio/pcm, audio/pcmu, audio/pcma). Wire bytes are still PCM16 LE.
_PCM_FORMAT = "audio/pcm"  # arch:deterministic — GA Realtime audio format id
_TRANSCRIBE_MODEL = "whisper-1"  # arch:deterministic — input-caption transcription
# server-VAD silence: 500ms matches the aggressive best-of-the-best endpoint
# (OpenAI Realtime's own default). The model's VAD is far better than a naive
# RMS gate, so 500ms here is safe where 500ms on the cascade would clip.
_DEFAULT_SILENCE_MS = 500  # arch:deterministic — engine fallback
_DEFAULT_VAD_THRESHOLD = 0.5  # arch:deterministic — engine fallback
_DEFAULT_PREFIX_PADDING_MS = 300  # arch:deterministic — engine fallback
_DEFAULT_TEMPERATURE = 0.8  # arch:deterministic — engine fallback
_OPENAI_REALTIME_BASE = "wss://api.openai.com/v1/realtime"  # arch:deterministic
# Hard cap so a runaway client can't pump unbounded audio into the OpenAI WS.
_MAX_INBOUND_FRAME_BYTES = 1 * 1024 * 1024  # arch:deterministic — 1 MB / frame

# Robustness gate (gate_responses / create_response:false mode) — phrases that
# whisper + realtime VAD commonly HALLUCINATE from silence, music, or room noise.
# When the WHOLE transcribed turn is one of these (after normalization), no
# response fires. Conservative on purpose: only pure noise artifacts that aren't
# plausible real one-word turns — NOT "yes"/"no"/"thanks"/"bye", which a user
# genuinely says alone. Overridable in voice.yaml realtime.ignore_phrases.
_DEFAULT_IGNORE_PHRASES = frozenset({  # arch:deterministic — engine fallback
    "you", "thank you", "thanks for watching", "uh", "um", "mm", "mhm", "hmm",
})
# A turn must transcribe to at least this many characters to earn a response.
_DEFAULT_MIN_TRANSCRIPT_CHARS = 2  # arch:deterministic — engine fallback
# Fallback-response timer (ms). When > 0 the bridge replies anyway if the input
# transcription stalls past this window after a turn ends. DEFAULT 0 (DISABLED):
# the timer fires response.create WITHOUT a gated transcript, so on a noise-only
# turn that produces no transcription it makes the agent talk to itself — the
# reported "talkative, created its own talk" monologue. The gate's whole point is
# "reply ONLY to a real transcribed turn", so the safe default is no timer; a
# rare stalled real turn is just re-asked. Opt in (e.g. 1500) only if you must.
_DEFAULT_RESPONSE_FALLBACK_MS = 0  # arch:deterministic — disabled by default
# Characters stripped from both ends of a transcript before the ignore-phrase
# match (so "You." / "thank you!" reduce to the bare phrase).
_TRANSCRIPT_EDGE_CHARS = " .,!?\"'-…"  # arch:deterministic — punctuation set

# Server-event name families — the preview model emits ``response.audio.*`` and
# the GA ``gpt-realtime`` model emits ``response.output_audio.*``; we accept both
# so the bridge works whichever model voice.yaml points at. (arch:deterministic —
# protocol identifiers, not strategy.)
_AUDIO_DELTA_EVENTS = frozenset({"response.audio.delta", "response.output_audio.delta"})  # arch:deterministic
_RESPONSE_DONE_EVENTS = frozenset({  # arch:deterministic
    "response.done", "response.audio.done", "response.output_audio.done",
})
_ASSISTANT_TRANSCRIPT_DELTA_EVENTS = frozenset({  # arch:deterministic
    "response.audio_transcript.delta", "response.output_audio_transcript.delta",
})
_ASSISTANT_TRANSCRIPT_DONE_EVENTS = frozenset({  # arch:deterministic
    "response.audio_transcript.done", "response.output_audio_transcript.done",
})


@dataclass
class RealtimeConfig:
    """Resolved realtime settings from voice.yaml (fail-soft defaults)."""

    enabled: bool = False
    model: str = _DEFAULT_MODEL
    voice: str = _DEFAULT_VOICE
    silence_ms: int = _DEFAULT_SILENCE_MS
    vad_threshold: float = _DEFAULT_VAD_THRESHOLD
    prefix_padding_ms: int = _DEFAULT_PREFIX_PADDING_MS
    temperature: float = _DEFAULT_TEMPERATURE
    instructions: str = ""
    extra_instructions: str = field(default="")
    # Output language for spoken replies. "" / "auto" → mirror the user's spoken
    # language (English fallback when ambiguous). An ISO-639-1 code (en|sv|es|…)
    # → hard-pin every reply (and the whisper caption) to that language.
    language: str = ""
    # ── robustness gate (the world-class anti-hallucination control) ──────
    # When True (default): server-VAD runs with create_response:false and the
    # bridge only creates a response when the user's transcribed turn has real
    # content — so the model NEVER replies to silence, room noise, or its own
    # echo. When False: legacy auto-response (lower latency, can hallucinate).
    gate_responses: bool = True
    min_transcript_chars: int = _DEFAULT_MIN_TRANSCRIPT_CHARS
    ignore_phrases: frozenset[str] = field(default=_DEFAULT_IGNORE_PHRASES)
    response_fallback_ms: int = _DEFAULT_RESPONSE_FALLBACK_MS
    # Realtime is open-ended, so admission reserves one bounded session and
    # enforces the corresponding wall-clock ceiling before another hold is
    # required. Strategy remains in voice.yaml.
    budget_session_hold: float = 0.60
    budget_cost_per_minute: float = 0.06
    budget_max_session_minutes: float = 10.0


def resolve_realtime_config(skill_loader: Any = None, *, enabled_override: bool | None = None) -> RealtimeConfig:
    """Read the ``realtime:`` block from the voice-conversation skill's
    voice.yaml. Fail-soft: any error returns the disabled default, so a broken
    config can never accidentally route voice to the cloud.

    ``enabled_override`` is the user's persistent opt-in from
    config.toml ``[voice].realtime_enabled``. When not None it WINS over the
    YAML ``enabled`` flag — voice.yaml lives under ``_meta/`` and is silently
    overwritten by the defaults sync on every boot, so a vault-side flip would
    be wiped; config.toml is durable and is where the toggle persists. The YAML
    still owns every strategy knob (model/voice/VAD) per Rule 12.
    """
    cfg = RealtimeConfig()
    block: dict = {}
    if skill_loader is not None:
        try:
            data = skill_loader.load_skill_config_file("voice-conversation", "voice.yaml")
            maybe = (data or {}).get("realtime")
            if isinstance(maybe, dict):
                block = maybe
        except Exception as exc:  # noqa: BLE001 — config read is best-effort
            log.debug("realtime config read failed: %s", exc)
            block = {}
    cfg.enabled = bool(enabled_override) if enabled_override is not None else bool(block.get("enabled", False))
    if not block:
        return cfg
    cfg.model = str(block.get("model") or _DEFAULT_MODEL).strip() or _DEFAULT_MODEL
    cfg.voice = str(block.get("voice") or _DEFAULT_VOICE).strip() or _DEFAULT_VOICE
    with contextlib.suppress(Exception):
        cfg.silence_ms = max(100, min(2000, int(block.get("silence_ms", _DEFAULT_SILENCE_MS))))
    with contextlib.suppress(Exception):
        cfg.vad_threshold = max(0.0, min(1.0, float(block.get("vad_threshold", _DEFAULT_VAD_THRESHOLD))))
    with contextlib.suppress(Exception):
        cfg.prefix_padding_ms = max(0, min(1000, int(block.get("prefix_padding_ms", _DEFAULT_PREFIX_PADDING_MS))))
    with contextlib.suppress(Exception):
        # OpenAI Realtime rejects temperature outside [0.6, 1.2] with a 400 on
        # session.update — clamp to the API's accepted range, not the chat range.
        cfg.temperature = max(0.6, min(1.2, float(block.get("temperature", _DEFAULT_TEMPERATURE))))
    extra = block.get("extra_instructions")
    if isinstance(extra, str):
        cfg.extra_instructions = extra.strip()
    lang = block.get("language")
    if isinstance(lang, str):
        # Normalize; "auto" collapses to "" (the auto-detect default).
        norm = lang.strip().lower()
        cfg.language = "" if norm == "auto" else norm
    # ── robustness gate knobs ─────────────────────────────────────────────
    if "gate_responses" in block:
        cfg.gate_responses = bool(block.get("gate_responses"))
    with contextlib.suppress(Exception):
        cfg.min_transcript_chars = max(1, min(40, int(block.get(
            "min_transcript_chars", _DEFAULT_MIN_TRANSCRIPT_CHARS))))
    with contextlib.suppress(Exception):
        # 0 = disabled (no fallback timer). Any positive value is clamped into a
        # sane window; values 1..199 round up to 200 so an opt-in is never a
        # near-instant self-fire.
        _fb = int(block.get("response_fallback_ms", _DEFAULT_RESPONSE_FALLBACK_MS))
        cfg.response_fallback_ms = 0 if _fb <= 0 else max(200, min(8000, _fb))
    with contextlib.suppress(Exception):
        cfg.budget_session_hold = max(
            0.01, min(100.0, float(block.get("budget_session_hold", 0.60))),
        )
    with contextlib.suppress(Exception):
        cfg.budget_cost_per_minute = max(
            0.0001, min(10.0, float(block.get("budget_cost_per_minute", 0.06))),
        )
    with contextlib.suppress(Exception):
        cfg.budget_max_session_minutes = max(
            0.25, min(120.0, float(block.get("budget_max_session_minutes", 10.0))),
        )
    raw_phrases = block.get("ignore_phrases")
    if isinstance(raw_phrases, list):
        phrases = {
            str(p).strip().lower() for p in raw_phrases
            if isinstance(p, str) and str(p).strip()
        }
        # An empty list is a deliberate "filter nothing"; a non-empty list
        # REPLACES the engine default so users have full control (Rule 12).
        cfg.ignore_phrases = frozenset(phrases)
    return cfg


def should_create_response(
    transcript: str | None,
    *,
    ignore_phrases: frozenset[str] | None = None,
    min_chars: int = _DEFAULT_MIN_TRANSCRIPT_CHARS,
) -> bool:
    """True iff a transcribed user turn earns a model response.

    The heart of the anti-hallucination gate (gate_responses mode). server-VAD
    fires on silence tails, room noise, coughs, and the agent's own echo — all
    of which transcribe to either an empty string OR a tiny set of phrases that
    whisper/realtime love to hallucinate ("you", "thank you", "uh", …). This
    function refuses a response for those, so the model can ONLY ever reply to a
    turn that actually carried words. Pure — no I/O. Conservative: a real
    sentence that merely CONTAINS an ignore phrase is fine; only a turn whose
    WHOLE normalized transcript is noise is rejected.
    """
    if not isinstance(transcript, str):
        return False
    text = transcript.strip()
    if len(text) < max(1, int(min_chars)):
        return False
    phrases = ignore_phrases if ignore_phrases is not None else _DEFAULT_IGNORE_PHRASES
    # Lowercase + strip edge punctuation so "You." / "thank you!" reduce to the
    # bare phrase before the whole-transcript match.
    norm = text.lower().strip(_TRANSCRIPT_EDGE_CHARS).strip()
    if not norm:
        return False
    return norm not in phrases


def should_create_with_state(
    transcript: str | None,
    *,
    response_in_flight: bool,
    ignore_phrases: frozenset[str] | None = None,
    min_chars: int = _DEFAULT_MIN_TRANSCRIPT_CHARS,
) -> bool:
    """Full create decision: the noise gate PLUS a concurrency guard.

    Never create a reply while one is already in flight — a turn that transcribes
    WHILE the agent is speaking is its own echo (the agent's words loop back
    through the mic and transcribe to real text, which would pass the bare noise
    gate and make it talk to itself). A genuine barge-in is unaffected: the API's
    interrupt_response cancels the in-flight reply FIRST, so response_in_flight is
    already False by the time the user's turn transcribes. Pure — no I/O.
    """
    if response_in_flight:
        return False
    return should_create_response(
        transcript, ignore_phrases=ignore_phrases, min_chars=min_chars
    )


def openai_realtime_url(model: str) -> str:
    """The OpenAI Realtime WS URL for a model id."""
    m = (model or _DEFAULT_MODEL).strip() or _DEFAULT_MODEL
    return f"{_OPENAI_REALTIME_BASE}?model={m}"


def build_session_update(
    cfg: RealtimeConfig,
    *,
    instructions: str,
    tools: list[dict] | None = None,
) -> dict:
    """Build the ``session.update`` payload (GA Realtime schema).

    The GA API (``gpt-realtime``) nests audio under ``session.audio.input`` /
    ``session.audio.output`` with object-form ``format`` and requires
    ``session.type: "realtime"`` — the old flat preview shape
    (``input_audio_format``/top-level ``voice``) is rejected on GA-shape accounts
    with ``beta_api_shape_disabled``. Verified against the live API by
    ``scripts/verify_realtime_latency.py``.

    Pure — no I/O. Unit-locked so a schema change is a deliberate, reviewed edit.
    """
    # GA dropped session-level `temperature` (rejected as Unknown parameter,
    # verified live — same as the newer chat models). cfg.temperature is kept on
    # the config for forward-compat but not emitted; the model uses its default.
    transcription: dict[str, Any] = {"model": _TRANSCRIBE_MODEL}
    # When the user hard-pins an output language, pin the whisper input caption
    # to the same code so the transcript side-channel stays stable. Auto ("") /
    # any non-ISO value leaves it unpinned (whisper auto-detects).
    _lang = (cfg.language or "").strip().lower()
    if _lang and _lang != "auto" and _lang.isalpha() and 2 <= len(_lang) <= 3:
        transcription["language"] = _lang
    session: dict[str, Any] = {
        "type": "realtime",
        # GA uses `output_modalities` (the beta `modalities` is rejected as
        # Unknown parameter on GA accounts — verified live). Audio-only output;
        # the transcript still streams as response.output_audio_transcript.*.
        "output_modalities": ["audio"],
        "instructions": instructions or "",
        "audio": {
            "input": {
                "format": {"type": _PCM_FORMAT, "rate": _PCM_RATE},
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": cfg.vad_threshold,
                    "prefix_padding_ms": cfg.prefix_padding_ms,
                    "silence_duration_ms": cfg.silence_ms,
                    # create_response:false → server-VAD still commits the turn
                    # and transcribes it, but does NOT auto-reply; the bridge
                    # decides via should_create_response() so noise/echo/silence
                    # never gets a response. interrupt_response stays true so a
                    # real barge-in still cancels an in-flight reply.
                    "create_response": not cfg.gate_responses,
                    "interrupt_response": True,
                },
                "transcription": transcription,
            },
            "output": {
                "format": {"type": _PCM_FORMAT, "rate": _PCM_RATE},
                "voice": cfg.voice or _DEFAULT_VOICE,
            },
        },
    }
    if tools:
        session["tools"] = tools
        session["tool_choice"] = "auto"
    return {"type": "session.update", "session": session}


def parse_openai_event(raw: str | bytes) -> dict | None:
    """Decode an OpenAI Realtime server event. Returns None on non-JSON."""
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="replace")
        obj = json.loads(raw)
        return obj if isinstance(obj, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return None


def _resolve_openai_key(credential_store: Any) -> str:
    """OpenAI API key from the encrypted CredentialStore (Rule 7).
    The Realtime API requires a real OpenAI key — never read it from the
    browser. Fail-soft: empty string when unavailable."""
    if credential_store is None:
        return ""
    try:
        creds = credential_store.get("openai")
        if isinstance(creds, dict):
            key = str(creds.get("api_key") or "").strip()
            if key and key != "ollama":
                return key
    except Exception as exc:  # noqa: BLE001
        log.debug("openai key lookup failed: %s", exc)
    return ""


def resolve_enabled_override(settings_service: Any) -> bool | None:
    """The user's persistent realtime opt-in from config.toml ``[voice].
    realtime_enabled``. Returns None when unset (YAML governs), else the bool.
    Durable across reboots — config.toml is not touched by the defaults sync."""
    if settings_service is None:
        return None
    try:
        val = settings_service.get_value("voice", "realtime_enabled", None)
    except Exception as exc:  # noqa: BLE001 — config read is best-effort
        log.debug("realtime enable override read failed: %s", exc)
        return None
    return None if val is None else bool(val)


# Honesty guardrail for the TOOL-LESS realtime path. Until RT2/RT3 land, the
# realtime voice has NO access to the user's files, memory, calendar, email, or
# tools — so without this it would happily FABRICATE specifics about the user's
# life (the content-hallucination failure mode). This tells it to be honest
# about that boundary instead of guessing. Dropped automatically once tools are
# wired (has_tools=True), since then the claim would be false.
_REALTIME_GROUNDING = (
    "Important: in this live voice mode you do NOT have access to the user's "
    "files, notes, calendar, email, messages, tasks, saved memory, or any of "
    "their personal data — voice mode can't read those yet. So never state "
    "specifics about their schedule, documents, history, or anything personal "
    "as if you looked it up: you'd be guessing, and guessing here is wrong. If "
    "they ask about their own data, say plainly you can't see it from voice and "
    "offer to pull it up in the chat. You can still think, explain, brainstorm, "
    "and talk through general knowledge — just don't invent facts about them or "
    "claim tools you don't have."
)


# Output-language control. The Realtime model picks its OUTPUT language from its
# own audio perception + these instructions — a short or accented utterance can
# make it guess wrong (the reported English-in / Spanish-out bug). The soft
# "match the user's language" line in the persona is NOT a strong enough anchor
# on its own, so we pin it explicitly. Auto mode mirrors the user and falls back
# to English when genuinely ambiguous (which fixes the observed mis-detection).
_REALTIME_LANGUAGE_AUTO = (
    "Language: respond in the SAME language the user is actually speaking — "
    "detect it from their words and mirror it exactly, and stay in it for the "
    "whole reply. Never switch to a different language unless the user switches "
    "first. If a short or unclear utterance leaves the spoken language genuinely "
    "ambiguous, default to English rather than guessing another language."
)

# ISO-639-1 → display name, for the hard-pin directive only.
_LANGUAGE_NAMES = {  # arch:deterministic — language-code lookup, not strategy
    "en": "English", "sv": "Swedish", "es": "Spanish", "fr": "French",
    "de": "German", "it": "Italian", "pt": "Portuguese", "nl": "Dutch",
    "da": "Danish", "no": "Norwegian", "fi": "Finnish", "pl": "Polish",
    "ru": "Russian", "uk": "Ukrainian", "ja": "Japanese", "ko": "Korean",
    "zh": "Chinese", "ar": "Arabic", "hi": "Hindi", "tr": "Turkish",
}


def _language_directive(language: str) -> str:
    """Strong output-language rule for the realtime instructions.

    Empty / "auto" → mirror the user's spoken language, English fallback when
    ambiguous. A specific ISO-639-1 code → HARD-PIN every reply to that language
    regardless of what the user speaks. Pure — no I/O.
    """
    code = (language or "").strip().lower()
    if not code or code == "auto":
        return _REALTIME_LANGUAGE_AUTO
    name = _LANGUAGE_NAMES.get(code, code)
    return (
        f"Language: ALWAYS respond in {name}, and only {name}, regardless of "
        f"which language the user speaks. Do not switch languages."
    )


def _default_instructions(
    skill_loader: Any, extra: str, *, has_tools: bool = False, language: str = ""
) -> str:
    """Baseline voice persona for the Realtime session.

    RT1 uses the voice-conversation reply_style_suffix as the persona so the
    spoken style matches the cascade. RT3 enriches this with SOUL.md identity +
    memory/vault context. ``extra`` is the voice.yaml realtime.extra_instructions.

    When ``has_tools`` is False (the current RT1 state — no tools/memory wired)
    the honesty grounding is appended so the voice never fabricates facts about
    the user's data; once tools land (has_tools=True) it's dropped automatically.
    """
    persona = (
        "You are a warm, sharp voice companion in a live spoken conversation. "
        "React to what the user actually said. Keep replies to 1-3 short, "
        "natural sentences with contractions. No markdown, no lists, plain "
        "spoken prose. Match the user's language and energy."
    )
    try:
        if skill_loader is not None:
            data = skill_loader.load_skill_config_file("voice-conversation", "voice.yaml")
            suffix = (data or {}).get("reply_style_suffix")
            if isinstance(suffix, str) and suffix.strip():
                persona = suffix.strip()
    except Exception as exc:  # noqa: BLE001 — persona read is best-effort
        log.debug("realtime persona read failed: %s", exc)
    if extra:
        persona = f"{persona}\n\n{extra}"
    persona = f"{persona}\n\n{_language_directive(language)}"
    if not has_tools:
        persona = f"{persona}\n\n{_REALTIME_GROUNDING}"
    return persona


class _suppress_ws(contextlib.suppress):
    """Suppress errors when talking to an already-closed socket."""

    def __init__(self) -> None:
        super().__init__(Exception)


def _realtime_budget_estimate(cfg: RealtimeConfig) -> Decimal:
    try:
        hold = Decimal(str(cfg.budget_session_hold))
        ceiling_cost = (
            Decimal(str(cfg.budget_cost_per_minute))
            * Decimal(str(cfg.budget_max_session_minutes))
        )
        return max(hold, ceiling_cost).quantize(Decimal("0.000001"))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0.600000")


def _realtime_actual_cost(cfg: RealtimeConfig, elapsed_seconds: float) -> Decimal:
    minutes = Decimal(str(max(0.0, elapsed_seconds))) / Decimal("60")
    return (
        minutes * Decimal(str(cfg.budget_cost_per_minute))
    ).quantize(Decimal("0.000001"))


async def ws_voice_realtime_handler(websocket: WebSocket) -> None:
    """Bridge a browser voice session to the OpenAI Realtime API."""
    await websocket.accept()

    skill_loader = getattr(websocket.app.state, "skills", None)
    credential_store = getattr(websocket.app.state, "credential_store", None)
    settings_service = getattr(websocket.app.state, "settings_service", None)

    cfg = resolve_realtime_config(skill_loader, enabled_override=resolve_enabled_override(settings_service))
    if not cfg.enabled:
        await websocket.send_json({
            "type": "error",
            "detail": "Realtime voice is disabled. Turn on cloud speech-to-speech "
                      "in Settings → Voice (it sends mic audio to OpenAI).",
        })
        await websocket.close()
        return

    api_key = _resolve_openai_key(credential_store)
    if not api_key:
        await websocket.send_json({
            "type": "error",
            "detail": "Realtime voice needs an OpenAI API key. Add one in "
                      "Settings → LLM (stored encrypted).",
        })
        await websocket.close()
        return

    from agntspace.llm.budget_ownership import shared_inference_budget_admission

    admission = shared_inference_budget_admission()
    reservation = None
    estimate = _realtime_budget_estimate(cfg)
    if admission is not None:
        try:
            reservation = await admission.reserve(estimate)
        except Exception as exc:  # noqa: BLE001 - refusal shape stays internal
            log.info("Realtime voice budget admission refused: %s", exc)
            await websocket.send_json({
                "type": "error",
                "detail": "Realtime voice is outside the active inference budget. "
                          "Increase the limit or use the local voice mode.",
            })
            await websocket.close()
            return

    try:
        from websockets.asyncio.client import connect as ws_connect  # noqa: PLC0415
    except Exception as exc:  # pragma: no cover — websockets is a base dep
        log.exception("websockets import failed")
        if admission is not None and reservation is not None:
            with contextlib.suppress(Exception):
                await admission.release(reservation)
        await websocket.send_json({"type": "error", "detail": f"WS client unavailable: {exc}"})
        await websocket.close()
        return

    url = openai_realtime_url(cfg.model)
    # GA Realtime: no OpenAI-Beta header (it forces the beta shape, which is
    # disabled on GA-shape accounts → beta_api_shape_disabled). Auth only.
    headers = {"Authorization": f"Bearer {api_key}"}
    instructions = _default_instructions(
        skill_loader, cfg.extra_instructions, language=cfg.language
    )
    # RT2 will pass tools=<AgntSpace tool defs> here.
    session_update = build_session_update(cfg, instructions=instructions, tools=None)

    session_started = time.monotonic()
    session_established = False
    try:
        async with ws_connect(url, additional_headers=headers, max_size=None) as oai:
            await oai.send(json.dumps(session_update))
            # Discard anything that landed in the input buffer before the session
            # was configured (connect-time transient / early frames). Without this
            # server-VAD can fire on that noise and auto-respond before the user
            # speaks. Belt-and-braces with the browser mic-gate-until-ready.
            await oai.send(json.dumps({"type": "input_audio_buffer.clear"}))
            await websocket.send_json({"type": "ready", "voice": cfg.voice, "model": cfg.model})
            session_established = True

            stop = asyncio.Event()

            # ── response gate (gate_responses mode) ───────────────────────
            # In gate_responses mode the bridge — not server-VAD — owns response
            # creation, so silence/noise/echo NEVER gets a reply. We wait for the
            # input transcript and create a response only when it carried real
            # words AND no reply is already in flight (the latter blocks the
            # echo-loop: the agent's own speech transcribing back to real text).
            pending_response_timer: asyncio.Task | None = None
            response_in_flight = False

            def _cancel_pending_response_timer() -> None:
                nonlocal pending_response_timer
                t = pending_response_timer
                pending_response_timer = None
                if t is not None and not t.done():
                    t.cancel()

            async def _create_response() -> None:
                with contextlib.suppress(Exception):
                    await oai.send(json.dumps({"type": "response.create"}))

            async def _fallback_create_after(ms: int) -> None:
                try:
                    await asyncio.sleep(max(0.05, ms / 1000.0))
                except asyncio.CancelledError:
                    return
                await _create_response()

            async def _browser_to_openai() -> None:
                """Forward mic PCM (binary) + control messages to OpenAI."""
                try:
                    while not stop.is_set():
                        msg = await websocket.receive()
                        if msg.get("type") == "websocket.disconnect":
                            return
                        data = msg.get("bytes")
                        if data is not None:
                            if len(data) > _MAX_INBOUND_FRAME_BYTES:
                                continue  # drop a runaway frame, keep the session
                            b64 = base64.b64encode(data).decode("ascii")
                            await oai.send(json.dumps({
                                "type": "input_audio_buffer.append", "audio": b64,
                            }))
                            continue
                        text = msg.get("text")
                        if text is None:
                            continue
                        try:
                            ctrl = json.loads(text)
                        except json.JSONDecodeError:
                            continue
                        ct = ctrl.get("type")
                        if ct == "cancel_response":
                            await oai.send(json.dumps({"type": "response.cancel"}))
                        elif ct == "commit":
                            await oai.send(json.dumps({"type": "input_audio_buffer.commit"}))
                            await oai.send(json.dumps({"type": "response.create"}))
                finally:
                    stop.set()

            async def _openai_to_browser() -> None:
                """Forward agent audio (binary) + status (json) to the browser."""
                nonlocal pending_response_timer, response_in_flight
                try:
                    async for raw in oai:
                        ev = parse_openai_event(raw)
                        if ev is None:
                            continue
                        et = ev.get("type", "")
                        # Event names differ between the preview model
                        # (response.audio.*) and the GA gpt-realtime model
                        # (response.output_audio.*) — handle both families so the
                        # bridge works whichever the user points voice.yaml at.
                        if et in _AUDIO_DELTA_EVENTS:
                            b64 = ev.get("delta")
                            if isinstance(b64, str) and b64:
                                with contextlib.suppress(Exception):
                                    await websocket.send_bytes(base64.b64decode(b64))
                        elif et == "input_audio_buffer.speech_started":
                            await websocket.send_json({"type": "speech_started"})
                        elif et == "input_audio_buffer.committed":
                            # Turn ended. The fallback timer is OPT-IN (default
                            # off): when enabled it replies if transcription
                            # stalls, but it bypasses the gate, so it's only armed
                            # when the user explicitly set response_fallback_ms>0.
                            if cfg.gate_responses and cfg.response_fallback_ms > 0:
                                _cancel_pending_response_timer()
                                pending_response_timer = asyncio.create_task(
                                    _fallback_create_after(cfg.response_fallback_ms)
                                )
                        elif et == "response.created":
                            # A reply is underway — disarm the fallback net and
                            # mark in-flight so the next transcribed turn (likely
                            # the agent's own echo) can't trigger a second reply.
                            _cancel_pending_response_timer()
                            response_in_flight = True
                            await websocket.send_json({"type": "response_started"})
                        elif et in _RESPONSE_DONE_EVENTS:
                            response_in_flight = False
                            await websocket.send_json({"type": "response_done"})
                        elif et in _ASSISTANT_TRANSCRIPT_DELTA_EVENTS:
                            d = ev.get("delta")
                            if isinstance(d, str) and d:
                                await websocket.send_json({
                                    "type": "transcript", "role": "assistant",
                                    "text": d, "final": False,
                                })
                        elif et in _ASSISTANT_TRANSCRIPT_DONE_EVENTS:
                            await websocket.send_json({
                                "type": "transcript", "role": "assistant",
                                "text": str(ev.get("transcript") or ""), "final": True,
                            })
                        elif et == "conversation.item.input_audio_transcription.completed":
                            user_text = str(ev.get("transcript") or "")
                            # The anti-hallucination decision: create a response
                            # only when the user's turn actually carried words.
                            if cfg.gate_responses:
                                _cancel_pending_response_timer()
                                if should_create_with_state(
                                    user_text,
                                    response_in_flight=response_in_flight,
                                    ignore_phrases=cfg.ignore_phrases,
                                    min_chars=cfg.min_transcript_chars,
                                ):
                                    await _create_response()
                                else:
                                    log.debug(
                                        "realtime: gated turn %r (in_flight=%s)",
                                        user_text, response_in_flight,
                                    )
                            await websocket.send_json({
                                "type": "transcript", "role": "user",
                                "text": user_text, "final": True,
                            })
                        elif et == "error":
                            # A failed/cancelled response is no longer in flight —
                            # clear the guard so the next real turn isn't blocked.
                            response_in_flight = False
                            detail = ev.get("error") or {}
                            await websocket.send_json({
                                "type": "error",
                                "detail": str(detail.get("message") or "OpenAI Realtime error"),
                            })
                finally:
                    stop.set()

            b2o = asyncio.create_task(_browser_to_openai())
            o2b = asyncio.create_task(_openai_to_browser())
            try:
                await asyncio.wait_for(
                    stop.wait(), timeout=cfg.budget_max_session_minutes * 60,
                )
            except TimeoutError:
                stop.set()
                with _suppress_ws():
                    await websocket.send_json({
                        "type": "error",
                        "detail": "Realtime voice reached its bounded session limit. "
                                  "Reconnect to continue under a new budget check.",
                    })
            _cancel_pending_response_timer()
            for t in (b2o, o2b):
                if not t.done():
                    t.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await t
    except WebSocketDisconnect:
        pass
    except Exception as exc:  # noqa: BLE001
        log.warning("Realtime bridge error: %s", exc)
        with _suppress_ws():
            await websocket.send_json({"type": "error", "detail": "Realtime bridge failed."})
    finally:
        if session_established and admission is not None and reservation is not None:
            try:
                await admission.settle(
                    reservation,
                    _realtime_actual_cost(cfg, time.monotonic() - session_started),
                )
            except Exception:
                log.debug("realtime budget settlement failed", exc_info=True)
        with _suppress_ws():
            await websocket.close()
