"""Microsoft 365 / Graph OAuth 2.0 — device-code flow (Phase 1).

Authenticates against Microsoft Graph to reach a user's M365 **cloud**
mailbox directly — reachable from New Outlook, Classic Outlook, the web,
or mobile, since it talks to the cloud, not a desktop COM surface. This
is the "portable second track" the COM `outlook-import` plugin can't be:
New Outlook has no COM/MAPI interface.

Built directly on httpx + the existing encrypted ``CredentialStore`` —
mirrors ``integrations/google_oauth.py`` (no ``msal`` dependency; same
raw-httpx posture as the rest of the project).

Device-code flow (no localhost redirect — ideal for a local-first server):

1. ``start_device_flow()`` → POST ``/devicecode`` → returns the user-facing
   ``user_code`` + ``verification_uri`` ("go to microsoft.com/devicelogin,
   enter ABC-DEF") and persists the in-flight ``device_code`` so polling can
   resume across requests.
2. The UI/CLI polls ``poll_device_token()`` → POST ``/token`` with the
   device-code grant. While the user hasn't finished consenting, Microsoft
   returns HTTP 400 ``authorization_pending``; on success HTTP 200 with the
   token set. On success the access + refresh tokens are persisted (encrypted)
   and the pending state cleared.
3. ``ensure_access_token()`` refreshes automatically within 60s of expiry.

App-registration model (both supported, per plan-m365-graph-mail-ingest.md):
- **BYO (secure default):** user registers their own Azure app, calls
  ``configure_client(client_id, tenant_id)``. Their tenant, their identity;
  AgntSpace stores only encrypted tokens.
- **Shared (one-click):** a maintainer-supplied multi-tenant ``_SHARED_CLIENT_ID``.
  EMPTY until Phase 5 — a deliberate LOUD placeholder. Resolution order:
  BYO config → shared constant → unconfigured.

Scope ``offline_access Mail.Read`` — delegated (acts as the user, reads only
their mailbox, no admin consent). ``offline_access`` yields a refresh token.

Storage (encrypted via ``CredentialStore``):
- ``m365_mail_client`` — BYO client_id + tenant_id (public for a device-code
  public client, but kept in the same encrypted store for one mechanism).
- ``m365_mail`` — ``{access_token, refresh_token, expires_at, scopes,
  token_type, client_id, tenant}``.
- ``m365_mail_device_pending`` — in-flight ``{device_code, user_code,
  verification_uri, interval, expires_at, tenant, client_id}``; cleared on
  success/expiry/decline.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

import httpx

log = logging.getLogger(__name__)

# Microsoft identity platform endpoints (tenant-parameterized). Stable;
# documented at https://learn.microsoft.com/azure/active-directory/develop/v2-oauth2-device-code
_LOGIN_BASE = "https://login.microsoftonline.com"
_DEVICECODE_PATH = "/oauth2/v2.0/devicecode"
_TOKEN_PATH = "/oauth2/v2.0/token"
_DEVICE_CODE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"

# Delegated, read-only. offline_access → refresh token.
#
# `Calendars.Read` added 2026-07-27 for the Outlook calendar sync (Calendar v2
# P4). READ-only on purpose, matching the Google connection's posture: nothing
# in AgntSpace writes back to a connected calendar.
#
# **An already-connected account does NOT gain the new scope.** Microsoft
# issues a refresh token against the scopes the user consented to, and a
# refresh returns those same scopes — so a mailbox connected before this
# change can refresh forever and still be denied on every calendar call.
# `has_scope()` below exists so that shows up as "reconnect to grant calendar
# access", not as a mystery 403.
# B4 (2026-09-06): Mail.ReadWrite (drafts, read/unread, move) + Mail.Send
# (send / reply) join the ask. A token minted before that carries neither;
# `GraphMailAccount` checks `has_scope` first and the caller renders a
# "reconnect to grant Mail.Send" refusal — never a silent fall-through.
# User.Read is what `/me` needs to resolve the MAILBOX ADDRESS the account
# is shown and addressed by; a token without it (every pre-B4 token) leaves
# the address empty and the id (`m365`) stands in — never a guessed address.
_SCOPE = "offline_access User.Read Mail.Read Mail.ReadWrite Mail.Send Calendars.Read"
DEFAULT_SCOPES = tuple(_SCOPE.split())
MAIL_SEND_SCOPE = "Mail.Send"
MAIL_WRITE_SCOPE = "Mail.ReadWrite"
# The scope a calendar read needs — named once so the importer, the route and
# the UI all test the same string.
CALENDAR_SCOPE = "Calendars.Read"

# `common` works for personal Outlook.com + work/school M365 (multi-tenant).
_DEFAULT_TENANT = "common"

# Shared multi-tenant Azure app client_id. EMPTY = the maintainer has NOT yet
# registered the shared app (plan-m365-graph-mail-ingest.md Phase 5). Until it
# is filled, the shared one-click path is unavailable and users MUST register
# their own app (BYO). Deliberate LOUD placeholder — never let the shared path
# silently appear "ready".
_SHARED_CLIENT_ID = ""

# CredentialStore keys.
_CLIENT_KEY = "m365_mail_client"
_TOKEN_KEY = "m365_mail"
_DEVICE_PENDING_KEY = "m365_mail_device_pending"
# Multi-account registry — {slug: {label, tenant, added_at}}. The single Azure
# app (``_CLIENT_KEY``) backs every account; ``tenant=common`` lets each account
# be ANY Microsoft account (personal or work). A NULL/``"default"`` slug maps to
# the legacy single-account keys above, so pre-multi-account installs (and the
# existing 42 single-account tests) keep working untouched.
_ACCOUNTS_KEY = "m365_mail_accounts"

# Reserved slug for the legacy single-account token (the ``_TOKEN_KEY`` /
# ``_DEVICE_PENDING_KEY`` pair). ``None`` and this slug both resolve to those
# keys, so a pre-existing connection surfaces in ``list_accounts()`` as one
# named "default" account without any migration.
DEFAULT_ACCOUNT_SLUG = "default"

# Slug shape: lowercase alnum + single dashes, 1-40 chars. Keeps credential-store
# keys simple + filesystem-safe (per-account state files derive from the slug).
import re as _re  # noqa: E402

_SLUG_RE = _re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def slugify_account(value: str) -> str:
    """Best-effort slug for an account label. Lowercase, alnum + dashes."""
    s = _re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return s[:40] or DEFAULT_ACCOUNT_SLUG


def is_valid_account_slug(slug: str) -> bool:
    return bool(slug) and len(slug) <= 40 and bool(_SLUG_RE.match(slug))


def _now_utc() -> datetime:
    return datetime.now(UTC)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


class M365GraphOAuthError(Exception):
    """OAuth flow error — missing client config, failed device-code start,
    no refresh token, terminal token-poll error, etc."""


# ── pure helpers (testable without httpx) ────────────────────────────


def parse_device_code_response(payload: dict) -> dict:
    """Extract the device-code fields from the ``/devicecode`` response.

    Pure. Tolerates missing fields with sane defaults so a malformed
    response surfaces as "missing device_code/user_code" upstream rather
    than a KeyError.
    """
    if not isinstance(payload, dict):
        payload = {}
    try:
        interval = int(payload.get("interval", 5) or 5)
    except (TypeError, ValueError):
        interval = 5
    try:
        expires_in = int(payload.get("expires_in", 900) or 900)
    except (TypeError, ValueError):
        expires_in = 900
    return {
        "device_code": str(payload.get("device_code", "") or ""),
        "user_code": str(payload.get("user_code", "") or ""),
        # Microsoft sometimes sends verification_uri_complete; prefer the plain one.
        "verification_uri": str(
            payload.get("verification_uri", "")
            or payload.get("verification_url", "")
            or "https://microsoft.com/devicelogin"
        ),
        "interval": max(1, interval),
        "expires_in": max(1, expires_in),
        "message": str(payload.get("message", "") or ""),
    }


def classify_token_poll(status_code: int, payload: dict) -> tuple[str, dict]:
    """Classify a device-code ``/token`` poll response. Pure.

    Microsoft returns HTTP 400 ``{"error": "authorization_pending"}`` while
    the user hasn't finished consenting, and HTTP 200 with the token set on
    success. Returns ``(status, data)`` where status is one of:
    ``connected`` | ``pending`` | ``slow_down`` | ``declined`` | ``expired``
    | ``error``.
    """
    if not isinstance(payload, dict):
        payload = {}
    if status_code == 200 and payload.get("access_token"):
        return ("connected", payload)
    err = str(payload.get("error", "") or "")
    desc = str(payload.get("error_description", "") or "")
    if err == "authorization_pending":
        return ("pending", {})
    if err == "slow_down":
        return ("slow_down", {})
    if err == "authorization_declined":
        return ("declined", {"error_description": desc})
    if err in ("expired_token", "code_expired"):
        return ("expired", {"error_description": desc})
    # Unknown error, or 200-without-token: terminal.
    return ("error", {"error": err or "unknown", "error_description": desc})


# ── client ───────────────────────────────────────────────────────────


class M365GraphOAuth:
    """Device-code OAuth flow + encrypted token store for Microsoft Graph.

    Inject ``http_client`` (an ``httpx.AsyncClient`` with a
    ``httpx.MockTransport``) in tests; production lazily creates one per call.
    """

    def __init__(
        self,
        credential_store=None,
        *,
        scopes: tuple[str, ...] = DEFAULT_SCOPES,
        http_client: httpx.AsyncClient | None = None,
        login_base: str = _LOGIN_BASE,
    ) -> None:
        self._creds = credential_store
        self._scopes = tuple(scopes)
        self._http_client = http_client
        self._login_base = login_base.rstrip("/")

    # ── client (httpx) ─────────────────────────────────────────────────

    def _make_client(self) -> tuple[httpx.AsyncClient, bool]:
        """Return ``(client, should_close)``. An injected override is reused
        and NOT closed; a real client is created per call and closed."""
        if self._http_client is not None:
            return self._http_client, False
        return httpx.AsyncClient(timeout=30.0), True

    def _devicecode_url(self, tenant: str) -> str:
        return f"{self._login_base}/{tenant}{_DEVICECODE_PATH}"

    def _token_url(self, tenant: str) -> str:
        return f"{self._login_base}/{tenant}{_TOKEN_PATH}"

    # ── app-registration resolution ────────────────────────────────────

    def is_shared_app_available(self) -> bool:
        """True once a maintainer has registered the shared multi-tenant app."""
        return bool(_SHARED_CLIENT_ID)

    def _resolve_client(self) -> tuple[str, str, str | None]:
        """Resolve ``(client_id, tenant, source)``. BYO wins; then shared;
        then unconfigured (``("", "common", None)``)."""
        if self._creds is not None:
            try:
                data = self._creds.get(_CLIENT_KEY) or {}
            except Exception:  # noqa: BLE001
                data = {}
            cid = str(data.get("client_id", "") or "").strip()
            if cid:
                tenant = str(data.get("tenant_id", "") or "").strip() or _DEFAULT_TENANT
                return (cid, tenant, "byo")
        if _SHARED_CLIENT_ID:
            return (_SHARED_CLIENT_ID, _DEFAULT_TENANT, "shared")
        return ("", _DEFAULT_TENANT, None)

    def is_client_configured(self) -> bool:
        return bool(self._resolve_client()[0])

    def configure_client(self, client_id: str, tenant_id: str = _DEFAULT_TENANT) -> None:
        """Persist a BYO Azure app registration (client_id + tenant_id).

        For a device-code public client there is NO client_secret. The user
        gets these from the Azure portal (App registrations → Overview →
        Application (client) ID + Directory (tenant) ID)."""
        if self._creds is None:
            raise M365GraphOAuthError("credential store not configured")
        cid = (client_id or "").strip()
        if not cid:
            raise M365GraphOAuthError("client_id is required")
        tenant = (tenant_id or _DEFAULT_TENANT).strip() or _DEFAULT_TENANT
        self._creds.set(_CLIENT_KEY, {"client_id": cid, "tenant_id": tenant})

    # ── per-account key resolution + registry ──────────────────────────

    @staticmethod
    def _is_default_slug(slug: str | None) -> bool:
        """``None`` / ``""`` / ``"default"`` all mean the legacy single-account
        keys — so a pre-multi-account connection keeps working as the
        ``"default"`` account with zero migration."""
        return not slug or slug == DEFAULT_ACCOUNT_SLUG

    def _token_key(self, slug: str | None) -> str:
        if self._is_default_slug(slug):
            return _TOKEN_KEY
        return f"{_TOKEN_KEY}_acct_{slug}"

    def _pending_key(self, slug: str | None) -> str:
        if self._is_default_slug(slug):
            return _DEVICE_PENDING_KEY
        return f"{_DEVICE_PENDING_KEY}_acct_{slug}"

    def _accounts_registry(self) -> dict:
        if self._creds is None:
            return {}
        try:
            reg = self._creds.get(_ACCOUNTS_KEY) or {}
        except Exception:  # noqa: BLE001
            return {}
        return reg if isinstance(reg, dict) else {}

    def register_account(self, slug: str, label: str = "", tenant: str = "") -> str:
        """Register (idempotent) a named account in the registry. Returns the
        normalized slug. No token yet — that comes from the device flow."""
        if self._creds is None:
            raise M365GraphOAuthError("credential store not configured")
        slug = (slug or "").strip().lower()
        if not is_valid_account_slug(slug):
            raise M365GraphOAuthError(
                f"invalid account slug {slug!r} — use lowercase letters, digits, dashes"
            )
        if slug == DEFAULT_ACCOUNT_SLUG:
            # The default account is implicit (legacy keys) — no registry row.
            return slug
        reg = self._accounts_registry()
        row = reg.get(slug) if isinstance(reg.get(slug), dict) else {}
        reg[slug] = {
            "label": (label or row.get("label") or slug).strip(),
            "tenant": (tenant or row.get("tenant") or _DEFAULT_TENANT).strip(),
            "added_at": row.get("added_at") or _iso(_now_utc()),
        }
        self._creds.set(_ACCOUNTS_KEY, reg)
        return slug

    def list_accounts(self) -> list[dict]:
        """All accounts (registry + the implicit legacy ``default``), each with
        ``{slug, label, tenant, connected}``. Sorted: default first, then by
        slug. The implicit default appears only if it holds a token."""
        out: list[dict] = []
        # Implicit default account (legacy keys) — surface only when connected,
        # so a fresh multi-account install doesn't show a phantom "default".
        if self.is_connected(DEFAULT_ACCOUNT_SLUG):
            tok = (self._creds.get(_TOKEN_KEY) if self._creds else None) or {}
            out.append({
                "slug": DEFAULT_ACCOUNT_SLUG,
                "label": "Default",
                "tenant": str(tok.get("tenant", _DEFAULT_TENANT) or _DEFAULT_TENANT),
                "connected": True,
            })
        for slug, row in sorted(self._accounts_registry().items()):
            if slug == DEFAULT_ACCOUNT_SLUG:
                continue
            row = row if isinstance(row, dict) else {}
            out.append({
                "slug": slug,
                "label": str(row.get("label") or slug),
                "tenant": str(row.get("tenant") or _DEFAULT_TENANT),
                "connected": self.is_connected(slug),
            })
        return out

    def connected_account_slugs(self) -> list[str]:
        """Slugs of accounts that currently hold a usable token."""
        return [a["slug"] for a in self.list_accounts() if a["connected"]]

    def any_connected(self) -> bool:
        return bool(self.connected_account_slugs())

    def remove_account(self, slug: str) -> None:
        """Disconnect + drop a named account from the registry. The implicit
        ``default`` account can be disconnected but not removed from a registry
        (it has no registry row)."""
        self.disconnect(slug)
        if self._is_default_slug(slug) or self._creds is None:
            return
        reg = self._accounts_registry()
        if slug in reg:
            del reg[slug]
            self._creds.set(_ACCOUNTS_KEY, reg)

    # ── connection state ───────────────────────────────────────────────

    def is_connected(self, slug: str | None = None) -> bool:
        """True when the given account (default if omitted) holds a refresh token."""
        if self._creds is None:
            return False
        try:
            tok = self._creds.get(self._token_key(slug)) or {}
        except Exception:  # noqa: BLE001
            return False
        return bool(tok.get("refresh_token"))

    def granted_scopes(self, slug: str | None = None) -> list[str]:
        """The scopes this account's stored token was actually issued for.

        Not the same as ``DEFAULT_SCOPES``: that is what we ASK for on the
        next connect, while this is what the user has already consented to.
        The two diverge whenever the requested set grows (as it did when
        ``Calendars.Read`` was added), and the divergence is invisible until
        a call 403s.
        """
        if self._creds is None:
            return []
        try:
            tok = self._creds.get(self._token_key(slug)) or {}
        except Exception:  # noqa: BLE001
            return []
        scopes = tok.get("scopes") or []
        return [str(s) for s in scopes] if isinstance(scopes, list) else []

    def has_scope(self, scope: str, slug: str | None = None) -> bool:
        """True when this account's token carries ``scope``.

        Case-insensitive: Microsoft echoes scopes back in the token response
        with inconsistent casing (and often fully-qualified, e.g.
        ``https://graph.microsoft.com/Calendars.Read``), so a naive `in` test
        against the bare name reports a false negative and sends a
        correctly-connected user round the reconnect loop for nothing.
        """
        wanted = (scope or "").strip().lower()
        if not wanted:
            return False
        for granted in self.granted_scopes(slug):
            g = granted.strip().lower()
            if g == wanted or g.rsplit("/", 1)[-1] == wanted:
                return True
        return False

    def disconnect(self, slug: str | None = None) -> None:
        """Forget one account's tokens + in-flight device flow. BYO client
        config stays so a re-connect doesn't require re-pasting it."""
        if self._creds is None:
            return
        for key in (self._token_key(slug), self._pending_key(slug)):
            try:
                self._creds.delete(key)
            except Exception:  # noqa: BLE001
                log.debug("m365: delete %s failed", key, exc_info=True)

    def auth_status(self, slug: str | None = None) -> dict:
        """Current auth state for one account (default if omitted). No Graph
        call. Drives the panel/CLI.

        ``state`` ∈ ``not_configured`` | ``connected`` | ``pending`` |
        ``disconnected``. Carries ``slug`` so multi-account callers can tell
        which account this is.
        """
        cid, tenant, source = self._resolve_client()
        eff_slug = DEFAULT_ACCOUNT_SLUG if self._is_default_slug(slug) else slug
        if not cid:
            return {
                "state": "not_configured",
                "client_source": None,
                "slug": eff_slug,
                "shared_available": self.is_shared_app_available(),
            }
        if self.is_connected(slug):
            return {
                "state": "connected",
                "client_source": source,
                "tenant": tenant,
                "slug": eff_slug,
            }
        pending = (self._creds.get(self._pending_key(slug)) if self._creds else None) or {}
        if pending.get("device_code") and not self._pending_expired(pending):
            return {
                "state": "pending",
                "client_source": source,
                "tenant": tenant,
                "slug": eff_slug,
                "user_code": pending.get("user_code", ""),
                "verification_uri": pending.get("verification_uri", ""),
            }
        return {
            "state": "disconnected",
            "client_source": source,
            "tenant": tenant,
            "slug": eff_slug,
            "shared_available": self.is_shared_app_available(),
        }

    def accounts_status(self) -> dict:
        """Overall multi-account view for the panel: per-account states + a
        roll-up. ``overall`` ∈ ``not_configured`` | ``connected`` (≥1 account)
        | ``pending`` (a flow in flight, none connected) | ``disconnected``."""
        cid, _tenant, _source = self._resolve_client()
        if not cid:
            return {
                "overall": "not_configured",
                "accounts": [],
                "shared_available": self.is_shared_app_available(),
            }
        accounts = self.list_accounts()
        if any(a["connected"] for a in accounts):
            overall = "connected"
        else:
            # No connected account — is a flow pending for default or any named?
            st = self.auth_status(DEFAULT_ACCOUNT_SLUG)
            overall = "pending" if st.get("state") == "pending" else "disconnected"
        return {
            "overall": overall,
            "accounts": accounts,
            "connected_count": sum(1 for a in accounts if a["connected"]),
        }

    @staticmethod
    def _pending_expired(pending: dict) -> bool:
        try:
            exp = datetime.fromisoformat(str(pending.get("expires_at", "")))
        except (TypeError, ValueError):
            return True
        return exp <= _now_utc()

    # ── device-code flow ───────────────────────────────────────────────

    async def start_device_flow(self, slug: str | None = None) -> dict:
        """Begin the device-code flow for one account (default if omitted).
        Persists the in-flight state under that account's pending key and
        returns the user-facing ``{user_code, verification_uri, interval,
        expires_in, message, slug}``. A non-default named slug is auto-registered
        so it surfaces in ``list_accounts()`` immediately (even before it
        connects)."""
        cid, tenant, _source = self._resolve_client()
        if not cid:
            raise M365GraphOAuthError(
                "Microsoft 365 app not configured. Register your own Azure app "
                "(client_id + tenant_id) or use the shared app once available."
            )
        if not self._is_default_slug(slug):
            # Honor a pre-registered per-account tenant (e.g. "organizations" to
            # force work/school accounts and dodge the personal-MSA-with-same-email
            # trap) over the client default; fall back to the client tenant.
            reg = self._accounts_registry()
            norm = (slug or "").strip().lower()
            row = reg.get(norm) if isinstance(reg.get(norm), dict) else {}
            acct_tenant = str(row.get("tenant") or "").strip()
            if acct_tenant and acct_tenant != _DEFAULT_TENANT:
                tenant = acct_tenant
            # Auto-register so the panel shows it as "pending" (preserve label).
            self.register_account(slug, label=str(row.get("label") or slug), tenant=tenant)
        body = {"client_id": cid, "scope": " ".join(self._scopes)}
        client, should_close = self._make_client()
        try:
            r = await client.post(self._devicecode_url(tenant), data=body)
        except Exception as exc:  # noqa: BLE001
            raise M365GraphOAuthError(f"device-code start failed: {exc}") from exc
        finally:
            if should_close:
                await client.aclose()

        if r.status_code != 200:
            raise M365GraphOAuthError(
                f"device-code start failed: HTTP {r.status_code} {r.text[:200]}"
            )
        parsed = parse_device_code_response(r.json())
        if not parsed["device_code"] or not parsed["user_code"]:
            raise M365GraphOAuthError(
                f"device-code response missing fields: {r.text[:200]}"
            )

        if self._creds is not None:
            self._creds.set(
                self._pending_key(slug),
                {
                    "device_code": parsed["device_code"],
                    "user_code": parsed["user_code"],
                    "verification_uri": parsed["verification_uri"],
                    "interval": parsed["interval"],
                    "expires_at": _iso(
                        _now_utc() + timedelta(seconds=parsed["expires_in"])
                    ),
                    "tenant": tenant,
                    "client_id": cid,
                },
            )
        message = parsed["message"] or (
            f"Go to {parsed['verification_uri']} and enter code {parsed['user_code']}"
        )
        return {
            "user_code": parsed["user_code"],
            "verification_uri": parsed["verification_uri"],
            "interval": parsed["interval"],
            "expires_in": parsed["expires_in"],
            "message": message,
            "slug": DEFAULT_ACCOUNT_SLUG if self._is_default_slug(slug) else slug,
        }

    async def poll_device_token(self, slug: str | None = None) -> dict:
        """Poll once for the device-code token for one account (default if
        omitted). Returns ``{status, ...}`` where status ∈ ``connected`` |
        ``pending`` | ``slow_down`` | ``declined`` | ``expired`` | ``error`` |
        ``no_pending``. On ``connected`` the token is persisted under that
        account's token key."""
        if self._creds is None:
            raise M365GraphOAuthError("credential store not configured")
        pending_key = self._pending_key(slug)
        pending = self._creds.get(pending_key) or {}
        device_code = pending.get("device_code")
        if not device_code:
            return {"status": "no_pending"}
        if self._pending_expired(pending):
            self._creds.delete(pending_key)
            return {"status": "expired"}

        cid = pending.get("client_id", "")
        tenant = pending.get("tenant", _DEFAULT_TENANT)
        body = {
            "grant_type": _DEVICE_CODE_GRANT,
            "client_id": cid,
            "device_code": device_code,
        }
        client, should_close = self._make_client()
        try:
            r = await client.post(self._token_url(tenant), data=body)
        except Exception as exc:  # noqa: BLE001
            # Network blip — keep pending so the next poll retries.
            log.debug("m365: token poll request failed: %s", exc)
            return {"status": "pending", "interval": pending.get("interval", 5)}
        finally:
            if should_close:
                await client.aclose()

        try:
            payload = r.json()
        except Exception:  # noqa: BLE001
            payload = {}
        status, data = classify_token_poll(r.status_code, payload)

        if status == "connected":
            self._persist_token(data, tenant=tenant, client_id=cid, slug=slug)
            self._creds.delete(pending_key)
            return {"status": "connected"}
        if status in ("expired", "declined", "error"):
            self._creds.delete(pending_key)
            return {"status": status, **data}
        # pending / slow_down → keep waiting
        return {"status": status, "interval": pending.get("interval", 5)}

    # ── token persistence + refresh ────────────────────────────────────

    def _persist_token(
        self, payload: dict, *, tenant: str, client_id: str, slug: str | None = None
    ) -> None:
        access = str(payload.get("access_token", "") or "")
        refresh = str(payload.get("refresh_token", "") or "")
        try:
            expires_in = int(payload.get("expires_in", 3600) or 3600)
        except (TypeError, ValueError):
            expires_in = 3600
        scope = payload.get("scope", " ".join(self._scopes))
        token_type = str(payload.get("token_type", "Bearer") or "Bearer")
        token = {
            "access_token": access,
            "refresh_token": refresh,
            "expires_at": _iso(_now_utc() + timedelta(seconds=expires_in)),
            "scopes": scope.split() if isinstance(scope, str) else list(scope or []),
            "token_type": token_type,
            "client_id": client_id,
            "tenant": tenant,
        }
        # A refresh response may omit refresh_token; keep the stored one.
        token_key = self._token_key(slug)
        if not refresh and self._creds is not None:
            existing = self._creds.get(token_key) or {}
            if existing.get("refresh_token"):
                token["refresh_token"] = existing["refresh_token"]
        if self._creds is not None:
            self._creds.set(token_key, token)

    async def refresh_token(self, slug: str | None = None) -> dict:
        """Refresh one account's access token from its stored refresh token
        (default account if omitted). Persists the new access token + expiry."""
        if self._creds is None:
            raise M365GraphOAuthError("credential store not configured")
        token_key = self._token_key(slug)
        existing = self._creds.get(token_key) or {}
        refresh = existing.get("refresh_token", "")
        if not refresh:
            raise M365GraphOAuthError("no refresh token — user must reconnect")
        cid = existing.get("client_id") or self._resolve_client()[0]
        tenant = existing.get("tenant") or _DEFAULT_TENANT
        if not cid:
            raise M365GraphOAuthError("no client_id — reconnect")

        body = {
            "grant_type": "refresh_token",
            "client_id": cid,
            "refresh_token": refresh,
            "scope": " ".join(self._scopes),
        }
        client, should_close = self._make_client()
        try:
            r = await client.post(self._token_url(tenant), data=body)
        except Exception as exc:  # noqa: BLE001
            raise M365GraphOAuthError(f"token refresh failed: {exc}") from exc
        finally:
            if should_close:
                await client.aclose()

        if r.status_code != 200:
            raise M365GraphOAuthError(
                f"token refresh failed: HTTP {r.status_code} {r.text[:200]}"
            )
        payload = r.json()
        if not payload.get("access_token"):
            raise M365GraphOAuthError(f"refresh returned no access_token: {r.text[:200]}")
        self._persist_token(payload, tenant=tenant, client_id=cid, slug=slug)
        return self._creds.get(token_key) or {}

    async def ensure_access_token(self, slug: str | None = None) -> str:
        """Return a valid access token for one account (default if omitted),
        refreshing within 60s of expiry."""
        if self._creds is None:
            raise M365GraphOAuthError("credential store not configured")
        token = self._creds.get(self._token_key(slug)) or {}
        if not token.get("access_token"):
            raise M365GraphOAuthError("not connected — run the device-code flow first")
        try:
            expires_at = datetime.fromisoformat(str(token.get("expires_at", "")))
        except (TypeError, ValueError):
            expires_at = _now_utc()  # treat as expired
        if expires_at <= _now_utc() + timedelta(seconds=60):
            refreshed = await self.refresh_token(slug)
            return str(refreshed.get("access_token", ""))
        return str(token["access_token"])

    # ── per-account oauth view (for the Graph client / importer) ────────

    def account_view(self, slug: str | None = None) -> _AccountOAuthView:
        """A thin per-account adapter exposing ``ensure_access_token()`` (no
        slug) so the existing ``M365GraphClient`` / importer — which are
        account-agnostic — operate against a specific account unchanged."""
        return _AccountOAuthView(self, slug)


class _AccountOAuthView:
    """Binds an ``M365GraphOAuth`` to one account slug. Exposes the
    account-agnostic surface ``M365GraphClient`` + ``M365MailImporter`` rely on
    (``ensure_access_token`` / ``is_connected``) without those classes needing
    to know about slugs."""

    def __init__(self, oauth: M365GraphOAuth, slug: str | None) -> None:
        self._oauth = oauth
        self._slug = slug

    @property
    def slug(self) -> str:
        return DEFAULT_ACCOUNT_SLUG if self._oauth._is_default_slug(self._slug) else self._slug

    def is_connected(self) -> bool:
        return self._oauth.is_connected(self._slug)

    async def ensure_access_token(self) -> str:
        return await self._oauth.ensure_access_token(self._slug)
