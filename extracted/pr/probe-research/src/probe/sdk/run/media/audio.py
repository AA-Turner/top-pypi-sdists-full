"""`probe.Audio`: a clip from a file or an array (16-bit PCM WAV), with its sample rate, caption and the word timings
Probe's audio view draws (`meta.words`, D30)."""

from __future__ import annotations

import io
import math
import numbers
import os
import wave
from collections.abc import Iterable, Mapping
from typing import Any

from .media import Media

#: Channels at most in a clip: a 2-D array with no more rows than this and more columns is (channels, samples).
MAX_CHANNELS = 8


class Audio(Media):
    """One audio clip for `probe.log({"eval/clip": probe.Audio(wave, sample_rate=24_000)}, step=...)` or a sample's
    `files=`. `data` is a file path (uploaded as is) or an array of samples: 1-D mono, (samples, channels), or
    (channels, samples) as torchaudio gives it; floats in [-1, 1] or integer PCM. An array needs `sample_rate`.
    `words`: `[{"word", "start", "end", "wrong"?}]` in seconds, the timings a speech-to-text judge returned."""

    MEDIA = "audio"

    def __init__(self, data: Any, *, sample_rate: int | None = None, caption: str | None = None,
                 words: Iterable[Mapping[str, Any]] | None = None) -> None:  # fmt: skip
        super().__init__(caption=caption)
        self.sample_rate = None if sample_rate is None else int(sample_rate)
        if self.sample_rate is not None and self.sample_rate <= 0:
            raise ValueError(f"probe.Audio: sample_rate must be positive, not {sample_rate!r}")
        self.words = to_words(words)
        self.duration_s: float | None = None
        self._samples = None
        if isinstance(data, (str, os.PathLike)):
            self._set_path(data)
            facts = read_wav_facts(self._path) if self._ext == "wav" else None
            if facts is not None:
                self.sample_rate = self.sample_rate or facts[0]
                self.duration_s = facts[1]
            return
        if self.sample_rate is None:
            raise ValueError("probe.Audio: an array of samples needs sample_rate=")
        self._samples = to_pcm16(data)
        self._ext = "wav"
        self.duration_s = round(self._samples.shape[0] / self.sample_rate, 6)

    def _get_facts(self) -> dict[str, Any]:
        return {"sample_rate": self.sample_rate, "duration_s": self.duration_s, "words": self.words}

    def _encode(self) -> bytes:
        samples = self._samples
        out = io.BytesIO()
        with wave.open(out, "wb") as clip:
            clip.setnchannels(samples.shape[1])
            clip.setsampwidth(2)
            clip.setframerate(self.sample_rate)
            clip.writeframes(samples.astype("<i2").tobytes())
        return out.getvalue()


def to_pcm16(data: Any):
    """`data` as a (samples, channels) int16 numpy array. Raises on a shape or value that is not audio."""
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy ships beside every array a caller could pass
        raise TypeError("probe.Audio: an array of samples needs numpy; or pass a file path") from None
    if hasattr(data, "detach"):  # a torch tensor
        data = data.detach().cpu().numpy()
    is_typed = hasattr(data, "dtype")
    samples = np.asarray(data)
    if not is_typed and samples.dtype.kind in "iu":  # a plain list of ints: 16-bit PCM, the one width it can mean
        if samples.size and (samples.min() < -32768 or samples.max() > 32767):
            raise ValueError("probe.Audio: a list of integers is 16-bit PCM (-32768..32767); pass a typed array")
        samples = samples.astype(np.int16)
    if samples.ndim == 2 and samples.shape[0] <= MAX_CHANNELS < samples.shape[1]:
        samples = samples.T
    if samples.ndim == 1:
        samples = samples[:, None]
    if samples.ndim != 2 or samples.shape[0] == 0 or samples.shape[1] > MAX_CHANNELS:
        raise ValueError(f"probe.Audio: expected 1-D or (samples, channels) audio, got shape {tuple(samples.shape)}")
    if samples.dtype == np.int16:
        return samples
    if samples.dtype.kind not in "fiu":
        raise ValueError(f"probe.Audio: samples must be numbers, got {samples.dtype}")
    floats = samples.astype(np.float64)
    if samples.dtype.kind in "iu":  # integer PCM at its own width (int32, uint8 centred at 128) to [-1, 1]
        info = np.iinfo(samples.dtype)
        middle = (int(info.max) + int(info.min) + 1) / 2
        floats = (floats - middle) / (int(info.max) - middle + 1)
    if not np.isfinite(floats).all():
        raise ValueError("probe.Audio: samples hold NaN or infinity")
    return (np.clip(floats, -1.0, 1.0) * 32767).round().astype(np.int16)


def to_words(words: Iterable[Mapping[str, Any]] | None) -> list[dict[str, Any]] | None:
    """Word timings as the audio view reads them: `{"word", "start", "end"}` plus `"wrong": True` on a word the judge
    got wrong. `"w"` is read as `"word"`. Raises on a word with no text or times that are not finite seconds."""
    if words is None:
        return None
    found = []
    for entry in words:
        text = entry.get("word", entry.get("w")) if isinstance(entry, Mapping) else None
        start, end = (entry.get("start"), entry.get("end")) if isinstance(entry, Mapping) else (None, None)
        if not isinstance(text, str) or not _is_seconds(start) or not _is_seconds(end) or end < start:
            raise ValueError(f"probe.Audio: a word needs text and finite start <= end seconds, got {entry!r}")
        word = {"word": text, "start": float(start), "end": float(end)}
        if entry.get("wrong"):
            word["wrong"] = True
        found.append(word)
    return found


def _is_seconds(value: Any) -> bool:
    return isinstance(value, numbers.Real) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def read_wav_facts(path: str) -> tuple[int, float] | None:
    """A WAV file's (sample rate, duration in seconds) from its header; None for anything `wave` cannot read."""
    try:
        with wave.open(path, "rb") as clip:
            rate = clip.getframerate()
            return (rate, round(clip.getnframes() / rate, 6)) if rate > 0 else None
    except (OSError, EOFError, wave.Error):
        return None
