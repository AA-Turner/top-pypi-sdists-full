"""A Microsoft Graph mailbox as an email ACCOUNT (bots B4, 2026-09-06).

Until B4 the M365 side was read-only ingest (the m365-mail-import plugin)
and the agent's four mail tools only ever saw the IMAP default account. This
adapter gives a Graph mailbox the SAME surface as `EmailIntegration`
(`list_emails` / `read_email` / `save_draft` / `send_email` /
`get_inbox_count` / `list_folders` / `mark_read` / `move_email`), so the
`EmailRegistry`, the tools, the routes and the CLI address every mailbox
through one shape and one ``account`` id — "send from work" is a registry
lookup, not a second code path.

Threading on Graph is server-side: a reply goes through
``/me/messages/{id}/reply`` and Outlook sets In-Reply-To / References
itself, which is why `SendResult.message_id` is empty for a Graph send (the
202 carries no body — reporting an id we never received would be Rule 16).

Scopes: a token minted before B4 carries ``Mail.Read`` only. `send_email` /
`save_draft` check `has_scope` FIRST and return ``missing_scope:<scope>`` —
the caller turns that into a structured "reconnect to grant Mail.Send"
refusal, never a silent fall-through to SMTP.

The Graph client is async; the account's methods are sync like the IMAP
one's, bridged through `agntspace.agent.tools._run_async` (Path 1 from a
tool worker thread, Path 2 from a route) — inject ``bridge`` in tests.
"""

from __future__ import annotations

import asyncio
import logging
import re
from html import unescape
from typing import Any

from agntspace.integrations.base import IntegrationStatus
from agntspace.integrations.email_client import (
    EmailConfig,
    EmailMessage,
    MailboxUnreadable,
    SendResult,
)
from agntspace.integrations.email_outbound import Attachment, reply_subject
from agntspace.integrations.m365_graph_client import (
    GraphReadError,
    M365GraphClient,
    build_graph_message,
)
from agntspace.integrations.m365_graph_oauth import (
    DEFAULT_ACCOUNT_SLUG,
    MAIL_SEND_SCOPE,
    MAIL_WRITE_SCOPE,
)

log = logging.getLogger(__name__)

__all__ = ["GraphMailAccount", "attach_graph_accounts", "graph_account_id"]

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+\n|\n{3,}")


def graph_account_id(slug: str | None) -> str:
    """The registry id a Graph mailbox is addressed by: ``m365`` for the
    implicit default account, ``m365-<slug>`` for a named one."""
    if not slug or slug == DEFAULT_ACCOUNT_SLUG:
        return "m365"
    return f"m365-{slug}"


def _text_of(body: Any) -> str:
    if not isinstance(body, dict):
        return ""
    content = str(body.get("content") or "")
    if str(body.get("contentType") or "").lower() == "html":
        content = unescape(_TAG_RE.sub(" ", content))  # arch:deterministic — markup removal, not a content decision
        content = _WS_RE.sub("\n", content)
    return content.strip()


def _addr(entry: Any) -> str:
    ea = entry.get("emailAddress") if isinstance(entry, dict) else None
    if not isinstance(ea, dict):
        return ""
    name, address = str(ea.get("name") or ""), str(ea.get("address") or "")
    return f"{name} <{address}>" if name and address else address or name


async def _capture_read(coro: Any) -> tuple[Any, str]:
    """``(value, "")``, or ``(None, reason)`` when a strict Graph read failed."""
    try:
        return await coro, ""
    except GraphReadError as exc:
        return None, exc.reason


def _to_message(m: dict, folder: str, *, full: bool) -> EmailMessage:
    body = _text_of(m.get("body")) if full else str(m.get("bodyPreview") or "")
    snippet = (body[:200].replace("\n", " ").strip()) if body else ""
    return EmailMessage(
        uid=str(m.get("id") or ""),
        subject=str(m.get("subject") or ""),
        sender=_addr(m.get("from")),
        to=", ".join(a for a in (_addr(r) for r in (m.get("toRecipients") or [])) if a),
        date=str(m.get("receivedDateTime") or ""),
        body=body if full else snippet,
        is_read=bool(m.get("isRead", True)),
        folder=folder,
        snippet=snippet,
        headers={
            "message-id": str(m.get("internetMessageId") or ""),
            "in-reply-to": "",
            "references": "",
            "conversation-id": str(m.get("conversationId") or ""),
            "cc": ", ".join(a for a in (_addr(r) for r in (m.get("ccRecipients") or [])) if a),
        },
    )


