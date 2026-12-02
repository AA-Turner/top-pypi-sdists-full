"""The one place that finds and checks FFmpeg (VID1-01, 2026-11-15).

Every caller that runs ``ffmpeg`` or ``ffprobe`` asks this module for the
binary — a second ``shutil.which("ffmpeg")`` is a second answer to "is FFmpeg
here?", free to disagree with Settings (CI-guarded by
``tests/arch/test_ffmpeg_single_resolver.py``).

Search order: ``[media] ffmpeg_path`` in config.toml (a folder or the binary;
non-secret), then ``PATH``, then the platform's usual install folders from
``_meta/video-ingest/config/ingest.yaml`` — a daemon's ``PATH`` can differ
from the person's shell, which is why the last step exists.

Checks: ``ffmpeg -version`` and ``ffprobe -version`` succeed, the version is
at least the YAML minimum, and the required encoders are present. The status
shape mirrors ``chromium_status``: ``{ok, reason, detail, ffmpeg, ffprobe,
version, encoders, hardware_encoder}``. Reason codes are stable — the
failure-remediation catalog keys off them.

Every call is list-form argv with ``no_window_kwargs()``.
"""

from __future__ import annotations

import glob
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = [
    "REASONS",
    "configure",
    "ffmpeg_bin",
    "ffprobe_bin",
    "install_command",
    "invalidate",
    "resolve",
]

# arch:deterministic — the stable reason vocabulary the catalog keys off.
REASONS = ("ffmpeg_missing", "ffprobe_missing", "ffmpeg_too_old", "ffmpeg_missing_encoder", "ffmpeg_probe_failed")

_EXE = ".exe" if sys.platform == "win32" else ""

_cfg_lock = threading.Lock()
_config: dict[str, Any] | None = None
_cache: dict[str, Any] = {"at": 0.0, "value": None}

# Test seams — replaced in unit tests, never in production code.
_which = shutil.which


