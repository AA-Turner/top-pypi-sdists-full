"""Email API endpoints — read, search, send, manage.

All IMAP/SMTP operations run in a thread pool via run_in_executor
because imaplib is synchronous and would block the async event loop.
"""

from __future__ import annotations

import asyncio
import logging
from functools import partial

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.infra.i18n import t

log = logging.getLogger(__name__)


async def _run_sync(fn, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003
    """Run a blocking function in the thread pool."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(fn, *args, **kwargs))


async def _read_mailbox(fn, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003
    """A mailbox read; a refused one is a 502 naming why, never an empty
    result that reads as "no mail"."""
    from agntspace.integrations.email_client import MailboxUnreadable

    try:
        return await _run_sync(fn, *args, **kwargs)
    except MailboxUnreadable as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": "mailbox_unreadable", "reason": exc.reason, "mailbox": exc.mailbox, "message": str(exc)},
        ) from exc


def _user_confirmed(request: Request) -> bool:
    """The human's answer to a 428 (bots B4): the UI's dialog and the CLI's
    prompt retry with ``X-Contract-Confirmed: true``."""
    return request.headers.get("x-contract-confirmed", "").strip().lower() == "true"


def _enforce(request: Request, action: str) -> None:
    """Check the contract before any email action.

    A confirm-tier action answers 428 so the caller can ASK the human; the
    retry carries ``X-Contract-Confirmed: true`` and proceeds. The header
    lifts a CONFIRMATION only — a blocked action stays 403 whatever the
    headers say (Rule 3: a block is never lifted), and the activity
    middleware records the send as a high-importance user action either way.
    """
    from agntspace.security.middleware import ActionDenied, ConfirmationRequired, enforce

    contract = request.app.state.contract
    try:
        enforce(contract, action, integration="email", skip_confirmation=_user_confirmed(request))
    except ActionDenied as e:
        raise HTTPException(status_code=403, detail=e.reason) from e
    except ConfirmationRequired as e:
        raise HTTPException(status_code=428, detail=e.reason) from e

router = APIRouter(prefix="/email", tags=["email"])


class EmailConnectRequest(BaseModel):
    email: str
    imap_host: str
    imap_port: int = 993
    smtp_host: str
    smtp_port: int = 587
    username: str = ""
    password: str


class EmailAttachmentRef(BaseModel):
    """A file from a project's own areas — the only place an attachment may come from."""

    project: str
    path: str
    area: str = "workspace"


class EmailSendRequest(BaseModel):
    to: str
    subject: str
    body: str
    cc: str = ""
    bcc: str = ""
    reply_to_uid: str = Field("", description="UID of the message this replies to (threads the reply)")
    folder: str = Field("INBOX", description="Folder the reply_to_uid lives in")
    attachments: list[EmailAttachmentRef] = Field(default_factory=list)


class EmailMoveRequest(BaseModel):
    to_folder: str


def _registry(request: Request):  # noqa: ANN202
    """Get the EmailRegistry from app state."""
    return request.app.state.email_registry


def _get_account(request: Request, account: str):  # noqa: ANN202
    """Resolve an account, falling back to the default connected one."""
    reg = _registry(request)
    em = reg.get(account)
    if em and em.is_connected:
        return em
    if account == "default":
        em = reg.get_default()
        if em:
            return em
    return None


def _account_or_refuse(request: Request, account: str):  # noqa: ANN202
    """``(account, id)`` or a Rule-26 refusal: an unknown mailbox is named
    back with the real ids (400), no mailbox at all is 400 not_connected."""
    reg = _registry(request)
    em, aid = reg.resolve(account)
    if em is not None:
        return em, aid
    wanted = (account or "").strip()
    if wanted and wanted != "default":
        ids = [str(a.get("id")) for a in reg.list_accounts() if a.get("connected")]
        raise HTTPException(
            status_code=400,
            detail={"error": f"No connected mailbox is called {wanted!r}.", "reason": "unknown_email_account", "requested": wanted, "accounts": ids},
        )
    raise HTTPException(status_code=400, detail=t("api.email.not_connected"))


def _mailbox_of(em) -> str:  # noqa: ANN001
    return str(getattr(getattr(em, "_config", None), "email_address", "") or "")


def _attachments_or_refuse(request: Request, refs: list, em) -> list:  # noqa: ANN001
    from agntspace.integrations.email_outbound import load_policy, resolve_attachments

    items = [r.model_dump() if hasattr(r, "model_dump") else dict(r) for r in (refs or [])]
    atts, refusal = resolve_attachments(
        items,
        workspace=getattr(request.app.state, "workspace", None),
        policy=load_policy(getattr(request.app.state, "skills", None)),
        graph=str(getattr(em, "kind", "imap")) == "m365",
    )
    if refusal:
        raise HTTPException(status_code=400, detail=refusal)
    return atts


@router.get("/accounts")
async def list_email_accounts(request: Request) -> list[dict]:
    """List all configured email accounts."""
    return _registry(request).list_accounts()


@router.get("/status")
async def email_status(request: Request, account: str = "default") -> dict:
    """Get email connection status."""
    reg = _registry(request)
    if account == "default":
        em = reg.get_default()
    else:
        em = reg.get(account)
    if em:
        status = await em.check_status()
        return {
            "connected": status.connected,
            "email": status.metadata.get("email", ""),
            "last_sync": status.last_sync,
            "account": account,
        }
    # Legacy compat: check if any account is connected
    accounts = reg.list_accounts()
    if accounts:
        first = accounts[0]
        return {"connected": first["connected"], "email": first["email"], "account": first["id"]}
    return {"connected": False, "email": "", "account": ""}


@router.post("/connect")
async def connect_email(request: Request, body: EmailConnectRequest) -> dict:
    """Connect email with IMAP/SMTP credentials.

    The ``account`` field is optional — defaults to a slug derived from the
    email domain (e.g. ``gmail``, ``outlook``).  Connecting the same account
    again reconnects it with the new credentials.
    """
    import logging

    log = logging.getLogger(__name__)
    log.info("Email connect: host=%s email=%s", body.imap_host, body.email)

    # Derive account id from email domain if not provided
    account_id = (body.username or "").strip()
    if not account_id:
        domain = body.email.split("@")[-1].split(".")[0] if "@" in body.email else "default"
        # Make unique if domain already exists with a different email
        reg = _registry(request)
        existing = reg.get(domain)
        if existing and existing._config and existing._config.email_address != body.email:
            account_id = body.email.replace("@", "-at-").replace(".", "-")
        else:
            account_id = domain

    creds = {
        "email": body.email,
        "imap_host": body.imap_host,
        "imap_port": body.imap_port,
        "smtp_host": body.smtp_host,
        "smtp_port": body.smtp_port,
        "username": body.username or body.email,
        "password": body.password,
    }
    try:
        reg = _registry(request)
        await reg.connect(account_id, creds)
        request.app.state.credential_store.set(f"email.{account_id}", creds)
        return {"connected": True, "email": body.email, "account": account_id}
    except ConnectionError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/disconnect")
async def disconnect_email(request: Request, account: str = "") -> dict:
    """Disconnect an email account (or all if no account specified)."""
    reg = _registry(request)
    body: dict = {}
    try:
        body = await request.json()
    except Exception:
        pass
    account = body.get("account", account) or ""

    if account:
        await reg.disconnect(account)
        request.app.state.credential_store.delete(f"email.{account}")
        # Also try legacy key
        request.app.state.credential_store.delete("email")
    else:
        # Disconnect all
        for acct in reg.list_accounts():
            request.app.state.credential_store.delete(f"email.{acct['id']}")
        request.app.state.credential_store.delete("email")
        await reg.disconnect_all()
    return {"connected": False}


@router.get("/count")
async def inbox_count(request: Request, folder: str = "INBOX", account: str = "default") -> dict:
    """Get total and unread email count."""
    _enforce(request, "read_inbox")
    em, aid = _account_or_refuse(request, account)
    counts = await _read_mailbox(em.get_inbox_count, folder=folder)
    counts["account"] = aid
    counts["mailbox"] = _mailbox_of(em)
    return counts


@router.get("/learning")
async def draft_learning(request: Request, limit: int = 20) -> dict:
    """What the agent has learned from the user's draft edits: drafts per status
    (open, sent as written, edited, discarded) and the newest ones — the
    `agntspace email learning` view. True counts (Rule 20)."""
    learning = getattr(request.app.state, "email_learning", None)
    if learning is None:
        raise HTTPException(status_code=503, detail="Draft learning is not running in this deployment")
    _enforce(request, "read_inbox")
    return await learning.summary(limit=max(1, min(int(limit), 200)))


@router.delete("/learning/rules/{rule_id}")
async def remove_style_rule(request: Request, rule_id: str) -> dict:
    """Stop following an approved style rule. It is not proposed again for the
    cooldown set in the email-learning skill (Rule 27: the user can retract)."""
    learning = getattr(request.app.state, "email_learning", None)
    if learning is None:
        raise HTTPException(status_code=503, detail="Draft learning is not running in this deployment")
    _enforce(request, "draft_content")
    removed = await learning.remove_rule(rule_id)
    if removed is None:
        raise HTTPException(status_code=404, detail="No active style rule with that id")
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user", action="email_style_rule_removed",
                summary=f"Removed an email style rule: {removed['text'][:100]}",
                details={"rule_id": rule_id, "text": removed["text"]}, importance="medium",
            )
            request.state.activity_recorded = True  # this event names the rule; skip the middleware's generic row
        except Exception:  # noqa: BLE001 — the rule is removed; a failed log must not undo the answer
            log.warning("email learning: rule removed but not logged", exc_info=True)
    return {"removed": rule_id, "text": removed["text"]}


