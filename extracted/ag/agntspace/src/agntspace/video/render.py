"""The render's FFmpeg plan (VID1-02 spec 5.1), as pure functions.

One pass from the ORIGINAL sources (never the proxies):

* the kept ranges, aligned to the output frame grid, cut with
  ``trim``/``atrim`` by frame and sample number and joined with ``concat``;
* a short fade out and in at each join so a cut does not click (the
  ``crossfade_ms`` of the YAML; a fade, not ``acrossfade``, so the output is
  exactly the length the edit describes — the verification gate checks it);
* two files: the screen aligned to the camera's clock with the sync offset,
  the camera composited as a rounded box; one file: the frame as recorded;
* loudness to the YAML target with two-pass ``loudnorm``;
* H.264 + AAC with ``+faststart``.

Times: the edit list is in the SPEECH role's time (the camera for two files,
the recording for one). The camera time of a screen frame is
``screen_time + sync_offset_ms``, the convention the page's player uses.

Frame alignment never removes more than the edit: a kept range's start is
rounded down and its end up, so a range can only grow, and a cut, which
never enters a kept word, still never does.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any

from agntspace.video.edit_times import Span

__all__ = ["AUDIO_RATE", "FrameRange", "frame_align", "build_filter", "parse_loudnorm", "encoder_args"]

AUDIO_RATE = 48000  # arch:deterministic — the render's audio sample rate (AAC at 48 kHz)


@dataclass(frozen=True)
class FrameRange:
    first: int  # first frame kept (inclusive)
    end: int  # first frame after the range (exclusive)

    @property
    def frames(self) -> int:
        return self.end - self.first


def frame_align(kept: list[Span], fps: int, total_frames: int) -> list[FrameRange]:
    """Kept ranges on the frame grid: start rounded down, end rounded up,
    clamped to the recording, overlaps merged, empty ranges dropped. The list
    order is the OUTPUT order (VID1-15: passages may play out of the
    recording's order), so a range is merged into the one before it only
    when it also starts inside or right after it in the recording."""
    out: list[FrameRange] = []
    for span in kept:
        first = max(0, math.floor(span.start_ms * fps / 1000))
        end = min(total_frames, math.ceil(span.end_ms * fps / 1000))
        if end <= first:
            continue
        if out and out[-1].first <= first <= out[-1].end:
            out[-1] = FrameRange(out[-1].first, max(out[-1].end, end))
        else:
            out.append(FrameRange(first, end))
    return out


def frames_to_spans(ranges: list[FrameRange], fps: int) -> list[Span]:
    """The aligned ranges back in milliseconds (what was really rendered)."""
    return [Span(round(r.first * 1000 / fps), round(r.end * 1000 / fps)) for r in ranges]


def _samples(frame: int, fps: int) -> int:
    return round(frame * AUDIO_RATE / fps)


def _rounded_alpha(radius: int) -> str:
    """A ``geq`` alpha expression: opaque inside a box whose corners are
    rounded with ``radius`` pixels, transparent outside the corners."""
    r = max(1, int(radius))
    return (f"if(gt(abs(X-W/2),W/2-{r})*gt(abs(Y-H/2),H/2-{r}),"
            f"if(lte(hypot(abs(X-W/2)-(W/2-{r}),abs(Y-H/2)-(H/2-{r})),{r}),255,0),255)")


def _even(x: float) -> int:
    return max(2, int(round(x / 2)) * 2)


# ── footage effects and layouts (VID1-16 spec 3 to 5) ───────────────────────
# Every effect acts on the screen picture in SOURCE time, before the trim:
# frames inside cuts are dropped afterwards, so a window never needs remapping.
# Order: blur, spotlight, zoom, magnify (a magnified copy is taken from the
# picture before the zoom and laid over the zoomed frame).

def _px(frac: float, total: int) -> int:
    return max(0, min(total, int(round(float(frac) * total))))


def _box_px(region: dict[str, float], w: int, h: int) -> tuple[int, int, int, int]:
    x, y = _px(region["x"], w), _px(region["y"], h)
    bw, bh = _even(float(region["w"]) * w), _even(float(region["h"]) * h)
    return min(x, max(0, w - bw)), min(y, max(0, h - bh)), min(bw, w), min(bh, h)


def _between(a: float, b: float, var: str = "t") -> str:
    return f"between({var},{a:.3f},{b:.3f})"


def _zoom_terms(zooms: list[dict[str, Any]], max_zoom: float) -> tuple[str, str, str]:
    """``zoompan`` expressions for z and the visible centre, from the zooms'
    windows: each eases in and out (smoothstep) over its ``ease_ms``."""
    z_terms, x_terms, y_terms = [], [], []
    for item in zooms:
        a, b = float(item["a"]), float(item["b"])
        ease = max(0.0, float((item.get("params") or {}).get("ease_ms", 0)) / 1000)
        r = item["region"]
        target = min(max_zoom, 1.0 / max(1e-3, float(r["w"])), 1.0 / max(1e-3, float(r["h"])))
        if ease > 0:
            lin = f"clip(min((it-{a:.3f})/{ease:.3f},({b:.3f}-it)/{ease:.3f}),0,1)"
            prog = f"(if({_between(a, b, 'it')},{lin}*{lin}*(3-2*{lin}),0))"
        else:
            prog = f"(if({_between(a, b, 'it')},1,0))"
        cx, cy = float(r["x"]) + float(r["w"]) / 2, float(r["y"]) + float(r["h"]) / 2
        z_terms.append(f"{target - 1:.4f}*{prog}")
        x_terms.append(f"{cx - 0.5:.4f}*{prog}")
        y_terms.append(f"{cy - 0.5:.4f}*{prog}")
    return "1+" + "+".join(z_terms), "0.5+" + "+".join(x_terms), "0.5+" + "+".join(y_terms)


def _magnify_place(region: dict[str, float], mw: int, mh: int, w: int, h: int, position: str,
                   margin: float) -> tuple[int, int]:
    """Where the magnified copy goes: the named corner, or (auto) the corner
    farthest from the region's centre."""
    m = int(round(margin * min(w, h)))
    corners = {"top_left": (m, m), "top_right": (w - mw - m, m), "bottom_left": (m, h - mh - m),
               "bottom_right": (w - mw - m, h - mh - m)}
    if position not in corners:
        cx, cy = (float(region["x"]) + float(region["w"]) / 2) * w, (float(region["y"]) + float(region["h"]) / 2) * h
        position = max(corners, key=lambda k: (corners[k][0] + mw / 2 - cx) ** 2 + (corners[k][1] + mh / 2 - cy) ** 2)
    x, y = corners[position]
    return max(0, x), max(0, y)


def effect_parts(src: str, effects: list[dict[str, Any]], size: tuple[int, int], fps: int, *,
                 accent: str = "white", border_px: int = 4, margin: float = 0.04,
                 max_zoom: float = 4.0, tag: str = "fx") -> tuple[list[str], str]:
    """Filter steps applying ``effects`` to the stream ``[src]`` of ``size``.
    Each effect is ``{type, region, params, a, b}`` with ``a``/``b`` the
    window in source seconds. Returns the steps and the output label."""
    w, h = size
    parts: list[str] = []
    cur = src
    n = 0

    def nxt() -> str:
        nonlocal n
        n += 1
        return f"{tag}{n}"

    for item in (e for e in effects if e["type"] == "blur"):
        x, y, bw, bh = _box_px(item["region"], w, h)
        sigma = max(1.0, float((item.get("params") or {}).get("strength", 24)) / 2)
        keep, piece, out = nxt(), nxt(), nxt()
        parts.append(f"[{cur}]split[{keep}][{piece}]")
        parts.append(f"[{piece}]crop={bw}:{bh}:{x}:{y},gblur=sigma={sigma:.1f}[{piece}b]")
        parts.append(f"[{keep}][{piece}b]overlay={x}:{y}:enable='{_between(item['a'], item['b'])}'[{out}]")
        cur = out
    for item in (e for e in effects if e["type"] == "spotlight"):
        x, y, bw, bh = _box_px(item["region"], w, h)
        dim = float((item.get("params") or {}).get("dim", 0.6))
        on = _between(item["a"], item["b"])
        boxes = [(0, 0, w, y), (0, y + bh, w, h - y - bh), (0, y, x, bh), (x + bw, y, w - x - bw, bh)]
        steps = [f"drawbox=x={bx}:y={by}:w={bw_}:h={bh_}:color=black@{dim:.2f}:t=fill:enable='{on}'"
                 for bx, by, bw_, bh_ in boxes if bw_ > 0 and bh_ > 0]
        if steps:
            out = nxt()
            parts.append(f"[{cur}]" + ",".join(steps) + f"[{out}]")
            cur = out
    zooms = [e for e in effects if e["type"] == "zoom"]
    mags = [e for e in effects if e["type"] == "magnify"]
    pre = cur
    if mags:
        a_label, b_label = nxt(), nxt()
        parts.append(f"[{cur}]split[{a_label}][{b_label}]")
        cur, pre = a_label, b_label
    if zooms:
        z, cx, cy = _zoom_terms(zooms, max_zoom)
        out = nxt()
        parts.append(f"[{cur}]zoompan=z='{z}':x='clip(iw*({cx})-iw/zoom/2,0,iw-iw/zoom)'"
                     f":y='clip(ih*({cy})-ih/zoom/2,0,ih-ih/zoom)':d=1:s={w}x{h}:fps={fps},setsar=1[{out}]")
        cur = out
    if mags:
        sources = [nxt() for _ in mags]
        parts.append(f"[{pre}]split={len(mags)}" + "".join(f"[{s_}]" for s_ in sources) if len(mags) > 1
                     else f"[{pre}]null[{sources[0]}]")
        for item, source in zip(mags, sources, strict=True):
            params = item.get("params") or {}
            x, y, bw, bh = _box_px(item["region"], w, h)
            scale = float(params.get("scale", 1.8))
            mw, mh = _even(bw * scale), _even(bh * scale)
            fit = min(1.0, (0.45 * w) / mw, (0.45 * h) / mh)
            mw, mh = _even(mw * fit), _even(mh * fit)
            bpx = max(1, int(round(border_px * h / 1080)))
            ox, oy = _magnify_place(item["region"], mw + 2 * bpx, mh + 2 * bpx, w, h, str(params.get("position", "auto")),
                                    margin)
            fade = max(0.0, float(params.get("fade_ms", 250)) / 1000)
            a, b = float(item["a"]), float(item["b"])
            fades = ""
            if fade > 0 and b - a > 2 * fade:
                fades = f",fade=t=in:st={a:.3f}:d={fade:.3f}:alpha=1,fade=t=out:st={b - fade:.3f}:d={fade:.3f}:alpha=1"
            mag, out = nxt(), nxt()
            parts.append(f"[{source}]crop={bw}:{bh}:{x}:{y},scale={mw}:{mh},pad={mw + 2 * bpx}:{mh + 2 * bpx}:{bpx}:{bpx}"
                         f":color={accent},format=yuva420p{fades}[{mag}]")
            parts.append(f"[{cur}][{mag}]overlay={ox}:{oy}:enable='{_between(a, b)}'[{out}]")
            cur = out
    return parts, cur


def vertical_crop(out_frame: tuple[int, int]) -> str:
    """A centred crop of the finished picture to ``out_frame``'s aspect, then
    a scale to it (VID1-06: the 9:16 version). Overlays are drawn before the
    crop, so one placed near a side edge can fall outside a narrow frame."""
    w, h = int(out_frame[0]), int(out_frame[1])
    return (f"crop=w='min(iw,ih*{w}/{h})':h='min(ih,iw*{h}/{w})':x='(iw-ow)/2':y='(ih-oh)/2',"
            f"scale={w}:{h},setsar=1")


def overlay_placement(transform: dict[str, float] | None, width: int, height: int) -> tuple[int, int, int, int]:
    """Where an overlay clip goes (VID1-15 spec 5): its size and top-left
    corner. The clip is the composition drawn on the whole canvas; ``scale``
    resizes it around the canvas centre and ``x``/``y`` move it by fractions
    of the canvas. No transform: the whole canvas at 0, 0."""
    if not transform:
        return width, height, 0, 0
    s = float(transform.get("scale", 1.0))
    tw, th = _even(width * s), _even(height * s)
    x = int(round((width - tw) / 2 + float(transform.get("x", 0.0)) * width))
    y = int(round((height - th) / 2 + float(transform.get("y", 0.0)) * height))
    return tw, th, x, y


def build_filter(*, layout: str, ranges: list[FrameRange], fps: int, crossfade_ms: int,
                 sync_offset_ms: int = 0, screen_size: tuple[int, int] | None = None,
                 camera_box: dict[str, float] | None = None, corner_radius_ratio: float = 0.12,
                 video: bool = True, loudnorm: str | None = None, voice_filter: str | None = None,
                 overlays: list[tuple[Any, ...]] | None = None, out_size: tuple[int, int] | None = None,
                 effects: list[dict[str, Any]] | None = None, camera_full: list[tuple[float, float]] | None = None,
                 effect_style: dict[str, Any] | None = None, out_frame: tuple[int, int] | None = None,
                 bed: dict[str, Any] | None = None) -> str:
    """The ``-filter_complex`` graph. Outputs ``[vout]`` (when ``video``) and
    ``[aout]``. Input 0 is the screen (two files) or the recording (one file);
    input 1 is the camera (two files).

    ``overlays`` (VID1-03) lists ``(input index, output start ms)`` for each
    transparent overlay clip: each is shifted to its start and laid over the
    joined picture, scaled to ``out_size``, in list order (later on top). A
    third item, the overlay's transform (VID1-15), moves and resizes it
    (:func:`overlay_placement`).

    ``effects`` (VID1-16) are footage effects on the screen picture, each with
    its window ``a``/``b`` in source seconds; ``camera_full`` lists source
    windows shown as the camera full frame. In a one-file recording the
    presenter's box is cut from the untouched picture and laid back on top
    after the effects, so no effect changes the presenter."""
    if not ranges:
        raise ValueError("nothing is kept")
    n = len(ranges)
    parts: list[str] = []
    speech = 1 if layout == "two_files" else 0

    effects = list(effects or [])
    camera_full = list(camera_full or [])
    style = effect_style or {}
    if video:
        parts.append(f"[0:v]fps={fps},scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1[s0]")
        if layout == "two_files":
            off = int(sync_offset_ms)
            if off > 0:
                parts.append(f"[s0]tpad=start_duration={off / 1000:.3f}:start_mode=add:color=black[scr]")
            elif off < 0:
                parts.append(f"[s0]trim=start={-off / 1000:.3f},setpts=PTS-STARTPTS[scr]")
            else:
                parts.append("[s0]null[scr]")
            w, h = screen_size or (1920, 1080)
            w, h = int(w) - int(w) % 2, int(h) - int(h) % 2
            box = camera_box or {"x": 0.74, "y": 0.70, "w": 0.24, "h": 0.26}
            cw, ch = _even(float(box["w"]) * w), _even(float(box["h"]) * h)
            x, y = int(float(box["x"]) * w), int(float(box["y"]) * h)
            radius = max(2, int(min(cw, ch) * float(corner_radius_ratio)))
            screen = "scr"
            if effects:
                fx, screen = effect_parts("scr", effects, (w, h), fps, **_fx_style(style))
                parts.extend(fx)
            cam_in = "1:v"
            if camera_full:
                parts.append("[1:v]split[camb][camf]")
                cam_in = "camb"
            parts.append(
                f"[{cam_in}]fps={fps},scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch},setsar=1,"
                f"format=yuva420p,geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)':a='{_rounded_alpha(radius)}'[cam]"
            )
            parts.append(f"[{screen}][cam]overlay={x}:{y}:eof_action=pass,format=yuv420p[base0]")
            if camera_full:
                parts.append(f"[camf]fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[camfull]")
                on = "+".join(_between(a, b) for a, b in camera_full)
                parts.append(f"[base0][camfull]overlay=0:0:eof_action=pass:enable='{on}',format=yuv420p[base]")
            else:
                parts.append("[base0]null[base]")
        else:
            w, h = screen_size or (1920, 1080)
            w, h = int(w) - int(w) % 2, int(h) - int(h) % 2
            box = camera_box or {"x": 0.74, "y": 0.70, "w": 0.24, "h": 0.26}
            bx, by, bw, bh = _box_px(box, w, h)
            if effects or camera_full:
                parts.append("[s0]split=3[pic][pbox][pfull]" if camera_full else "[s0]split[pic][pbox]")
                current = "pic"
                if effects:
                    fx, current = effect_parts("pic", effects, (w, h), fps, **_fx_style(style))
                    parts.extend(fx)
                parts.append(f"[pbox]crop={bw}:{bh}:{bx}:{by}[pcam]")
                parts.append(f"[{current}][pcam]overlay={bx}:{by}[pk]")
                if camera_full:
                    parts.append(f"[pfull]crop={bw}:{bh}:{bx}:{by},scale={w}:{h}:force_original_aspect_ratio=increase,"
                                 f"crop={w}:{h},setsar=1[pcf]")
                    on = "+".join(_between(a, b) for a, b in camera_full)
                    parts.append(f"[pk][pcf]overlay=0:0:enable='{on}',format=yuv420p[base]")
                else:
                    parts.append("[pk]format=yuv420p[base]")
            else:
                parts.append("[s0]format=yuv420p[base]")
        parts.append(f"[base]split={n}" + "".join(f"[b{i}]" for i in range(n)))

    # VID1-18: the voice cleanup chain (checked in ``video.voice``) runs on the
    # speech track before everything else, so loudness measures cleaned sound.
    cleanup = f"{voice_filter}," if voice_filter else ""
    parts.append(f"[{speech}:a]{cleanup}aresample={AUDIO_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo[ab]")
    parts.append(f"[ab]asplit={n}" + "".join(f"[c{i}]" for i in range(n)))

    fade = max(0, int(crossfade_ms)) / 1000
    joins: list[str] = []
    for i, r in enumerate(ranges):
        if video:
            parts.append(f"[b{i}]trim=start_frame={r.first}:end_frame={r.end},setpts=PTS-STARTPTS[v{i}]")
        length = r.frames / fps
        fades = ""
        if fade and length > 2 * fade:
            if i > 0:
                fades += f",afade=t=in:d={fade:.3f}"
            if i < n - 1:
                fades += f",afade=t=out:st={length - fade:.3f}:d={fade:.3f}"
        parts.append(f"[c{i}]atrim=start_sample={_samples(r.first, fps)}:end_sample={_samples(r.end, fps)},"
                     f"asetpts=PTS-STARTPTS{fades}[a{i}]")
        joins.append((f"[v{i}]" if video else "") + f"[a{i}]")
    if video:
        parts.append("".join(joins) + f"concat=n={n}:v=1:a=1[vc][ac]")
        current = "vc"
        if overlays:
            ow, oh = out_size or screen_size or (1920, 1080)
            ow, oh = int(ow) - int(ow) % 2, int(oh) - int(oh) % 2
            for k, spec in enumerate(overlays):
                index, start_ms = spec[0], spec[1]
                tw, th, tx, ty = overlay_placement(spec[2] if len(spec) > 2 else None, ow, oh)
                parts.append(f"[{int(index)}:v]format=rgba,scale={tw}:{th},"
                             f"setpts=PTS-STARTPTS+{int(start_ms) / 1000:.3f}/TB[ov{k}]")
                parts.append(f"[{current}][ov{k}]overlay={tx}:{ty}:eof_action=pass:format=auto[vo{k}]")
                current = f"vo{k}"
            if out_frame:
                parts.append(f"[{current}]{vertical_crop(out_frame)}[vfr]")
                current = "vfr"
            parts.append(f"[{current}]format=yuv420p[vout]")
        elif out_frame:
            parts.append(f"[vc]{vertical_crop(out_frame)},format=yuv420p[vout]")
        else:
            parts.append("[vc]null[vout]")
    else:
        parts.append("".join(joins) + f"concat=n={n}:v=0:a=1[ac]")
    # The loudness filter in its linear mode works in 100 ms blocks and can
    # leave the sound's timestamps running up to a block past the picture
    # (measured: 3.233 s of picture, 3.300 s of sound, after a join of ranges
    # whose length is not a whole number of blocks). Restamp the samples in
    # order and trim them to the exact length of the kept frames.
    total = sum(_samples(r.end, fps) - _samples(r.first, fps) for r in ranges)
    mixed = _sound_bed(parts, bed, total) if bed else "ac"
    parts.append(f"[{mixed}]{loudnorm or 'anull'},asetpts=N/SR/TB,atrim=end_sample={total}[aout]")
    return ";".join(parts)


def _sound_bed(parts: list[str], bed: dict[str, Any], total: int) -> str:
    """VID1-11: music under the voice, ducked by it, and the sound effects,
    mixed before loudness. ``bed`` = ``{"music": (input, gain_db) | None,
    "duck": {threshold, ratio, attack_ms, release_ms}, "sfx": [(input,
    start_ms, gain_db)]}``. Returns the label of the mixed sound."""
    music, sfx = bed.get("music"), list(bed.get("sfx") or [])
    if not music and not sfx:
        return "ac"
    fmt = f"aresample={AUDIO_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo"
    inputs = ["[voice]"]
    if music:
        duck = bed.get("duck") or {}
        parts.append("[ac]asplit=2[voice][key]")
        parts.append(f"[{int(music[0])}:a]{fmt},volume={float(music[1]):.1f}dB,atrim=end_sample={total},"
                     f"asetpts=N/SR/TB[mus]")
        parts.append(f"[mus][key]sidechaincompress=threshold={float(duck.get('threshold', 0.03))}:"
                     f"ratio={float(duck.get('ratio', 8))}:attack={float(duck.get('attack_ms', 20))}:"
                     f"release={float(duck.get('release_ms', 400))}[duck]")
        inputs.append("[duck]")
    else:
        parts.append("[ac]anull[voice]")
    for k, (index, start_ms, gain) in enumerate(sfx):
        ms = max(0, int(start_ms))
        parts.append(f"[{int(index)}:a]{fmt},volume={float(gain):.1f}dB,adelay={ms}|{ms}[sx{k}]")
        inputs.append(f"[sx{k}]")
    parts.append("".join(inputs) + f"amix=inputs={len(inputs)}:duration=first:normalize=0[mixed]")
    return "mixed"


def _fx_style(style: dict[str, Any]) -> dict[str, Any]:
    return {"accent": str(style.get("accent") or "white"), "border_px": int(style.get("border_px") or 4),
            "margin": float(style.get("margin") or 0.04), "max_zoom": float(style.get("max_zoom") or 4.0)}


def loudnorm_measure(cfg: dict[str, Any]) -> str:
    return (f"loudnorm=I={float(cfg.get('loudness_lufs', -14))}:TP={float(cfg.get('true_peak_db', -1))}"
            f":LRA={float(cfg.get('loudness_range', 11))}:print_format=json")


def loudnorm_apply(cfg: dict[str, Any], measured: dict[str, Any]) -> str:
    base = (f"loudnorm=I={float(cfg.get('loudness_lufs', -14))}:TP={float(cfg.get('true_peak_db', -1))}"
            f":LRA={float(cfg.get('loudness_range', 11))}")
    keys = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    if all(_finite(measured.get(k)) for k in keys):
        base += (f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
                 f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
                 f":offset={measured['target_offset']}:linear=true")
    return base + f",aresample={AUDIO_RATE}"


def _finite(v: Any) -> bool:
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


_JSON_BLOCK = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.S)  # arch:deterministic — loudnorm's own JSON report


def parse_loudnorm(stderr: str) -> dict[str, Any]:
    """The JSON report ``loudnorm`` prints with ``print_format=json``."""
    found = _JSON_BLOCK.findall(stderr or "")
    if not found:
        return {}
    try:
        return json.loads(found[-1])
    except ValueError:
        return {}


def encoder_args(enc: str, cfg: dict[str, Any]) -> list[str]:
    if enc == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", str(cfg.get("nvenc_preset") or "p5"), "-cq", str(cfg.get("crf") or 20)]
    return ["-c:v", "libx264", "-preset", str(cfg.get("preset") or "medium"), "-crf", str(cfg.get("crf") or 20)]
