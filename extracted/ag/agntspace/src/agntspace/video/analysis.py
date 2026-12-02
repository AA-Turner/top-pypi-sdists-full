"""Pure analysis for the ingest phases (VID1-01 section 6): probe parsing,
silence parsing, waveform peaks and the two-file audio sync.

No I/O beyond reading a WAV the caller names; no policy — every threshold
comes in as an argument from ``_meta/video-ingest/config/ingest.yaml``.
"""

from __future__ import annotations

import array
import math
import re
import sys
import wave
from fractions import Fraction
from pathlib import Path
from typing import Any

__all__ = [
    "envelope",
    "estimate_offset",
    "parse_probe",
    "parse_silences",
    "peaks",
    "read_pcm16_mono",
]


def _rate(text: Any) -> float:
    """``"30000/1001"`` → 29.97; ``"0/0"`` / junk → 0.0."""
    try:
        frac = Fraction(str(text))
        return float(frac) if frac.denominator else 0.0
    except (ValueError, ZeroDivisionError, TypeError):
        return 0.0


def _uneven(pts: list[float], spread: float) -> bool:
    """Frame timestamps whose intervals vary by more than ``spread`` of the
    median interval (a variable-frame-rate recording)."""
    ts = sorted(t for t in pts if t is not None)
    gaps = [b - a for a, b in zip(ts, ts[1:], strict=False) if b > a]
    if len(gaps) < 5:
        return False
    gaps.sort()
    median = gaps[len(gaps) // 2]
    if median <= 0:
        return False
    lo, hi = gaps[int(len(gaps) * 0.05)], gaps[int(len(gaps) * 0.95) - 1]
    return (hi - lo) / median > spread


def parse_probe(data: dict[str, Any], *, vfr_tolerance: float = 0.01, frame_pts: list[float] | None = None,
                interval_spread: float = 0.25) -> dict[str, Any]:
    """ffprobe ``-show_format -show_streams`` JSON → the stored probe."""
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    video = next((s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    out: dict[str, Any] = {
        "container": str(fmt.get("format_name") or ""),
        "duration": float(fmt.get("duration") or 0.0) or float((video or {}).get("duration") or 0.0) or float((audio or {}).get("duration") or 0.0),
        "start_time": float(fmt.get("start_time") or 0.0),
        "has_video": video is not None,
        "has_audio": audio is not None,
    }
    if video is not None:
        avg = _rate(video.get("avg_frame_rate"))
        real = _rate(video.get("r_frame_rate"))
        rotation = 0
        for sd in video.get("side_data_list") or []:
            if "rotation" in sd:
                try:
                    rotation = int(float(sd["rotation"]))
                except (TypeError, ValueError):
                    rotation = 0
        tags = video.get("tags") or {}
        if not rotation and "rotate" in tags:
            try:
                rotation = int(tags["rotate"])
            except (TypeError, ValueError):
                rotation = 0
        rate_differs = bool(avg and real and abs(avg - real) / max(avg, real) > vfr_tolerance)
        uneven = _uneven(frame_pts or [], interval_spread) if frame_pts else False
        out.update(
            width=int(video.get("width") or 0), height=int(video.get("height") or 0),
            codec=str(video.get("codec_name") or ""), avg_frame_rate=round(avg, 3), real_frame_rate=round(real, 3),
            vfr=bool(rate_differs or uneven), rotation=rotation,
        )
    if audio is not None:
        out.update(
            audio_codec=str(audio.get("codec_name") or ""),
            sample_rate=int(audio.get("sample_rate") or 0),
            channels=int(audio.get("channels") or 0),
        )
    return out


_SIL_START = re.compile(r"silence_start:\s*(-?[\d.]+)")
_SIL_END = re.compile(r"silence_end:\s*(-?[\d.]+)")


def parse_silences(stderr: str, *, duration_s: float | None = None) -> list[tuple[int, int]]:
    """``silencedetect`` log lines → ``[(start_ms, end_ms)]``. A silence still
    open at the end of the file closes at ``duration_s``."""
    spans: list[tuple[int, int]] = []
    start: float | None = None
    for line in (stderr or "").splitlines():
        m = _SIL_START.search(line)
        if m:
            start = max(0.0, float(m.group(1)))
            continue
        m = _SIL_END.search(line)
        if m and start is not None:
            end = float(m.group(1))
            if end > start:
                spans.append((int(round(start * 1000)), int(round(end * 1000))))
            start = None
    if start is not None and duration_s and duration_s > start:
        spans.append((int(round(start * 1000)), int(round(duration_s * 1000))))
    return spans


def read_pcm16_mono(path: Path) -> tuple[array.array, int]:
    """A 16-bit mono WAV (what the audio phase writes) → (samples, rate)."""
    with wave.open(str(path), "rb") as wf:
        if wf.getsampwidth() != 2 or wf.getnchannels() != 1:
            raise ValueError(f"{path.name}: expected 16-bit mono, got {wf.getsampwidth() * 8}-bit x{wf.getnchannels()}")
        rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder == "big":
        samples.byteswap()
    return samples, rate


def peaks(samples: array.array, rate: int, per_second: int) -> list[float]:
    """Max absolute amplitude per bucket, 0..1. Slicing keeps the inner loop
    in C (``max``/``min`` over an array slice)."""
    if not samples or rate <= 0 or per_second <= 0:
        return []
    step = max(1, rate // per_second)
    out: list[float] = []
    for i in range(0, len(samples), step):
        chunk = samples[i:i + step]
        out.append(round(max(max(chunk), -min(chunk)) / 32768.0, 4))
    return out


def envelope(samples: array.array, rate: int, env_rate: int) -> list[float]:
    """Peak envelope at ``env_rate`` samples per second (the sync signal)."""
    return peaks(samples, rate, env_rate)


def _normalise(x: list[float]) -> list[float]:
    if not x:
        return []
    mean = sum(x) / len(x)
    centred = [v - mean for v in x]
    norm = math.sqrt(sum(v * v for v in centred))
    return [v / norm for v in centred] if norm > 0 else [0.0] * len(x)


def estimate_offset(screen_env: list[float], camera_env: list[float], env_rate: int, *,
                    search_seconds: float, min_confidence: float) -> tuple[int, float, bool]:
    """Cross-correlate two envelopes → ``(offset_ms, confidence, confident)``.

    ``offset_ms`` is camera minus screen: an event at screen time ``t``
    appears in the camera at ``t + offset``. ``confidence`` is the normalised
    correlation peak (-1..1). A flat screen envelope (no sound) is never
    confident. Uses numpy when present (it ships with the speech engine),
    else a direct loop over the bounded lag window."""
    if not screen_env or not camera_env or env_rate <= 0:
        return 0, 0.0, False
    a = _normalise(screen_env)
    b = _normalise(camera_env)
    if not any(a) or not any(b):
        return 0, 0.0, False
    max_lag = int(search_seconds * env_rate)
    best_lag, best = 0, -2.0
    try:
        import numpy as np  # noqa: PLC0415

        na, nb = np.asarray(a), np.asarray(b)
        for lag in range(-max_lag, max_lag + 1):
            if lag >= 0:
                n = min(len(na), len(nb) - lag)
                v = float(np.dot(na[:n], nb[lag:lag + n])) if n > 0 else -2.0
            else:
                n = min(len(na) + lag, len(nb))
                v = float(np.dot(na[-lag:-lag + n], nb[:n])) if n > 0 else -2.0
            if v > best:
                best, best_lag = v, lag
    except ImportError:
        for lag in range(-max_lag, max_lag + 1):
            if lag >= 0:
                n = min(len(a), len(b) - lag)
                v = sum(a[i] * b[i + lag] for i in range(n)) if n > 0 else -2.0
            else:
                n = min(len(a) + lag, len(b))
                v = sum(a[i - lag] * b[i] for i in range(n)) if n > 0 else -2.0
            if v > best:
                best, best_lag = v, lag
    offset_ms = int(round(best_lag * 1000.0 / env_rate))
    return offset_ms, round(best, 4), best >= min_confidence