def _run(argv: list[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, **no_window_kwargs())


def _shipped_block() -> dict[str, Any]:
    try:
        import yaml

        from agntspace.setup.init import _find_defaults_dir

        path = _find_defaults_dir() / "skills" / "_meta" / "video-ingest" / "config" / "ingest.yaml"
        if path.is_file():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            block = data.get("ffmpeg") if isinstance(data, dict) else None
            return dict(block) if isinstance(block, dict) else {}
    except Exception:  # noqa: BLE001
        log.debug("shipped video-ingest config unavailable", exc_info=True)
    return {}


def configure(block: dict[str, Any] | None) -> None:
    """Install the ``ffmpeg:`` block (vault copy via the skill loader) over
    the shipped file. ``None`` returns to the shipped file. Invalidates the
    cached status."""
    global _config
    with _cfg_lock:
        merged = _shipped_block()
        if isinstance(block, dict):
            merged.update({k: v for k, v in block.items() if v is not None})
        _config = merged
    invalidate()


def _cfg() -> dict[str, Any]:
    global _config
    with _cfg_lock:
        if _config is None:
            _config = _shipped_block()
        return dict(_config)


def _platform_key() -> str:
    if sys.platform == "win32":
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def install_command(kind: str = "install") -> str:
    """The copyable command for this OS (``install`` or ``update``)."""
    table = _cfg().get("install_commands" if kind == "install" else "update_commands") or {}
    return str(table.get(_platform_key()) or "")


def _configured_path() -> str:
    """``[media] ffmpeg_path`` read straight from config.toml (the bind-host
    pattern: no Settings field, so a change is seen on the next recheck)."""
    try:
        import tomllib

        from agntspace.infra.config import app_home

        path = app_home() / "config.toml"
        if not path.is_file():
            return ""
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        media = data.get("media") if isinstance(data, dict) else None
        return str((media or {}).get("ffmpeg_path") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _expand(folder: str) -> list[Path]:
    text = folder.replace("{home}", str(Path.home()))
    text = text.replace("{localappdata}", os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    if any(ch in text for ch in "*?["):
        return [Path(p) for p in sorted(glob.glob(text), reverse=True)]
    return [Path(text)]


def _pair_in(folder: Path) -> tuple[str | None, str | None]:
    ff = folder / f"ffmpeg{_EXE}"
    fp = folder / f"ffprobe{_EXE}"
    return (str(ff) if ff.is_file() else None, str(fp) if fp.is_file() else None)


def _locate(configured: str | None = None) -> tuple[str | None, str | None, str]:
    """(ffmpeg, ffprobe, where) — the first place holding ffmpeg wins, and
    ffprobe is taken from the same folder when it is there."""
    configured = _configured_path() if configured is None else configured
    if configured:
        p = Path(configured).expanduser()
        folder = p if p.is_dir() else p.parent
        ff, fp = _pair_in(folder)
        if p.is_file() and p.name.lower().startswith("ffmpeg"):
            ff = str(p)
        if ff:
            return ff, fp, "config"
    ff = _which("ffmpeg")
    if ff:
        fp = _pair_in(Path(ff).parent)[1] or _which("ffprobe")
        return ff, fp, "path"
    folders = (_cfg().get("search_folders") or {}).get(_platform_key()) or []
    for raw in folders:
        for folder in _expand(str(raw)):
            ff, fp = _pair_in(folder)
            if ff:
                return ff, fp, "folder"
    return None, _which("ffprobe"), ""


_VERSION_RE = re.compile(r"version\s+n?(\d+)\.(\d+)(?:\.(\d+))?", re.IGNORECASE)


def _parse_version(text: str) -> tuple[int, ...] | None:
    m = _VERSION_RE.search(text or "")
    if not m:
        return None
    return tuple(int(g) for g in m.groups() if g is not None)


def _version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", str(text or "0"))[:3]) or (0,)


def _parse_encoders(text: str) -> set[str]:
    names: set[str] = set()
    for line in (text or "").splitlines():
        parts = line.split()
        # " V....D libx264   libx264 H.264 ..." — a 6-char flags column, then the name.
        if len(parts) >= 2 and len(parts[0]) == 6 and parts[0][0] in "VAS" and parts[1] != "=":
            names.add(parts[1])
    return names


def _probe() -> dict[str, Any]:
    cfg = _cfg()
    timeout = float(cfg.get("probe_timeout_seconds") or 15)
    required = [str(x) for x in (cfg.get("required_encoders") or [])]
    optional = [str(x) for x in (cfg.get("optional_encoders") or [])]
    hardware = [str(x) for x in (cfg.get("hardware_encoders") or [])]
    base: dict[str, Any] = {
        "ok": False, "reason": "", "detail": "", "ffmpeg": None, "ffprobe": None,
        "version": None, "encoders": {}, "hardware_encoder": None, "found_in": "",
        "install_command": install_command("install"), "update_command": install_command("update"),
    }
    ff, fp, where = _locate()
    base.update(ffmpeg=ff, ffprobe=fp, found_in=where)
    if not ff:
        base.update(reason="ffmpeg_missing", detail="FFmpeg was not found in Settings, on PATH or in the usual install folders.")
        return base
    try:
        out = _run([ff, "-hide_banner", "-version"], timeout)
        if out.returncode != 0:
            raise RuntimeError((out.stderr or out.stdout or "").strip()[:300] or f"exit {out.returncode}")
    except Exception as exc:  # noqa: BLE001
        base.update(reason="ffmpeg_probe_failed", detail=f"{ff} -version failed: {exc}")
        return base
    version = _parse_version(out.stdout)
    base["version"] = ".".join(str(v) for v in version) if version else None
    if not fp:
        base.update(reason="ffprobe_missing", detail=f"ffprobe was not found next to {ff} or on PATH.")
        return base
    try:
        pout = _run([fp, "-hide_banner", "-version"], timeout)
        if pout.returncode != 0:
            raise RuntimeError((pout.stderr or "").strip()[:300] or f"exit {pout.returncode}")
    except Exception as exc:  # noqa: BLE001
        base.update(reason="ffmpeg_probe_failed", detail=f"{fp} -version failed: {exc}")
        return base
    minimum = _version_tuple(str(cfg.get("min_version") or "0"))
    if version is not None and version < minimum:
        base.update(reason="ffmpeg_too_old", detail=f"FFmpeg {base['version']} is older than {cfg.get('min_version')}.")
        return base
    try:
        enc = _run([ff, "-hide_banner", "-encoders"], timeout)
        have = _parse_encoders(enc.stdout)
    except Exception as exc:  # noqa: BLE001
        base.update(reason="ffmpeg_probe_failed", detail=f"{ff} -encoders failed: {exc}")
        return base
    base["encoders"] = {name: name in have for name in [*required, *optional]}
    base["hardware_encoder"] = next((h for h in hardware if h in have), None)
    missing = [name for name in required if name not in have]
    if missing:
        base.update(reason="ffmpeg_missing_encoder", detail=f"This FFmpeg build lacks: {', '.join(missing)}.")
        return base
    base["ok"] = True
    return base


def resolve(*, fresh: bool = False) -> dict[str, Any]:
    """The status, cached for ``status_ttl_seconds``. Never raises."""
    ttl = float(_cfg().get("status_ttl_seconds") or 30)
    now = time.time()
    if not fresh and _cache["value"] is not None and now - _cache["at"] < ttl:
        return dict(_cache["value"])
    try:
        value = _probe()
    except Exception as exc:  # noqa: BLE001
        value = {"ok": False, "reason": "ffmpeg_probe_failed", "detail": str(exc), "ffmpeg": None, "ffprobe": None,
                 "version": None, "encoders": {}, "hardware_encoder": None, "found_in": "",
                 "install_command": install_command("install"), "update_command": install_command("update")}
    _cache["at"], _cache["value"] = now, dict(value)
    return dict(value)


def invalidate() -> None:
    """The next ``resolve`` re-probes (Settings' Check again, a config change)."""
    _cache["value"] = None


def ffmpeg_bin() -> str | None:
    """The ffmpeg binary, or None. For call sites that degrade on absence
    (they keep their own behaviour); cheap — located, not probed."""
    cached = _cache["value"]
    if cached is not None and cached.get("ffmpeg"):
        return str(cached["ffmpeg"])
    return _locate()[0]


def ffprobe_bin() -> str | None:
    cached = _cache["value"]
    if cached is not None and cached.get("ffprobe"):
        return str(cached["ffprobe"])
    return _locate()[1]
