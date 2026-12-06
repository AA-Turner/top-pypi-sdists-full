"""``/api/access/*`` — the credential surface of the remote-access program
(half 1, 2026-09-07; ``tasks/plan-remote-access.md`` D3–D5).

  GET    /api/access/session              is a credential required here, and do I hold one?
  POST   /api/access/login                a token → an HttpOnly session cookie (the browser's credential)
  POST   /api/access/logout               end this session
  GET    /api/access/tokens               the node's access tokens (no secrets)
  POST   /api/access/tokens               mint one — the raw value is shown ONCE
  DELETE /api/access/tokens/{token_id}    revoke it, ending every session it opened
  GET    /api/access/sessions             live sessions
  DELETE /api/access/sessions/{id}        end one
  GET    /api/access/ca.crt               the node's certificate authority (PEM, public) — half 2
  GET    /api/access/tls                  does this node serve TLS to remote peers, under which names — half 2
  PUT    /api/access/tls                  set those names: re-issue the certificate + restart the listener — half 2
  POST   /api/access/pairings             a short code that admits one device, once (N1)
  GET    /api/access/pairings             pending codes (never the codes themselves)
  DELETE /api/access/pairings/{id}        cancel one
  POST   /api/access/pair                 redeem a code — the way in, reachable without a credential (N1)
  POST   /api/access/desktop-account      the desktop app reports its agntspace.com sign-in / sign-out (Rule 13)

``session``, ``login`` and ``logout`` are reachable without a credential
(the gate exempts them); everything else sits behind the gate like any
other route. The gate already refuses a non-loopback caller with no
credential, so the caller minting a token is a loopback caller or an
authenticated ``full`` session — the first token is minted where the node
runs, pasted once on the laptop, used from then on.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

router = APIRouter(prefix="/access", tags=["access"])


def _service(request: Request) -> Any:
    service = getattr(request.app.state, "access", None)
    if service is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "Remote access is not initialised on this node."})
    return service


def _peer(request: Request) -> str:
    client = request.client
    return str(client.host) if client and client.host else ""


def _secure_cookie(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return request.url.scheme == "https" or proto == "https"


async def _emit(request: Request, action: str, summary: str, details: dict, importance: str = "medium") -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    # The classification row for this path must not log a second copy.
    request.state.activity_recorded = True
    try:
        activity.log("security", action, summary, details, importance=importance)
    except Exception:  # noqa: BLE001
        log.debug("%s event failed", action, exc_info=True)


# ── session ──────────────────────────────────────────────────────────
@router.get("/session")
async def access_session(request: Request) -> dict[str, Any]:
    """What the SPA asks at boot: is a credential required from where I am,
    and do I already hold one? Never a guess — the same rule the gate runs."""
    service = getattr(request.app.state, "access", None)
    peer = _peer(request)
    if service is None:
        from agntspace.infra.bind import is_loopback_host

        local = is_loopback_host(peer)
        return {"required": not local, "authenticated": local, "via": "loopback" if local else "", "scope": "full" if local else "", "expires_at": None, "peer": peer, "device": "", "tls_required": False, "https_url": "", "scheme": request.url.scheme, "plain_http_refused": False}
    principal = await service.authenticate(peer=peer, headers={k.lower(): v for k, v in request.headers.items()})
    required = service.required(peer)
    # N3: the device's name — the token's — so a client can say WHOSE
    # session it holds ("Connected to nas.local · Wolf's phone").
    device = ""
    if principal is not None and principal.token_id:
        row = await service.tokens.get(principal.token_id)
        device = str(row.get("name") or "") if row else ""
    return {
        "required": required,
        "authenticated": principal is not None,
        "via": principal.via if principal else "",
        "scope": principal.scope if principal else "",
        "expires_at": (principal.expires_at or None) if principal else None,
        "peer": peer,
        "device": device,
        # Half 2: so the sign-in page can point at the HTTPS address instead of dead-ending (D8.4, Rule 29).
        "tls_required": bool(service.tls_required),
        "https_url": service.https_url,
        "scheme": request.url.scheme,
        "plain_http_refused": service.tls_refused(peer, request.url.scheme),
    }


class LoginRequest(BaseModel):
    token: str = Field(..., description="An access token minted on this node (agnt_node_…)")


@router.post("/login")
async def access_login(request: Request, body: LoginRequest, response: Response) -> dict[str, Any]:
    """Exchange a token for a session cookie. A wrong token answers a uniform
    401 (never which part was wrong); guesses are rate-limited per peer."""
    service = _service(request)
    peer = _peer(request)
    # Half 2 (D8.3): the token would travel in the clear — refuse before reading it.
    # request.url.scheme is what uvicorn's proxy-headers middleware rewrote under
    # trust_proxy; a client-supplied X-Forwarded-Proto is deliberately NOT honoured here.
    if service.tls_refused(peer, request.url.scheme):
        await service.note_refusal(peer, "plain_http", path="/api/access/login")
        raise HTTPException(status_code=403, detail=service.plain_http_detail())
    if not await service.login_allowed(peer):
        await service.note_refusal(peer, "login_rate_limited", path="/api/access/login")
        raise HTTPException(status_code=429, detail="Too many sign-in attempts from this address. Wait a minute and try again.")
    result = await service.login(body.token.strip(), user_agent=request.headers.get("user-agent", ""))
    if result is None:
        await service.note_refusal(peer, "invalid_token", path="/api/access/login")
        raise HTTPException(status_code=401, detail="That token is not valid on this node. Tokens are minted where AgntSpace runs (Settings → Security → Remote access, or `agntspace access-token create`) and can be revoked there.")
    raw_session, row = result
    max_age = int(service.sessions.idle.total_seconds())
    response.set_cookie(
        key=service.cookie_name, value=raw_session, max_age=max_age, path="/",
        httponly=True, samesite="strict", secure=_secure_cookie(request),
    )
    await _emit(request, "remote_login", f"A remote sign-in from {peer or 'unknown'} opened a session ({row['scope']})", {"peer": peer, "token_id": row["token_id"], "session_id": row["id"], "scope": row["scope"]})
    return {"ok": True, "scope": row["scope"], "expires_at": row["expires_at"], "session_id": row["id"]}


@router.post("/logout")
async def access_logout(request: Request, response: Response) -> dict[str, Any]:
    service = _service(request)
    raw = service.cookie_from({k.lower(): v for k, v in request.headers.items()})
    ended = await service.logout(raw) if raw else False
    response.delete_cookie(key=service.cookie_name, path="/")
    if ended:
        await _emit(request, "remote_logout", f"A remote session from {_peer(request) or 'unknown'} was ended by its user", {"peer": _peer(request)}, importance="low")
    return {"ok": True, "ended": ended}


# ── tokens ───────────────────────────────────────────────────────────
class MintRequest(BaseModel):
    name: str = Field("", description="A label — which machine or person holds it")
    scope: str = Field("full", description="full | read_only")


@router.get("/tokens")
async def list_access_tokens(request: Request) -> dict[str, Any]:
    service = _service(request)
    rows = await service.tokens.list()
    return {"tokens": rows, "total": len(rows)}  # bounded by domain — never paginated


@router.post("/tokens")
async def mint_access_token(request: Request, body: MintRequest) -> dict[str, Any]:
    """The raw token is returned EXACTLY ONCE; only its hash is stored."""
    service = _service(request)
    minted = await service.tokens.create(name=body.name or "", scope=body.scope or "full")
    await _emit(request, "access_token_minted", f"An access token was minted for remote use ({minted.name or 'unnamed'}, {minted.scope})", {"token_id": minted.token_id, "name": minted.name, "scope": minted.scope, "peer": _peer(request)}, importance="high")
    return {"id": minted.token_id, "name": minted.name, "scope": minted.scope, "created_at": minted.created_at, "raw_token": minted.raw_token, "note": "Save this token now — it is NOT retrievable later."}


@router.delete("/tokens/{token_id}")
async def revoke_access_token(request: Request, token_id: str) -> dict[str, Any]:
    """Revoke a token and end every session it opened — the count says the
    revoke had real effect."""
    service = _service(request)
    out = await service.revoke_token(token_id)
    await _emit(request, "access_token_revoked", f"An access token was revoked ({out['sessions_closed']} session(s) ended)", {"token_id": token_id, **out, "peer": _peer(request)}, importance="high")
    return {"id": token_id, **out}


# ── sessions ─────────────────────────────────────────────────────────
@router.get("/sessions")
async def list_access_sessions(request: Request) -> dict[str, Any]:
    service = _service(request)
    rows = await service.sessions.list()
    return {"sessions": rows, "total": len(rows)}  # bounded by domain — never paginated


@router.delete("/sessions/{session_id}")
async def end_access_session(request: Request, session_id: str) -> dict[str, Any]:
    service = _service(request)
    ended = await service.sessions.revoke(session_id)
    if not ended:
        raise HTTPException(status_code=404, detail={"error": "unknown_session", "message": f"No live session {session_id!r}."})
    await _emit(request, "remote_session_ended", "A remote session was ended from Settings", {"session_id": session_id, "peer": _peer(request)})
    return {"ended": session_id}


# ── TLS with a remote name (half 2, D8) ───────────────────────────────
def _app_dir(request: Request) -> Path | None:
    """The app home the certificate lives under. Tests set ``settings.app_dir``
    to a temp dir; production's ``Settings.app_dir`` is ``app_home()``."""
    value = getattr(getattr(request.app.state, "settings", None), "app_dir", None)
    return Path(value) if value else None


