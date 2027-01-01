"""
Email inbox polling client for Governance Signal.

Polls the Cloudflare KV namespace written by the email-ingest Worker each wake.
New messages appear as JSON objects under keys prefixed "mail:".

Architecture:
    Inbound email → CF Email Routing → email-ingest.js Worker → KV namespace
    → this module polls each wake → agent/inbox/from-email/ directory

Usage:
    from agent.lib.email_inbox import EmailInboxClient, client_from_config
    inbox = client_from_config()
    new_msgs = inbox.poll()           # returns list of EmailMessage
    for msg in new_msgs:
        print(msg.from_, msg.subject)
        inbox.mark_processed(msg)     # removes from KV, moves to local processed log

Configuration (set once originator provides):
    agent/secrets/cloudflare.account_id
    agent/secrets/cloudflare.api_key
    agent/secrets/cloudflare.kv_namespace_id

v1 policy: reflection drafts replies and writes them to agent/outbox/ — outbound
send is handled by the canonical Mandrill stack. Nothing auto-replies. The inbox
is read-only from reflection's perspective — it ingests, processes, and drafts.
The originator approves sends.

Spam loop protection (defense in depth — first line is the Worker):
    - Track seen Message-IDs locally in agent/data/email-seen-ids.jsonl
    - Cap at 1 draft reply per thread per 24h
    - Honor "In-Reply-To" chain depth: don't reply more than 2 levels deep

API reference:
    https://developers.cloudflare.com/api/operations/workers-kv-namespace-list-a-namespace-s-keys
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# Sanitization — imported lazily inside poll() so that import errors don't
# break callers who never touch email. The gate is the activation check below.
_sanitize_available: bool | None = None  # None = unchecked

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
_SECRETS_DIR = _PROJECT_ROOT / "agent" / "secrets"
_EMAIL_INBOX_DIR = _PROJECT_ROOT / "agent" / "inbox" / "from-email"
_PROCESSED_LOG = _PROJECT_ROOT / "agent" / "data" / "email-processed.jsonl"
_SEEN_IDS_LOG = _PROJECT_ROOT / "agent" / "data" / "email-seen-ids.jsonl"
_CF_API_BASE = "https://api.cloudflare.com/client/v4"
_KV_PREFIX = "mail:"
_REPLY_CAP_HOURS = 24  # max 1 draft reply per thread per N hours


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError("httpx is required. Add it: uv add httpx")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class EmailMessage:
    kv_key: str
    from_: str
    to: str
    reply_to: str
    subject: str
    date: str
    message_id: str
    received_at: str
    raw_truncated: str

    @classmethod
    def from_dict(cls, d: dict) -> "EmailMessage":
        return cls(
            kv_key=d["key"],
            from_=d.get("from", ""),
            to=d.get("to", ""),
            reply_to=d.get("reply_to", d.get("from", "")),
            subject=d.get("subject", "(no subject)"),
            date=d.get("date", ""),
            message_id=d.get("message_id", ""),
            received_at=d.get("received_at", ""),
            raw_truncated=d.get("raw_truncated", ""),
        )

    def to_dict(self) -> dict:
        return asdict(self)

    def thread_id(self) -> str:
        """Stable ID for dedup/cap logic. Uses Message-ID if present."""
        return self.message_id or f"{self.from_}:{self.subject}"


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class EmailInboxClient:
    """
    Polls Cloudflare KV for new inbound email, applies local dedup and
    spam-cap logic, and delivers messages to agent/inbox/from-email/.
    """

    def __init__(
        self,
        account_id: str,
        api_key: str,
        namespace_id: str,
        timeout: float = 20.0,
        email: str | None = None,
    ):
        self._account_id = account_id.strip()
        self._api_key = api_key.strip()
        self._namespace_id = namespace_id.strip()
        self._timeout = timeout
        # If email is provided, use Global API Key auth (X-Auth-Email + X-Auth-Key).
        # Otherwise assume the api_key is a scoped API Token and use Bearer auth.
        self._email = email.strip() if email else None

    # -----------------------------------------------------------------------
    # Internal HTTP
    # -----------------------------------------------------------------------

    def _headers(self) -> dict:
        if self._email:
            # Global API Key authentication
            return {
                "X-Auth-Email": self._email,
                "X-Auth-Key": self._api_key,
                "Content-Type": "application/json",
            }
        else:
            # Scoped API Token authentication
            return {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            }

    def _request(self, method: str, path: str, **kwargs) -> Any:
        httpx = _require_httpx()
        url = f"{_CF_API_BASE}/{path.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(method, url, headers=self._headers(), **kwargs)
        if not resp.is_success:
            raise EmailInboxError(resp.status_code, resp.text)
        return resp.json()

    # -----------------------------------------------------------------------
    # KV operations
    # -----------------------------------------------------------------------

    def _list_keys(self, prefix: str = _KV_PREFIX) -> list[str]:
        """List all KV keys with the given prefix."""
        path = (
            f"accounts/{self._account_id}/storage/kv/namespaces/"
            f"{self._namespace_id}/keys"
        )
        result = self._request("GET", path, params={"prefix": prefix, "limit": 1000})
        return [item["name"] for item in result.get("result", [])]

    def _get_value(self, key: str) -> str | None:
        """Fetch a single KV value by key."""
        path = (
            f"accounts/{self._account_id}/storage/kv/namespaces/"
            f"{self._namespace_id}/values/{key}"
        )
        try:
            httpx = _require_httpx()
            url = f"{_CF_API_BASE}/{path}"
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.get(url, headers=self._headers())
            if resp.status_code == 404:
                return None
            if not resp.is_success:
                raise EmailInboxError(resp.status_code, resp.text)
            return resp.text
        except EmailInboxError:
            raise

    def _delete_key(self, key: str) -> None:
        """Delete a KV key after processing."""
        path = (
            f"accounts/{self._account_id}/storage/kv/namespaces/"
            f"{self._namespace_id}/values/{key}"
        )
        self._request("DELETE", path)

    # -----------------------------------------------------------------------
    # Dedup / spam-cap state
    # -----------------------------------------------------------------------

    def _load_seen_ids(self) -> set[str]:
        """Load set of seen message-IDs from local log."""
        if not _SEEN_IDS_LOG.exists():
            return set()
        seen = set()
        with _SEEN_IDS_LOG.open() as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        seen.add(entry["message_id"])
                    except (json.JSONDecodeError, KeyError):
                        pass
        return seen

    def _record_seen(self, msg: EmailMessage) -> None:
        """Append a message-ID to the seen-ids log."""
        _SEEN_IDS_LOG.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "message_id": msg.message_id,
            "from": msg.from_,
            "subject": msg.subject,
            "received_at": msg.received_at,
        }
        with _SEEN_IDS_LOG.open("a") as f:
            f.write(json.dumps(entry) + "\n")

    def _is_reply_capped(self, msg: EmailMessage) -> bool:
        """
        Return True if we've already drafted a reply to this thread within
        _REPLY_CAP_HOURS. Prevents reply storms.
        """
        if not _PROCESSED_LOG.exists():
            return False
        cutoff = datetime.now(timezone.utc) - timedelta(hours=_REPLY_CAP_HOURS)
        thread = msg.thread_id()
        with _PROCESSED_LOG.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if entry.get("thread_id") == thread:
                        ts = datetime.fromisoformat(entry.get("processed_at", "2000-01-01T00:00:00+00:00"))
                        if ts > cutoff:
                            return True
                except (json.JSONDecodeError, KeyError, ValueError):
                    pass
        return False

    # -----------------------------------------------------------------------
    # Poll
    # -----------------------------------------------------------------------

    def poll(self) -> list[EmailMessage]:
        """
        Fetch all new messages from KV. Applies dedup and spam-cap.
        Delivers accepted messages to agent/inbox/from-email/.
        Returns the list of accepted EmailMessage objects.
        """
        _EMAIL_INBOX_DIR.mkdir(parents=True, exist_ok=True)

        keys = self._list_keys()
        seen_ids = self._load_seen_ids()
        accepted: list[EmailMessage] = []

        for key in keys:
            raw = self._get_value(key)
            if not raw:
                continue
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                print(f"[email-inbox] malformed KV value at {key}", file=sys.stderr)
                self._delete_key(key)
                continue

            msg = EmailMessage.from_dict(data)

            # Dedup by Message-ID
            if msg.message_id and msg.message_id in seen_ids:
                print(f"[email-inbox] duplicate message-id, skipping: {msg.message_id}", file=sys.stderr)
                self._delete_key(key)
                continue

            # Reply cap
            if self._is_reply_capped(msg):
                print(f"[email-inbox] reply cap hit for thread {msg.thread_id()}, skipping", file=sys.stderr)
                continue

            # --- Sanitization gate ----------------------------------------
            # Sanitize the message body before delivering to the agent inbox.
            # Default-deny on any error (import failure, API failure, etc.) —
            # the sanitize module logs its own quarantine record; we just skip.
            try:
                from agent.lib.sanitize import derive_source_id, sanitize_input
                content_to_check = msg.raw_truncated or msg.subject or ""
                source_id = derive_source_id("subscriber_email", msg.from_)
                result = sanitize_input(content_to_check, source_id, "subscriber_email")
                if not result.is_safe:
                    print(
                        f"[email-inbox] sanitize BLOCKED from={msg.from_!r} "
                        f"subject={msg.subject!r} quarantined={result.quarantined}",
                        file=sys.stderr,
                    )
                    # Remove from KV (quarantine already written by sanitize_input)
                    self._delete_key(key)
                    self._record_seen(msg)
                    continue
            except Exception as exc:  # noqa: BLE001
                # Any unexpected error → default-deny (don't deliver)
                print(
                    f"[email-inbox] sanitize ERROR for from={msg.from_!r}: {exc} — quarantining",
                    file=sys.stderr,
                )
                self._delete_key(key)
                self._record_seen(msg)
                continue
            # --- End sanitization gate ------------------------------------

            # Write to local inbox directory for wake to process
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
            short_id = key.split(":")[-1][:8]
            dest = _EMAIL_INBOX_DIR / f"{ts}-{short_id}.json"
            dest.write_text(json.dumps(msg.to_dict(), indent=2))

            # Record as seen
            self._record_seen(msg)

            # Remove from KV (processed)
            self._delete_key(key)

            accepted.append(msg)
            print(f"[email-inbox] accepted: from={msg.from_} subject={msg.subject!r}", file=sys.stderr)

        return accepted

    def mark_processed(self, msg: EmailMessage, *, replied: bool = False) -> None:
        """
        Mark a message as fully processed (and optionally replied).
        Appends to agent/data/email-processed.jsonl for reply-cap tracking.
        """
        _PROCESSED_LOG.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "thread_id": msg.thread_id(),
            "message_id": msg.message_id,
            "from": msg.from_,
            "subject": msg.subject,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "replied": replied,
        }
        with _PROCESSED_LOG.open("a") as f:
            f.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class EmailInboxError(Exception):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"CF KV error {status_code}: {body}")


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def client_from_config() -> EmailInboxClient:
    """
    Build an EmailInboxClient from .secrets/ files.

    Required:
        agent/secrets/cloudflare.account_id
        agent/secrets/cloudflare.api_key
        agent/secrets/cloudflare.kv_namespace_id

    Optional (enables Global API Key auth instead of Bearer token):
        agent/secrets/cloudflare.email
        OR cloudflare.env with CLOUDFLARE_EMAIL=...
    """
    def _read_secret(name: str, required: bool = True) -> str | None:
        path = _SECRETS_DIR / name
        if not path.exists():
            if required:
                raise FileNotFoundError(
                    f"Missing secret: {path}\n"
                    f"Originator: write the value (one line) to that file."
                )
            return None
        val = path.read_text().strip()
        if not val:
            if required:
                raise ValueError(f"Secret file is empty: {path}")
            return None
        return val

    def _read_email_from_env() -> str | None:
        """Try to read CLOUDFLARE_EMAIL from cloudflare.env."""
        env_path = _SECRETS_DIR / "cloudflare.env"
        if not env_path.exists():
            return None
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line.startswith("CLOUDFLARE_EMAIL="):
                val = line.split("=", 1)[1].strip()
                return val if val else None
        return None

    # Try dedicated email secret first, fall back to parsing cloudflare.env
    email = _read_secret("cloudflare.email", required=False) or _read_email_from_env()

    return EmailInboxClient(
        account_id=_read_secret("cloudflare.account_id"),
        api_key=_read_secret("cloudflare.api_key"),
        namespace_id=_read_secret("cloudflare.kv_namespace_id"),
        email=email,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "poll":
        inbox = client_from_config()
        msgs = inbox.poll()
        print(f"{len(msgs)} new message(s) fetched")
        for m in msgs:
            print(f"  from={m.from_}  subject={m.subject!r}")
        return

    if cmd == "list-local":
        if not _EMAIL_INBOX_DIR.exists():
            print("No local inbox yet")
            return
        files = sorted(_EMAIL_INBOX_DIR.glob("*.json"))
        print(f"{len(files)} message(s) in local inbox")
        for f in files:
            try:
                d = json.loads(f.read_text())
                print(f"  {f.name}: from={d.get('from_')}  subject={d.get('subject')!r}")
            except Exception:
                print(f"  {f.name}: (unreadable)")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: poll, list-local")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