@router.get("/summary")
async def mailbox_summary(request: Request, hours: int = 24) -> dict:
    """Every mailbox: unread, arrivals in the last ``hours`` and the newest
    few — the dock's Email panel and `agntspace email summary`. A mailbox
    that cannot be read says why instead of reading as empty."""
    from agntspace.integrations.email_summary import summarize_mailboxes

    _enforce(request, "read_inbox")
    hours = max(1, min(int(hours), 24 * 7))
    return await _run_sync(summarize_mailboxes, _registry(request), hours=hours)


@router.post("/draft")
async def save_draft(request: Request, body: EmailSendRequest, account: str = "default") -> dict:
    """Save an email as a draft in the mailbox's Drafts folder (Gmail/IMAP or Outlook)."""
    _enforce(request, "draft_content")
    em, aid = _account_or_refuse(request, account)
    atts = _attachments_or_refuse(request, body.attachments, em)
    success = await _run_sync(em.save_draft, to=body.to, subject=body.subject, body=body.body, cc=body.cc, attachments=atts)
    if not success:
        raise HTTPException(status_code=500, detail=t("api.email.draft_save_failed"))
    return {
        "drafted": True,
        "account": aid,
        "mailbox": _mailbox_of(em),
        "to": body.to,
        "cc": body.cc,
        "subject": body.subject,
        "attachments": [a.filename for a in atts],
    }