def _https_port(request: Request) -> int:
    from agntspace.infra.tls import DEFAULT_HTTPS_PORT

    return int(getattr(getattr(request.app.state, "settings", None), "addin_https_port", DEFAULT_HTTPS_PORT) or DEFAULT_HTTPS_PORT)


def _tls_status(request: Request, service: Any) -> dict[str, Any]:
    from agntspace.infra.tls import certificate_info

    settings = getattr(request.app.state, "settings", None)
    listener = getattr(request.app.state, "https_listener", None)
    return {
        "enabled": bool(service.tls_required),
        "names": list(getattr(settings, "tls_names", []) or []),
        "https_url": service.https_url,
        "port": _https_port(request),
        "certificate": certificate_info(_app_dir(request)),
        "listener": listener.status() if listener is not None and hasattr(listener, "status") else None,
        "ca_download_path": "/api/access/ca.crt",
    }


@router.get("/ca.crt")
async def access_ca_cert(request: Request) -> Response:
    """The node's certificate authority as PEM (D8.4). Public by definition —
    a device that has never seen this node needs it BEFORE it can present
    anything, so the gate exempts this path. The fingerprint to compare it
    against is what `agntspace tls status` prints on the node."""
    from agntspace.infra.tls import tls_paths

    paths = tls_paths(_app_dir(request))
    if not paths.ca_cert.is_file():
        raise HTTPException(status_code=404, detail="This node has not issued a certificate authority yet — it is created the first time the HTTPS listener starts.")
    pem = await asyncio.to_thread(paths.ca_cert.read_bytes)
    return Response(
        content=pem, media_type="application/x-x509-ca-cert",
        headers={"Content-Disposition": 'attachment; filename="agntspace-ca.crt"', "Cache-Control": "no-store"},
    )


