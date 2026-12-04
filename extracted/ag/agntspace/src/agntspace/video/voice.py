"""Voice cleanup (VID1-18): noise and echo reduction on the speech track,
with a before-and-after listen.

The levels are FFmpeg audio filter chains in ``edit.yaml voice_cleanup:``
(strategy: what "light" means is a judgement about recordings, Rule 12). The
engine only checks that every filter in a chain is one it allows — the YAML
lives in the vault and a filter graph can name filters that read or write
files (``amovie``, ``ametadata=file=``), so the allowlist is a safety net, not
taste. The chosen level is part of the edit (``document.audio.cleanup``), so
it is versioned and undone like any other change, and the render applies it
to the speech track before loudness.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

__all__ = ["VoiceCleanupError", "checked_chain", "level_names", "preview", "voice_filter"]

# FFmpeg audio filters that only transform the samples they are given (no file or device I/O).
_ALLOWED_FILTERS = frozenset({  # arch:deterministic — a security allowlist of side-effect-free filters, not strategy
    "highpass", "lowpass", "bandpass", "bandreject", "equalizer", "afftdn", "anlmdn", "agate", "acompressor",
    "deesser", "dynaudnorm", "speechnorm", "volume", "aecho", "adeclick", "adeclip", "silenceremove",
})
_preview_slots: asyncio.Semaphore | None = None


class VoiceCleanupError(ValueError):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def _block(cfg: dict[str, Any]) -> dict[str, Any]:
    block = (cfg or {}).get("voice_cleanup")
    return block if isinstance(block, dict) else {}


def level_names(cfg: dict[str, Any]) -> list[str]:
    """The levels a person can pick, in YAML order (``off`` is always one)."""
    levels = _block(cfg).get("levels") or {}
    return ["off", *[str(k) for k in levels if str(k) != "off"]]


def checked_chain(chain: Any) -> str:
    """``chain`` when every filter in it is allowed; raises otherwise."""
    if not isinstance(chain, str) or not chain.strip():
        raise VoiceCleanupError("video_voice_bad_level", "A cleanup level needs a filter chain.")
    for part in chain.split(","):
        name = part.split("=", 1)[0].strip()
        if name not in _ALLOWED_FILTERS:
            raise VoiceCleanupError("video_voice_bad_level",
                                    f"The cleanup filter {name!r} is not one AgntSpace runs on a recording.")
        if any(ch in part for ch in "[];"):
            raise VoiceCleanupError("video_voice_bad_level", "A cleanup level is one chain of filters, without labels.")
    return chain.strip()


def voice_filter(cfg: dict[str, Any], level: str | None) -> str | None:
    """The checked filter chain for ``level``; ``None`` for off or no level."""
    if not level or level == "off":
        return None
    levels = _block(cfg).get("levels") or {}
    if level not in levels:
        raise VoiceCleanupError("video_voice_bad_level", f"There is no cleanup level {level!r}; use one of "
                                f"{', '.join(level_names(cfg))}.")
    return checked_chain(levels[level])


async def preview(svc: Any, pid: str, source: dict[str, Any], *, level: str, at_ms: int, variant: str) -> Path:
    """A short clip of the speech at ``at_ms``, as recorded (``original``) or
    with ``level`` applied (``cleaned``), cached by level and time. Bounded:
    the time rounds to ``step_ms`` and at most two clips are made at once."""
    from agntspace.infra.ffmpeg import ffmpeg_bin
    from agntspace.video.edit_service import IngestFailure
    from agntspace.video.process import run_ffmpeg

    global _preview_slots
    cfg = svc.edit_list.config()
    block = _block(cfg)
    length = max(1000, int(block.get("preview_ms") or 8000))
    step = max(250, int(block.get("step_ms") or 1000))
    chain = voice_filter(cfg, level) if variant == "cleaned" else None
    if variant not in ("original", "cleaned"):
        raise VoiceCleanupError("video_voice_bad_variant", "Listen to the original or the cleaned version.")
    duration_ms = int(float((source.get("probe") or {}).get("duration") or 0.0) * 1000)
    t = max(0, int(at_ms))
    if duration_ms > 0:
        t = min(t, max(0, duration_ms - length))
    t = (t // step) * step
    ff = ffmpeg_bin()
    if not ff:
        raise IngestFailure("ffmpeg_missing")
    cache = svc.cache_dir(pid)
    tag = "original" if chain is None else level
    out = cache / f"voice-{source['role']}-{tag}-{t}.m4a"
    if out.is_file():
        return out
    if _preview_slots is None:
        _preview_slots = asyncio.Semaphore(2)
    async with _preview_slots:
        if not out.is_file():
            tmp = cache / f"voice-{source['role']}-{tag}-{t}.part.m4a"
            argv = [ff, "-hide_banner", "-y", "-ss", f"{t / 1000:.3f}", "-t", f"{length / 1000:.3f}",
                    "-i", str(svc.source_path(source)), "-vn"]
            if chain:
                argv += ["-af", chain]
            argv += ["-c:a", "aac", "-b:a", "128k", str(tmp)]
            res = await run_ffmpeg(argv, duration_s=length / 1000)
            if not res.ok or not tmp.is_file():
                tmp.unlink(missing_ok=True)
                raise VoiceCleanupError("video_voice_preview_failed",
                                        res.stderr_tail[-400:] or "FFmpeg could not make the clip.")
            tmp.replace(out)
    return out
