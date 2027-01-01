# @scry.entry
# id: code.dashboard-shell-frame~22850aac
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice-shell", "voice-shell", "topic:dashboard", "dashboard",
#        "topic:iframe", "iframe", "framed-mode", "scope:reflect-mcp"]
# summary: >
#   Framed mode for dashboard pages (voice shell unit U1). Detects that a
#   page is loaded inside the /voice shell's iframe (Sec-Fetch-Dest: iframe
#   server-side via a ContextVar set by ShellFrameMiddleware, and
#   window.top !== window client-side), sets --shell-dock on the framed
#   document from parent.voiceShell.dockBand before first paint, routes
#   Voice links to the shell with an open-voice postMessage, and serves the
#   stub that framed /voice returns. Unframed pages behave as before.
#   Also: shell-dock, --shell-dock, open-voice, shell-dock-yield,
#   in-shell class, framed /voice stub, Sec-Fetch-Dest iframe, nested
#   voice page guard, D2 dock yield, D3 offset rule.
# rationale: >
#   The voice shell (design.voice-shell~6c1a97d7) keeps a call alive while
#   dashboard pages load in a same-origin iframe. Pages need to know they
#   are framed so they never nest a second voice page and keep
#   bottom-fixed elements clear of the dock.
# applies: >
#   changing how dashboard pages behave inside the voice shell, adding a
#   bottom-fixed element to a dashboard page, debugging a nested /voice,
#   wiring the shell (U2) to framed pages
# seeded_questions:
#   - "How does a dashboard page know it is inside the voice shell?"
#   - "What does /voice return when loaded in an iframe?"
#   - "Where is --shell-dock set?"
#   - "shell-dock-yield open-voice postMessage"
# @scry.entry.end
# @scry.bind shell-frame-u1~77a4c35a design.voice-shell~6c1a97d7#U1 framed mode for dashboard pages
"""Framed mode for dashboard pages inside the /voice shell (U1).

Messages a framed page posts to its parent (always with targetOrigin set
to the page's own origin, so nothing leaks to a cross-origin framer):

- ``{type: "open-voice"}``: the Voice link was tapped (or framed /voice
  loaded); the shell opens its transcript instead of nesting a page.
- ``{type: "shell-dock-yield", open: bool}``: a bottom overlay (More menu,
  analytics range sheet) opened or closed; the dock hides while open.

The shell publishes ``window.voiceShell.dockBand`` (px) for the head
snippet, and rewrites ``--shell-dock`` on the framed root itself after
each frame load and layout change.
"""
from __future__ import annotations

from contextvars import ContextVar

_FRAMED: ContextVar[bool] = ContextVar("shell_framed", default=False)


def is_framed() -> bool:
    """True while handling a request the browser made for an iframe."""
    return _FRAMED.get()


def request_is_framed(headers) -> bool:
    """Server-side detection from request headers (Starlette Headers)."""
    return (headers.get("sec-fetch-dest") or "").lower() == "iframe"


class ShellFrameMiddleware:
    """Pure ASGI middleware: sets the framed ContextVar per HTTP request.

    Pure ASGI (not BaseHTTPMiddleware) so the value is set in the context
    that the endpoint, and any threadpool it uses, inherits.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        framed = False
        for k, v in scope.get("headers") or ():
            if k == b"sec-fetch-dest":
                framed = v.lower() == b"iframe"
                break
        token = _FRAMED.set(framed)
        try:
            return await self.app(scope, receive, send)
        finally:
            _FRAMED.reset(token)


# <head> snippet, runs before first paint. Marks the root with .in-shell
# (the safe-area hook: inside a frame env(safe-area-inset-*) is 0 and the
# shell pads the frame instead, so framed-only CSS keys off this class)
# and copies the shell's dock band into --shell-dock (D3 offset rule).
# It also turns off iOS text autosizing in the frame (text-size-adjust
# 100%): iPhone WebKit runs autosizing per frame and can draw framed text
# larger than its CSS size, so framed pages would not match the same page
# opened normally. Unframed pages are untouched.
SHELL_FRAME_HEAD_JS = (
    "(function(){var d=document.documentElement,f;"
    "try{f=window.top!==window.self}catch(e){f=true}"
    "if(!f)return;d.classList.add('in-shell');"
    "d.style.setProperty('-webkit-text-size-adjust','100%');"
    "d.style.setProperty('text-size-adjust','100%');"
    "try{var s=window.parent.voiceShell;"
    "if(s&&typeof s.dockBand==='number'&&isFinite(s.dockBand))"
    "d.style.setProperty('--shell-dock',Math.max(0,s.dockBand)+'px')}catch(e){}"
    "})();"
)

# End-of-body script: when framed by the shell, Voice links post
# open-voice instead of loading a second voice page in the frame. When
# framed by anything else the link navigates, and the stub explains.
SHELL_FRAME_BODY_JS = (
    "(function(){var f;try{f=window.top!==window.self}catch(e){f=true}"
    "if(!f)return;"
    "document.addEventListener('click',function(e){"
    "var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;if(!a)return;"
    "var u;try{u=new URL(a.getAttribute('href'),location.href)}catch(_){return}"
    "if(u.origin!==location.origin||u.pathname!=='/voice')return;"
    "var s=null;try{s=window.parent.voiceShell}catch(_){}"
    "if(!s)return;e.preventDefault();"
    "window.parent.postMessage({type:'open-voice'},location.origin)},true)"
    "})();"
)

SHELL_FRAME_HEAD = f"<script>{SHELL_FRAME_HEAD_JS}</script>"
SHELL_FRAME_BODY = f"<script>{SHELL_FRAME_BODY_JS}</script>"

# Posts shell-dock-yield; shared by the More menu and other bottom
# overlays. No-op when unframed (window.parent === window).
SHELL_DOCK_YIELD_FN = (
    "function _shellDockYield(o){try{if(window.parent!==window)"
    "window.parent.postMessage({type:'shell-dock-yield',open:!!o},location.origin)}"
    "catch(e){}}"
)

# What /voice returns inside a frame: never a nested voice page.
FRAMED_VOICE_STUB_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<title>Voice</title>
<style>
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{margin:0;padding:24px 16px;font-family:system-ui,sans-serif;
  background:#fff;color:#1f2937;line-height:1.5}
a{display:inline-flex;align-items:center;min-height:44px;color:#2563eb}
@media(prefers-color-scheme:dark){body{background:#0b1520;color:#e2edf5}
  a{color:#7cb3ff}}
</style></head>
<body data-voice-stub="1">
<p>Voice opens in the voice bar, not inside this page.</p>
<p><a href="/voice" target="_top">Open Voice on its own</a></p>
<script>(function(){try{if(window.parent!==window)
window.parent.postMessage({type:'open-voice'},location.origin)}catch(e){}})();</script>
</body></html>
"""