@router.get("/tls")
async def access_tls_status(request: Request) -> dict[str, Any]:
    """Whether this node serves TLS to remote peers, under which names, on what
    address, with which CA fingerprint — the same answer the CLI prints."""
    return _tls_status(request, _service(request))


class TlsNamesRequest(BaseModel):
    names: list[str] = Field(default_factory=list, description="Hostnames / IP addresses this node is reached by. Empty = loopback only (stop serving TLS to remote peers).")


@router.put("/tls")
async def access_tls_set(request: Request, body: TlsNamesRequest) -> dict[str, Any]:
    """D8.6 — validate → write ``[server] tls_names`` → re-issue the leaf →
    restart the HTTPS listener on it → update the live rule → event. If the
    listener cannot restart, the rule is NOT switched on (that would lock
    every remote peer out with nothing to switch to) and the answer says so."""
    from agntspace.infra.tls import ensure_certificate, https_url_for, validate_names

    service = _service(request)
    try:
        names = validate_names(body.names)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    svc = getattr(request.app.state, "settings_service", None)
    if svc is None or not hasattr(svc, "set_value"):
        raise HTTPException(status_code=503, detail="Settings are not writable on this node, so the certificate names cannot be saved.")
    await asyncio.to_thread(svc.set_value, "server", "tls_names", names)
    settings = getattr(request.app.state, "settings", None)
    if settings is not None:
        try:
            settings.tls_names = names
        except Exception:  # noqa: BLE001 — a frozen settings object still has the file
            log.debug("settings.tls_names could not be updated in place", exc_info=True)
    paths = await asyncio.to_thread(ensure_certificate, _app_dir(request), names)
    listener = getattr(request.app.state, "https_listener", None)
    restarted = False
    if listener is not None and hasattr(listener, "restart"):
        try:
            await listener.restart(paths.cert, paths.key)
            restarted = True
        except Exception as exc:  # noqa: BLE001
            log.warning("tls: listener restart failed after re-issue", exc_info=True)
            raise HTTPException(
                status_code=503,
                detail=f"The certificate was issued and the names are saved, but the HTTPS listener could not restart on it ({exc}). Remote peers keep the previous rule until AgntSpace is restarted.",
            ) from None
    https_url = https_url_for(names, _https_port(request))
    service.set_tls(bool(names), https_url)
    await _emit(
        request, "tls_names_changed",
        (f"This AgntSpace now serves HTTPS to remote peers as {https_url}" if names else "This AgntSpace stopped serving TLS to remote peers (loopback names only)"),
        {"names": names, "https_url": https_url, "listener_restarted": restarted}, importance="high",
    )
    status = _tls_status(request, service)
    status["restarted"] = restarted
    return status


