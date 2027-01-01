# <!-- @scry.entry
# id: code.dashboard-ui-gate~b57d4036
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:serving-gate"
#   - "serving-gate"
#   - "topic:weblab"
#   - "weblab"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The serving gate of the React dashboard migration (unit M3, design
#   sections 4.2 to 4.4): the one place the dash-react flag is read for
#   page requests. serve_ui("route-id") wraps a legacy page handler and
#   returns the SPA document when the user is signed in, gets T1, the
#   route id is in the bundle manifest's covered list and the bundle is
#   whole; otherwise, or on any exception, the legacy handler runs. Also
#   holds the manifest reader (mtime cache), the bundle health check
#   (directory missing, manifest unreadable, listed asset missing; logged
#   once per bundle state), the SPA document with its 8 s load notice
#   ("The new dashboard did not load." with Reload and Use the current
#   dashboard = ?wl=dash-react:C), the /ui/ asset route and the routes
#   for React-only (spa_only) pages, 404 under C.
#   Since TH4 (design 7.6) the SPA document carries the user's theme:
#   data-style, data-palette, data-mode and color-scheme on <html> and a
#   font preload for the style, resolved by resolve_theme() against the
#   manifest with fallback to the default (the saved setting untouched).
#   Since MO2 (design 7.10) it also writes data-motion="full" or "low"
#   from the saved motion.level (apply_motion); system or no choice
#   leaves the attribute off, so the device preference decides.
#   Since OT1 (design 7.11.6.1) it writes data-open-trail="C", "T1",
#   "T2" or "T3", the user's treatment of the weblab dash-open-trail
#   (apply_open_trail); the app reads it there and no endpoint does.
#   Since the collapsible track pane (question 1026, answer xg) it writes
#   data-collapsible-pane="T1" for T1 of the weblab collapsible-track-pane
#   (apply_collapsible_pane); C and signed-out documents are unchanged.
#   It writes data-call-transcript="T1" for T1 of the weblab
#   voice-transcript-live-activity (apply_call_transcript): the iPhone
#   call's Live Activity then gets transcript lines.
#   Since tracks-view U20 (design.tracks-unified-view~9c2567fa 11.2) it
#   writes data-tracks-view="C", "T1" or "T2", the user's treatment of
#   the weblab dash-tracks-view (apply_tracks_view); the app reads it
#   through shell/tracks-view.ts and no endpoint does.
#   Since TH5 (design 7.7) a saved palette may name one of the user's
#   custom palettes: data-palette is its base and its hex values go into
#   the style attribute as --color-<token> for the first paint.
#   The SPA document also carries a load report script (separate from
#   the notice script): it POSTs script errors, failed resource loads,
#   unhandled rejections, the notice becoming visible and a mount after
#   an early error to POST /ui/load-report (load_report), which logs
#   each event and appends it to agent/runtime/state/ui-load-reports.jsonl
#   with the user agent and build. Read that file to see what a phone saw.
#   The same route takes a voice_connect event from the voice engine:
#   one /voice call start with the length of each phase (token request,
#   client module, microphone, WebRTC, first speech) and the server's
#   own split of the connect request.
#   Also: data-tracks-view, apply_tracks_view, dash-tracks-view gate,
#   tracks-view U20, data-collapsible-pane, apply_collapsible_pane,
#   collapsible-track-pane gate, first paint motion, apply_motion,
#   data-motion, first paint
#   theme, apply_theme, resolve_theme, font preload, custom palette values,
#   ui_gate, serve_ui decorator, SPA document, index.html, load
#   notice, mount signal, reflect:mounted, __reflectMounted, bundle
#   health, broken bundle fallback, manifest reader, covered route ids,
#   asset route /ui/, spa_only routes, Cache-Control no-store, React
#   migration M3, load report, /ui/load-report, ui-load-reports.jsonl,
#   _REPORT_JS, report_js, client error log, browser errors from a phone.
# rationale: >
#   Gating every page in one decorator, reading the flag in one place
#   and falling back to the legacy page on any doubt keeps a broken or
#   missing bundle from ever costing a user the dashboard, and keeps the
#   API ungated so an override cannot be missed by a second gate.
# applies: >
#   porting a dashboard page to React, adding a legacy page route,
#   debugging why T1 still shows the legacy page, debugging the "new
#   dashboard did not load" notice, serving the React bundle, adding a
#   React-only page
# seeded_questions:
#   - "Why does a T1 user still get the legacy dashboard page?"
#   - "How does the dashboard decide between the legacy page and React?"
#   - "serve_ui decorator route id"
#   - "React dashboard load notice did not load"
#   - "Where is the /ui/ asset route?"
#   - "broken bundle falls back to legacy"
#   - "Where do I read the errors a React page saw on a phone?"
#   - "ui-load-reports.jsonl load report endpoint"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end -->
"""Serving gate for the React dashboard (migration design, section 4).

Usage in a page module::

    from agent.dashboard.ui_gate import serve_ui

    @app.get("/reports", response_class=HTMLResponse)
    @serve_ui("reports")
    def reports_tab(req: Request, ...): ...

``configure()`` (called once by app.py) supplies how to tell who is
signed in and which treatment they get. Until it is called every
decorated handler runs as before.
"""
from __future__ import annotations

import functools
import html
import inspect
import json
import logging
import mimetypes
import re
import threading
from datetime import datetime, timezone
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from fastapi import Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response

from agent.dashboard import custom_palettes as _custom_palettes
from agent.dashboard import icons as _icons  # icon links for the document head

log = logging.getLogger("reflect.ui_gate")

