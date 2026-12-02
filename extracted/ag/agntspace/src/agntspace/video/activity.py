"""Where the screen changed (VID1-16 spec 8): the evidence the visuals agent
reads before proposing a zoom or a magnified copy.

The screen picture is sampled a few times a second at a small size in grey;
each sample is compared with the one before, per cell of a grid, and the
cells that changed give a box and a share of the picture. Recorders do not
save the cursor, so change in the pixels is the signal.

Built on demand and cached in the project's cache folder (``activity.json``),
so projects prepared before VID1-16 get it too. Every number that is a choice
lives in ``edit.yaml`` ``activity:``.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

__all__ = ["activity_segments", "build_activity", "load_or_build"]

_VERSION = 1  # arch:deterministic — the cache file's format version


def build_activity(ff: str, path: Path, cfg: dict[str, Any], *, offset_ms: int = 0) -> dict[str, Any]:
    """Change samples for the whole recording, in edit time (``offset_ms`` is
    added to each sample's time: the screen of a two-file project starts
    later or earlier than the camera)."""
    fps = float(cfg.get("sample_fps") or 2)
    w, h = int(cfg.get("width") or 160), int(cfg.get("height") or 90)
    cell = max(2, int(cfg.get("cell") or 10))
    pixel_threshold = int(cfg.get("pixel_threshold") or 24)
    cell_share = float(cfg.get("cell_share") or 0.1)
    raw = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-i", str(path), "-vf",
                          f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, timeout=3600, check=False, **no_window_kwargs()).stdout
    size = w * h
    frames = [raw[i:i + size] for i in range(0, len(raw) - size + 1, size)]
    cols, rows = w // cell, h // cell
    samples: list[dict[str, Any]] = []
    for k in range(1, len(frames)):
        prev, cur = frames[k - 1], frames[k]
        changed: list[tuple[int, int]] = []
        for cy in range(rows):
            for cx in range(cols):
                hits = 0
                for y in range(cy * cell, cy * cell + cell):
                    row = y * w
                    for x in range(cx * cell, cx * cell + cell):
                        if abs(cur[row + x] - prev[row + x]) > pixel_threshold:
                            hits += 1
                if hits > cell_share * cell * cell:
                    changed.append((cx, cy))
        if not changed:
            continue
        x0, x1 = min(c[0] for c in changed), max(c[0] for c in changed) + 1
        y0, y1 = min(c[1] for c in changed), max(c[1] for c in changed) + 1
        samples.append({"t_ms": int(round(k * 1000 / fps)) + int(offset_ms),
                        "box": {"x": x0 / cols, "y": y0 / rows, "w": (x1 - x0) / cols, "h": (y1 - y0) / rows},
                        "share": round(len(changed) / (cols * rows), 4)})
    return {"version": _VERSION, "sample_fps": fps, "grid": [cols, rows], "samples": samples}


def load_or_build(cache: Path, ff: str, path: Path, cfg: dict[str, Any], *, source_id: str,
                  offset_ms: int = 0) -> dict[str, Any]:
    """The cached map when it belongs to this source and offset, else built
    and cached (tmp-then-rename)."""
    file = cache / "activity.json"
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
        if data.get("version") == _VERSION and data.get("source_id") == source_id and data.get("offset_ms") == offset_ms:
            return data
    except (OSError, ValueError):
        pass
    data = {**build_activity(ff, path, cfg, offset_ms=offset_ms), "source_id": source_id, "offset_ms": offset_ms}
    cache.mkdir(parents=True, exist_ok=True)
    tmp = file.with_suffix(".json.part")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(file)
    return data


def activity_segments(data: dict[str, Any], cfg: dict[str, Any], *, start_ms: int | None = None,
                      end_ms: int | None = None) -> list[dict[str, Any]]:
    """Samples in a window joined into segments of continuous change: each
    with its time range, the box covering it, and its peak share. A sample
    where most of the picture changed (a scene change, a scroll of the whole
    page) is left out: there is no one place to zoom to."""
    min_share = float(cfg.get("min_share") or 0.0)
    max_share = float(cfg.get("max_share") or 1.0)
    gap = int(cfg.get("merge_gap_ms") or 1000)
    step = int(round(1000 / float(data.get("sample_fps") or 2)))
    segs: list[dict[str, Any]] = []
    for s in data.get("samples") or []:
        t = int(s["t_ms"])
        if start_ms is not None and t < start_ms or end_ms is not None and t > end_ms:
            continue
        if not min_share <= float(s["share"]) <= max_share:
            continue
        b = s["box"]
        if segs and t - segs[-1]["end_ms"] <= gap:
            seg = segs[-1]
            sb = seg["box"]
            x0, y0 = min(sb["x"], b["x"]), min(sb["y"], b["y"])
            x1, y1 = max(sb["x"] + sb["w"], b["x"] + b["w"]), max(sb["y"] + sb["h"], b["y"] + b["h"])
            seg["box"] = {"x": round(x0, 4), "y": round(y0, 4), "w": round(x1 - x0, 4), "h": round(y1 - y0, 4)}
            seg["end_ms"] = t + step
            seg["peak_share"] = max(seg["peak_share"], float(s["share"]))
        else:
            segs.append({"start_ms": t, "end_ms": t + step, "box": dict(b), "peak_share": float(s["share"])})
    return segs


async def screen_activity(svc: Any, pid: str, *, start_ms: int | None = None, end_ms: int | None = None) -> dict[str, Any]:
    """The change segments of one project's screen in a window (edit time):
    what the route, the CLI and ``get_screen_activity`` read (Rule 25)."""
    import asyncio

    from agntspace.infra.ffmpeg import resolve
    from agntspace.video.edit_config import load_edit_config

    project = await svc.store.get_project(pid)
    if project is None:
        raise KeyError(pid)
    role = "screen" if project.get("layout") == "two_files" else "combined"
    source = await svc.store.get_source(pid, role)
    if source is None:
        return {"segments": [], "total": 0, "has_more": False, "note": f"no {role} recording yet"}
    status = resolve()
    if not status.get("ok"):
        return {"segments": [], "total": 0, "has_more": False, "note": f"FFmpeg is not usable: {status.get('reason')}"}
    proxy = svc.proxy_path(pid, source)
    path = proxy if proxy.is_file() else svc.source_path(source)
    offset = int(project.get("sync_offset_ms") or 0) if role == "screen" else 0
    cfg = load_edit_config(getattr(svc, "_skills", None)).get("activity") or {}
    data = await asyncio.to_thread(load_or_build, svc.cache_dir(pid), str(status["ffmpeg"]), path, cfg,
                                   source_id=str(source["id"]), offset_ms=offset)
    segs = activity_segments(data, cfg, start_ms=start_ms, end_ms=end_ms)
    # bounded by the recording's length at the YAML sample rate — never paged
    return {"segments": segs, "total": len(segs), "has_more": False}