@router.get("/inbox")
async def list_inbox(
    request: Request,
    limit: int = 20,
    unread_only: bool = False,
    folder: str = "INBOX",
    query: str = "",
    account: str = "default",
) -> dict:
    """List emails in a folder of one mailbox (Rule-20 shape: the page plus the mailbox it came from)."""
    _enforce(request, "read_inbox")
    em, aid = _account_or_refuse(request, account)

    emails = await _read_mailbox(em.list_emails, folder=folder, limit=limit, unread_only=unread_only, search_query=(query.strip() or None))
    items = [
        {
            "uid": e.uid,
            "subject": e.subject,
            "sender": e.sender,
            "date": e.date,
            "snippet": e.snippet,
            "is_read": e.is_read,
        }
        for e in emails
    ]
    return {"items": items, "total": len(items), "has_more": len(items) >= limit, "account": aid, "mailbox": _mailbox_of(em), "folder": folder}


@router.get("/message/{uid}")
async def read_email(request: Request, uid: str, folder: str = "INBOX", account: str = "default") -> dict:
    """Read a single email."""
    _enforce(request, "read_inbox")
    em, aid = _account_or_refuse(request, account)

    msg = await _run_sync(em.read_email, uid, folder=folder)
    if not msg:
        raise HTTPException(status_code=404, detail=t("api.email.not_found"))

    headers = getattr(msg, "headers", None) or {}
    return {
        "uid": msg.uid,
        "account": aid,
        "mailbox": _mailbox_of(em),
        "folder": msg.folder or folder,
        "subject": msg.subject,
        "sender": msg.sender,
        "to": msg.to,
        "cc": str(headers.get("cc") or ""),
        "date": msg.date,
        "message_id": str(headers.get("message-id") or ""),
        "body": msg.body,
        "is_read": msg.is_read,
    }


