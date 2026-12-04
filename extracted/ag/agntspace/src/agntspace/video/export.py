"""Export (VID1-06): the edit as a timeline another editor can open.

A render with ``package`` on writes, beside its MP4, a folder with:

* ``timeline.otio`` — OpenTimelineIO JSON (written by hand; the schema is
  small and stable, so no dependency): the kept ranges of the original
  recordings in play order, one track per recording, and the overlays as
  clips on their own track at their output times;
* ``timeline.fcpxml`` — the same timeline as Final Cut Pro XML 1.10, which
  DaVinci Resolve and Premiere also import;
* ``overlays/`` — each overlay drawn once, with transparency (the clips the
  render made), so the other editor can move or re-time them;
* ``chapters.txt`` — chapter overlays as ``m:ss Title`` lines, the format
  video sites read.

Every time here is in frames at the render's frame rate, taken from the same
frame-aligned ranges the MP4 was cut with, so the timeline and the MP4 agree.
Everything is pure except :func:`write_package`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape, quoteattr

__all__ = ["chapters", "chapters_text", "credits_text", "fcpxml", "otio", "write_package"]


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def _rt(frames: int, fps: int) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": float(frames)}


def _range(first: int, length: int, fps: int) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "TimeRange.1", "start_time": _rt(first, fps), "duration": _rt(length, fps)}


def _clip(name: str, path: Path, first: int, length: int, fps: int) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "Clip.2", "name": name, "source_range": _range(first, length, fps),
            "media_references": {"DEFAULT_MEDIA": {"OTIO_SCHEMA": "ExternalReference.1", "target_url": _uri(path),
                                                   "available_range": None}},
            "active_media_reference_key": "DEFAULT_MEDIA", "effects": [], "markers": [], "metadata": {}}


def _gap(length: int, fps: int) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "Gap.1", "name": "", "source_range": _range(0, length, fps), "effects": [],
            "markers": [], "metadata": {}}


def _track(name: str, kind: str, children: list[dict[str, Any]]) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "Track.1", "name": name, "kind": kind, "children": children, "effects": [],
            "markers": [], "metadata": {}, "source_range": None}


def _recording_tracks(sources: dict[str, Path], ranges: list[tuple[int, int]], fps: int,
                      screen_offset: int) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """(name, kind, clips) per recording. ``ranges`` are (first, end) frames in
    the speech recording's time; a two-file screen runs ``screen_offset``
    frames behind it."""
    out = []
    for role, path in sources.items():
        shift = screen_offset if role == "screen" else 0
        clips = [_clip(f"{role} {k + 1}", path, max(0, a - shift), b - a, fps) for k, (a, b) in enumerate(ranges)]
        if role != "screen":
            out.append((f"{role} audio", "Audio", [_clip(f"{role} {k + 1}", path, a, b - a, fps)
                                                    for k, (a, b) in enumerate(ranges)]))
        out.append((role, "Video", clips))
    return out


def _overlay_track(overlays: list[dict[str, Any]], fps: int) -> list[dict[str, Any]]:
    children: list[dict[str, Any]] = []
    pos = 0
    for ov in sorted(overlays, key=lambda o: o["start_ms"]):
        start = round(int(ov["start_ms"]) * fps / 1000)
        length = max(1, round((int(ov["end_ms"]) - int(ov["start_ms"])) * fps / 1000))
        if start < pos:  # overlays on other tracks may overlap; a track cannot
            continue
        if start > pos:
            children.append(_gap(start - pos, fps))
        clip = _clip(f"{ov['template']}: {ov.get('words', '')}"[:120], Path(ov["clip"]), 0, length, fps)
        clip["metadata"] = {"agntspace": {"overlay_id": ov["id"], "transform": ov.get("transform")}}
        children.append(clip)
        pos = start + length
    return children


def otio(*, title: str, fps: int, sources: dict[str, Path], ranges: list[tuple[int, int]],
         overlays: list[dict[str, Any]], screen_offset: int = 0) -> dict[str, Any]:
    tracks = [_track(n, k, c) for n, k, c in _recording_tracks(sources, ranges, fps, screen_offset)]
    if overlays:
        tracks.append(_track("overlays", "Video", _overlay_track(overlays, fps)))
    return {"OTIO_SCHEMA": "Timeline.1", "name": title, "global_start_time": None, "metadata": {},
            "tracks": {"OTIO_SCHEMA": "Stack.1", "name": "tracks", "children": tracks, "effects": [],
                       "markers": [], "metadata": {}, "source_range": None}}


def _t(frames: int, fps: int) -> str:
    return "0s" if frames == 0 else f"{frames}/{fps}s"


def fcpxml(*, title: str, fps: int, size: tuple[int, int], sources: dict[str, Path], ranges: list[tuple[int, int]],
           overlays: list[dict[str, Any]], durations: dict[str, int], screen_offset: int = 0,
           chapter_marks: list[dict[str, Any]] | None = None) -> str:
    """FCPXML 1.10: the main recording's ranges on the spine; a second
    recording and every overlay as connected clips (lanes 1 and 2) on the
    spine clip their start falls in."""
    w, h = size
    main_role = "screen" if "screen" in sources else next(iter(sources))
    assets = []
    ids: dict[str, str] = {}
    for k, (role, path) in enumerate(sources.items(), start=2):
        ids[role] = f"r{k}"
        assets.append(f'<asset id="r{k}" name={quoteattr(role)} start="0s" duration="{_t(durations.get(role, 0), fps)}" '
                      f'hasVideo="1" hasAudio="1" format="r1"><media-rep kind="original-media" src={quoteattr(_uri(path))}/></asset>')
    overlay_ids: dict[str, str] = {}
    for k, ov in enumerate(overlays, start=len(sources) + 2):
        overlay_ids[ov["id"]] = f"r{k}"
        length = max(1, round((int(ov["end_ms"]) - int(ov["start_ms"])) * fps / 1000))
        assets.append(f'<asset id="r{k}" name={quoteattr(ov["template"])} start="0s" duration="{_t(length, fps)}" '
                      f'hasVideo="1" format="r1"><media-rep kind="original-media" src={quoteattr(_uri(Path(ov["clip"])))}/></asset>')
    spine = []
    offset = 0
    for k, (a, b) in enumerate(ranges):
        length = b - a
        shift = screen_offset if main_role == "screen" else 0
        inner = []
        if main_role == "screen" and "camera" in sources:
            inner.append(f'<asset-clip ref="{ids["camera"]}" lane="1" offset="{_t(a, fps)}" start="{_t(a, fps)}" '
                         f'duration="{_t(length, fps)}" name="camera {k + 1}"/>')
        for ov in overlays:
            start = round(int(ov["start_ms"]) * fps / 1000)
            if offset <= start < offset + length:
                olen = max(1, round((int(ov["end_ms"]) - int(ov["start_ms"])) * fps / 1000))
                inner.append(f'<asset-clip ref="{overlay_ids[ov["id"]]}" lane="2" offset="{_t(max(0, a - shift) + start - offset, fps)}" '
                             f'start="0s" duration="{_t(olen, fps)}" name={quoteattr(ov["template"])}/>')
        for mark in chapter_marks or []:
            start = round(int(mark["start_ms"]) * fps / 1000)
            if offset <= start < offset + length:
                inner.append(f'<chapter-marker start="{_t(max(0, a - shift) + start - offset, fps)}" duration="{_t(1, fps)}" '
                             f'value={quoteattr(mark["title"])}/>')
        spine.append(f'<asset-clip ref="{ids[main_role]}" offset="{_t(offset, fps)}" start="{_t(max(0, a - shift), fps)}" '
                     f'duration="{_t(length, fps)}" name="{escape(main_role)} {k + 1}">{"".join(inner)}</asset-clip>')
        offset += length
    return ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE fcpxml>\n<fcpxml version=\"1.10\"><resources>"
            f'<format id="r1" name="FFVideoFormat{h}p{fps}" frameDuration="1/{fps}s" width="{w}" height="{h}"/>'
            + "".join(assets) + f'</resources><library><event name={quoteattr(title)}><project name={quoteattr(title)}>'
            f'<sequence format="r1" duration="{_t(offset, fps)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" '
            f'audioRate="48k"><spine>' + "".join(spine) + "</spine></sequence></project></event></library></fcpxml>\n")


def chapters(overlays: list[dict[str, Any]], *, title: str, chapter_templates: list[str],
             param_names: list[str]) -> list[dict[str, Any]]:
    """Chapter marks from the overlays whose template is a chapter template,
    titled from their first non-empty text param, at their output start. When
    the first chapter is not at the start, the video's own title opens it."""
    marks = []
    for ov in sorted(overlays, key=lambda o: o["start_ms"]):
        if ov["template"] not in chapter_templates:
            continue
        params = ov.get("params") or {}
        text = next((str(params[p]).strip() for p in param_names if str(params.get(p) or "").strip()), "")
        if text:
            marks.append({"start_ms": int(ov["start_ms"]), "title": text})
    if marks and marks[0]["start_ms"] > 0:
        marks.insert(0, {"start_ms": 0, "title": title})
    return marks


