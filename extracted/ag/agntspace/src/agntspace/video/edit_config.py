"""The video editor's strategy YAML (``_meta/video-ingest/config/ingest.yaml``):
the vault copy (via the skill loader) deep-merged over the shipped file, so a
key the person never touched keeps its shipped value and the engine never
runs on a missing threshold (Rule 12)."""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["load_edit_config", "load_filler_hints", "load_ingest_config"]

_SKILL = "video-ingest"
_FILE = "ingest.yaml"


def _shipped(skill: str = _SKILL, filename: str = _FILE) -> dict[str, Any]:
    try:
        import yaml

        from agntspace.setup.init import _find_defaults_dir

        path = _find_defaults_dir() / "skills" / "_meta" / skill / "config" / filename
        if path.is_file():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        log.debug("shipped %s config unavailable", skill, exc_info=True)
    return {}


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        elif value is not None:
            out[key] = value
    return out


def _load(skills: Any | None, skill: str, filename: str) -> dict[str, Any]:
    cfg = _shipped(skill, filename)
    if skills is not None:
        try:
            raw = skills.load_skill_config_file(skill, filename)
            if isinstance(raw, dict):
                cfg = _merge(cfg, raw)
        except Exception:  # noqa: BLE001
            log.debug("vault %s config unavailable; shipped defaults", skill, exc_info=True)
    return cfg


def load_ingest_config(skills: Any | None = None) -> dict[str, Any]:
    return _load(skills, _SKILL, _FILE)


def load_edit_config(skills: Any | None = None) -> dict[str, Any]:
    """The cut's YAML (``_meta/video-edit/config/edit.yaml``, VID1-02)."""
    return _load(skills, "video-edit", "edit.yaml")


def load_filler_hints(skills: Any | None, language: str) -> list[str]:
    """The ``video-cut`` skill's filler words for ``language`` (hints the
    agent weighs, never a list the engine cuts by). The vault copy wins; the
    shipped file is the fallback, so a fresh vault still gets its hints."""
    data: Any = None
    if skills is not None:
        try:
            data = skills.load_skill_config_file("video-cut", "filler.yaml")
        except Exception:  # noqa: BLE001
            log.debug("vault video-cut filler hints unavailable", exc_info=True)
    if not isinstance(data, dict):
        try:
            import yaml

            from agntspace.setup.init import _find_defaults_dir

            path = _find_defaults_dir() / "skills" / "creative" / "video-cut" / "config" / "filler.yaml"
            data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except Exception:  # noqa: BLE001
            log.debug("shipped video-cut filler hints unavailable", exc_info=True)
            data = {}
    words = (data or {}).get((language or "").lower()[:2]) or []
    return [str(w) for w in words if str(w).strip()]
