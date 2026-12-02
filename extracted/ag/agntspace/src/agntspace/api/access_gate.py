"""The access gate — pure ASGI, default-deny for callers beyond loopback
(remote-access program half 1, 2026-09-07; ``tasks/plan-remote-access.md`` D2).

Installed directly INSIDE the origin guard (the guard stays outermost: a
cross-origin page is refused before it can attempt a credential). Pure ASGI
on purpose — the five ``BaseHTTPMiddleware`` layers cannot see WebSocket
scope, and an authentication that skipped ``/ws/*`` would be no
authentication at all.

What passes without a credential: a loopback peer (unless ``[server]
trust_proxy`` — a same-host reverse proxy makes every peer loopback), any
path outside ``/api/`` and ``/ws/`` (the SPA's own HTML and bundles, which
carry no user data and must load for the login page to render), and the
handful of ``/api/access/*`` endpoints a caller needs BEFORE it has a
credential plus ``/api/health`` (what proxies and keep-alives probe).
``/mcp/*`` carries its own bearer check (MCP tokens) and is not gated here.

Refusals: HTTP 401 with a JSON ``detail`` and ``WWW-Authenticate: Bearer``;
a ``read_only`` scope on a mutating request or a WebSocket → 403; a
WebSocket without a credential closes with ``4401`` before ``accept()``
(``1008`` is the origin guard's code and the SPA must tell them apart).
No service wired at all: a loopback peer passes, anyone else is refused —
fail closed, never open.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from agntspace.infra.bind import is_loopback_host

log = logging.getLogger(__name__)

__all__ = ["AccessGate", "EXEMPT_PATHS", "WS_CLOSE_AUTH_REQUIRED", "WS_CLOSE_SCOPE_REFUSED", "WS_CLOSE_TLS_REQUIRED"]

WS_CLOSE_AUTH_REQUIRED = 4401
WS_CLOSE_SCOPE_REFUSED = 4403
WS_CLOSE_TLS_REQUIRED = 4426  # 426 Upgrade Required, in WebSocket clothing
# Reachable before a caller has a credential. arch:deterministic — structural
# paths of the login handshake, not policy.
# ``ca.crt`` (half 2, D8.4): a CA certificate is public by definition, and a
# machine that has never seen this node needs it BEFORE it can present anything.
# ``pair`` (N1, 2026-09-08): redeeming a pairing code IS the way in — rate-limited
# and TLS-gated exactly like login.
EXEMPT_PATHS = frozenset({"/api/health", "/api/access/session", "/api/access/login", "/api/access/logout", "/api/access/ca.crt", "/api/access/pair"})
_GATED_PREFIXES = ("/api/", "/ws/")


def is_gated_path(path: str) -> bool:
    if path in EXEMPT_PATHS:
        return False
    return path.startswith(_GATED_PREFIXES)


def _headers(scope: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in scope.get("headers") or []:
        try:
            out[k.decode("latin-1").lower()] = v.decode("latin-1")
        except Exception:  # noqa: BLE001
            continue
    return out


class AccessGate:
    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        kind = scope.get("type")
        if kind not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        path = str(scope.get("path") or "")
        if not is_gated_path(path):
            await self.app(scope, receive, send)
            return
        client = scope.get("client") or ("", 0)
        peer = str(client[0] or "") if client else ""
        app = scope.get("app")
        service = getattr(getattr(app, "state", None), "access", None)
        if service is None:
            # Not wired (boot, setup mode, a bare test app): the laptop is
            # unaffected; a remote caller is refused — fail closed.
            if is_loopback_host(peer):
                await self.app(scope, receive, send)
                return
            await self._refuse(scope, send, kind, status=401, detail="Remote access is not available on this node.", ws_code=WS_CLOSE_AUTH_REQUIRED)
            return
        # Half 2 (D8.3): the node serves TLS itself → a remote credential over
        # plain HTTP is refused before it is read. uvicorn's proxy-headers
        # middleware has already rewritten the scheme from X-Forwarded-Proto
        # when [server] trust_proxy is set, so a TLS-terminating proxy passes.
        scheme = str(scope.get("scheme") or ("ws" if kind == "websocket" else "http"))
        if service.tls_refused(peer, scheme):
            await service.note_refusal(peer, "plain_http", path=path)
            await self._refuse(scope, send, kind, status=403, detail=service.plain_http_detail(), ws_code=WS_CLOSE_TLS_REQUIRED)
            return
        principal = await service.authenticate(peer=peer, headers=_headers(scope))
        if principal is None:
            await service.note_refusal(peer, "no_credential", path=path)
            await self._refuse(
                scope, send, kind, status=401,
                detail="This AgntSpace needs an access token from another machine. Sign in with a token minted where it runs (Settings → Security → Remote access, or `agntspace access-token create`).",
                ws_code=WS_CLOSE_AUTH_REQUIRED,
            )
            return
        method = str(scope.get("method") or "GET")
        if not service.scope_allows(principal, method=method, websocket=(kind == "websocket"), path=path):
            if principal.scope == "machine":
                await service.note_refusal(peer, "machine_scope", path=path)
                detail = "This is a machine's token: it reaches the machine channel (/api/machine-agent/) and nothing else on this AgntSpace."
            else:
                await service.note_refusal(peer, "read_only_scope", path=path)
                detail = "This access token is read-only: it can read, not change or stream."
            await self._refuse(scope, send, kind, status=403, detail=detail, ws_code=WS_CLOSE_SCOPE_REFUSED)
            return
        scope.setdefault("state", {})["access_principal"] = principal
        await self.app(scope, receive, send)

    @staticmethod
    async def _refuse(scope: dict, send: Any, kind: str, *, status: int, detail: str, ws_code: int) -> None:
        if kind == "websocket":
            await send({"type": "websocket.close", "code": ws_code})
            return
        body = json.dumps({"detail": detail}).encode("utf-8")
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode("ascii"))]
        if status == 401:
            headers.append((b"www-authenticate", b'Bearer realm="agntspace"'))
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})
