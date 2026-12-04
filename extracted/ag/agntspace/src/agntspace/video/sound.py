"""Sound (VID1-11): music under the voice with ducking, sound effects, and the
loudness target over the whole mix.

* **Music** is a project asset of kind ``music`` (VID1-17): the person's own
  file with its origin and terms. It loops under the edit, at ``gain_db``,
  and a sidechain compressor keyed by the speech lowers it while someone is
  talking (``duck`` settings in YAML).
* **Sound effects** are made by AgntSpace from recipes in the ``sound`` YAML
  block (D8, 2026-12-02): original sounds released as CC0, so nothing with
  unclear terms is bundled. A recipe is one FFmpeg audio source plus filters,
  checked against an allowlist of sources and filters that read and write no
  file; an effect is pinned to a word and moves with it when the edit is cut.
* The render mixes voice, ducked music and effects, then applies the same
  two-pass loudness target as before (VID1-02), so the target holds for the
  finished sound.
"""

from __future__ import annotations

import asyncio
import hashlib
import subprocess
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

__all__ = ["SoundError", "checked_recipe", "effect_file", "effect_names", "music_bounds", "sound_cfg"]

# FFmpeg audio sources that generate samples from parameters only (no file or device I/O).
_SOURCES = frozenset({"sine", "anoisesrc", "aevalsrc", "anullsrc"})  # arch:deterministic — security allowlist
_FILTERS = frozenset({  # arch:deterministic — a security allowlist of side-effect-free audio filters, not strategy
    "highpass", "lowpass", "bandpass", "bandreject", "equalizer", "volume", "aecho", "afade", "atrim", "apad",
    "adelay", "atempo", "asetrate", "aresample", "tremolo", "vibrato", "chorus", "flanger", "acompressor",
})


class SoundError(ValueError):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def sound_cfg(cfg: dict[str, Any]) -> dict[str, Any]:
    block = (cfg or {}).get("sound")
    return block if isinstance(block, dict) else {}


def effect_names(cfg: dict[str, Any]) -> list[str]:
    return [str(k) for k in (sound_cfg(cfg).get("effects") or {})]


def music_bounds(cfg: dict[str, Any]) -> tuple[float, float]:
    b = sound_cfg(cfg).get("gain_db") or {}
    return float(b.get("min", -40)), float(b.get("max", 0))


def checked_recipe(recipe: Any) -> str:
    """``recipe`` when it is one allowed source followed by allowed filters."""
    if not isinstance(recipe, str) or not recipe.strip():
        raise SoundError("video_sound_bad_recipe", "A sound effect needs a recipe.")
    parts = [p.strip() for p in recipe.split(",")]
    for i, part in enumerate(parts):
        name = part.split("=", 1)[0].strip()
        allowed = _SOURCES if i == 0 else _FILTERS
        if name not in allowed:
            raise SoundError("video_sound_bad_recipe", f"{name!r} is not a sound source or filter AgntSpace runs.")
        if any(ch in part for ch in "[];"):
            raise SoundError("video_sound_bad_recipe", "A recipe is one chain, without labels.")
    return ",".join(parts)


def effect_recipe(cfg: dict[str, Any], name: str) -> str:
    effects = sound_cfg(cfg).get("effects") or {}
    spec = effects.get(name)
    if spec is None:
        raise SoundError("video_sound_unknown_effect", f"There is no sound effect {name!r}; use one of "
                         f"{', '.join(effect_names(cfg)) or 'none'}.")
    return checked_recipe(spec.get("recipe") if isinstance(spec, dict) else spec)


async def effect_file(cache_dir: Path, ff: str, cfg: dict[str, Any], name: str) -> Path:
    """The effect's WAV, made once per recipe (cached by the recipe's hash)."""
    recipe = effect_recipe(cfg, name)
    digest = hashlib.sha256(recipe.encode()).hexdigest()[:12]
    out = cache_dir / f"sfx-{name}-{digest}.wav"
    if out.is_file():
        return out
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.wav")
    res = await asyncio.to_thread(
        subprocess.run, [ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", recipe, "-ac", "2",
                         "-ar", "48000", str(tmp)], capture_output=True, timeout=60, check=False, **no_window_kwargs())
    if res.returncode != 0 or not tmp.is_file():
        raise SoundError("video_sound_effect_failed",
                         f"The sound effect {name!r} could not be made: {res.stderr.decode(errors='replace')[-300:]}")
    tmp.replace(out)
    return out