def chapters_text(marks: list[dict[str, Any]]) -> str:
    lines = []
    for m in marks:
        s = int(m["start_ms"]) // 1000
        stamp = f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"
        lines.append(f"{stamp} {m['title']}")
    return "\n".join(lines) + ("\n" if lines else "")


def credits_text(rights: dict[str, Any]) -> str:
    """CREDITS.txt (VID1-17): the images with origin and terms, unknown terms
    marked, then the fonts."""
    lines = ["Images"]
    for a in rights.get("assets") or []:
        flag = "" if a.get("terms_known") else "  [TERMS UNKNOWN - check before publishing]"
        attribution = f" - {a['attribution']}" if a.get("attribution") else ""
        lines.append(f"- {a.get('name') or a['id']}: {a.get('origin') or 'unknown origin'}; terms: "
                     f"{a.get('terms') or 'unknown'}{attribution}{flag}")
    if len(lines) == 1:
        lines.append("- none")
    sounds = sorted({s["sound"] for s in rights.get("sounds") or []})
    if sounds:
        lines.append("")
        lines.append("Sound effects (made by AgntSpace from recipes; CC0)")
        lines += [f"- {s}" for s in sounds]
    lines.append("")
    lines.append("Fonts (drawn from what is installed on the computer that rendered)")
    lines += [f"- {f['family']}" for f in rights.get("fonts") or []] or ["- none"]
    return "\n".join(lines) + "\n"