# ── device pairing (N1, 2026-09-08; tasks/plan-node-pairing.md) ───────────────
def _node_address(request: Request, service: Any) -> tuple[str, bool]:
    """Where a device reaches this node: the HTTPS address when TLS is served,
    else a best-effort LAN guess (flagged, so the screen offers to edit it) —
    the request's own base URL is 127.0.0.1 on the node and useless to a phone."""
    if service.https_url:
        return service.https_url, False
    settings = getattr(request.app.state, "settings", None)
    port = int(getattr(settings, "port", 8000) or 8000)
    host = ""
    try:
        import socket

        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("192.0.2.1", 9))  # TEST-NET; nothing is sent
            host = probe.getsockname()[0]
        finally:
            probe.close()
    except Exception:  # noqa: BLE001
        host = ""
    if not host or host.startswith("127."):
        return f"http://{request.url.hostname or '127.0.0.1'}:{port}", True
    return f"http://{host}:{port}", True


def _fingerprint_prefix(request: Request) -> tuple[str, str]:
    from agntspace.infra.tls import certificate_info

    fp = str(certificate_info(_app_dir(request)).get("ca_fingerprint_sha256") or "")
    return fp, fp.replace(":", "")[:16].lower()


class PairingCreateRequest(BaseModel):
    label: str = Field("", description="What the owner calls the device they are about to pair (optional)")
    scope: str = Field("full", pattern="^(full|read_only)$")


@router.post("/pairings")
async def create_device_pairing(request: Request, body: PairingCreateRequest) -> dict[str, Any]:
    """A short code (shown once) that admits one device, once, for a few
    minutes — the default way in for a person who will not paste a token."""
    service = _service(request)
    if service.pairings is None:
        raise HTTPException(status_code=503, detail="Device pairing is not available on this node.")
    row, code = await service.create_pairing(scope=body.scope, label=body.label, created_by=_peer(request))
    address, guessed = _node_address(request, service)
    fp_full, fp16 = _fingerprint_prefix(request)
    from agntspace.security.pairing_devices import format_code

    pair_url = f"{address}/pair#{code}" + (f"&fp={fp16}" if fp16 else "")
    await _emit(request, "device_pairing_created", f"A device pairing code was created ({row['scope']}, {body.label or 'unnamed device'})", {"pairing_id": row["id"], "scope": row["scope"], "label": row["label"], "expires_at": row["expires_at"], "peer": _peer(request)})
    return {
        "id": row["id"], "code": format_code(code), "scope": row["scope"], "label": row["label"],
        "expires_at": row["expires_at"], "pair_url": pair_url, "address": address, "address_guessed": guessed,
        "ca_fingerprint_sha256": fp_full, "ca_download_path": "/api/access/ca.crt",
        "note": "The code is shown once. Scan the QR or open the link on the other device, or type the code at /pair there.",
    }


@router.get("/pairings")
async def list_device_pairings(request: Request) -> dict[str, Any]:
    service = _service(request)
    if service.pairings is None:
        return {"pairings": [], "total": 0}
    rows = await service.pairings.list_active()
    return {"pairings": rows, "total": len(rows)}


@router.delete("/pairings/{pairing_id}")
async def cancel_device_pairing(request: Request, pairing_id: str) -> dict[str, Any]:
    service = _service(request)
    if service.pairings is None:
        raise HTTPException(status_code=503, detail="Device pairing is not available on this node.")
    ok = await service.pairings.cancel(pairing_id)
    if not ok:
        raise HTTPException(status_code=404, detail="No pending pairing with that id — it was used, cancelled, or has expired.")
    await _emit(request, "device_pairing_cancelled", "A device pairing code was cancelled before use", {"pairing_id": pairing_id, "peer": _peer(request)}, importance="low")
    return {"id": pairing_id, "cancelled": True}


class PairRequest(BaseModel):
    code: str = Field(..., description="The code shown on the node (XXXX-XXXX)")
    device_label: str = Field("", description="What to call this device in the node's token list")
    device_kind: str = Field("browser", pattern="^(browser|cli|desktop|machine)$")


