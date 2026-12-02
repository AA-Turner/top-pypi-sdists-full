"""Native email integration via IMAP/SMTP. No external tools needed."""

from __future__ import annotations

import email
import email.header
import email.utils
import imaplib
import logging
import smtplib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from agntspace.integrations.base import Integration, IntegrationStatus
from agntspace.integrations.email_outbound import Attachment, reply_subject

log = logging.getLogger(__name__)

# Socket timeout for every IMAP and SMTP connection. Without one, a server
# that accepts the connection and never answers blocks the calling thread
# forever (2026-11-23: the worker sat in startup for 2.5 hours). A structural
# safety net, not strategy (Rule 12).
MAIL_SOCKET_TIMEOUT_SECONDS = 30.0


class MailboxUnreadable(RuntimeError):
    """A mailbox read that failed, raised instead of returning an empty
    result. An empty inbox and a refused sign-in looked the same ("0
    unread"), so the agent, the briefing and the UI reported a mailbox they
    could not read as empty. ``reason`` is a stable code a surface can
    explain; the message is the English fallback."""

    MESSAGES = {
        "sign_in_expired": "The mail provider no longer accepts the saved sign-in. Sign in to this mailbox again.",
        "sign_in_failed": "The saved sign-in could not be used. Sign in to this mailbox again.",
        "not_permitted": "The mailbox refused access to this sign-in.",
        "unreachable": "The mail server did not answer.",
    }

    def __init__(self, reason: str, mailbox: str = "") -> None:
        self.reason = reason
        self.mailbox = mailbox
        super().__init__(self.MESSAGES.get(reason, f"The mailbox could not be read ({reason})."))


@dataclass
class EmailMessage:
    """A parsed email message."""

    uid: str
    subject: str
    sender: str
    to: str
    date: str
    body: str
    is_read: bool = False
    folder: str = "INBOX"
    snippet: str = ""
    headers: dict = field(default_factory=dict)


@dataclass
class EmailConfig:
    """IMAP/SMTP configuration."""

    email_address: str = ""
    imap_host: str = ""
    imap_port: int = 993
    smtp_host: str = ""
    smtp_port: int = 587
    username: str = ""
    password: str = ""
    use_ssl: bool = True


@dataclass
class SendResult:
    """What a send produced (bots B4). Truthy when the message left — the
    pre-B4 callers tested a bool and still can — and carries the headers a
    reply thread is built on, so the tool result, the route response and
    the CLI can all state the Message-ID / In-Reply-To that were actually
    written (Rule 16: never a made-up id)."""

    ok: bool
    message_id: str = ""
    in_reply_to: str = ""
    references: str = ""
    subject: str = ""
    attachments: list[str] = field(default_factory=list)
    error: str = ""

    def __bool__(self) -> bool:
        return self.ok

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "message_id": self.message_id,
            "in_reply_to": self.in_reply_to,
            "references": self.references,
            "subject": self.subject,
            "attachments": list(self.attachments),
            "error": self.error,
        }


