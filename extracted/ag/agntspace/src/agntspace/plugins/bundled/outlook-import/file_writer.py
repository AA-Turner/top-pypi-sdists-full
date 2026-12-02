"""State tracking + inbox write for imported Outlook emails.

Unlike the OneNote plugin (which writes a browsable markdown TREE into a
top-level ``<vault>/OneNote/`` folder the inbox watcher deliberately skips),
the Outlook plugin drops each email as markdown into the GLOBAL vault inbox
(``inbox/`` → ``agntspace-inbox/``) via the ``VaultWriter`` — exactly like
the web-clipper (``api/routes/clip.py``). The existing inbox watcher then
routes it through the standard ingest → compile pipeline into the ``main``
KB by default. So this module does NOT write files directly; it asks a
``VaultWriter`` to, with ``trust_reason="outlook_import"`` so the runtime
guard accepts the write (mirrors the clipper's ``trust_reason="web_clipper"``).

The incremental-state JSON lives in the plugin data dir (NOT the inbox — the
inbox is transient, files get copied out + ingested). It's keyed by
Message-ID: emails are immutable once received, so presence in the state IS
"already ingested" — no last_modified comparison needed (the OneNote plugin
compares last_modified because a page can be edited in place; an email can't).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from agntspace.integrations.email_markdown import (
    derive_email_filename as _derive_email_filename,
)

# Trust label written into the VaultWriter audit trail. The runtime guard
# accepts writes carrying a trust_reason without a per-write contract action
# (the plugin boundary owns the write_vault authorization). Same pattern the
# web-clipper uses.
TRUST_REASON = "outlook_import"

# Default logical inbox prefix. ``inbox/`` resolves to ``agntspace-inbox/``
# via VaultPaths. The inbox watcher scans it and routes to ``main``.
DEFAULT_INBOX_PREFIX = "inbox"


class _Writer(Protocol):
    """Minimal VaultWriter surface this module needs (also the test stub)."""

    def write(self, path: str, content: str, *, trust_reason: str) -> object: ...


@dataclass
class ImportState:
    """Map of message_id → {filename, received}, persisted as JSON.

    ``filename`` is the inbox filename (with ``.md``) we wrote for this
    email. ``received`` is the email's received timestamp, kept for audit /
    debugging — the skip decision is purely presence-of-key.
    """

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
    # Atomic write via tmp + replace, consistent with the OneNote plugin and
    # the kb/service compile-state pattern.
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(state.to_json(), encoding="utf-8")
    tmp.replace(path)


# Filename derivation moved to integrations/email_markdown when the Outlook
# add-in became the third email source — one implementation, so an email
# captured from the add-in and the same email pulled by this importer resolve
# to the SAME inbox filename. Re-exported because the importer and its tests
# import it from here.
derive_email_filename = _derive_email_filename


def write_email_to_inbox(
    writer: _Writer,
    *,
    filename: str,
    markdown: str,
    inbox_prefix: str = DEFAULT_INBOX_PREFIX,
) -> str:
    """Write ``<inbox_prefix>/<filename>.md`` via the VaultWriter.

    Returns the logical target path written. The VaultWriter resolves the
    logical ``inbox/`` prefix to the physical ``agntspace-inbox/`` dir and
    enforces the runtime guard via ``trust_reason``.
    """
    target = f"{inbox_prefix}/{filename}.md"
    writer.write(target, markdown, trust_reason=TRUST_REASON)
    return target