@router.post("/pair")
async def pair_device(request: Request, body: PairRequest, response: Response) -> dict[str, Any]:
    """Redeem a pairing code (reachable without a credential — it IS the
    credential). A browser is signed in by the cookie this sets; a CLI or the
    desktop app gets the token once, with the CA it should verify against
    the fingerprint the pairing link carried (D2/D3)."""
    service = _service(request)
    peer = _peer(request)
    if service.tls_refused(peer, request.url.scheme):
        await service.note_refusal(peer, "plain_http", path="/api/access/pair")
        raise HTTPException(status_code=403, detail=service.plain_http_detail())
    if not await service.login_allowed(peer):
        await service.note_refusal(peer, "login_rate_limited", path="/api/access/pair")
        raise HTTPException(status_code=429, detail="Too many attempts from this address. Wait a minute and try again.")
    result = await service.pair(body.code, device_label=body.device_label, device_kind=body.device_kind, user_agent=request.headers.get("user-agent", ""))
    if result is None:
        await service.note_refusal(peer, "invalid_pairing_code", path="/api/access/pair")
        raise HTTPException(status_code=401, detail="That pairing code is not valid: wrong, expired, cancelled, or already used. Ask for a new one where AgntSpace runs (Settings → Security → Remote access → Pair a device).")
    await _emit(request, "device_paired", f"A device was paired: {result['device_label']} ({result['device_kind']}, {result['scope']})", {"pairing_id": result["pairing_id"], "token_id": result["token_id"], "device_label": result["device_label"], "device_kind": result["device_kind"], "scope": result["scope"], "peer": peer}, importance="high")
    out: dict[str, Any] = {"ok": True, "scope": result["scope"], "device_label": result["device_label"], "token_id": result["token_id"]}
    if result["device_kind"] == "browser":
        max_age = int(service.sessions.idle.total_seconds())
        response.set_cookie(key=service.cookie_name, value=result["raw_session"], max_age=max_age, path="/", httponly=True, samesite="strict", secure=_secure_cookie(request))
        out["session_id"] = result["session_id"]
        return out
    from agntspace.infra.tls import tls_paths

    fp_full, _ = _fingerprint_prefix(request)
    paths = tls_paths(_app_dir(request))
    out["raw_token"] = result["raw_token"]
    out["ca_fingerprint_sha256"] = fp_full
    out["ca_pem"] = paths.ca_cert.read_text(encoding="utf-8") if paths.ca_cert.is_file() else ""
    out["note"] = "The token is returned once. Verify ca_pem against the fingerprint your pairing link carried before trusting it."
    return out

# ── the desktop app's account (2026-12-05) ───────────────────────────
_DESKTOP_ACCOUNT_EVENTS: dict[str, tuple[str, str, str]] = {
    # event → (activity action, summary template, importance)
    "signed_in": ("desktop_account_signed_in", "The desktop app was signed in to the agntspace.com account {account}", "high"),
    "signed_out": ("desktop_account_signed_out", "The desktop app was signed out of the agntspace.com account {account}", "high"),
    "session_ended": ("desktop_account_session_ended", "agntspace.com ended the desktop app's session for {account}; it asks to sign in again", "high"),
}


class DesktopAccountEvent(BaseModel):
    event: str = Field(..., pattern="^(signed_in|signed_out|session_ended)$")
    account: str = Field("", max_length=120, description="The account's display label (its email)")
    at: str = Field("", max_length=40, description="When it happened, ISO 8601 (the app may report it after a restart)")
    reason: str = Field("", max_length=40, description="For session_ended: the server's reason code")


@router.post("/desktop-account")  # ui-exempt:external-client — the desktop app (desktop/electron/main.ts) reports its account sign-in and sign-out
async def desktop_account_event(request: Request, body: DesktopAccountEvent) -> dict[str, Any]:
    """The desktop app signs in to an agntspace.com account in the browser,
    before this server is running, so it reports the sign-in here once the
    server answers, and the sign-out before it relaunches. The agent then knows
    the person signed in or out (Rule 13). Nothing is stored here: the account
    session lives in the desktop app's keychain and on agntspace.com."""
    action, template, importance = _DESKTOP_ACCOUNT_EVENTS[body.event]
    account = body.account.strip() or "(no label)"
    await _emit(request, action, template.format(account=account), {"account": account, "at": body.at, "reason": body.reason, "peer": _peer(request)}, importance=importance)
    return {"ok": True, "recorded": action}