def build_outgoing(
    *,
    sender: str,
    to: str,
    subject: str,
    body: str,
    cc: str = "",
    bcc: str = "",
    original: EmailMessage | None = None,
    attachments: list[Attachment] | None = None,
    reply_prefixes: tuple[str, ...] = ("re",),
) -> tuple[MIMEMultipart, dict]:
    """The outbound MIME message + the header facts it carries.

    Every message gets a ``Message-ID`` (minted under the sender's domain)
    and a ``Date``. A reply (``original`` given) gets ``In-Reply-To`` = the
    original's Message-ID and ``References`` = the original's References +
    its Message-ID (RFC 5322 §3.6.4), and a subject that carries exactly one
    reply marker. Attachments make it ``multipart/mixed`` around the
    ``multipart/alternative`` text part. ``Bcc`` is set as a header so
    ``smtplib.send_message`` addresses it — smtplib strips the header
    before the bytes leave (it never reaches the other recipients).
    """
    atts = list(attachments or [])
    text_part = MIMEText(body, "plain", "utf-8")
    if atts:
        msg = MIMEMultipart("mixed")
        alt = MIMEMultipart("alternative")
        alt.attach(text_part)
        msg.attach(alt)
    else:
        msg = MIMEMultipart("alternative")
        msg.attach(text_part)
    domain = sender.rsplit("@", 1)[-1].strip() if "@" in sender else None
    message_id = email.utils.make_msgid(domain=domain or None)
    in_reply_to = references = ""
    subj = subject
    if original is not None:
        omid = str(original.headers.get("message-id") or "").strip()
        if omid:
            in_reply_to = omid
            prior = str(original.headers.get("references") or "").strip()
            references = f"{prior} {omid}".strip() if prior else omid
        subj = reply_subject(subject, original.subject, reply_prefixes)
    msg["From"] = sender
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc
    msg["Subject"] = subj
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = message_id
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = references
    for a in atts:
        maintype, _, subtype = (a.mime or "application/octet-stream").partition("/")
        part = MIMEBase(maintype or "application", subtype or "octet-stream")
        part.set_payload(a.data)
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=a.filename)
        msg.attach(part)
    meta = {
        "message_id": message_id,
        "in_reply_to": in_reply_to,
        "references": references,
        "subject": subj,
        "attachments": [a.filename for a in atts],
    }
    return msg, meta