def write_package(folder: Path, *, title: str, fps: int, size: tuple[int, int], sources: dict[str, Path],
                  ranges: list[tuple[int, int]], overlays: list[dict[str, Any]], durations: dict[str, int],
                  screen_offset: int, marks: list[dict[str, Any]]) -> list[str]:
    """Write the package; returns the file names written, relative to it."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "overlays").mkdir(exist_ok=True)
    local = []
    for ov in overlays:
        target = folder / "overlays" / f"{ov['id']}.mov"
        shutil.copyfile(ov["clip"], target)
        local.append({**ov, "clip": str(target)})
    files = []
    (folder / "timeline.otio").write_text(json.dumps(otio(title=title, fps=fps, sources=sources, ranges=ranges,
                                                          overlays=local, screen_offset=screen_offset), indent=2),
                                          encoding="utf-8")
    files.append("timeline.otio")
    (folder / "timeline.fcpxml").write_text(fcpxml(title=title, fps=fps, size=size, sources=sources, ranges=ranges,
                                                   overlays=local, durations=durations, screen_offset=screen_offset,
                                                   chapter_marks=marks), encoding="utf-8")
    files.append("timeline.fcpxml")
    if marks:
        (folder / "chapters.txt").write_text(chapters_text(marks), encoding="utf-8")
        files.append("chapters.txt")
    files += [f"overlays/{ov['id']}.mov" for ov in overlays]
    return files