@router.get("/search")
async def search_emails(
    request: Request, q: str, folder: str = "INBOX", limit: int = 20, account: str = "default"
) -> list[dict]:
    """Search emails by subject or sender."""
    _enforce(request, "read_inbox")
    em, _aid = _account_or_refuse(request, account)

    emails = await _read_mailbox(em.search_emails, q, folder=folder, limit=limit)
    return [
        {
            "uid": e.uid,
            "subject": e.subject,
            "sender": e.sender,
            "date": e.date,
            "snippet": e.snippet,
        }
        for e in emails
    ]


@router.post("/send")
async def send_email(request: Request, body: EmailSendRequest, account: str = "default") -> dict:
    """Send an email from one mailbox — threaded when ``reply_to_uid`` is given,
    with attachments from a project's own areas only (bots B4)."""
    _enforce(request, "send_email")
    em, aid = _account_or_refuse(request, account)
    atts = _attachments_or_refuse(request, body.attachments, em)
    from agntspace.integrations.email_outbound import load_policy

    policy = load_policy(getattr(request.app.state, "skills", None))
    result = await _run_sync(
        em.send_email,
        to=body.to,
        subject=body.subject,
        body=body.body,
        reply_to_uid=(body.reply_to_uid.strip() or None),
        folder=body.folder or "INBOX",
        cc=body.cc,
        bcc=body.bcc,
        attachments=atts,
        reply_prefixes=policy.reply_prefixes if policy else ("re",),
    )
    if not result:
        error = str(getattr(result, "error", "") or "send_failed")
        if error.startswith("missing_scope:"):
            raise HTTPException(
                status_code=409,
                detail={"error": f"Mailbox {aid} is connected without the {error.split(':', 1)[1]} permission — reconnect it to grant sending.", "reason": error, "account": aid},
            )
        if error == "reply_target_not_found":
            raise HTTPException(status_code=404, detail={"error": f"The message to reply to (uid {body.reply_to_uid}) was not found in {body.folder} of {aid}; nothing was sent.", "reason": error, "account": aid})
        raise HTTPException(status_code=500, detail={"error": t("api.email.send_failed"), "reason": error, "account": aid})

    return {
        "sent": True,
        "account": aid,
        "mailbox": _mailbox_of(em),
        "to": body.to,
        "cc": body.cc,
        "subject": getattr(result, "subject", "") or body.subject,
        "message_id": getattr(result, "message_id", ""),
        "in_reply_to": getattr(result, "in_reply_to", ""),
        "attachments": list(getattr(result, "attachments", []) or []),
        "confirmed_by": "user" if _user_confirmed(request) else "contract",
    }


@router.get("/folders")
async def list_folders(request: Request, account: str = "default") -> list[str]:
    """List available email folders."""
    _enforce(request, "list_folders")
    em, _aid = _account_or_refuse(request, account)
    return await _read_mailbox(em.list_folders)


@router.post("/message/{uid}/move")
async def move_email(request: Request, uid: str, body: EmailMoveRequest, folder: str = "INBOX") -> dict:
    """Move an email to another folder."""
    _enforce(request, "move_email")
    em = _get_account(request, request.query_params.get("account", "default"))
    if not em:
        raise HTTPException(status_code=400, detail=t("api.email.not_connected"))
    success = await _run_sync(em.move_email, uid, folder, body.to_folder)
    return {"moved": success}


@router.post("/message/{uid}/read")
async def mark_read(request: Request, uid: str, folder: str = "INBOX") -> dict:
    """Mark email as read."""
    em = _get_account(request, request.query_params.get("account", "default"))
    if not em:
        raise HTTPException(status_code=400, detail=t("api.email.not_connected"))
    await _run_sync(em.mark_read, uid, folder)
    return {"marked": "read"}


@router.post("/message/{uid}/unread")
async def mark_unread(request: Request, uid: str, folder: str = "INBOX") -> dict:
    """Mark email as unread."""
    em = _get_account(request, request.query_params.get("account", "default"))
    if not em:
        raise HTTPException(status_code=400, detail=t("api.email.not_connected"))
    await _run_sync(em.mark_unread, uid, folder)
    return {"marked": "unread"}


@router.post("/sync")
async def sync_email(request: Request) -> dict:
    """Sync email — check for new messages."""
    em = _get_account(request, request.query_params.get("account", "default"))
    if not em:
        raise HTTPException(status_code=400, detail=t("api.email.not_connected"))
    return await em.sync()
