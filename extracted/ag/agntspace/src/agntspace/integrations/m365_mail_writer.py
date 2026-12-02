"""State tracking + inbox write for imported M365 (Graph) emails.

A near-copy of the COM ``outlook-import`` plugin's ``file_writer`` — the
state-by-Message-ID + inbox-write + filename-derivation logic is genuinely
source-agnostic. Duplicated rather than shared per the
plan-m365-graph-mail-ingest.md decision ("duplicate now, extract a shared
``email_inbox_writer`` only if a 3rd email source appears"); the COM copy
lives inside a bundled plugin, and ``integrations/`` must not import from
``plugins/bundled/``. The ONLY substantive difference is ``TRUST_REASON``.

Each email is dropped as markdown into the GLOBAL vault inbox (``inbox/`` →
``agntspace-inbox/``) via the ``VaultWriter`` with ``trust_reason`` so the
runtime guard accepts the write (the plugin boundary owns the ``write_vault``
authorization). The inbox watcher then routes it through ingest → compile
into the ``main`` KB. Incremental state (keyed by ``internetMessageId``) lives
in the plugin data dir, NOT the inbox (the inbox is transient). Emails are
immutable once received, so presence in state IS "already ingested" — no
last_modified comparison needed.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from agntspace.vault.writer import title_to_filename

# Trust label in the VaultWriter audit trail — distinguishes Graph-imported
# emails from COM-imported ones ("outlook_import").
TRUST_REASON = "m365_mail_import"

# ``inbox/`` resolves to ``agntspace-inbox/`` via VaultPaths.
DEFAULT_INBOX_PREFIX = "inbox"


class _Writer(Protocol):
    """Minimal VaultWriter surface this module needs (also the test stub)."""

    def write(self, path: str, content: str, *, trust_reason: str) -> object: ...


@dataclass
class ImportState:
    """Map of ``internetMessageId`` → ``{filename, received}``, JSON-persisted."""

    version: int = 1
    emails: dict[str, dict[str, str]] = field(default_factory=dict)

    def get(self, message_id: str) -> dict[str, str] | None:
        return self.emails.get(message_id)

    def put(self, message_id: str, *, filename: str, received: str) -> None:
        self.emails[message_id] = {"filename": filename, "received": received}

    def to_json(self) -> str:
        return json.dumps(
            {"version": self.version, "emails": self.emails},
            indent=2,
            ensure_ascii=False,
        )

    @classmethod
    def from_json(cls, raw: str) -> ImportState:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return cls()
        if not isinstance(data, dict):
            return cls()
        emails = data.get("emails", {})
        if not isinstance(emails, dict):
            emails = {}
        return cls(version=int(data.get("version", 1) or 1), emails=emails)


def load_state(path: Path) -> ImportState:
    if not path.exists():
        return ImportState()
    try:
        return ImportState.from_json(path.read_text(encoding="utf-8"))
    except OSError:
        return ImportState()


def save_state(path: Path, state: ImportState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(state.to_json(), encoding="utf-8")
    tmp.replace(path)


_DATE_COMPACT_RE = re.compile(r"(\d{4})\D?(\d{2})\D?(\d{2})\D?(\d{2})?\D?(\d{2})?")


def _received_compact(received: str) -> str:
    """``YYYYMMDD-HHMM`` for the filename; ``00000000-0000`` when unparseable."""
    m = _DATE_COMPACT_RE.search(received or "")
    if not m:
        return "00000000-0000"
    y, mo, d = m.group(1), m.group(2), m.group(3)
    hh = m.group(4) or "00"
    mm = m.group(5) or "00"
    return f"{y}{mo}{d}-{hh}{mm}"


def derive_email_filename(subject: str, received: str, uid: str) -> str:
    """Deterministic, collision-free filename STEM (no ``.md``).

    Shape: ``email-<YYYYMMDD-HHMM>-<slug>-<uidhash6>``. The hash of the
    Message-ID (or id fallback) guarantees uniqueness without a filesystem
    probe; re-deriving for the same email yields the same name (idempotent).
    """
    slug = title_to_filename(subject) or "no-subject"
    slug = slug[:60].rstrip("-") or "no-subject"
    stamp = _received_compact(received)
    digest = hashlib.sha1((uid or subject).encode("utf-8")).hexdigest()[:6]
    return f"email-{stamp}-{slug}-{digest}"


def write_email_to_inbox(
    writer: _Writer,
    *,
    filename: str,
    markdown: str,
    inbox_prefix: str = DEFAULT_INBOX_PREFIX,
) -> str:
    """Write ``<inbox_prefix>/<filename>.md`` via the VaultWriter. Returns the
    logical target path."""
    target = f"{inbox_prefix}/{filename}.md"
    writer.write(target, markdown, trust_reason=TRUST_REASON)
    return target