class GraphMailAccount:
    """One Graph mailbox, addressable exactly like an IMAP `EmailIntegration`."""

    kind = "m365"
    name = "email"

    def __init__(
        self,
        oauth: Any,
        *,
        slug: str | None = None,
        address: str = "",
        client: M365GraphClient | None = None,
        bridge: Any = None,
    ) -> None:
        self._oauth = oauth
        self._slug = None if (not slug or slug == DEFAULT_ACCOUNT_SLUG) else slug
        self._client = client or M365GraphClient(oauth.account_view(self._slug))
        self._bridge = bridge
        # `EmailRegistry.list_accounts` reads `em._config.email_address` — keep the shape.
        self._config = EmailConfig(email_address=address)

    # ── identity ────────────────────────────────────────────────────────
    @property
    def account_slug(self) -> str:
        return self._slug or DEFAULT_ACCOUNT_SLUG

    @property
    def address(self) -> str:
        return self._config.email_address

    @property
    def is_connected(self) -> bool:
        try:
            return bool(self._oauth.is_connected(self._slug))
        except Exception:  # noqa: BLE001
            return False

    def missing_scope(self, scope: str) -> str:
        """``""`` when the token carries ``scope``, else the scope name."""
        try:
            return "" if self._oauth.has_scope(scope, self._slug) else scope
        except Exception:  # noqa: BLE001
            return scope

    async def resolve_address(self) -> str:
        me = await self._client.me()
        addr = str((me or {}).get("mail") or (me or {}).get("userPrincipalName") or "").strip()
        if addr:
            self._config.email_address = addr
        return addr

    # ── sync bridge ─────────────────────────────────────────────────────
    def _run(self, coro: Any) -> Any:
        if self._bridge is not None:
            return self._bridge(coro)
        from agntspace.agent.tools import (
            _run_async,  # lazy: integrations must not import agent at module load
        )

        return _run_async(coro, timeout=60.0)

    # ── the EmailIntegration surface ────────────────────────────────────
    def list_emails(
        self,
        folder: str = "INBOX",
        limit: int = 20,
        unread_only: bool = False,
        search_query: str | None = None,
    ) -> list[EmailMessage]:
        rows = self._read(self._client.list_messages(folder=folder, limit=limit, unread_only=unread_only, search=search_query or ""))
        return [_to_message(m, folder, full=False) for m in rows]

    def _read(self, coro: Any) -> Any:
        """A mailbox read that raises :class:`MailboxUnreadable` when Graph
        refused it, instead of an empty result that reads as "no mail".

        The failure is caught inside the coroutine and carried back as a
        value: the sync bridge (`_run_async`) does not pass a coroutine's
        exception through, it turns it into an unrelated RuntimeError."""
        value, reason = self._run(_capture_read(coro))
        if reason:
            raise MailboxUnreadable(reason, mailbox=self.address or self.account_slug)
        return value

    def search_emails(self, query: str, folder: str = "INBOX", limit: int = 20) -> list[EmailMessage]:
        return self.list_emails(folder=folder, limit=limit, search_query=query)

    def read_email(self, uid: str, folder: str = "INBOX") -> EmailMessage | None:
        data = self._run(self._client.get_message(uid, text_body=True))
        if not data:
            return None
        return _to_message(data, folder, full=True)

    def list_sent(self, since: Any, limit: int = 60, candidates: Any = ()) -> list[EmailMessage]:
        """Messages in Sent Items since ``since`` (an aware datetime), newest first.
        ``candidates`` is the IMAP folder-name fallback; Graph names the folder itself."""
        from agntspace.integrations.email_learning import parse_mail_date

        rows = self._read(self._client.list_messages(folder="sentitems", limit=limit))
        out = []
        for m in rows:
            msg = _to_message(m, "sentitems", full=False)
            when = parse_mail_date(msg.date)
            if when is None or when >= since:
                out.append(msg)
        return out

    def read_sent(self, uid: str, folder: str = "sentitems") -> EmailMessage | None:
        return self.read_email(uid, folder)

    def get_inbox_count(self, folder: str = "INBOX") -> dict:
        data = self._read(self._client.folder_counts(folder))
        return {
            "folder": folder,
            "total": int(data.get("totalItemCount") or 0),
            "unread": int(data.get("unreadItemCount") or 0),
        }

    def list_folders(self) -> list[str]:
        return list(self._read(self._client.list_folders()))

    def save_draft(self, to: str, subject: str, body: str, *, cc: str = "", attachments: list[Attachment] | None = None) -> bool:
        miss = self.missing_scope(MAIL_WRITE_SCOPE)
        if miss:
            log.warning("m365 draft refused: token lacks %s", miss)
            return False
        message = build_graph_message(to=to, subject=subject, body=body, cc=cc, attachments=attachments)
        draft_id, err = self._run(self._client.create_draft(message))
        if not draft_id:
            log.warning("m365 draft failed: %s", err)
        return bool(draft_id)

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        reply_to_uid: str | None = None,
        *,
        folder: str = "INBOX",
        cc: str = "",
        bcc: str = "",
        attachments: list[Attachment] | None = None,
        reply_prefixes: tuple[str, ...] = ("re",),
    ) -> SendResult:
        miss = self.missing_scope(MAIL_SEND_SCOPE)
        if miss:
            return SendResult(ok=False, error=f"missing_scope:{miss}")
        names = [a.filename for a in (attachments or [])]
        if reply_to_uid:
            original = self._run(self._client.get_message(str(reply_to_uid), text_body=False))
            if not original:
                return SendResult(ok=False, error="reply_target_not_found")
            subj = reply_subject(subject, str(original.get("subject") or ""), reply_prefixes)
            override = build_graph_message(to=to, subject=subj, body="", cc=cc, bcc=bcc, attachments=attachments)
            override.pop("body", None)  # the reply's text rides in `comment`; Graph refuses both
            override.pop("subject", None)  # Outlook keeps the thread's subject
            ok, err = self._run(self._client.reply(str(reply_to_uid), comment=body, message=override))
            if not ok:
                return SendResult(ok=False, error=err or "graph_reply_failed", subject=subj, attachments=names)
            return SendResult(
                ok=True,
                message_id="",  # Graph returns 202 with no body — no id to report
                in_reply_to=str(original.get("internetMessageId") or reply_to_uid),
                references=str(original.get("conversationId") or ""),
                subject=subj,
                attachments=names,
            )
        message = build_graph_message(to=to, subject=subject, body=body, cc=cc, bcc=bcc, attachments=attachments)
        ok, err = self._run(self._client.send_mail(message))
        if not ok:
            return SendResult(ok=False, error=err or "graph_send_failed", subject=subject, attachments=names)
        return SendResult(ok=True, message_id="", subject=subject, attachments=names)

    def move_email(self, uid: str, from_folder: str, to_folder: str) -> bool:
        return bool(self._run(self._client.move(uid, to_folder)))

    def mark_read(self, uid: str, folder: str = "INBOX") -> bool:
        return bool(self._run(self._client.set_read(uid, True)))

    def mark_unread(self, uid: str, folder: str = "INBOX") -> bool:
        return bool(self._run(self._client.set_read(uid, False)))

    # ── Integration lifecycle (the registry calls these) ────────────────
    async def connect(self, credentials: dict) -> None:  # the token lives in the OAuth store
        return None

    async def disconnect(self) -> None:
        return None

    async def check_status(self) -> IntegrationStatus:
        return IntegrationStatus(
            name="email",
            connected=self.is_connected,
            metadata={"email": self.address, "kind": self.kind, "account": self.account_slug},
        )


async def attach_graph_accounts(registry: Any, oauth: Any, *, address_timeout: float = 8.0) -> list[str]:
    """Register every connected Graph mailbox in the email registry (boot).

    Best effort by design: a Graph outage must never delay the server — the
    address lookup is bounded and the account stays attached under its id
    even when the address could not be resolved yet.
    """
    attached: list[str] = []
    try:
        slugs = list(oauth.connected_account_slugs())
    except Exception:  # noqa: BLE001
        return attached
    for slug in slugs:
        account_id = graph_account_id(slug)
        account = GraphMailAccount(oauth, slug=slug)
        try:
            await asyncio.wait_for(account.resolve_address(), timeout=address_timeout)
        except Exception:  # noqa: BLE001 — unresolved address is not a broken account
            log.debug("m365 mailbox %s: address not resolved at boot", account_id)
        registry.attach(account_id, account)
        attached.append(account_id)
    return attached
