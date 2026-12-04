"""Compositions: one self-contained HTML document per overlay (VID1-03 spec 3).

:func:`build` wraps a template fragment in the composition contract
(HyperFrames' attribute names), fills its slots with HTML-escaped values,
adds the brand kit's CSS variables, the window's timing variables and the
engine's seek script. :func:`lint` checks a fragment before anything renders
it; its vocabularies and messages are YAML (``video-templates/config/lint.yaml``).

Seeking needs no library: the script pauses every CSS and Web Animations
animation and sets its time through ``document.getAnimations()``, then calls
the template's optional ``window.__agnt.tick(seconds)``. The renderer calls
``window.__agnt.seek`` through CDP; the preview posts ``{type: "agnt-seek", t}``.
``Math.random`` is seeded and ``Date.now`` frozen before any template code.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from typing import Any

from agntspace.video.brand_kit import css_variables, font_families
from agntspace.video.templates import TemplateSpec

__all__ = ["CSP", "build", "composition_hash", "fill", "lint", "lint_config", "overlay_seed"]

# The same policy the renderer sends as a response header (spec 3.4).
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; "
       "font-src data:; connect-src 'none'; frame-src 'none'; media-src 'none'; object-src 'none'; "
       "base-uri 'none'; form-action 'none'")

# arch:deterministic — the template slot syntax.
_SLOT = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")

_SEEK_SCRIPT = """(function () {
  var s = %(seed)d >>> 0;
  Math.random = function () { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  Date.now = function () { return 0; };
  window.__agnt = {
    tick: null,
    seek: function (t) {
      var list = document.getAnimations();
      for (var i = 0; i < list.length; i++) { list[i].pause(); list[i].currentTime = t * 1000; }
      if (typeof window.__agnt.tick === 'function') { window.__agnt.tick(t); }
      return list.length;
    }
  };
  window.addEventListener('message', function (e) {
    var d = e.data;
    if (d && d.type === 'agnt-seek' && typeof d.t === 'number' && isFinite(d.t)) { window.__agnt.seek(d.t); }
  });
  document.addEventListener('DOMContentLoaded', function () { window.__agnt.seek(0); });
})();"""


def _number(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def fill(spec: TemplateSpec, params: dict[str, Any],
         assets: dict[str, str] | None = None) -> tuple[str, dict[str, str]]:
    """The fragment with its slots filled, and the extra CSS variables a
    region parameter contributes. ``assets`` maps an asset id to its data URI
    (VID1-17); an asset param with no entry fills empty."""
    extra: dict[str, str] = {}
    assets = assets or {}

    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        rule = spec.params.get(name) or {}
        v = params.get(name)
        if v is None:
            return ""
        kind = rule.get("type")
        if kind == "list":
            return "".join(f'<span class="item" style="--i:{i}">{html.escape(str(item), quote=True)}</span>'
                           for i, item in enumerate(v))
        if kind == "region":
            for k in ("x", "y", "w", "h"):
                extra[f"--r{k}"] = f"{float(v[k]):.4f}"
            return ""
        if kind == "number":
            return html.escape(_number(v), quote=True)
        if kind == "asset":
            return html.escape(assets.get(str(v), ""), quote=True)
        return html.escape(str(v), quote=True)

    filled = _SLOT.sub(value, spec.html)
    # A region is read through CSS variables, so it must reach them whether
    # or not the fragment also names it as a slot.
    for name, rule in spec.params.items():
        v = params.get(name)
        if rule.get("type") == "region" and isinstance(v, dict):
            for k in ("x", "y", "w", "h"):
                extra[f"--r{k}"] = f"{float(v[k]):.4f}"
    return filled, extra


def build(spec: TemplateSpec, params: dict[str, Any], kit: dict[str, Any], *, duration_ms: int, fps: int,
          lang: str = "en", seed: int = 1, assets: dict[str, str] | None = None) -> str:
    """The composition document for one overlay window of ``duration_ms``."""
    canvas = kit.get("canvas") or {}
    width, height = int(canvas.get("width") or 1920), int(canvas.get("height") or 1080)
    fragment, extra = fill(spec, params, assets)
    dur_s = max(0.001, duration_ms / 1000)
    exit_s = max(0.0, dur_s - (kit["motion"]["exit_ms"] / 1000))
    variables = {**css_variables(kit), **extra, "--dur": f"{dur_s:.3f}s", "--exit-at": f"{exit_s:.3f}s"}
    root_vars = "".join(f"{k}:{v};" for k, v in variables.items())
    script = _SEEK_SCRIPT % {"seed": int(seed) & 0xFFFFFFFF}
    return (
        "<!doctype html>\n"
        f'<html lang="{html.escape(lang or "en", quote=True)}"><head><meta charset="utf-8">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
        f"<style>html,body{{margin:0;padding:0;background:transparent;overflow:hidden}}"
        f":root{{{root_vars}}}"
        f"#agnt-root{{position:relative;width:{width}px;height:{height}px;overflow:hidden;"
        f"font-family:var(--font-body);color:var(--text)}}</style>\n"
        f"<script>{script}</script></head>\n"
        f'<body><div id="agnt-root" data-composition-id="{html.escape(spec.id, quote=True)}" '
        f'data-width="{width}" data-height="{height}" data-fps="{int(fps)}" data-duration="{dur_s:.3f}">'
        f'<div class="clip" data-start="0" data-duration="{dur_s:.3f}" data-track-index="{spec.track}">'
        f"{fragment}</div></div></body></html>\n"
    )


def overlay_seed(overlay_id: str) -> int:
    """The seed for one overlay's random numbers: the same in the preview and
    the render, so a composition that uses randomness looks the same in both."""
    return int(hashlib.sha1(str(overlay_id).encode()).hexdigest()[:8], 16)  # noqa: S324 — a seed, not security


def composition_hash(document: str, *, width: int, height: int, fps: int) -> str:
    """The cache key of a rendered overlay clip."""
    h = hashlib.sha256()
    h.update(json.dumps([width, height, fps]).encode())
    h.update(document.encode("utf-8"))
    return h.hexdigest()[:24]


def lint_config(skills: Any = None) -> dict[str, Any]:
    from agntspace.video.edit_config import _load

    return _load(skills, "video-templates", "lint.yaml")


# arch:deterministic — HTML structure readers for the lint (where code and URLs can live), not content rules.
_SCRIPT_OR_STYLE = re.compile(r"<(script|style)\b[^>]*>(.*?)</\1\s*>", re.S | re.I)
_TAG = re.compile(r"<\s*([A-Za-z][A-Za-z0-9-]*)\b([^>]*)>", re.S)
_ATTR = re.compile(r"""([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""", re.S)
_URL_FN = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.S | re.I)
_FONT_DECL = re.compile(r"font-family\s*:\s*([^;}]+)", re.I)
_NET = re.compile(r"(https?:|wss?:|ftp:|file:|//[A-Za-z0-9])", re.I)


def _msg(cfg: dict[str, Any], key: str, detail: str) -> dict[str, str]:
    template = (cfg.get("messages") or {}).get(key) or "{detail}"
    return {"rule": key, "detail": template.replace("{detail}", detail)}


def lint(fragment: str, kit: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, str]]:
    """Every rule the filled fragment breaks (empty list = clean).

    Code (``<script>``, ``<style>``, ``on*`` handlers, ``style`` attributes)
    is checked for network and wall-clock tokens; text nodes are not, so a
    caption that says "location" is not a violation."""
    problems: list[dict[str, str]] = []
    if not fragment or not fragment.strip():
        return [_msg(cfg, "empty", "")]
    max_bytes = int(cfg.get("max_bytes") or 200_000)
    if len(fragment.encode("utf-8")) > max_bytes:
        problems.append(_msg(cfg, "size", str(max_bytes)))
    forbidden_tags = {str(t).lower() for t in cfg.get("forbidden_tags") or []}
    tokens = [str(t) for t in cfg.get("forbidden_tokens") or []]

    code_parts: list[str] = [body for _kind, body in _SCRIPT_OR_STYLE.findall(fragment)]
    for tag, attrs in _TAG.findall(fragment):
        if tag.lower() in forbidden_tags:
            problems.append(_msg(cfg, "tag", tag.lower()))
        for name, raw in _ATTR.findall(attrs):
            value = raw.strip("'\"")
            lname = name.lower()
            if lname.startswith("on") or lname == "style":
                code_parts.append(value)
            if lname in ("src", "href", "xlink:href", "action", "formaction", "poster", "srcset", "data") \
                    and value and not value.startswith(("#", "data:")):
                problems.append(_msg(cfg, "network", f"{lname}={value[:60]}"))
    code = "\n".join(code_parts)
    for target in _URL_FN.findall(code):
        ref = target[1].strip()
        if ref and not ref.startswith(("data:", "#")):
            problems.append(_msg(cfg, "network", f"url({ref[:60]})"))
    match = _NET.search(code)
    if match:
        problems.append(_msg(cfg, "network", match.group(0)))
    for token in tokens:
        if token in code:
            problems.append(_msg(cfg, "token", token))
    allowed = font_families(kit) | {str(g).lower() for g in cfg.get("generic_fonts") or []}
    for decl in _FONT_DECL.findall(code):
        if "var(--font-" in decl:
            continue
        for name in decl.split(","):
            fam = name.strip().strip("'\"").strip().lower().replace("!important", "").strip()
            if fam and fam not in allowed:
                problems.append(_msg(cfg, "font", fam))
    seen: set[tuple[str, str]] = set()
    unique = []
    for p in problems:
        key = (p["rule"], p["detail"])
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique
