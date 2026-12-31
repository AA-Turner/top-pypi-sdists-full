"""Private preparation for a delegated request against an explicit mail snapshot.

The caller selects the sent request, authorized correspondence window, freshness
limit and language-specific template. This module has no mailbox client, model,
delivery channel or scheduler. A draft can only be returned to its caller.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from agntspace.integrations.calendar_store import CalendarStore
from agntspace.integrations.email_client import EmailMessage
from agntspace.integrations.email_learning import addresses, parse_mail_date
from agntspace.integrations.email_outbound import reply_subject
from agntspace.security.contract import ContractEnforcer


@dataclass(frozen=True)
class SupplierCorrespondence:
    """One mailbox. Complete requires the entire response window, not a result page."""

    account: str
    mailbox: str
    request: EmailMessage
    received: tuple[EmailMessage, ...]
    covered_since: datetime
    checked_at: datetime
    complete: bool


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def _held(reason: str) -> dict:
    return {"status": "held", "reason": reason, "sent": False}


_MESSAGE_ID = re.compile(r"<[^<>@\s]+@[^<>@\s]+>")


def _check_replies(
    mail: SupplierCorrespondence, supplier: str, sent_at: datetime, request_id: str,
) -> tuple[str, str]:
    """Return a proven thread reply or a reason we cannot establish absence."""
    uncertain = False
    for msg in mail.received:
        sender = addresses(msg.sender)
        links = " ".join(msg.headers.get(k, "") or "" for k in ("in-reply-to", "references"))
        thread = _MESSAGE_ID.findall(links)
        if supplier not in sender and request_id not in thread and sender:
            continue
        when = parse_mail_date(msg.date)
        if when and when < sent_at and request_id not in thread:
            continue
        reply_id = (msg.headers.get("message-id") or "").strip()
        if (
            sender != [supplier] or mail.mailbox.lower() not in addresses(msg.to, msg.headers.get("cc", ""))
            or not when or not sent_at <= when <= mail.checked_at
            or not _MESSAGE_ID.fullmatch(reply_id) or reply_id == request_id or not thread
        ):
            uncertain = True
        elif request_id in thread:
            return reply_id, ""
    return "", "reply_uncertain" if uncertain else ""


async def _meeting_hold(
    store: CalendarStore, event: dict, supplier: str, now: datetime, max_age: timedelta,
) -> str:
    if not event:
        return "meeting_missing"
    if event["status"] == "cancelled":
        return "meeting_cancelled"
    starts = parse_mail_date(event["sort_start"])
    if event["all_day"] or event["rrule"] or not starts or starts <= now:
        return "meeting_unavailable"
    attendees = {
        str(person.get("email") or "").strip().lower()
        for person in event["attendees"] if isinstance(person, dict)
    }
    if supplier not in attendees:
        return "supplier_absent"
    updated = parse_mail_date(event["updated_at"])
    if not updated or not now - max_age <= updated <= now:
        return "calendar_stale"
    if event["source"] == "ics":
        feed = await store.get_feed(event["calendar_id"])
        if not feed or not feed["enabled"] or feed["last_status"] != "ok":
            return "calendar_incomplete"
        refreshed = parse_mail_date(feed["last_fetched"])
        if not refreshed or not now - max_age <= refreshed <= now:
            return "calendar_stale"
    return ""


async def prepare(
    store: CalendarStore, *, contract: ContractEnforcer, mail: SupplierCorrespondence, event_id: str,
    now: datetime, max_age: timedelta, template: str,
) -> dict:
    for action, integration in (("read_inbox", "email"), ("read_calendar", "calendar"), ("draft_content", "email")):
        permission = contract.check(action, integration=integration)
        if not permission.allowed or permission.requires_confirmation:
            return {**_held("permission_required"), "action": action}
    request = mail.request
    recipients = addresses(request.to)
    owner = mail.mailbox.strip().lower()
    request_id = (request.headers.get("message-id") or "").strip()
    sent_at = parse_mail_date(request.date)
    if (
        not mail.account.strip() or addresses(request.sender) != [owner]
        or len(recipients) != 1 or owner in recipients or request.headers.get("cc")
        or not _MESSAGE_ID.fullmatch(request_id) or not sent_at
        or not request.subject.strip() or any(c in request.subject for c in "\r\n")
    ):
        return _held("request_uncertain")
    if (
        mail.checked_at.tzinfo is None or max_age <= timedelta(0)
        or not sent_at <= mail.checked_at <= now
    ):
        return _held("mail_stale")
    supplier = recipients[0]
    key = _fingerprint(mail.account, owner, request_id)
    reply_id, uncertain = _check_replies(mail, supplier, sent_at, request_id)
    event = {}
    # A verified reply is positive evidence even in a partial or older window.
    # Inferring that no reply has arrived requires complete, current coverage.
    if not reply_id:
        if now - mail.checked_at > max_age:
            return _held("mail_stale")
        if mail.complete is not True or mail.covered_since.tzinfo is None or mail.covered_since > sent_at:
            return _held("mail_incomplete")
        if uncertain:
            return _held(uncertain)
        event = await store.get_event(event_id) or {}
        if reason := await _meeting_hold(store, event, supplier, now, max_age):
            return _held(reason)
        if not template.strip():
            return _held("template_missing")
    status = "withdrawn" if reply_id else "draft"
    revision = _fingerprint(key, reply_id) if reply_id else _fingerprint(
        key, event_id, event["sort_start"], supplier, request.subject, template,
    )
    receipt, changed = await store.record_supplier_preparation(
        request_key=key, revision=revision, status=status, reply_id=reply_id,
        checked_at=mail.checked_at.astimezone(UTC).isoformat(),
    )
    evidence = {
        "request_id": request_id, "event_id": event_id, "account": mail.account,
        "sent_at": sent_at.isoformat(), "mail_checked_at": mail.checked_at.isoformat(),
    }
    result = {
        "id": key, "revision": receipt["revision"], "changed": changed,
        "status": receipt["status"], "sent": False, "evidence": evidence,
    }
    if receipt["status"] == "withdrawn":
        evidence["reply_id"] = receipt["reply_id"]
        return {**result, "reason": "reply_received"}
    if receipt["revision"] != revision:
        return {**result, "status": "held", "reason": "superseded"}
    evidence.update(meeting_start=event["sort_start"], calendar_updated_at=event["updated_at"])
    result["draft"] = {
        "to": supplier, "subject": reply_subject("", request.subject),
        "body": template.replace("{meeting_start}", event["sort_start"]),
    }
    return {**result, "reason": "unanswered"}
