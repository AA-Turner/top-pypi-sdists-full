"""What each connected mailbox holds right now: the Email panel's data.

One summary for every surface that shows it (`GET /api/email/summary`, the
dock's Email panel, `agntspace email summary`), so the numbers cannot differ
between them (Rule 25's shared-path corollary).

Per mailbox: unread and total from the provider's own counts, how many
messages arrived in the last ``hours`` and the newest few. The arrival count
reads one page of the newest messages; when every message on that page is
inside the window, more may be, and the count says so (``received_capped``)
instead of showing the page length as a total (Rule 20).

A mailbox that cannot be read says why (``readable: false`` with a reason
code and a sentence). It is never reported as empty.
"""

from __future__ import annotations

import email.utils
import imaplib
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from agntspace.integrations.email_client import MailboxUnreadable

log = logging.getLogger(__name__)

# The errors a mailbox read raises when the provider is unreachable or refuses
# it. Anything else is a bug in our code and propagates.
_READ_ERRORS = (MailboxUnreadable, OSError, imaplib.IMAP4.error)


def message_time(value: str) -> datetime | None:
    """A message's date: ISO 8601 (Microsoft Graph) or a mail Date header
    (IMAP). None when it is neither."""
    text = (value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = email.utils.parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _reason_of(exc: Exception) -> str:
    if isinstance(exc, MailboxUnreadable):
        return exc.reason
    return "unreachable"


def summarize_mailbox(
    account_id: str,
    mailbox: Any,
    *,
    hours: int,
    recent: int,
    page: int,
    now: datetime,
) -> dict:
    """One mailbox's summary. ``mailbox`` is an EmailIntegration-shaped object."""
    row: dict = {
        "id": account_id,
        "address": str(getattr(getattr(mailbox, "_config", None), "email_address", "") or ""),
        "kind": str(getattr(mailbox, "kind", "") or "imap"),
        "connected": bool(getattr(mailbox, "is_connected", False)),
        "readable": False,
        "reason": "",
        "message": "",
        "unread": None,
        "total": None,
        "received": None,
        "received_capped": False,
        "latest": [],
    }
    if not row["connected"]:
        row["reason"] = "not_connected"
        row["message"] = "Not connected."
        return row
    try:
        counts = mailbox.get_inbox_count()
        messages = mailbox.list_emails(limit=page)
    except _READ_ERRORS as exc:
        row["reason"] = _reason_of(exc)
        row["message"] = str(exc) if isinstance(exc, MailboxUnreadable) else MailboxUnreadable("unreachable").args[0]
        log.info("email summary: %s unreadable (%s)", account_id, row["reason"])
        return row
    cutoff = now - timedelta(hours=hours)
    times = [message_time(m.date) for m in messages]
    received = sum(1 for t in times if t is not None and t >= cutoff)
    row.update(
        readable=True,
        unread=int(counts.get("unread") or 0),
        total=int(counts.get("total") or 0),
        received=received,
        # The page was full and every message on it is inside the window:
        # older ones may be too, so the count is a floor, not a total.
        received_capped=len(messages) >= page and received == len(messages),
        latest=[
            {
                "uid": m.uid,
                "sender": m.sender,
                "subject": m.subject,
                "date": t.isoformat() if t else m.date,
                "is_read": bool(m.is_read),
            }
            for m, t in list(zip(messages, times, strict=True))[:recent]
        ],
    )
    return row


def summarize_mailboxes(registry: Any, *, hours: int = 24, recent: int = 5, page: int = 25, now: datetime | None = None) -> dict:
    """Every mailbox the registry knows, connected or not, in its order."""
    now = now or datetime.now(UTC)
    rows = []
    for account in registry.list_accounts():
        account_id = str(account.get("id") or "")
        mailbox = registry.get(account_id)
        if mailbox is None:
            continue
        rows.append(summarize_mailbox(account_id, mailbox, hours=hours, recent=recent, page=page, now=now))
    readable = [r for r in rows if r["readable"]]
    return {
        "hours": hours,
        "items": rows,
        "total": len(rows),
        "has_more": False,  # every configured mailbox, bounded by domain
        "unread": sum(r["unread"] or 0 for r in readable),
        "unreadable": sum(1 for r in rows if r["connected"] and not r["readable"]),
    }