class EmailIntegration(Integration):
    """Native email client using IMAP for reading and SMTP for sending."""

    name = "email"
    description = "Read, search, and send emails via IMAP/SMTP"

    def __init__(self) -> None:
        self._config: EmailConfig | None = None
        self._connected = False
        self._imap: imaplib.IMAP4_SSL | imaplib.IMAP4 | None = None
        self._last_sync: str = ""

    async def connect(self, credentials: dict) -> None:
        """Connect with IMAP/SMTP credentials."""
        import asyncio

        self._config = EmailConfig(
            email_address=credentials.get("email", "").strip(),
            imap_host=credentials.get("imap_host", "").strip(),
            imap_port=int(credentials.get("imap_port", 993)),
            smtp_host=credentials.get("smtp_host", "").strip(),
            smtp_port=int(credentials.get("smtp_port", 587)),
            username=credentials.get("username", credentials.get("email", "")).strip(),
            password=credentials.get("password", "").replace(" ", ""),
            use_ssl=credentials.get("use_ssl", True),
        )

        # Test IMAP connection in thread pool (imaplib is blocking)
        def _test_connection() -> None:
            imap = self._connect_imap()
            imap.logout()

        try:
            await asyncio.get_event_loop().run_in_executor(None, _test_connection)
            self._connected = True
            log.debug("Email connected: %s via %s", self._config.email_address, self._config.imap_host)
        except Exception as e:
            self._connected = False
            raise ConnectionError(f"IMAP connection failed: {e}") from e

    async def disconnect(self) -> None:
        import contextlib

        if self._imap:
            with contextlib.suppress(Exception):
                self._imap.logout()
            self._imap = None
        self._connected = False
        self._config = None

    async def check_status(self) -> IntegrationStatus:
        return IntegrationStatus(
            name=self.name,
            connected=self._connected,
            last_sync=self._last_sync,
            metadata={"email": self._config.email_address if self._config else ""},
        )

    async def sync(self) -> dict:
        """Fetch recent unread email count."""
        import asyncio

        if not self._connected or not self._config:
            return {"error": "Not connected"}
        try:
            emails = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.list_emails(folder="INBOX", unread_only=True, limit=10)
            )
            self._last_sync = datetime.now(UTC).isoformat()
            return {
                "unread": len(emails),
                "subjects": [e.subject for e in emails[:5]],
                "status": "ok",
            }
        except Exception as e:
            return {"error": str(e)}

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ---- Email operations ----

    def get_inbox_count(self, folder: str = "INBOX") -> dict:
        """Get total and unread email counts for a folder.

        For Gmail: uses X-GM-RAW to query only the Primary category,
        excluding Promotions, Social, Updates, Forums.
        """
        if not self._config:
            return {"total": 0, "unread": 0}

        imap = self._connect_imap()
        try:
            status, data = imap.select(folder, readonly=True)
            total_all = int(data[0]) if data[0] else 0

            # Try Gmail-specific: only Primary category
            is_gmail = "gmail" in (getattr(self._config, "imap_host", "") or "").lower()
            if is_gmail:
                try:
                    _, primary_data = imap.search(None, 'X-GM-RAW', '"category:primary"')
                    total = len(primary_data[0].split()) if primary_data[0] else 0

                    _, unread_data = imap.search(None, 'X-GM-RAW', '"category:primary is:unread"')
                    unread = len(unread_data[0].split()) if unread_data[0] else 0

                    return {"total": total, "unread": unread, "total_all": total_all, "folder": folder}
                except Exception:
                    pass  # fall through to standard IMAP

            # Standard IMAP fallback
            _, unread_data = imap.search(None, "(UNSEEN)")
            unread = len(unread_data[0].split()) if unread_data[0] else 0

            return {"total": total_all, "unread": unread, "folder": folder}
        finally:
            imap.logout()

    def save_draft(
        self,
        to: str,
        subject: str,
        body: str,
        *,
        cc: str = "",
        attachments: list[Attachment] | None = None,
    ) -> bool:
        """Save an email as a draft in the Gmail/IMAP Drafts folder."""
        if not self._config:
            return False

        msg, _meta = build_outgoing(
            sender=self._config.email_address, to=to, subject=subject, body=body, cc=cc, attachments=attachments,
        )

        imap = self._connect_imap()
        try:
            # Gmail uses "[Gmail]/Drafts", other providers may use "Drafts"
            draft_folder = "[Gmail]/Drafts"
            try:
                imap.select(draft_folder)
            except Exception:
                draft_folder = "Drafts"
                imap.select(draft_folder)

            imap.append(
                draft_folder, "\\Draft",
                None, msg.as_bytes(),
            )
            log.info("Draft saved to %s: %s", draft_folder, subject)
            return True
        except Exception:
            log.exception("Failed to save draft")
            return False
        finally:
            imap.logout()

    def list_emails(
        self,
        folder: str = "INBOX",
        limit: int = 20,
        unread_only: bool = False,
        search_query: str | None = None,
    ) -> list[EmailMessage]:
        """List emails from a folder."""
        if not self._config:
            return []

        imap = self._connect_imap()
        try:
            imap.select(folder, readonly=True)

            is_gmail = "gmail" in (getattr(self._config, "imap_host", "") or "").lower()

            if search_query:
                if is_gmail:
                    _, data = imap.search(None, 'X-GM-RAW', f'"category:primary {search_query}"')
                else:
                    criteria = f'(OR SUBJECT "{search_query}" FROM "{search_query}")'
                    _, data = imap.search(None, criteria)
            elif unread_only:
                if is_gmail:
                    _, data = imap.search(None, 'X-GM-RAW', '"category:primary is:unread"')
                else:
                    _, data = imap.search(None, "(UNSEEN)")
            else:
                if is_gmail:
                    _, data = imap.search(None, 'X-GM-RAW', '"category:primary"')
                else:
                    _, data = imap.search(None, "ALL")
            uids = data[0].split()

            # Take the most recent
            uids = uids[-limit:] if len(uids) > limit else uids
            uids.reverse()

            messages = []
            for uid in uids:
                msg = self._fetch_message(imap, uid, folder)
                if msg:
                    messages.append(msg)

            return messages
        finally:
            imap.logout()

    def read_email(self, uid: str, folder: str = "INBOX") -> EmailMessage | None:
        """Read a single email by UID."""
        if not self._config:
            return None

        imap = self._connect_imap()
        try:
            imap.select(folder, readonly=False)
            msg = self._fetch_message(imap, uid.encode(), folder, full_body=True)
            if msg:
                # Mark as read
                imap.store(uid.encode(), "+FLAGS", "\\Seen")
            return msg
        finally:
            imap.logout()

    def search_emails(self, query: str, folder: str = "INBOX", limit: int = 20) -> list[EmailMessage]:
        """Search emails by subject or sender."""
        return self.list_emails(folder=folder, limit=limit, search_query=query)

    def _fetch_original(self, uid: str, folder: str) -> EmailMessage | None:
        """The message a reply threads onto — headers only, read-only select
        (unlike `read_email` this never marks it seen)."""
        imap = self._connect_imap()
        try:
            imap.select(folder, readonly=True)
            return self._fetch_message(imap, uid.encode(), folder, full_body=False)
        except Exception:
            log.debug("reply target %s in %s not fetched", uid, folder, exc_info=True)
            return None
        finally:
            try:
                imap.logout()
            except Exception:  # noqa: BLE001
                pass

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
        """Send an email via SMTP.

        ``reply_to_uid`` (bots B4) threads the message onto that uid in
        ``folder``: In-Reply-To / References from the original's headers and
        a single reply marker on the subject. If the original cannot be
        fetched the send is REFUSED (``reply_target_not_found``) — an
        unthreaded mail is not what was asked for.
        """
        if not self._config:
            return SendResult(ok=False, error="not_connected")

        original: EmailMessage | None = None
        if reply_to_uid:
            original = self._fetch_original(str(reply_to_uid), folder or "INBOX")
            if original is None:
                return SendResult(ok=False, error="reply_target_not_found")

        msg, meta = build_outgoing(
            sender=self._config.email_address,
            to=to,
            subject=subject,
            body=body,
            cc=cc,
            bcc=bcc,
            original=original,
            attachments=attachments,
            reply_prefixes=reply_prefixes,
        )

        try:
            if self._config.smtp_port == 465:
                smtp = smtplib.SMTP_SSL(
                    self._config.smtp_host,
                    self._config.smtp_port,
                    timeout=MAIL_SOCKET_TIMEOUT_SECONDS,
                )
            else:
                smtp = smtplib.SMTP(
                    self._config.smtp_host,
                    self._config.smtp_port,
                    timeout=MAIL_SOCKET_TIMEOUT_SECONDS,
                )
                smtp.starttls()

            smtp.login(self._config.username, self._config.password)
            smtp.send_message(msg)
            smtp.quit()
            log.info("Email sent to %s: %s", to, meta["subject"])
            return SendResult(ok=True, **meta)
        except Exception:
            log.exception("Failed to send email")
            return SendResult(ok=False, error="smtp_failed", subject=meta["subject"], attachments=meta["attachments"])

    def sent_folder(self, candidates: list[str] | tuple[str, ...] = ()) -> str:
        """The Sent folder: the one the server flags ``\\Sent`` (RFC 6154), else
        the first of ``candidates`` that exists, else ""."""
        if not self._config:
            return ""
        imap = self._connect_imap()
        try:
            _, lines = imap.list()
        finally:
            imap.logout()
        names: list[str] = []
        for raw in lines or []:
            line = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
            parts = line.split('"')
            name = parts[-2] if len(parts) >= 4 else line.split()[-1]
            if "\\sent" in line.split(")")[0].lower():
                return name
            names.append(name)
        for candidate in candidates:
            if candidate in names:
                return candidate
        return ""

    @staticmethod
    def _quoted_folder(folder: str) -> str:
        return f'"{folder}"' if " " in folder and not folder.startswith('"') else folder

    def list_sent(
        self, since: datetime, limit: int = 60, candidates: list[str] | tuple[str, ...] = (),
    ) -> list[EmailMessage]:
        """Messages in the Sent folder since ``since``, newest first, headers only.
        Never applies the Gmail inbox category filter ``list_emails`` uses, and
        opens the folder read-only so nothing is marked as seen."""
        folder = self.sent_folder(candidates)
        if not folder:
            return []
        months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")  # arch:deterministic — IMAP SEARCH date syntax (RFC 3501), not user text
        imap_date = f"{since.day:02d}-{months[since.month - 1]}-{since.year}"
        imap = self._connect_imap()
        try:
            imap.select(self._quoted_folder(folder), readonly=True)
            _, data = imap.search(None, "SINCE", imap_date)
            uids = (data[0].split() if data and data[0] else [])[-max(1, int(limit)):]
            uids.reverse()
            return [m for m in (self._fetch_message(imap, uid, folder) for uid in uids) if m]
        finally:
            imap.logout()

    def read_sent(self, uid: str, folder: str) -> EmailMessage | None:
        """One sent message with its full body, read-only."""
        if not self._config:
            return None
        imap = self._connect_imap()
        try:
            imap.select(self._quoted_folder(folder), readonly=True)
            return self._fetch_message(imap, uid.encode(), folder, full_body=True)
        finally:
            imap.logout()

    def list_folders(self) -> list[str]:
        """List available email folders."""
        if not self._config:
            return []

        imap = self._connect_imap()
        try:
            _, folders = imap.list()
            result = []
            for f in folders or []:
                if isinstance(f, bytes):
                    # Parse folder name from IMAP response
                    parts = f.decode().split('"')
                    if len(parts) >= 4:
                        result.append(parts[-2])
                    else:
                        result.append(f.decode().split()[-1])
            return result
        finally:
            imap.logout()

    def move_email(self, uid: str, from_folder: str, to_folder: str) -> bool:
        """Move an email to another folder."""
        if not self._config:
            return False

        imap = self._connect_imap()
        try:
            imap.select(from_folder)
            imap.copy(uid.encode(), to_folder)
            imap.store(uid.encode(), "+FLAGS", "\\Deleted")
            imap.expunge()
            return True
        except Exception:
            log.exception("Failed to move email")
            return False
        finally:
            imap.logout()

    def mark_read(self, uid: str, folder: str = "INBOX") -> bool:
        """Mark an email as read."""
        if not self._config:
            return False

        imap = self._connect_imap()
        try:
            imap.select(folder)
            imap.store(uid.encode(), "+FLAGS", "\\Seen")
            return True
        except Exception:
            return False
        finally:
            imap.logout()

    def mark_unread(self, uid: str, folder: str = "INBOX") -> bool:
        """Mark an email as unread."""
        if not self._config:
            return False

        imap = self._connect_imap()
        try:
            imap.select(folder)
            imap.store(uid.encode(), "-FLAGS", "\\Seen")
            return True
        except Exception:
            return False
        finally:
            imap.logout()

    # ---- Internal helpers ----

    def _connect_imap(self) -> imaplib.IMAP4_SSL | imaplib.IMAP4:
        if not self._config:
            raise ConnectionError("Email not configured")

        if self._config.use_ssl:
            imap = imaplib.IMAP4_SSL(
                self._config.imap_host,
                self._config.imap_port,
                timeout=MAIL_SOCKET_TIMEOUT_SECONDS,
            )
        else:
            imap = imaplib.IMAP4(
                self._config.imap_host,
                self._config.imap_port,
                timeout=MAIL_SOCKET_TIMEOUT_SECONDS,
            )

        imap.login(self._config.username, self._config.password)
        return imap

    def _fetch_message(
        self,
        imap: imaplib.IMAP4_SSL | imaplib.IMAP4,
        uid: bytes,
        folder: str,
        full_body: bool = False,
    ) -> EmailMessage | None:
        try:
            fetch_cmd = "(RFC822)" if full_body else "(RFC822.HEADER FLAGS BODY.PEEK[TEXT]<0.500>)"
            _, data = imap.fetch(uid, fetch_cmd)
            if not data or not data[0]:
                return None

            raw = data[0][1] if isinstance(data[0], tuple) else data[0]
            if not isinstance(raw, bytes):
                return None

            msg = email.message_from_bytes(raw)

            subject = self._decode_header(msg.get("Subject", ""))
            sender = self._decode_header(msg.get("From", ""))
            to_addr = self._decode_header(msg.get("To", ""))
            date_str = msg.get("Date", "")

            # Extract body
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")

            # Check flags for read status
            flags_data = data[0][0] if isinstance(data[0], tuple) else b""
            is_read = b"\\Seen" in flags_data if isinstance(flags_data, bytes) else False

            snippet = body[:200].replace("\n", " ").strip() if body else ""

            headers = {
                "message-id": str(msg.get("Message-ID", "") or "").strip(),
                "in-reply-to": str(msg.get("In-Reply-To", "") or "").strip(),
                "references": " ".join(str(msg.get("References", "") or "").split()),
                "reply-to": self._decode_header(msg.get("Reply-To", "")),
                "cc": self._decode_header(msg.get("Cc", "")),
            }

            return EmailMessage(
                uid=uid.decode() if isinstance(uid, bytes) else str(uid),
                subject=subject,
                sender=sender,
                to=to_addr,
                date=date_str,
                body=body if full_body else snippet,
                is_read=is_read,
                folder=folder,
                snippet=snippet,
                headers=headers,
            )
        except Exception:
            log.debug("Failed to parse email %s", uid, exc_info=True)
            return None

    @staticmethod
    def _decode_header(value: str) -> str:
        if not value:
            return ""
        decoded_parts = email.header.decode_header(value)
        result = []
        for part, charset in decoded_parts:
            if isinstance(part, bytes):
                result.append(part.decode(charset or "utf-8", errors="replace"))
            else:
                result.append(part)
        return " ".join(result)


