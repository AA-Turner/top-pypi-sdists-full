"""Microsoft Graph mail REST client (Phase 2).

Read-only client over Microsoft Graph ``/me/messages``. Authenticates via the
Phase-1 ``M365GraphOAuth`` (``ensure_access_token`` → ``Authorization: Bearer``).
Built on httpx, mirrors the project's raw-httpx posture.

**Fail-soft at every boundary** — a tool path must NEVER raise because Graph
hiccuped. Auth failure / HTTP error / network error / bad JSON all degrade to
``[]`` (list methods) or ``None`` (``get_message``), logged at debug.

Methods:
- ``list_categorized(category)`` — every message tagged with an Outlook
  category, server-side filtered via OData (paginated, capped).
- ``list_recent(limit)`` — newest inbox messages (single page).
- ``get_message(id)`` — one full message including the body (for conversion).

Idempotency downstream uses ``internetMessageId`` (the stable, globally-unique
key — same one the COM path uses).
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from .m365_graph_oauth import M365GraphOAuth

log = logging.getLogger(__name__)


class GraphReadError(RuntimeError):
    """A strict Graph read failed; ``reason`` names why (``sign_in_expired``,
    ``sign_in_failed``, ``not_permitted``, ``unreachable``, ``http_<code>``,
    ``bad_response``)."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)

GRAPH_BASE = "https://graph.microsoft.com/v1.0"

# $select for list (metadata only — body fetched per-message in get_message).
_LIST_SELECT = "id,subject,from,receivedDateTime,internetMessageId,categories"
# $select for get (adds recipients + body for conversion).
_GET_SELECT = (
    "id,subject,from,toRecipients,ccRecipients,"
    "receivedDateTime,internetMessageId,categories,body"
)
# Pagination guard: cap pages so a huge mailbox can't run away. 20 * $top=50
# = 1000 messages worst-case for the categorized list.
_MAX_PAGES = 20
_LIST_PAGE_SIZE = 50
_RECENT_MAX = 100
# The mailbox-listing $select (B4): the metadata plus what an inbox row shows.
_MAILBOX_SELECT = _LIST_SELECT + ",isRead,bodyPreview,toRecipients,conversationId"
# IMAP-style folder names → Graph well-known folder ids. Anything else is
# passed through as a Graph folder id.
_WELL_KNOWN_FOLDERS = {  # arch:deterministic — Graph API identifiers
    "inbox": "inbox",
    "sent": "sentitems",
    "sent items": "sentitems",
    "drafts": "drafts",
    "archive": "archive",
    "trash": "deleteditems",
    "deleted": "deleteditems",
    "deleted items": "deleteditems",
    "junk": "junkemail",
    "spam": "junkemail",
    "outbox": "outbox",
}


def folder_id(folder: str | None) -> str:
    key = (folder or "inbox").strip().lower()
    return _WELL_KNOWN_FOLDERS.get(key, folder or "inbox")


def _recipients(value: str | list | None) -> list[dict]:
    from agntspace.integrations.email_outbound import split_recipients

    return [{"emailAddress": {"address": a}} for a in split_recipients(value)]


def build_graph_message(
    *,
    to: str | list,
    subject: str,
    body: str,
    cc: str | list | None = None,
    bcc: str | list | None = None,
    attachments: list | None = None,
) -> dict:
    """The Graph ``message`` resource for a send or a draft. Pure."""
    message: dict[str, Any] = {
        "subject": subject,
        "body": {"contentType": "Text", "content": body},
        "toRecipients": _recipients(to),
    }
    if cc:
        message["ccRecipients"] = _recipients(cc)
    if bcc:
        message["bccRecipients"] = _recipients(bcc)
    if attachments:
        message["attachments"] = [
            {
                "@odata.type": "#microsoft.graph.fileAttachment",
                "name": a.filename,
                "contentType": a.mime,
                "contentBytes": base64.b64encode(a.data).decode("ascii"),
            }
            for a in attachments
        ]
    return message


def graph_error(status: int, data: Any) -> str:
    """A short, specific reason for a failed Graph write."""
    if status == 0:
        return "graph_unreachable"
    if status in (401, 403):
        return f"graph_forbidden:{status}"
    code = ""
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict):
            code = str(err.get("code") or "")
    return f"graph_http_{status}" + (f":{code}" if code else "")


@dataclass
class GraphMessageRef:
    """Lightweight message metadata — the list/probe shape (no body)."""

    id: str
    subject: str
    sender_name: str
    sender_email: str
    received: str
    internet_message_id: str
    categories: list[str] = field(default_factory=list)

    @property
    def uid(self) -> str:
        """Stable per-email key: prefer internetMessageId, fall back to id."""
        return self.internet_message_id or self.id


