"""A run's Test Inbox state: one address per inbox name, the emails seen, the claims.

The owner is the host's: ``session:<kane id>/run:<token>/`` in auteur, ``session:export-<id>/``
in an exported test, ``session:<id>/`` in v16-runner. Claims are per-process memory, never
sent to the service: a claimed email is not offered again by this ``InboxSession``.
"""

from __future__ import annotations

import asyncio
import re
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from .rule import EmailRule, describe

# The service's inbox-name rule (auteur-inbox-service pkg/service/inbox/const.go).
INBOX_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,29}$")
RESERVED_INBOX_NAMES = frozenset({"new"})

# The service's list cap: every list asks for this many.
LIST_LIMIT = 10

# The service accepts these owner types (auteur-inbox-service pkg/service/inbox/inbox.go).
OWNER_TYPES = frozenset({"session", "instance"})

_FRACTION = re.compile(r"\.(\d+)")


class InboxError(Exception):
    """A refusal from the inbox service or the controller, or a check that failed here."""

    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(f"Test Inbox error {status}: {message}")


class InboxRuleMiss(InboxError):
    """The wait ended with no email matching the recorded rule. Its text is v16's miss
    message; auteur catches it to run the rule-miss heal, exports fail with it."""

    def __init__(self, *, inbox: str, rule: EmailRule, waited_s: int, read_id: str = "",
                 truncated: bool = False, failure: str = ""):
        message = (f"no email in {inbox} matched the recorded rule ({describe(rule)}) "
                   f"in {waited_s} s")
        if failure:
            message += f"; listing the inbox failed: {failure}"
        if truncated:
            message += "; older emails may be out of view"
        super().__init__(404, message)
        self.args = (message,)
        self.inbox = inbox
        self.rule = rule
        self.wait = waited_s
        self.read_id = read_id

    def __str__(self) -> str:
        return self.message


class InboxClientProtocol(Protocol):
    """The host's client for the inbox (v16-runner: the controller's routes; exports and auteur:
    the service, ``client.ServiceInboxClient``). A refusal raises ``InboxError``."""

    async def address(self, name: str, owner_type: str, owner_id: str) -> dict[str, Any]:
        """An address in inbox ``name`` for the owner: the service's answer."""
        ...

    async def list_emails(self, address: str, limit: int = 10) -> list[dict[str, Any]]:
        """The address's newest emails, newest first."""
        ...


class InboxLookupClientProtocol(Protocol):
    """A client that can look an inbox up (the service client). Optional: without it a fixed
    inbox is usable only once a step typed it."""

    async def get_inbox(self, name: str) -> dict[str, Any]:
        """The inbox: its ``type`` is ``fixed`` or ``unique``."""
        ...


class OwnerEndClientProtocol(Protocol):
    """A client that can end owners (the service client). Optional: v16-runner's client goes
    through the controller and kane-cli ends its owners, so ``InboxSession.end`` is never called
    there."""

    async def end_owner(self, prefix: str) -> None:
        """End every address whose owner id starts with ``prefix``, with its emails."""
        ...


class SyncInboxClientProtocol(Protocol):
    """The sync calls ``InboxSession.address_sync`` and ``end_sync`` need."""

    def address(self, name: str, owner_type: str, owner_id: str) -> dict[str, Any]: ...

    def end_owner(self, prefix: str) -> None: ...


def _parse_time(value: str) -> datetime:
    """An RFC 3339 time as the service writes it (Go's RFC3339Nano), cut to milliseconds: the
    precision emails are ordered and shown at, the same in every binding."""
    s = value.strip().replace("Z", "+00:00")
    s = _FRACTION.sub(lambda m: "." + m.group(1)[:3].ljust(3, "0"), s, count=1)
    dt = datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def format_time(dt: datetime) -> str:
    """RFC 3339 in UTC with milliseconds."""
    return dt.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _format_sender(entries: Any) -> str:
    parts = []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not entry.get("address"):
            continue
        name = (entry.get("name") or "").strip()
        parts.append(f"{name} <{entry['address']}>" if name else entry["address"])
    return ", ".join(parts)