class EmailRegistry:
    """Registry of multiple email accounts.

    Each account is an independent ``EmailIntegration`` keyed by a
    user-chosen label (e.g. ``"personal"``, ``"work"``).  The first
    connected account becomes the default.

    Backward compatible: the legacy single-account credential key
    ``"email"`` maps to account ``"default"`` on startup.
    """

    def __init__(self) -> None:
        # IMAP `EmailIntegration`s and (B4) Graph `GraphMailAccount`s — one shape.
        self._accounts: dict[str, Any] = {}

    # -- account lifecycle ---------------------------------------------------

    async def connect(self, account_id: str, credentials: dict) -> EmailIntegration:
        """Connect (or reconnect) an account."""
        em = self._accounts.get(account_id)
        if em and em.is_connected:
            await em.disconnect()
        em = EmailIntegration()
        await em.connect(credentials)
        self._accounts[account_id] = em
        return em

    def attach(self, account_id: str, account: Any) -> None:
        """Register a pre-built account (bots B4: a Graph mailbox) under ``account_id``."""
        self._accounts[account_id] = account

    async def disconnect(self, account_id: str) -> None:
        em = self._accounts.pop(account_id, None)
        if em:
            await em.disconnect()

    async def disconnect_all(self) -> None:
        for em in list(self._accounts.values()):
            await em.disconnect()
        self._accounts.clear()

    # -- queries -------------------------------------------------------------

    def get(self, account_id: str) -> Any | None:
        return self._accounts.get(account_id)

    def account_id_of(self, account: Any) -> str | None:
        for aid, em in self._accounts.items():
            if em is account:
                return aid
        return None

    def resolve(self, account_id: str | None) -> tuple[Any | None, str]:
        """``(account, id)`` for a requested id; ``""``/``"default"`` means the
        default. A named account that is unknown or disconnected resolves to
        ``(None, id)`` so the caller can refuse by name (never fall back to
        another mailbox — sending from the wrong account is worse than not
        sending)."""
        wanted = (account_id or "").strip()
        if wanted and wanted != "default":
            em = self._accounts.get(wanted)
            return (em, wanted) if em is not None and em.is_connected else (None, wanted)
        em = self.get_default()
        if em is None:
            return None, "default"
        return em, self.account_id_of(em) or "default"

    def account_ids(self) -> list[str]:
        return [aid for aid, em in self._accounts.items() if em.is_connected]

    def get_default(self) -> EmailIntegration | None:
        """Return the first connected account (or None)."""
        for em in self._accounts.values():
            if em.is_connected:
                return em
        return None

    def list_accounts(self) -> list[dict]:
        """Return a list of {id, email, connected} for all known accounts."""
        out: list[dict] = []
        for aid, em in self._accounts.items():
            cfg = em._config
            out.append({
                "id": aid,
                "email": cfg.email_address if cfg else "",
                "connected": em.is_connected,
                "kind": str(getattr(em, "kind", "imap") or "imap"),
            })
        return out

    @property
    def has_connected(self) -> bool:
        return any(em.is_connected for em in self._accounts.values())

    # -- backward compat shims -----------------------------------------------

    @property
    def is_connected(self) -> bool:
        """Legacy single-account compat."""
        return self.has_connected

    async def check_status(self) -> IntegrationStatus:
        """Legacy: returns status of default account."""
        em = self.get_default()
        if em:
            return await em.check_status()
        return IntegrationStatus(name="email", connected=False)
