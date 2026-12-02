"""Cross-origin defence for every WebSocket route and every state-changing
HTTP request (2026-07-16; HTTP half added 2026-07-17).

**The one-line version: a loopback check is not authentication, because browsers
are on localhost.**

WebSockets are exempt from CORS and the same-origin policy. Any page you visit
can call ``new WebSocket("ws://127.0.0.1:8000/ws/chat/…")`` and the browser will
connect. That socket's peer address really is ``127.0.0.1``, so a peer-address
check passes it — correctly, because the browser genuinely is on this machine.
Without an Origin check, "localhost only" means "every web page in the world".

``docs/threat-model.md`` §9.8 accepts unauthenticated local WebSockets on the
reasoning that *"any process with local code execution as the same user has
already defeated the threat model"*. That reasoning is sound and it does **not**
cover this: a web page has no local code execution. It is the one caller that
gains something real by asking, which is precisely why the sentence could be
true for months and still leave a hole. §9.8.2 is the record of finding it on
four routes; this module is the fix.

**Why middleware rather than a call in each handler.** The per-handler shape was
what §9.8.2 originally proposed, and it is the wrong shape: it protects exactly
the routes whose authors remembered, and the *next* WebSocket route silently
reopens the hole. That is the same failure that produced this gap — the terminal
was built to a security checklist that predated it and could not name a threat
nobody had thought of yet. A middleware fails CLOSED for routes that do not exist
yet, which is the only property that survives a codebase other people keep adding
to.

It is **pure ASGI**, not ``BaseHTTPMiddleware``. That distinction is the whole
reason this gap existed: ``ContractMiddleware`` is a ``BaseHTTPMiddleware`` and
**cannot see WebSocket scope at all**, so nothing in the middleware stack was ever
protecting any WebSocket route. A reader who assumes otherwise assumes wrong.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

__all__ = ["DEV_ORIGINS", "OriginGuard", "WebSocketOriginGuard", "is_trusted_origin"]

# RFC 6455 §7.4.1 — policy violation. The right code for "you are not allowed",
# as opposed to 1011 (server error): a client reading codes must not retry.
_POLICY_VIOLATION = 1008

# The Vite dev server. THE SINGLE SOURCE OF TRUTH — `create_app` passes this same
# frozenset to CORSMiddleware's allow_origins, so the two can never disagree
# about which origins are the developer's own UI.
#
# Needed only on the HTTP side, and only because `vite.config.ts` sets
# `changeOrigin: true` on the /api proxy: Host arrives rewritten to
# 127.0.0.1:8000 while Origin stays localhost:5173, so a strict same-origin rule
# would refuse every request `npm run dev` makes. The /ws proxy sets NO
# changeOrigin, so WebSockets match on host alone and do not need this — which is
# why the WS path deliberately does NOT consult it. Widening a gate that does not
# need widening is how a gate stops meaning anything.
#
# Honest cost: on a machine with no Vite running, a hostile page served from
# localhost:5173 would be trusted. That is not a NEW exposure — CORSMiddleware
# has trusted these exact origins with credentials since before this guard — and
# closing it means gating dev mode behind a runtime flag. Recorded rather than
# quietly accepted; see threat-model §9.13.
DEV_ORIGINS = frozenset({"http://localhost:5173", "http://127.0.0.1:5173"})

# CORS calls GET/HEAD/OPTIONS "safe" and lets them cross origins without a
# preflight. Everything here CHANGES something, which is what makes an unasked-for
# cross-origin call an attack rather than a nuisance.
#
# The marker below is load-bearing, not a silencer: this is the HTTP spec's own
# safe/unsafe method split (RFC 9110 §9.2.1). There is no user, locale or domain
# for which PUT stops changing state, so there is nothing a skill could sensibly
# tune — and moving it to YAML would let a config edit silently un-gate CSRF.
# Rule 12 names "HTTP routing" as deterministic; this is that.
_MUTATING = frozenset({"POST", "PUT", "PATCH", "DELETE"})  # arch:deterministic — RFC 9110 safe/unsafe methods, not policy

# The agntspace.com-hosted copy of the Outlook add-in, for users who will not
# install a local CA certificate. Two constraints make this narrow enough to be
# defensible, and BOTH are required — either alone would be a hole:
#
#   1. It is scoped to ONE PATH. A blanket entry in DEV_ORIGINS would let any
#      page on agntspace.com issue any state-changing request to every user's
#      local server — /api/audit/purge included. This exemption reaches exactly
#      the email-capture route, whose worst case is an unwanted file in an
#      inbox the user already reviews.
#   2. It is OFF by default and only turns on when the user sets
#      [addin] addin_allow_hosted_origin = true, i.e. when they have
#      deliberately chosen the hosted add-in over the local one.
#
# The local-HTTPS install needs none of this: the task pane and the API share
# https://localhost:8443, so the POST is same-origin and passes on its own.
# The cloud platform is one address. The machine behind it keeps its own host,
# so a page on the platform is not same-origin with that host. Only that one
# origin, and only an account machine, is accepted. Any other site still fails.
_CLOUD_PLATFORM_ORIGIN = "https://app.agntspace.com"
_FLY_APP_HOST = re.compile(r"^agnt-[0-9a-f]{20}\.fly\.dev(?::\d+)?$")
_HOSTED_ADDIN_ORIGINS = frozenset({"https://agntspace.com", "https://www.agntspace.com"})
_HOSTED_ADDIN_PATHS = frozenset({"/api/email-clip"})


def _hosted_addin_exempt(origin: str | None, path: str) -> bool:
    """True when this exact (origin, path) pair is the opted-in hosted add-in.

    Read lazily from settings rather than captured at import time so toggling
    the flag does not require a code change to take effect on next boot, and so
    a settings failure fails CLOSED (no exemption) rather than open.
    """
    if origin not in _HOSTED_ADDIN_ORIGINS or path not in _HOSTED_ADDIN_PATHS:
        return False
    try:
        from agntspace.infra.config import get_settings
        return bool(getattr(get_settings(), "addin_allow_hosted_origin", False))
    except Exception:
        return False


def is_trusted_origin(origin: str | None, host: str | None) -> bool:
    """True when a handshake carrying ``origin`` may talk to us on ``host``.

    A pure function over two header values — no framework types — so the
    middleware and the terminal's own belt-and-braces check share ONE
    implementation and cannot drift apart.

    The three cases, and why each lands where it does:

    - **No Origin at all** -> allowed. A browser cannot suppress this header, so
      this branch is unreachable from a web page; the caller is a script, curl,
      or our own tests. That caller already runs code as this user and could
      spawn its own shell — it is exactly the case §9.8's reasoning genuinely
      covers, and refusing it would break every headless client while buying
      nothing.
    - **Origin present** -> must equal the Host we were reached on. This is the
      app's own UI talking to the app's own server; anything else is another
      site talking to your machine.
    - **``null``** -> refused. It has no netloc, so it fails the comparison
      naturally rather than by a special case. Sandboxed iframes and ``file://``
      pages send it — and our own artifact preview iframe is sandboxed to a null
      origin, so this branch is not hypothetical: it must never reach a socket.
    """
    if origin is None:
        return True
    if not host:
        # We were reached without a Host header. We cannot say what "same origin"
        # would even mean, so we cannot say yes. Fail closed.
        return False
    if origin.strip().rstrip("/").lower() == _CLOUD_PLATFORM_ORIGIN and _FLY_APP_HOST.match(host.strip().lower()):
        return True
    try:
        netloc = urlsplit(origin).netloc.strip().lower()
    except ValueError:
        return False
    return bool(netloc) and _loopback_family(netloc) == _loopback_family(host.strip().lower())


_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "[::1]"})  # arch:deterministic — the loopback names the OS defines (RFC 6761), not a choice this code makes


def _loopback_family(netloc: str) -> str:
    """``localhost``, ``127.0.0.1`` (any ``127.x``) and ``[::1]`` are ONE host —
    this machine — so the app's page on ``http://localhost:8000`` may open a
    socket to ``127.0.0.1:8000`` (2026-09-10: the UI dials the loopback literal
    because a browser socket to the NAME ``localhost`` never left the owner's
    Chrome). The PORT stays strict: another loopback port is another program,
    not this app. Anything else is returned as it is."""
    hostpart, sep, port = netloc.rpartition(":")
    if not sep or not port.isdigit():
        hostpart, port = netloc, ""
    if hostpart in _LOOPBACK_HOSTS or (hostpart.startswith("127.") and hostpart.replace(".", "").isdigit()):
        hostpart = "loopback"
    return f"{hostpart}:{port}" if port else hostpart


class OriginGuard:
    """Refuse another site's page — on WebSockets AND on state-changing HTTP.

    **The HTTP half exists because CORS is not a CSRF defence, and this app has
    no authentication to fall back on.** A bodyless ``POST`` is a CORS *simple
    request*: no preflight, so the browser SENDS it and the side effect lands.
    The page cannot read the response, and does not care — the side effect is the
    payload. Starlette's CORSMiddleware only decorates responses; it never
    rejects the request, so the handler has already run by the time CORS has an
    opinion.

    Measured on the running server before this existed: **223 bodyless POSTs**,
    and a page served from a foreign origin wiped the canvas end to end in a real
    browser. The reachable set included `/api/audit/purge` (destroys the
    accountability record), `/api/channels/broadcast` (messages your contacts),
    `/api/update`, and 25 proposal approve/reject routes — a visited page could
    approve the agent's own capability proposals. See threat-model §9.13.

    Refuse cross-origin WebSocket handshakes, before ``accept()``.

    Refusing the HANDSHAKE rather than accepting and then sending a polite error
    matters: another site's page never learns the route exists, and never holds a
    connection even briefly. Our own UI is same-origin by construction, so nothing
    legitimate is ever refused here — which is why this gate, alone, gets no
    friendly message.

    HTTP requests pass straight through: they are covered by CORS, which is the
    control WebSockets lack.
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        kind = scope.get("type")
        if kind not in ("websocket", "http"):
            await self.app(scope, receive, send)  # lifespan
            return

        headers = {k.lower(): v for k, v in (scope.get("headers") or [])}

        def _get(name: bytes) -> str | None:
            raw = headers.get(name)
            return raw.decode("latin-1") if raw is not None else None

        origin = _get(b"origin")
        host = _get(b"host")

        if kind == "websocket":
            if not is_trusted_origin(origin, host):
                log.warning(
                    "WebSocket refused: cross-origin handshake from %r to %s",
                    origin, scope.get("path"),
                )
                # ASGI permits close-before-accept; it surfaces as a refused
                # handshake rather than an established-then-dropped socket.
                await send({"type": "websocket.close", "code": _POLICY_VIOLATION})
                return
            await self.app(scope, receive, send)
            return

        # --- HTTP ---
        # Only state-changing methods. A GET is CORS-"safe" and gating it would
        # break downloads/SSE for no gain; a GET that mutates is a separate bug
        # (and a Rule-20-adjacent one), not something to paper over here.
        if scope.get("method") in _MUTATING and not (
            is_trusted_origin(origin, host)
            or origin in DEV_ORIGINS
            or _hosted_addin_exempt(origin, scope.get("path") or "")
        ):
            log.warning(
                "Cross-origin %s refused: origin=%r path=%s",
                scope.get("method"), origin, scope.get("path"),
            )
            await send({
                "type": "http.response.start",
                "status": 403,
                "headers": [(b"content-type", b"application/json")],
            })
            await send({
                "type": "http.response.body",
                "body": (
                    b'{"detail":"Cross-origin request refused. AgntSpace has no '
                    b'authentication, so a state-changing request must come from '
                    b'its own UI."}'
                ),
            })
            return

        await self.app(scope, receive, send)


# Back-compat alias. The guard grew from WebSockets-only to the whole
# browser-page boundary; the old name is kept so nothing that imports it breaks.
WebSocketOriginGuard = OriginGuard