@dataclass(frozen=True)
class Email:
    """One received email, from the service's answer."""

    id: str
    sender: str  # each sender as "Name <address>" (or the bare address), joined with ", "
    subject: str
    received_at: datetime
    text: str
    html: str
    attachments: tuple[tuple[str, int], ...]  # (file name, size in bytes)

    @property
    def preview(self) -> str:
        """The first 100 characters of the text body, whitespace collapsed."""
        return " ".join(self.text.split())[:100]

    @classmethod
    def from_service(cls, d: dict[str, Any]) -> Email:
        return cls(
            id=str(d["id"]),
            sender=_format_sender(d.get("from")),
            subject=d.get("subject", "") or "",
            received_at=_parse_time(d["receivedAt"]),
            text=d.get("text", "") or "",
            html=d.get("html", "") or "",
            attachments=tuple(
                (a.get("fileName", "") or "", int(a.get("size", 0) or 0))
                for a in (d.get("attachments") or []) if isinstance(a, dict)
            ),
        )


def check_inbox_name(name: str) -> None:
    """Raise InboxError unless name is a valid inbox name for the service."""
    if not INBOX_NAME_RE.match(name or "") or name in RESERVED_INBOX_NAMES:
        raise InboxError(400, f"invalid inbox name {name!r}: 3-30 characters, lowercase letters, "
                              "digits and _, starting with a letter; 'new' is reserved")


def _id_order(email_id: str) -> int:
    return int(email_id) if email_id.isdigit() else -1