def parse_message_ref(msg: dict) -> GraphMessageRef:
    """Map a Graph message dict to a ``GraphMessageRef``. Pure; tolerant of
    missing fields."""
    if not isinstance(msg, dict):
        msg = {}
    name, email = "", ""
    frm = msg.get("from")
    addr = frm.get("emailAddress") if isinstance(frm, dict) else None
    if isinstance(addr, dict):
        name = str(addr.get("name", "") or "")
        email = str(addr.get("address", "") or "")
    cats = msg.get("categories")
    categories = [str(c) for c in cats if isinstance(c, str)] if isinstance(cats, list) else []
    return GraphMessageRef(
        id=str(msg.get("id", "") or ""),
        subject=str(msg.get("subject", "") or ""),
        sender_name=name,
        sender_email=email,
        received=str(msg.get("receivedDateTime", "") or ""),
        internet_message_id=str(msg.get("internetMessageId", "") or ""),
        categories=categories,
    )


def _odata_escape(value: str) -> str:
    """Escape a string literal for an OData filter (single quote → doubled)."""
    return (value or "").replace("'", "''")


class M365GraphClient:
    """Read-only Microsoft Graph mail client. Inject ``http_client``
    (``httpx.MockTransport``) in tests."""

    def __init__(
        self,
        oauth: M365GraphOAuth,
        *,
        http_client: httpx.AsyncClient | None = None,
        base: str = GRAPH_BASE,
        max_pages: int = _MAX_PAGES,
    ) -> None:
        self._oauth = oauth
        self._http_client = http_client
        self._base = base.rstrip("/")
        self._max_pages = max_pages

    def _make_client(self) -> tuple[httpx.AsyncClient, bool]:
        if self._http_client is not None:
            return self._http_client, False
        return httpx.AsyncClient(timeout=30.0), True

    async def _get(self, url: str, *, params: dict | None = None, headers: dict | None = None) -> dict | None:
        """Authenticated GET → parsed JSON, or ``None`` on any failure."""
        data, _reason = await self._get_or_reason(url, params=params, headers=headers)
        return data

    async def _get_strict(self, url: str, *, params: dict | None = None) -> dict:
        """Authenticated GET → parsed JSON, or :class:`GraphReadError` naming
        why. For reads whose caller must not mistake a failure for an empty
        mailbox."""
        data, reason = await self._get_or_reason(url, params=params)
        if data is None:
            raise GraphReadError(reason)
        return data

    async def _get_or_reason(
        self, url: str, *, params: dict | None = None, headers: dict | None = None
    ) -> tuple[dict | None, str]:
        """The parsed JSON and ``""``, or ``None`` and the reason it failed."""
        try:
            token = await self._oauth.ensure_access_token()
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 graph: ensure_access_token failed: %s", exc)
            return None, ("sign_in_expired" if "invalid_grant" in str(exc) else "sign_in_failed")
        client, should_close = self._make_client()
        try:
            r = await client.get(
                url, params=params, headers={"Authorization": f"Bearer {token}", **(headers or {})}
            )
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 graph: GET %s failed: %s", url, exc)
            return None, "unreachable"
        finally:
            if should_close:
                await client.aclose()
        if r.status_code != 200:
            log.debug("m365 graph: GET %s → HTTP %s %s", url, r.status_code, r.text[:200])
            return None, ("not_permitted" if r.status_code in (401, 403) else f"http_{r.status_code}")
        try:
            return r.json(), ""
        except Exception:  # noqa: BLE001
            return None, "bad_response"

    async def _send(
        self, method: str, url: str, *, json: dict | None = None, params: dict | None = None
    ) -> tuple[int, Any]:
        """Authenticated write (POST / PATCH / DELETE) → ``(status, parsed body
        or None)``. ``status`` 0 means the request never reached Graph. Unlike
        `_get` this returns the status: a write's caller must distinguish
        401/403 (reconnect) from 400 (the payload) from 0 (offline)."""
        try:
            token = await self._oauth.ensure_access_token()
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 graph: ensure_access_token failed: %s", exc)
            return 0, None
        client, should_close = self._make_client()
        try:
            r = await client.request(
                method, url, params=params, json=json, headers={"Authorization": f"Bearer {token}"}
            )
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 graph: %s %s failed: %s", method, url, exc)
            return 0, None
        finally:
            if should_close:
                await client.aclose()
        data: Any = None
        if r.content:
            try:
                data = r.json()
            except Exception:  # noqa: BLE001
                data = None
        if r.status_code >= 300:
            log.debug("m365 graph: %s %s → HTTP %s %s", method, url, r.status_code, r.text[:200])
        return r.status_code, data

    # ── mailbox reads the account surface needs (B4) ───────────────────
    async def me(self) -> dict | None:
        return await self._get(f"{self._base}/me", params={"$select": "mail,userPrincipalName,displayName"})

    async def list_messages(
        self, *, folder: str = "inbox", limit: int = 25, unread_only: bool = False, search: str = ""
    ) -> list[dict]:
        """One page of a folder, newest first — or a ``$search`` (which Graph
        refuses to combine with ``$orderby`` / ``$filter``)."""
        top = max(1, min(int(limit) if isinstance(limit, int) else 25, _RECENT_MAX))
        params: dict[str, str] = {"$select": _MAILBOX_SELECT, "$top": str(top)}
        if search:
            params["$search"] = '"' + search.replace('"', " ") + '"'
        else:
            params["$orderby"] = "receivedDateTime desc"
            if unread_only:
                params["$filter"] = "isRead eq false"
        data = await self._get_strict(f"{self._base}/me/mailFolders/{folder_id(folder)}/messages", params=params)
        return [m for m in (data.get("value") or []) if isinstance(m, dict)]

    async def folder_counts(self, folder: str = "inbox") -> dict:
        return await self._get_strict(
            f"{self._base}/me/mailFolders/{folder_id(folder)}",
            params={"$select": "displayName,totalItemCount,unreadItemCount"},
        )

    async def list_folders(self) -> list[str]:
        data = await self._get_strict(f"{self._base}/me/mailFolders", params={"$select": "displayName", "$top": "100"})
        return [str(f.get("displayName") or "") for f in (data.get("value") or []) if isinstance(f, dict)]

    # ── mailbox writes (B4) — every one returns a specific reason on failure ──
    async def send_mail(self, message: dict, *, save_to_sent: bool = True) -> tuple[bool, str]:
        status, data = await self._send(
            "POST", f"{self._base}/me/sendMail", json={"message": message, "saveToSentItems": save_to_sent}
        )
        return (True, "") if status == 202 else (False, graph_error(status, data))

    async def reply(self, message_id: str, *, comment: str, message: dict | None = None) -> tuple[bool, str]:
        """Reply in-thread: Outlook sets In-Reply-To / References itself."""
        payload: dict[str, Any] = {"comment": comment}
        if message:
            payload["message"] = message
        status, data = await self._send("POST", f"{self._base}/me/messages/{message_id}/reply", json=payload)
        return (True, "") if status == 202 else (False, graph_error(status, data))

    async def create_draft(self, message: dict) -> tuple[str, str]:
        status, data = await self._send("POST", f"{self._base}/me/messages", json=message)
        if status == 201 and isinstance(data, dict):
            return str(data.get("id") or ""), ""
        return "", graph_error(status, data)

    async def set_read(self, message_id: str, is_read: bool) -> bool:
        status, _ = await self._send("PATCH", f"{self._base}/me/messages/{message_id}", json={"isRead": bool(is_read)})
        return status == 200

    async def move(self, message_id: str, destination: str) -> bool:
        status, _ = await self._send(
            "POST", f"{self._base}/me/messages/{message_id}/move", json={"destinationId": folder_id(destination)}
        )
        return status in (200, 201)

    async def _paged_list(
        self, first_url: str, *, params: dict
    ) -> list[GraphMessageRef]:
        """Walk ``value`` + ``@odata.nextLink`` up to ``_max_pages``."""
        refs: list[GraphMessageRef] = []
        url: str | None = first_url
        page_params: dict | None = params
        pages = 0
        while url and pages < self._max_pages:
            data = await self._get(url, params=page_params)
            if not data:
                break
            for m in data.get("value", []) or []:
                if isinstance(m, dict):
                    refs.append(parse_message_ref(m))
            # nextLink is a full URL carrying its own query string.
            url = data.get("@odata.nextLink")
            page_params = None
            pages += 1
        return refs

    async def list_categorized(self, category: str) -> list[GraphMessageRef]:
        """Every message tagged with ``category`` (server-side OData filter)."""
        cat = _odata_escape(category)
        params = {
            "$filter": f"categories/any(c:c eq '{cat}')",
            "$select": _LIST_SELECT,
            "$top": str(_LIST_PAGE_SIZE),
        }
        return await self._paged_list(f"{self._base}/me/messages", params=params)

    async def list_recent(self, limit: int = 25) -> list[GraphMessageRef]:
        """Newest inbox messages, single page (no pagination)."""
        top = max(1, min(int(limit) if isinstance(limit, int) else 25, _RECENT_MAX))
        params = {
            "$select": _LIST_SELECT,
            "$top": str(top),
            "$orderby": "receivedDateTime desc",
        }
        data = await self._get(
            f"{self._base}/me/mailFolders/inbox/messages", params=params
        )
        if not data:
            return []
        return [
            parse_message_ref(m)
            for m in (data.get("value") or [])
            if isinstance(m, dict)
        ]

    async def get_message(self, message_id: str, *, text_body: bool = False) -> dict | None:
        """One full message (incl. body) for conversion. ``None`` on failure.
        ``text_body`` (B4) asks Outlook for the body as plain text and adds
        the fields an inbox reader shows (isRead, conversationId)."""
        if not message_id:
            return None
        if text_body:
            return await self._get(
                f"{self._base}/me/messages/{message_id}",
                params={"$select": _GET_SELECT + ",isRead,conversationId,bodyPreview"},
                headers={"Prefer": 'outlook.body-content-type="text"'},
            )
        return await self._get(
            f"{self._base}/me/messages/{message_id}", params={"$select": _GET_SELECT}
        )
