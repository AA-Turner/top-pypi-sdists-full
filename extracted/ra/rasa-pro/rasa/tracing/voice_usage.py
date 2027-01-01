"""In-process ASR and TTS usage for one voice conversation.

Counts only. Dollars are applied later by the benchmarking harness.
"""

from __future__ import annotations

import math
import threading
from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Iterator, Optional, Tuple

from rasa.utils.feature_flags import FeatureFlag, is_enabled

voice_usage_session_id: ContextVar[Optional[str]] = ContextVar(
    "voice_usage_session_id", default=None
)

_AsrKey = Tuple[str, str]
_TtsKey = Tuple[str, str]


@dataclass
class _AsrTotals:
    audio_seconds: float = 0.0


@dataclass
class _TtsTotals:
    voice: Optional[str] = None
    characters: int = 0
    audio_seconds: float = 0.0
    requests: int = 0
    cache_hit_characters: int = 0


@dataclass
class _VoiceSession:
    asr: Dict[_AsrKey, _AsrTotals] = field(default_factory=dict)
    tts: Dict[_TtsKey, _TtsTotals] = field(default_factory=dict)


_lock = threading.Lock()
_store: Dict[str, _VoiceSession] = {}


def is_collection_enabled() -> bool:
    """Return whether hidden sim/eval collection is enabled."""
    # Voice usage stays out of the eval testing guide while this flag is off.
    # When extended eval is finalized and the flag is removed, document
    # voice_usage there: ASR audio seconds and TTS characters per vendor and
    # model, with no price. A text run omits the key.
    return is_enabled(FeatureFlag.SIM_EVAL_EXTENDED)


@contextmanager
def bind_voice_usage_session(session_id: str) -> Iterator[None]:
    """Bind the conversation id that ASR and TTS usage is stored under."""
    if not is_collection_enabled() or not session_id:
        yield
        return
    token: Token[Optional[str]] = voice_usage_session_id.set(session_id)
    try:
        yield
    finally:
        voice_usage_session_id.reset(token)


def record_asr_audio(vendor: str, model: str, seconds: float) -> None:
    """Add audio seconds streamed to one ASR vendor and model."""
    amount = _accepted_seconds(seconds)
    if amount is None:
        return
    _update(_asr_bucket, vendor, model, lambda totals: _add_seconds(totals, amount))


def record_tts_text(
    vendor: str,
    model: str,
    voice: Optional[str],
    characters: int,
) -> None:
    """Add characters sent to one TTS vendor and count one request."""
    amount = _accepted_characters(characters)
    if amount is None:
        return
    _update(
        _tts_bucket,
        vendor,
        model,
        lambda totals: _add_tts_text(totals, voice, amount),
    )


def record_tts_audio(
    vendor: str,
    model: str,
    voice: Optional[str],
    seconds: float,
) -> None:
    """Add audio seconds returned by one TTS vendor. This is not a new request."""
    amount = _accepted_seconds(seconds)
    if amount is None:
        return
    _update(
        _tts_bucket,
        vendor,
        model,
        lambda totals: _add_tts_audio(totals, voice, amount),
    )


def record_tts_cache_hit(
    vendor: str,
    model: str,
    voice: Optional[str],
    characters: int,
) -> None:
    """Count characters served from the TTS cache. A hit is not billed."""
    amount = _accepted_characters(characters)
    if amount is None:
        return
    _update(
        _tts_bucket,
        vendor,
        model,
        lambda totals: _add_cache_hit(totals, voice, amount),
    )


def get_voice_usage(session_id: str) -> Dict[str, Any]:
    """Return accumulated ASR and TTS usage for one conversation id.

    ``status`` is ``complete`` when the conversation has recorded speech.
    ``not_found`` is an empty pair of lists, including when collection is off.
    """
    fetched_at = datetime.now(timezone.utc).isoformat()
    if not is_collection_enabled():
        return _empty_payload(session_id, fetched_at)
    with _lock:
        session = _store.get(session_id)
        if session is None or (not session.asr and not session.tts):
            return _empty_payload(session_id, fetched_at)
        return {
            "status": "complete",
            "session_id": session_id,
            "asr": [
                {
                    "vendor": vendor,
                    "model": model,
                    "audio_seconds": _reported_seconds(totals.audio_seconds),
                }
                for (vendor, model), totals in session.asr.items()
            ],
            "tts": [
                {
                    "vendor": vendor,
                    "model": model,
                    "voice": totals.voice,
                    "characters": totals.characters,
                    "audio_seconds": _reported_seconds(totals.audio_seconds),
                    "requests": totals.requests,
                    "cache_hit_characters": totals.cache_hit_characters,
                }
                for (vendor, model), totals in session.tts.items()
            ],
            "fetched_at": fetched_at,
        }


def pop_voice_usage(session_id: str) -> None:
    """Drop accumulated usage when a conversation tracker is deleted."""
    if not is_collection_enabled():
        return
    with _lock:
        _store.pop(session_id, None)


def clear_voice_usage_store() -> None:
    """Clear the in-memory store. Intended for tests."""
    with _lock:
        _store.clear()


def _empty_payload(session_id: str, fetched_at: str) -> Dict[str, Any]:
    return {
        "status": "not_found",
        "session_id": session_id,
        "asr": [],
        "tts": [],
        "fetched_at": fetched_at,
    }


def _reported_seconds(seconds: float) -> float:
    # Summing chunk durations leaves binary float residue in the eval JSON.
    return round(seconds, 4)


def _accepted_seconds(seconds: float) -> Optional[float]:
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        return None
    value = float(seconds)
    if not math.isfinite(value) or value <= 0:
        return None
    return value


def _accepted_characters(characters: int) -> Optional[int]:
    if isinstance(characters, bool) or not isinstance(characters, int):
        return None
    if characters <= 0:
        return None
    return characters


def _update(
    bucket_for: Callable[[_VoiceSession, str, str], Any],
    vendor: str,
    model: str,
    apply: Callable[[Any], None],
) -> None:
    if not is_collection_enabled():
        return
    session_id = voice_usage_session_id.get()
    if not session_id:
        return
    with _lock:
        session = _store.setdefault(session_id, _VoiceSession())
        apply(bucket_for(session, vendor or "", model or ""))


def _asr_bucket(session: _VoiceSession, vendor: str, model: str) -> _AsrTotals:
    return session.asr.setdefault((vendor, model), _AsrTotals())


def _tts_bucket(session: _VoiceSession, vendor: str, model: str) -> _TtsTotals:
    return session.tts.setdefault((vendor, model), _TtsTotals())


def _remember_voice(totals: _TtsTotals, voice: Optional[str]) -> None:
    if totals.voice is None and voice:
        totals.voice = voice


def _add_seconds(totals: _AsrTotals, seconds: float) -> None:
    totals.audio_seconds += seconds


def _add_tts_text(totals: _TtsTotals, voice: Optional[str], characters: int) -> None:
    _remember_voice(totals, voice)
    totals.characters += characters
    totals.requests += 1


def _add_tts_audio(totals: _TtsTotals, voice: Optional[str], seconds: float) -> None:
    _remember_voice(totals, voice)
    totals.audio_seconds += seconds


def _add_cache_hit(totals: _TtsTotals, voice: Optional[str], characters: int) -> None:
    _remember_voice(totals, voice)
    totals.cache_hit_characters += characters