class InboxSession:
    """The inboxes one run uses. Every address is owned by ``owner_id`` (a prefix the service
    ends in one call). ``address`` and ``address_sync`` share one cache.

    ``allow_fixed``: whether a fixed inbox (the service answers without this run's owner) may
    be used. Off, it is refused (409), as kane-cli authoring needs. On (Kane authoring and
    replay, kane-cli replay and evidence runs, exported tests), its address is used as is and
    the user manages its emails: every email in it is offered, those from before this run
    too, so a test can read one another test's flow sent. ``end`` ends only this run's owner,
    never a fixed inbox."""

    def __init__(self, client: InboxClientProtocol, owner_id: str, owner_type: str = "session",
                 sync_client: SyncInboxClientProtocol | None = None, allow_fixed: bool = False):
        if not owner_id:
            raise InboxError(400, "an inbox owner id is required")
        if owner_type not in OWNER_TYPES:
            raise InboxError(400, f"invalid inbox owner type {owner_type!r}: "
                                  f"one of {sorted(OWNER_TYPES)}")
        self.client = client
        self.sync_client = sync_client
        self.owner_id = owner_id
        self.owner_type = owner_type
        self.allow_fixed = allow_fixed
        self._addresses: dict[str, str] = {}  # inbox name → address, in first-use order
        self._lock = asyncio.Lock()
        # Guards _addresses across the sync path (any thread) and the async path. Held only
        # around the cache, plus the sync HTTP call, never across an await.
        self._cache_lock = threading.Lock()
        self._kept: dict[str, dict[str, Email]] = {}  # address → id → email
        self._full: dict[str, bool] = {}
        self._claimed: set[str] = set()
        # Classic Kane's email step (email_step.py): emails count from when the address was made
        # (an owned address's createdAt on the service's clock), or for a fixed inbox from this
        # run's start; each read claims at the service under its own claimedBy; a step that could
        # not save values reads that email again.
        self.started_at = format_time(datetime.now(UTC))
        self._since: dict[str, str] = {}
        self._run_tag = uuid.uuid4().hex[:6]
        self._reads = 0
        self.unfinished: dict[str, dict[str, Any]] = {}  # step id → the email it read

    def _accept(self, name: str, answer: dict[str, Any]) -> str:
        if answer.get("ownerId") != self.owner_id and not self.allow_fixed:
            raise InboxError(
                409, f"inbox {name} is a fixed inbox; tests can only use unique inboxes")
        address = answer.get("address") or ""
        if not address:
            raise InboxError(502, f"the inbox service gave no address for inbox {name}")
        self._since.setdefault(name, (answer.get("ownerId") and answer.get("createdAt")) or self.started_at)
        return address

    async def address(self, name: str) -> str:
        """This run's address in inbox ``name``, made on first use."""
        check_inbox_name(name)
        async with self._lock:
            with self._cache_lock:
                if name in self._addresses:
                    return self._addresses[name]
            answer = await self.client.address(name, self.owner_type, self.owner_id)
            address = self._accept(name, answer)
            with self._cache_lock:
                # The sync path may have made it meanwhile: the service returns the owner's
                # latest address, so both are the same.
                return self._addresses.setdefault(name, address)

    def address_sync(self, name: str) -> str:
        """``address`` for sync callers (an exported test's ``var()``): a blocking call that
        never waits on the async lock, so it is safe from a running event loop's thread."""
        check_inbox_name(name)
        if self.sync_client is None:
            raise InboxError(500, "no sync inbox client: this host makes addresses before the "
                                  "code runs")
        with self._cache_lock:
            if name not in self._addresses:
                answer = self.sync_client.address(name, self.owner_type, self.owner_id)
                self._addresses[name] = self._accept(name, answer)
            return self._addresses[name]

    def address_of(self, name: str) -> str | None:
        """The address already made for inbox ``name``, without a service call."""
        with self._cache_lock:
            return self._addresses.get(name)

    def names(self) -> list[str]:
        """The inboxes this session has an address in, in first-use order."""
        return list(self._addresses)

    async def open_fixed(self, name: str) -> str | None:
        """The address of inbox ``name`` when it is a fixed inbox this run may use, so a step can
        read it without typing it first (its one address is the same in every test). None for a
        unique inbox, one that does not exist, a run that refuses fixed inboxes, or a client that
        cannot look inboxes up: those are read only after a step typed the address."""
        known = self.address_of(name)
        if known is not None:
            return known
        get_inbox = getattr(self.client, "get_inbox", None)
        if not self.allow_fixed or get_inbox is None:
            return None
        check_inbox_name(name)
        try:
            inbox = await get_inbox(name)
        except InboxError as err:
            if err.status == 404:
                return None
            raise
        if inbox.get("type") != "fixed":
            return None
        return await self.address(name)

    async def unclaimed(self, name: str) -> tuple[list[Email], bool]:
        """The inbox's unclaimed emails, newest first, and whether a list hit the service's cap
        (older emails may then be out of view).

        Every call lists the newest emails and merges them by id. The service dates an email
        by when its raw mail was stored, so one processed late can carry an earlier time than
        an email already seen; a received-after cursor would never list it.
        """
        address = await self.address(name)
        rows = await self.client.list_emails(address, limit=LIST_LIMIT)
        if len(rows) >= LIST_LIMIT:
            self._full[address] = True
        kept = self._kept.setdefault(address, {})
        for row in rows:
            email = Email.from_service(row)
            kept[email.id] = email
        emails = sorted((e for e in kept.values() if e.id not in self._claimed),
                        key=lambda e: (e.received_at, _id_order(e.id)), reverse=True)
        return emails, self._full.get(address, False)

    def email(self, email_id: str) -> Email | None:
        """An email already listed in any of this run's inboxes."""
        for kept in self._kept.values():
            if email_id in kept:
                return kept[email_id]
        return None

    def since(self, name: str) -> str:
        """When emails to inbox ``name`` count from (its address must be made)."""
        return self._since.get(name) or self.started_at

    def claimed_by(self, step_id: str) -> str:
        """A new claimedBy for one email read of ``step_id``: retries of that read reuse it."""
        self._reads += 1
        return f"{step_id}#{self._run_tag}-{self._reads}"

    def claim(self, email_id: str) -> None:
        self._claimed.add(email_id)

    def release(self, email_id: str) -> None:
        """Undo a claim: a step that read this email runs again in the same run."""
        self._claimed.discard(email_id)

    def is_claimed(self, email_id: str) -> bool:
        return email_id in self._claimed

    def claimed_count(self, name: str) -> int:
        """How many emails listed in inbox ``name`` this run already claimed (earlier reads)."""
        address = self.address_of(name)
        kept = self._kept.get(address, {}) if address is not None else {}
        return sum(1 for email_id in kept if email_id in self._claimed)

    async def end(self) -> None:
        """End this run's owner at the service: every address under it, with its emails.
        The client must also be an ``OwnerEndClientProtocol``."""
        end_owner = getattr(self.client, "end_owner", None)
        if end_owner is None:
            raise InboxError(500, "this inbox client cannot end owners")
        await end_owner(self.owner_id)

    def end_sync(self) -> None:
        """``end`` for sync teardown (process exit, a signal)."""
        if self.sync_client is None:
            raise InboxError(500, "no sync inbox client")
        self.sync_client.end_owner(self.owner_id)


def candidate_dict(email: Email) -> dict[str, Any]:
    """An email as ``EmailReaderProtocol.email_candidates`` lists it: what the picker and the
    rule read."""
    return {"id": email.id, "from": email.sender, "subject": email.subject,
            "received_at": format_time(email.received_at), "preview": email.preview,
            "text": email.text}