DIST = Path(__file__).resolve().parent / "ui_dist"
MANIFEST_NAME = "manifest.json"
# The URL prefix the bundle is built for (dashboard-ui/vite.config.ts and
# the manifest's "base"). Routes are registered at this prefix; a bundle
# whose manifest names another base is treated as broken.
BASE = "/ui/"
FLAG = "dash-react"
REACT = "T1"
LOAD_TIMEOUT_MS = 8000
# Where the SPA document's report script sends what it saw (load_report).
REPORT_PATH = BASE + "load-report"
REPORT_FILE = "agent/runtime/state/ui-load-reports.jsonl"
REPORT_MAX_EVENTS = 10          # per page load (client) and per POST (server)
REPORT_MAX_BODY = 32 * 1024     # bytes of one POST
REPORT_MAX_FILE = 1024 * 1024   # bytes; then the file is renamed to <name>.1
ROUTE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
ROUTE_ID_ATTR = "__reflect_route_id__"
SPA_ONLY_ATTR = "__reflect_spa_only_id__"
ASSET_ATTR = "__reflect_ui_asset__"
_IMMUTABLE = "private, max-age=31536000, immutable"


# ── manifest reader and bundle health (4.3, 4.4) ─────────────────────────

@dataclass(frozen=True)
class Bundle:
    ok: bool
    reason: str = ""                      # "" when ok
    manifest: dict = field(default_factory=dict)
    index_html: str = ""

    @property
    def covered(self) -> frozenset[str]:
        return frozenset(self.manifest.get("covered") or ()) if self.ok else frozenset()

    def spa_only_ids(self) -> frozenset[str]:
        if not self.ok:
            return frozenset()
        return frozenset(e.get("id") for e in self.manifest.get("spa_only") or ()
                         if isinstance(e, dict))


def _str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _safe_rel(rel: str) -> bool:
    return bool(rel) and not rel.startswith(("/", "\\")) and ".." not in rel.split("/")


class ManifestReader:
    """Reads ui_dist/manifest.json, rereading only when it changes.

    The parse is cached by the manifest's (mtime, size, inode); the
    asset files are checked on every call, since a stat per asset is
    cheap and a deleted file must not be served as whole.
    """

    def __init__(self, dist_fn: Callable[[], Path]):
        self._dist_fn = dist_fn
        self._lock = threading.Lock()
        self._key: tuple | None = None
        self._parsed: tuple[str, dict, str] = ("", {}, "")  # reason, manifest, index
        self._logged: tuple | None = None

    def _parse(self, dist: Path) -> tuple[str, dict, str]:
        try:
            m = json.loads((dist / MANIFEST_NAME).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return f"manifest unreadable ({type(exc).__name__})", {}, ""
        if not isinstance(m, dict):
            return "manifest unreadable (not an object)", {}, ""
        for key in ("covered", "excluded", "assets"):
            if not _str_list(m.get(key)):
                return f"manifest malformed ({key!r} is not a list of strings)", {}, ""
        if not isinstance(m.get("spa_only", []), list):
            return "manifest malformed ('spa_only' is not a list)", {}, ""
        base = m.get("base", BASE)
        if base != BASE:
            return f"manifest base {base!r} is not {BASE!r}", {}, ""
        if "index.html" not in m["assets"]:
            return "manifest does not list index.html", {}, ""
        bad = [a for a in m["assets"] if not _safe_rel(a)]
        if bad:
            return f"manifest lists an unsafe asset path {bad[0]!r}", {}, ""
        try:
            index = (dist / "index.html").read_text(encoding="utf-8")
        except OSError:
            return "index.html unreadable", {}, ""
        return "", m, index

    def read(self) -> Bundle:
        dist = Path(self._dist_fn())
        with self._lock:
            if not dist.is_dir():
                bundle = Bundle(False, "bundle directory missing")
                self._log(("missing", str(dist)), bundle, dist)
                return bundle
            try:
                st = (dist / MANIFEST_NAME).stat()
                key = (str(dist), st.st_ino, st.st_mtime_ns, st.st_size)
            except OSError:
                key = (str(dist), None)
            if key != self._key:
                self._parsed = self._parse(dist)
                self._key = key
            reason, manifest, index = self._parsed
            if not reason:
                missing = [a for a in manifest["assets"] if not (dist / a).is_file()]
                if missing:
                    reason = f"listed asset missing: {missing[0]}"
            bundle = (Bundle(True, "", manifest, index) if not reason
                      else Bundle(False, reason))
            self._log((key, reason), bundle, dist)
            return bundle

    def _log(self, state: tuple, bundle: Bundle, dist: Path) -> None:
        if state == self._logged:
            return
        self._logged = state
        if bundle.ok:
            log.info("ui bundle %s ok at %s", bundle.manifest.get("build"), dist)
        else:
            log.warning("ui bundle not served (%s) at %s; T1 users get the "
                        "legacy pages", bundle.reason, dist)


# ── the SPA document (4.2, 4.4) ──────────────────────────────────────────

_NOTICE_CSS = """
#reflect-load-notice{position:fixed;inset:0;z-index:2147483647;display:flex;
align-items:center;justify-content:center;padding:24px;background:#fff;
color:#1a1a1a;font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
#reflect-load-notice[hidden]{display:none}
#reflect-load-notice .rln-box{max-width:28em}
#reflect-load-notice p{margin:0 0 16px;font-size:18px}
#reflect-load-notice a{display:inline-block;margin:0 16px 8px 0;color:#0b57d0;
font-size:16px;padding:8px 0}
"""

# Shows the notice when the app has not said it mounted within the
# timeout, or when the app's own code fails before it mounts. The app
# says it mounted by setting window.__reflectMounted = true and sending
# the reflect:mounted event (dashboard-ui/src/main.tsx). Not part of the
# bundle, so it works when the bundle does not.
#
# What counts as the app's own code failing, before mount:
#   - a script error on window whose file is on this origin (a muted
#     "Script error." from another origin's script does not count);
#   - a script, modulepreload link or stylesheet link under BASE on this
#     origin that fails to load (the capture phase sees these);
#   - an unhandled rejection whose message or stack names a file under
#     BASE on this origin, unless it is an abort.
# Nothing else counts. A resource from another origin that fails or is
# blocked (Cloudflare injects its Web Analytics beacon script into every
# HTML page for browser user agents, and iPhone Safari blocks it), a
# font or an image never shows the notice; the timeout still does if the
# app in fact never mounts. On mount the notice is hidden if it was
# shown, and nothing shows it afterwards.
_NOTICE_JS = """
(function(){
  var shown=false,done=false,base=location.origin+"%(base)s";
  function mounted(){return done||window.__reflectMounted===true;}
  function box(){return document.getElementById("reflect-load-notice");}
  function show(){
    if(shown||mounted())return;
    var n=box();
    if(!n){document.addEventListener("DOMContentLoaded",show);return;}
    shown=true;
    var r=n.querySelector("[data-reload]");
    if(r)r.addEventListener("click",function(e){e.preventDefault();location.reload();});
    var c=n.querySelector("[data-use-current]");
    if(c&&location.hash)c.setAttribute("href",c.getAttribute("href")+location.hash);
    n.hidden=false;
  }
  function hide(){
    done=true;
    var n=box();
    if(n)n.hidden=true;
  }
  function abs(u){
    try{return new URL(u,location.href).href;}catch(e){return "";}
  }
  function onError(e){
    if(mounted()){hide();return;}
    var t=e.target;
    if(t&&t!==window&&t.tagName){
      var tag=t.tagName,rel=" "+String(t.rel||"").toLowerCase()+" ";
      var code=tag==="SCRIPT"||(tag==="LINK"&&
        (rel.indexOf(" modulepreload ")>=0||rel.indexOf(" stylesheet ")>=0));
      if(code&&abs(t.src||t.href||"").indexOf(base)===0)show();
      return;
    }
    if(e.filename){
      if(abs(e.filename).indexOf(location.origin+"/")===0)show();
    }else if(e.message&&!/^Script error\\.?$/.test(e.message))show();
  }
  function onReject(e){
    if(mounted()){hide();return;}
    var r=e.reason,s="";
    if(!r||r.name==="AbortError")return;
    try{s=String(r.message||r)+" "+String(r.stack||"");}catch(x){}
    if(s.indexOf(base)>=0)show();
  }
  window.addEventListener("error",onError,true);
  window.addEventListener("unhandledrejection",onReject);
  window.addEventListener("reflect:mounted",hide);
  setTimeout(show,%(timeout)d);
})();
"""


def notice_js() -> str:
    """The load notice script with the timeout and the bundle base set."""
    return (_NOTICE_JS % {"timeout": LOAD_TIMEOUT_MS, "base": BASE}).strip()


# The load report script: a second head script, separate from the notice
# script above. It never shows or hides the notice. It POSTs to
# REPORT_PATH what this page load saw, so a failure on a device nobody
# can attach a debugger to (a phone) is named in the server log:
# - "error": a script error (message, file, line, stack),
# - "resource": an element whose load failed (tag, URL),
# - "rejection": an unhandled promise rejection,
# - "notice": the load notice became visible,
# - "mount": the app mounted after one of the above happened first.
# At most REPORT_MAX_EVENTS events per page load. A failed resource from
# another origin (a blocked analytics script fails on every page load
# and harms nothing) is reported once a day per browser, remembered in
# localStorage; a failed resource from this origin is reported every
# time. An element whose source is a data: URL is not reported: nothing
# was fetched (the voice wake-lock video is one, and a browser without
# its codec fails it on every call). Its own send can not raise an error
# or a rejection (sendBeacon,
# else XMLHttpRequest, both in try/catch).
_REPORT_JS = """
(function(){
  var T0=Date.now(),MAX=__MAX__,EP="__EP__",sent=0,pre=0,q=[],ft=null,seen=false;
  function mounted(){return window.__reflectMounted===true;}
  function str(v,n){try{v=v==null?"":String(v);}catch(_){v="";}return v.slice(0,n);}
  function framed(){try{return window.top!==window.self;}catch(_){return true;}}
  function flush(){
    if(ft){clearTimeout(ft);ft=null;}
    if(!q.length)return;
    var body;
    try{body=JSON.stringify({path:location.pathname,framed:framed(),
      cap:!!window.Capacitor,events:q});}catch(_){q=[];return;}
    q=[];
    try{if(navigator.sendBeacon&&navigator.sendBeacon(EP,body))return;}catch(_){}
    try{var x=new XMLHttpRequest();x.open("POST",EP,true);
      x.setRequestHeader("Content-Type","text/plain;charset=UTF-8");x.send(body);}catch(_){}
  }
  function own(u){return u.indexOf(location.origin+"/")===0;}
  function firstToday(u){
    try{var k="reflect-load-report:"+u.slice(0,200),d=new Date().toISOString().slice(0,10);
      if(localStorage.getItem(k)===d)return false;
      localStorage.setItem(k,d);}catch(_){}
    return true;
  }
  function report(ev){
    if(sent>=MAX)return;
    sent++;ev.t=Date.now()-T0;ev.mounted=mounted();
    if(!ev.mounted)pre++;
    q.push(ev);
    if(!ft)ft=setTimeout(flush,150);
  }
  window.addEventListener("error",function(e){
    try{
      var t=e&&e.target;
      if(t&&t!==window&&t.nodeType===1){
        var u=str(t.src||t.href||t.currentSrc,500);
        if(u.indexOf("data:")===0)return;
        if(!own(u)&&!firstToday(u))return;
        report({kind:"resource",tag:str(t.tagName,20).toLowerCase(),url:u,rel:str(t.rel,40)});
        return;
      }
      var er=e&&e.error;
      report({kind:"error",message:str(e&&e.message,500),source:str(e&&e.filename,500),
        line:(e&&e.lineno)||0,col:(e&&e.colno)||0,name:str(er&&er.name,80),
        stack:str(er&&er.stack,1500)});
    }catch(_){}
  },true);
  window.addEventListener("unhandledrejection",function(e){
    try{
      var r=e&&e.reason;
      report({kind:"rejection",name:str(r&&r.name,80),
        message:str((r&&r.message!=null)?r.message:r,500),stack:str(r&&r.stack,1500)});
    }catch(_){}
  });
  window.addEventListener("reflect:mounted",function(){if(pre)report({kind:"mount"});});
  function watch(){
    var n=document.getElementById("reflect-load-notice");
    if(!n)return;
    function check(){if(!n.hidden&&!seen){seen=true;report({kind:"notice"});}}
    check();
    try{new MutationObserver(check).observe(n,{attributes:true,attributeFilter:["hidden"]});}catch(_){}
  }
  if(document.getElementById("reflect-load-notice"))watch();
  else document.addEventListener("DOMContentLoaded",watch);
  window.addEventListener("pagehide",flush);
})();
"""


def report_js() -> str:
    """The load report script with its endpoint and cap filled in."""
    return (_REPORT_JS.strip()
            .replace("__MAX__", str(int(REPORT_MAX_EVENTS)))
            .replace("__EP__", REPORT_PATH))


def use_current_href(path: str, query: str) -> str:
    """The current path with ?wl=dash-react:C added (no JavaScript needed)."""
    q = (query + "&") if query else ""
    return f"{path}?{q}wl={FLAG}:C"


def spa_document(index_html: str, path: str, query: str) -> str:
    """index.html from the bundle with the load notice added."""
    current = html.escape(use_current_href(path, query), quote=True)
    reload_href = html.escape(path + (("?" + query) if query else ""), quote=True)
    head = (f"<style>{_NOTICE_CSS.strip()}</style>\n"
            f"<script>{notice_js()}</script>\n")
    head += f"<script>{report_js()}</script>\n"
    links = (f'<a href="{reload_href}" data-reload>Reload</a>'
             f'<a href="{current}" data-use-current>Use the current dashboard</a>')
    body = (f'<div id="reflect-load-notice" role="alert" hidden><div class="rln-box">'
            f"<p>The new dashboard did not load.</p>{links}</div></div>\n"
            f'<noscript><div style="padding:24px;font:16px/1.5 system-ui,sans-serif">'
            f"<p>The new dashboard needs JavaScript.</p>"
            f'<a href="{current}">Use the current dashboard</a></div></noscript>\n')
    # The icon links come first: the bundle's index.html has none.
    head = _icons.HEAD_LINKS + "\n" + head
    doc = index_html
    i = doc.lower().find("</head>")
    doc = doc[:i] + head + doc[i:] if i >= 0 else head + doc
    m = re.search(r"<body[^>]*>", doc, re.IGNORECASE)
    doc = doc[:m.end()] + "\n" + body + doc[m.end():] if m else doc + body
    return doc


# ── theme at first paint (7.6, unit TH4) ─────────────────────────────────

THEME_KEYS = ("theme.style", "theme.palette")


@dataclass(frozen=True)
class ThemeChoice:
    style: str
    palette: str
    mode: str                  # "light" or "dark", the palette's
    fonts: tuple[str, ...]     # the style's font files, bundle-relative
    # A custom palette's sparse values (7.7, unit TH5), (token, hex) pairs;
    # palette is then the custom palette's base preset.
    custom: tuple[tuple[str, str], ...] = ()


def bundle_themes(bundle: Bundle) -> dict | None:
    """The manifest's `themes` key, or None when the bundle has none."""
    t = bundle.manifest.get("themes") if bundle.ok else None
    if not isinstance(t, dict) or not isinstance(t.get("default"), dict):
        return None
    if not isinstance(t.get("styles"), list) or not isinstance(t.get("palettes"), list):
        return None
    return t


def theme_ids(themes: dict, kind: str) -> list[str]:
    """Style or palette ids in the manifest, in its order."""
    key = "styles" if kind == "style" else "palettes"
    return [e["id"] for e in themes.get(key, ()) if isinstance(e, dict)
            and isinstance(e.get("id"), str)]


def resolve_theme(themes: dict, saved: dict) -> ThemeChoice:
    """The saved ids, each falling back to the default when the bundle lacks it.

    The saved setting itself is never changed here (7.6): a palette
    dropped from one build comes back if a later build has it again.
    """
    default = themes["default"]
    styles = {e["id"]: e for e in themes["styles"] if isinstance(e, dict)}
    palettes = {e["id"]: e for e in themes["palettes"] if isinstance(e, dict)}
    style = saved.get("theme.style")
    style = style if style in styles else default.get("style")
    palette = saved.get("theme.palette")
    custom: tuple[tuple[str, str], ...] = ()
    own = None if palette in palettes else _custom_palettes.find(saved, palette)
    if own is not None and own.get("base") in palettes:
        palette, custom = own["base"], _custom_palettes.inline_values(own, themes)
    palette = palette if palette in palettes else default.get("palette")
    mode = (palettes.get(palette) or {}).get("mode")
    mode = mode if mode in ("light", "dark") else "light"
    fonts = tuple(f for f in (styles.get(style) or {}).get("fonts", ())
                  if isinstance(f, str) and _safe_rel(f))
    return ThemeChoice(str(style), str(palette), mode, fonts, custom)


def apply_theme(doc: str, choice: ThemeChoice) -> str:
    """Write the theme attributes into <html> and preload the style's fonts."""
    # Custom values were checked as hex on known tokens when saved and are
    # checked again here (custom_palettes.inline_values), so nothing but
    # "--color-<token>:#hex" reaches the style attribute.
    inline = "".join(f";--color-{k}:{v}" for k, v in choice.custom
                     if _custom_palettes.is_hex(v) and re.fullmatch(r"[a-z0-9-]+", k))
    # A custom palette that sets no glow does not keep its base palette's
    # glow colour: each element glows in its own colour (the custom ink,
    # muted or accent).  Same rule as apply() in dashboard-ui's
    # theme/runtime.ts, written here so the first paint has it.
    if inline and not any(k == "glow" for k, _ in choice.custom):
        inline += ";--color-glow:currentColor"
    attrs = (f' data-style="{html.escape(choice.style, quote=True)}"'
             f' data-palette="{html.escape(choice.palette, quote=True)}"'
             f' data-mode="{choice.mode}" style="color-scheme:{choice.mode}{inline}"')
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if m:
        tag = re.sub(r"\s(?:data-style|data-palette|data-mode|style)=\"[^\"]*\"", "",
                     m.group(0))
        doc = doc[:m.start()] + tag[:-1] + attrs + ">" + doc[m.end():]
    links = "".join(
        f'<link rel="preload" as="font" type="font/woff2" crossorigin '
        f'href="{html.escape(BASE + f, quote=True)}">\n' for f in choice.fonts)
    if links:
        i = doc.lower().find("</head>")
        doc = doc[:i] + links + doc[i:] if i >= 0 else links + doc
    return doc


# ── motion level at first paint (7.10, unit MO2) ─────────────────────────

MOTION_KEY = "motion.level"


def motion_attr(saved: dict) -> str | None:
    """The data-motion value for the saved entry; None for system or no choice."""
    v = saved.get(MOTION_KEY)
    return v if v in ("full", "low") else None


def apply_motion(doc: str, saved: dict) -> str:
    """Write data-motion into <html> so nothing animates before the setting is known."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-motion="[^"]*"', "", m.group(0))
    v = motion_attr(saved)
    if v:
        tag = tag[:-1] + f' data-motion="{v}">'
    return doc[:m.start()] + tag + doc[m.end():]


# ── Open trail's treatment at first paint (7.11.6.1, unit OT1) ───────────

OPEN_TRAIL_FLAG = "dash-open-trail"
# The treatments the app knows (design 7.11.6.1, "The flag has four
# treatments"): T1 is the trail on C's placement, T2 and T3 place a
# page's content differently (dashboard-ui/src/ui/layout.ts).
OPEN_TRAIL_TREATMENTS = ("C", "T1", "T2", "T3")


def apply_open_trail(doc: str, treatment: str | None) -> str:
    """Write data-open-trail="C", "T1", "T2" or "T3" into <html>: the
    user's treatment of the weblab dash-open-trail. The app reads it
    there, so the first painted frame is right and no request is made
    for it. Anything else is written as C."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    value = treatment if treatment in OPEN_TRAIL_TREATMENTS else "C"
    tag = re.sub(r'\sdata-open-trail="[^"]*"', "", m.group(0))
    tag = tag[:-1] + f' data-open-trail="{value}">'
    return doc[:m.start()] + tag + doc[m.end():]


ASKS_LINK_FLAG = "dash-asks-link"


def apply_asks_link(doc: str, treatment: str | None) -> str:
    """Write data-asks-link="C" or "T1" into <html>: the user's treatment
    of the weblab dash-asks-link (question 1004). Anything else is C."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    value = "T1" if treatment == "T1" else "C"
    tag = re.sub(r'\sdata-asks-link="[^"]*"', "", m.group(0))
    tag = tag[:-1] + f' data-asks-link="{value}">'
    return doc[:m.start()] + tag + doc[m.end():]


LOOK_TABS_FLAG = "voice-look-at-page"


def apply_look_tabs(doc: str, treatment: str | None) -> str:
    """Write data-look-tabs="T1" into <html> when the user is on T1 of the
    weblab voice-look-at-page: the app then says which tab is used
    (lib/look-tab.ts). Anyone else's document is unchanged."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-look-tabs="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-look-tabs="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


CALL_TRANSCRIPT_FLAG = "voice-transcript-live-activity"


def apply_call_transcript(doc: str, treatment: str | None) -> str:
    """Write data-call-transcript="T1" into <html> when the user is on T1
    of the weblab voice-transcript-live-activity: the iPhone call's Live
    Activity then gets the latest transcript lines
    (voice/live-activity-transcript.ts). Anyone else's document is
    unchanged."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-call-transcript="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-call-transcript="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


COLLAPSIBLE_PANE_FLAG = "collapsible-track-pane"


def apply_collapsible_pane(doc: str, treatment: str | None) -> str:
    """Write data-collapsible-pane="T1" into <html> when the user is on T1
    of the weblab collapsible-track-pane (question 1026, answer xg): the
    app then draws the track pane's collapse and expand controls
    (shell/track-pane-collapse.tsx). Anyone else's document is unchanged,
    so C and signed-out pages are pixel-identical to today."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-collapsible-pane="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-collapsible-pane="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


TRACKS_VIEW_FLAG = "dash-tracks-view"
# The treatments the app knows (design.tracks-unified-view~9c2567fa 11.1,
# unit U20): T1 is the merged view with the track pane, T2 the same
# without it (until U26 lands, T2 draws what T1 draws).
TRACKS_VIEW_TREATMENTS = ("C", "T1", "T2")


def apply_tracks_view(doc: str, treatment: str | None) -> str:
    """Write data-tracks-view="C", "T1" or "T2" into <html>: the user's
    treatment of the weblab dash-tracks-view (tracks-view U20). The app
    reads it through shell/tracks-view.ts, so the first painted frame is
    right and no request is made for it. Anything else is written as C."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    value = treatment if treatment in TRACKS_VIEW_TREATMENTS else "C"
    tag = re.sub(r'\sdata-tracks-view="[^"]*"', "", m.group(0))
    tag = tag[:-1] + f' data-tracks-view="{value}">'
    return doc[:m.start()] + tag + doc[m.end():]


LIVE_EVENTS_FLAG = "dash-live-events"


def apply_live_events(doc: str, treatment: str | None) -> str:
    """Write data-live-events="T1" into <html> when the user is on T1 of the
    weblab dash-live-events: the app then opens the change-notice socket
    (lib/live-events.ts). Anyone else's document is unchanged."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-live-events="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-live-events="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


DIRECTIVES_FLAG = "dash-directives"


def apply_directives(doc: str, treatment: str | None) -> str:
    """Write data-directives="T1" into <html> when the user is on T1 of the
    weblab dash-directives (question 979): the app then draws the Directives
    row, its Go entry and the drafts on the Inbox badge. Anyone else's
    document is unchanged."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-directives="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-directives="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


TOUR_FLAG = "tour"


def apply_tour(doc: str, treatment: str | None) -> str:
    """Write data-tour="T1" into <html> when the user is on T1 of the
    weblab tour: the app then draws the /tour page. Anyone else's
    document is unchanged."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-tour="[^"]*"', "", m.group(0))
    if treatment == "T1":
        tag = tag[:-1] + ' data-tour="T1">'
    return doc[:m.start()] + tag + doc[m.end():]


TOAST_BAR_FLAG = "dash-toast-bar"


def apply_toast_bar(doc: str, treatment: str | None) -> str:
    """Write data-toast-bar="C" or "T1" into <html>: the user's treatment
    of the weblab dash-toast-bar. The toast reads it there, so the first
    toast is drawn right. Anything else is written as C."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    value = treatment if treatment == "T1" else "C"
    tag = re.sub(r'\sdata-toast-bar="[^"]*"', "", m.group(0))
    tag = tag[:-1] + f' data-toast-bar="{value}">'
    return doc[:m.start()] + tag + doc[m.end():]


def apply_idle_code(doc: str, on: bool) -> str:
    """Write data-idle-code="off" into <html> when the page must not
    fetch the code of other pages while idle (Gate.idle_code)."""
    m = re.search(r"<html\b[^>]*>", doc, re.IGNORECASE)
    if not m:
        return doc
    tag = re.sub(r'\sdata-idle-code="[^"]*"', "", m.group(0))
    if not on:
        tag = tag[:-1] + ' data-idle-code="off">'
    return doc[:m.start()] + tag + doc[m.end():]


# ── the gate ─────────────────────────────────────────────────────────────

class Gate:
    def __init__(self) -> None:
        self.dist: Path = DIST
        # Whether a page fetches the code of the bundle's other pages
        # while the browser is idle (design 7.1.1). On for every real
        # box. The test harness turns it off: a test browser starts each
        # page with an empty cache, so it would fetch every code file on
        # every page (measured 2026-12-17: 37 code requests per test
        # against 9, and 34% more time for the same tests).
        self.idle_code: bool = True
        self.authed_fn: Callable[[Request], bool] | None = None
        self.treatment_fn: Callable[[Request], str] | None = None
        # The signed-in user's treatment of any other weblab, by key. It
        # changes what the SPA document says, never whether it is served.
        self.flag_fn: Callable[[Request, str], str] | None = None
        self.denied_fn: Callable[[Request], Response] | None = None
        # The signed-in user's saved entries, {"theme.style": ..., "motion.level": ...}.
        self.saved_theme_fn: Callable[[Request], dict] | None = None
        # The project root; load reports go to <root>/REPORT_FILE. None
        # (unconfigured) means reports are logged but not filed.
        self.root_fn: Callable[[], Path] | None = None
        self.report_lock = threading.Lock()
        self.reader = ManifestReader(lambda: self.dist)

    def bundle(self) -> Bundle:
        return self.reader.read()

    def is_react(self, req: Request) -> bool:
        if self.authed_fn is None or self.treatment_fn is None:
            return False
        return bool(self.authed_fn(req)) and self.treatment_fn(req) == REACT

    def flag(self, req: Request, key: str) -> str:
        """The user's treatment of weblab ``key``; C when it cannot be read."""
        if self.flag_fn is None:
            return "C"
        try:
            return self.flag_fn(req, key) or "C"
        except Exception:  # noqa: BLE001 - a bad store must not block the page
            log.exception("reading weblab %s failed", key)
            return "C"

    def document(self, req: Request, bundle: Bundle) -> HTMLResponse:
        doc = spa_document(bundle.index_html, req.url.path, req.url.query)
        saved: dict = {}
        if self.saved_theme_fn is not None:
            try:
                saved = self.saved_theme_fn(req) or {}
            except Exception:  # noqa: BLE001 - a bad store must not block the page
                log.exception("reading the saved theme failed")
        themes = bundle_themes(bundle)
        if themes is not None:
            doc = apply_theme(doc, resolve_theme(themes, saved))
        doc = apply_motion(doc, saved)
        doc = apply_open_trail(doc, self.flag(req, OPEN_TRAIL_FLAG))
        doc = apply_toast_bar(doc, self.flag(req, TOAST_BAR_FLAG))
        doc = apply_asks_link(doc, self.flag(req, ASKS_LINK_FLAG))
        doc = apply_look_tabs(doc, self.flag(req, LOOK_TABS_FLAG))
        doc = apply_call_transcript(doc, self.flag(req, CALL_TRANSCRIPT_FLAG))
        doc = apply_collapsible_pane(doc, self.flag(req, COLLAPSIBLE_PANE_FLAG))
        doc = apply_tracks_view(doc, self.flag(req, TRACKS_VIEW_FLAG))
        doc = apply_directives(doc, self.flag(req, DIRECTIVES_FLAG))
        doc = apply_live_events(doc, self.flag(req, LIVE_EVENTS_FLAG))
        doc = apply_tour(doc, self.flag(req, TOUR_FLAG))
        doc = apply_idle_code(doc, self.idle_code)
        return HTMLResponse(doc, headers={"Cache-Control": "no-store"})

    def page_response(self, req: Request, route_id: str) -> Response | None:
        """The SPA document for a covered route, or None for the legacy page."""
        if not self.is_react(req):
            return None
        bundle = self.bundle()
        if not bundle.ok or route_id not in bundle.covered:
            return None
        return self.document(req, bundle)


GATE = Gate()


def configure(*, authed_fn: Callable[[Request], bool],
              treatment_fn: Callable[[Request], str],
              denied_fn: Callable[[Request], Response] | None = None,
              flag_fn: Callable[[Request, str], str] | None = None,
              saved_theme_fn: Callable[[Request], dict] | None = None,
              root_fn: Callable[[], Path] | None = None,
              dist: Path | None = None) -> Gate:
    """Bind the gate to the app's auth and weblab lookups."""
    GATE.authed_fn = authed_fn
    GATE.treatment_fn = treatment_fn
    GATE.denied_fn = denied_fn
    GATE.flag_fn = flag_fn
    GATE.saved_theme_fn = saved_theme_fn
    GATE.root_fn = root_fn
    if dist is not None:
        GATE.dist = Path(dist)
    return GATE


def _request_param(fn: Callable) -> tuple[str, int]:
    params = list(inspect.signature(fn).parameters.values())
    for i, p in enumerate(params):
        ann = p.annotation
        if ann is Request or ann == "Request" or p.name in ("req", "request"):
            return p.name, i
    raise TypeError(f"serve_ui: {fn.__name__} has no Request parameter")


def serve_ui(route_id: str) -> Callable[[Callable], Callable]:
    """Decorate a legacy page handler with its route id (design 4.2).

    Put it below ``@app.get(...)``. The wrapped handler keeps its
    signature, so FastAPI sees the same parameters.
    """
    if not ROUTE_ID_RE.match(route_id):
        raise ValueError(f"serve_ui: bad route id {route_id!r}")

    def deco(fn: Callable) -> Callable:
        name, index = _request_param(fn)

        def spa(args: tuple, kwargs: dict) -> Response | None:
            try:
                req = kwargs[name] if name in kwargs else args[index]
                return GATE.page_response(req, route_id)
            except Exception:  # noqa: BLE001 - any doubt means the legacy page
                log.exception("serve_ui(%s) failed; serving the legacy page", route_id)
                return None

        if inspect.iscoroutinefunction(fn):
            @functools.wraps(fn)
            async def wrapper(*args, **kwargs):
                r = spa(args, kwargs)
                return r if r is not None else await fn(*args, **kwargs)
        else:
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                r = spa(args, kwargs)
                return r if r is not None else fn(*args, **kwargs)
        setattr(wrapper, ROUTE_ID_ATTR, route_id)
        return wrapper

    return deco


def route_id_of(endpoint: Callable) -> str | None:
    return getattr(endpoint, ROUTE_ID_ATTR, None)


# ── load reports from the SPA document (4.4) ─────────────────────────────

# What one reported event may carry: key -> max length of a string value.
# Other keys are dropped; "kind" must be one of _REPORT_KINDS.
_REPORT_KINDS = ("error", "resource", "rejection", "notice", "mount",
                 "voice_connect", "voice_record")
# A "voice_record" event: the /voice clean-track recorder failed (name:
# start, resume, no_track, track_ended, upload; message: the detail).
_REPORT_STR = {"message": 500, "source": 500, "name": 80, "stack": 1500,
               "tag": 20, "url": 500, "rel": 40}
_REPORT_INT = ("line", "col", "t")
# A "voice_connect" event: one /voice call start, timed by the voice
# engine (voice-session.js, _sendConnectReport). Every *_ms is a length
# of time in ms. outcome says how the start ended. A start that failed
# also says why: error (the message, with the adapter's detail such as
# each signaling try), error_code (HTTP status, server code or the
# error's name) and stage (token, load, mic, signaling, connect, or the
# phase a timeout stopped in).
_VOICE_STR = {"outcome": 20, "session": 40, "prepare_call": 10,
              "error": 500, "error_code": 80, "stage": 20}
_VOICE_INT = (
    "load_ms",       # tap to the engine's start (engine not loaded yet)
    "token_ms",      # the connect request, all tries
    "waits",         # tries that found another call of the user ending
    "sdk_ms",        # start to the provider's client module ready
    "sdk_ahead",     # 1: the module was loaded before the tap
    "mic_ms",        # the microphone request (getUserMedia)
    "rtc_ms",        # token and module ready to the call connected
    "connect_ms",    # start to the call connected
    "audio_ms",      # connected to the agent's first speech
    "total_ms",      # tap (or start) to the agent's first speech
    # the server's own split of the connect request (voice_page)
    "srv_upkeep_ms", "srv_prepare_ms", "srv_token_ms", "srv_total_ms",
    "token_ahead",   # 1: the token was fetched before the tap
)


def _clean_event(ev: Any) -> dict | None:
    if not isinstance(ev, dict) or ev.get("kind") not in _REPORT_KINDS:
        return None
    out: dict[str, Any] = {"kind": ev["kind"]}
    for k, n in _REPORT_STR.items():
        v = ev.get(k)
        if isinstance(v, str) and v:
            out[k] = v[:n]
    for k in _REPORT_INT:
        v = ev.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = int(v)
    if isinstance(ev.get("mounted"), bool):
        out["mounted"] = ev["mounted"]
    if ev["kind"] == "voice_connect":
        for k, n in _VOICE_STR.items():
            v = ev.get(k)
            if isinstance(v, str) and v:
                out[k] = v[:n]
        for k in _VOICE_INT:
            v = ev.get(k)
            if (isinstance(v, (int, float)) and not isinstance(v, bool)
                    and 0 <= v < 3_600_000):
                out[k] = int(v)
    return out


def clean_report(payload: Any) -> list[dict]:
    """The events of one POST body, checked and cut to size."""
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        return []
    path = payload.get("path")
    base = {
        "path": path[:300] if isinstance(path, str) else "",
        "framed": payload.get("framed") is True,
        "cap": payload.get("cap") is True,
    }
    out = []
    for ev in payload["events"][:REPORT_MAX_EVENTS]:
        clean = _clean_event(ev)
        if clean is not None:
            out.append({**base, **clean})
    return out


def _file_reports(records: list[dict]) -> None:
    if GATE.root_fn is None or not records:
        return
    target = Path(GATE.root_fn()) / REPORT_FILE
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    with GATE.report_lock:
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            if target.stat().st_size + len(lines.encode("utf-8")) > REPORT_MAX_FILE:
                target.replace(target.with_name(target.name + ".1"))
        except OSError:
            pass
        with target.open("a", encoding="utf-8") as f:
            f.write(lines)


async def load_report(req: Request) -> Response:
    """POST REPORT_PATH: log what the report script saw on one page load.

    Signed-in users only. The body is JSON (sendBeacon sends it as
    text/plain). Each event is logged as one line and appended to
    <root>/REPORT_FILE with the time, the user agent and the bundle build.
    """
    if GATE.authed_fn is None or not GATE.authed_fn(req):
        return PlainTextResponse("Not signed in", status_code=401)
    try:
        declared = int(req.headers.get("content-length") or 0)
    except ValueError:
        declared = 0
    if declared > REPORT_MAX_BODY:
        return PlainTextResponse("Too large", status_code=413)
    body = await req.body()
    if len(body) > REPORT_MAX_BODY:
        return PlainTextResponse("Too large", status_code=413)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return PlainTextResponse("Bad report", status_code=400)
    events = clean_report(payload)
    if events:
        try:
            build = GATE.bundle().manifest.get("build")
        except Exception:  # noqa: BLE001 - a report must not fail on the bundle
            build = None
        stamp = {
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ua": (req.headers.get("user-agent") or "")[:300],
            "build": build if isinstance(build, str) else "",
        }
        records = [{**stamp, **ev} for ev in events]
        for r in records:
            line = json.dumps(r, ensure_ascii=False)
            if r.get("kind") == "voice_connect":
                # A timing, not a fault. uvicorn's logger, because this
                # module's INFO lines do not reach the journal.
                logging.getLogger("uvicorn.error").info("voice connect report: %s", line)
            else:
                log.warning("ui load report: %s", line)
        try:
            _file_reports(records)
        except OSError:
            log.exception("filing the ui load report failed")
    return Response(status_code=204)


# ── asset route and React-only pages (4.2, section 6) ────────────────────

def _asset_response(req: Request, path: str) -> Response:
    if GATE.authed_fn is None or not GATE.authed_fn(req):
        return PlainTextResponse("Not signed in", status_code=401)
    if not _safe_rel(path) or path == MANIFEST_NAME:
        return PlainTextResponse("Not found", status_code=404)
    dist = Path(GATE.dist)
    target = dist / path
    try:
        target.resolve().relative_to(dist.resolve())
    except (OSError, ValueError):
        return PlainTextResponse("Not found", status_code=404)
    if not target.is_file():
        return PlainTextResponse("Not found", status_code=404)
    # Asset names under assets/ carry a content hash, so they never
    # change; anything else (index.html) is revalidated every time.
    cache = _IMMUTABLE if path.startswith("assets/") else "no-store"
    media = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if target.suffix in (".js", ".mjs"):
        media = "text/javascript"
    return FileResponse(target, media_type=media, headers={"Cache-Control": cache})


def spa_route_path(path: str) -> str | None:
    """A TanStack route path ("/a/$id", "/b/$") as a FastAPI path. A
    segment that ends with "_" ("/plans_/$id") is TanStack's mark for a
    route that is not nested under the route of that name; the address
    has no underscore ("/plans/{id}")."""
    if not isinstance(path, str) or not path.startswith("/") or "//" in path:
        return None
    out = []
    segs = path.split("/")[1:]
    for i, seg in enumerate(segs):
        if i < len(segs) - 1 and len(seg) > 1 and seg.endswith("_") \
                and not seg.startswith("$"):
            seg = seg[:-1]
        if seg == "$":
            out.append("{splat:path}")
        elif seg.startswith("$") and re.fullmatch(r"\$[A-Za-z_]\w*", seg):
            out.append("{" + seg[1:] + "}")
        elif re.fullmatch(r"[A-Za-z0-9._~-]*", seg):
            out.append(seg)
        else:
            return None
    return "/" + "/".join(out)


def _route_paths(app) -> set[str]:
    return {getattr(r, "path", None) for r in app.routes}


def register_spa_only(app, bundle: Bundle | None = None) -> list[str]:
    """Add a GET route for each spa_only manifest entry; return the paths.

    Read at startup (design 4.2). A path that an existing route already
    has is skipped with a warning; the coverage check reports it.
    """
    bundle = bundle or GATE.bundle()
    added: list[str] = []
    taken = _route_paths(app)
    for entry in bundle.manifest.get("spa_only") or () if bundle.ok else ():
        rid = entry.get("id") if isinstance(entry, dict) else None
        fpath = spa_route_path(entry.get("path")) if isinstance(entry, dict) else None
        if not rid or not ROUTE_ID_RE.match(rid) or fpath is None:
            log.warning("spa_only entry skipped (bad id or path): %r", entry)
            continue
        if fpath in taken:
            log.warning("spa_only %s skipped: %s already has a route", rid, fpath)
            continue

        def handler(req: Request, _rid: str = rid) -> Response:
            if GATE.authed_fn is not None and not GATE.authed_fn(req):
                if GATE.denied_fn is not None:
                    return GATE.denied_fn(req)
                return PlainTextResponse("Not signed in", status_code=401)
            if GATE.is_react(req):
                b = GATE.bundle()
                if b.ok and _rid in b.spa_only_ids():
                    return GATE.document(req, b)
            return PlainTextResponse("Not found", status_code=404)

        # FastAPI must not treat _rid as a query parameter.
        handler.__signature__ = inspect.Signature(
            [inspect.Parameter("req", inspect.Parameter.POSITIONAL_OR_KEYWORD,
                               annotation=Request)])
        setattr(handler, SPA_ONLY_ATTR, rid)
        app.add_api_route(fpath, handler, methods=["GET"], include_in_schema=False,
                          name=f"ui_spa_{rid}")
        taken.add(fpath)
        added.append(fpath)
    return added


def install(app) -> None:
    """Register the asset route and the React-only pages. Call after
    every other page route is defined, so existing routes match first."""
    if not any(getattr(r.endpoint, ASSET_ATTR, False) for r in app.routes
               if hasattr(r, "endpoint")):
        def ui_asset(req: Request, path: str) -> Response:
            return _asset_response(req, path)
        setattr(ui_asset, ASSET_ATTR, True)
        app.add_api_route(REPORT_PATH, load_report, methods=["POST"],
                          include_in_schema=False, name="ui_load_report")
        app.add_api_route(BASE + "{path:path}", ui_asset, methods=["GET"],
                          include_in_schema=False, name="ui_asset")
    register_spa_only(app)
