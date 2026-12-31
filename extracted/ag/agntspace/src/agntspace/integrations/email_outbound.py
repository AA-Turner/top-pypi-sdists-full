"""Outbound-mail policy + attachment resolution (bots B4, 2026-09-06).

Two things every sender (the IMAP/SMTP account, the Graph account, the
route, the tool, the CLI) shares:

* **The policy** — `OutboundPolicy`, loaded from the email-compose skill's
  ``config/sending.yaml`` (Rule 12: how many attachments, how big, from
  which areas, which subject prefixes already mark a reply). A missing or
  unreadable YAML yields ``None`` and the caller REFUSES attachments — never
  a guessed default (Rule 12 "no silent fallbacks").
* **Attachment resolution** — a request names files as
  ``{project, path, area}``; they are read through `WorkspaceService.read_bytes`,
  which confines every path to that project's own area. Nothing outside
  ``projects/<slug>/{workspace,output,downloads}`` can be attached, so the
  agent cannot mail the vault out (threat-model §9.31). Every refusal is a
  Rule-26 dict with a specific ``reason``.
"""

from __future__ import annotations

import hashlib
import mimetypes
import re
from dataclasses import dataclass, field
from typing import Any

POLICY_SKILL = "email-compose"
POLICY_FILE = "sending.yaml"

__all__ = [
    "Attachment",
    "OutboundPolicy",
    "ReviewedAttachments",
    "load_policy",
    "prepare_attachment_review",
    "reply_subject",
    "resolve_attachments",
    "split_recipients",
]


@dataclass
class Attachment:
    """One file ready to be attached — bytes in memory, name and MIME type."""

    filename: str
    data: bytes
    mime: str = "application/octet-stream"
    source: str = ""  # the logical workspace path, for the card and the result

    @property
    def size(self) -> int:
        return len(self.data)


@dataclass(frozen=True)
class OutboundPolicy:
    max_count: int
    max_bytes_each: int
    max_bytes_total: int
    graph_max_bytes_each: int
    areas: tuple[str, ...]
    reply_prefixes: tuple[str, ...] = field(default_factory=lambda: ("re",))


def load_policy(skill_loader: Any) -> OutboundPolicy | None:
    """The policy from the skill YAML, or ``None`` when it cannot be read."""
    if skill_loader is None:
        return None
    try:
        raw = skill_loader.load_skill_config_file(POLICY_SKILL, POLICY_FILE)
    except Exception:  # noqa: BLE001 — a broken loader is "no policy", which refuses
        return None
    if not isinstance(raw, dict):
        return None
    att = raw.get("attachments")
    rep = raw.get("reply")
    if not isinstance(att, dict):
        return None
    try:
        areas = tuple(str(a) for a in (att.get("areas") or []))
        prefixes = tuple(str(p).strip().lower() for p in ((rep or {}).get("subject_prefixes") or ["re"]) if str(p).strip())
        return OutboundPolicy(
            max_count=int(att["max_count"]),
            max_bytes_each=int(att["max_bytes_each"]),
            max_bytes_total=int(att["max_bytes_total"]),
            graph_max_bytes_each=int(att.get("graph_max_bytes_each") or att["max_bytes_each"]),
            areas=areas or ("workspace", "output", "downloads"),
            reply_prefixes=prefixes or ("re",),
        )
    except (KeyError, TypeError, ValueError):
        return None


def _refusal(reason: str, message: str, **extra: Any) -> dict:
    out = {"ok": False, "reason": reason, "error": message}
    out.update(extra)
    return out


def resolve_attachments(
    items: Any,
    *,
    workspace: Any,
    policy: OutboundPolicy | None,
    graph: bool = False,
) -> tuple[list[Attachment], dict | None]:
    """Turn ``[{project, path, area}]`` into bytes, or a refusal.

    Returns ``(attachments, None)`` on success and ``([], refusal)`` on the
    first problem — the refusal names the offending item so the user (or the
    model) can fix that one, not guess.
    """
    if not items:
        return [], None
    if not isinstance(items, list):
        return [], _refusal("attachment_items_invalid", "attachments must be a list of {project, path, area}.")
    if policy is None:
        return [], _refusal(
            "attachment_policy_missing",
            "The email-compose skill's sending.yaml could not be read, so no attachment policy is in force; nothing was attached.",
        )
    if workspace is None:
        return [], _refusal("attachment_workspace_unavailable", "The project workspace service is not wired; nothing was attached.")
    if len(items) > policy.max_count:
        return [], _refusal("attachments_too_many", f"At most {policy.max_count} attachments per message (asked for {len(items)}).", limit=policy.max_count)
    per_file_cap = min(policy.max_bytes_each, policy.graph_max_bytes_each) if graph else policy.max_bytes_each
    out: list[Attachment] = []
    total = 0
    for i, raw in enumerate(items, 1):
        if not isinstance(raw, dict):
            return [], _refusal("attachment_item_invalid", f"attachment {i} must be an object with project, path and area.")
        project = str(raw.get("project") or "").strip()
        rel = str(raw.get("path") or "").strip()
        area = str(raw.get("area") or "workspace").strip() or "workspace"
        if not project or not rel:
            return [], _refusal("attachment_item_invalid", f"attachment {i} needs both a project and a path.")
        if area not in policy.areas:
            return [], _refusal(
                "attachment_area_not_allowed",
                f"attachment {i}: files may only be attached from {', '.join(policy.areas)} (asked for {area!r}).",
                attachment=f"projects/{project}/{area}/{rel}",
            )
        try:
            logical, data, size = workspace.read_bytes(project, rel, area, max_bytes=per_file_cap)
        except Exception as exc:  # noqa: BLE001 — WorkspaceError carries the specific code
            code = str(getattr(exc, "code", "") or "unreadable")
            detail = str(getattr(exc, "detail", "") or exc)
            if code == "too_large":
                reason = "attachment_too_large_for_graph" if graph and per_file_cap < policy.max_bytes_each else "attachment_too_large"
                return [], _refusal(reason, detail, attachment=f"projects/{project}/{area}/{rel}", limit=per_file_cap)
            return [], _refusal(f"attachment_{code}", detail, attachment=f"projects/{project}/{area}/{rel}")
        total += size
        if total > policy.max_bytes_total:
            return [], _refusal(
                "attachments_too_large_total",
                f"The attachments together exceed {policy.max_bytes_total} bytes.",
                limit=policy.max_bytes_total,
            )
        name = rel.replace("\\", "/").rsplit("/", 1)[-1]
        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
        out.append(Attachment(filename=name, data=data, mime=mime, source=logical))
    return out, None


class ReviewedAttachments(list):
    """Keep the original JSON file references, plus a local snapshot of their identity.

    Only server-side preparation can construct this type. Neither bytes nor
    internal metadata are inserted into the model's arguments or chat history.
    """

    def __init__(self, items: list, account: str, mailbox: str, files: list[Attachment]) -> None:
        super().__init__(items)
        self.account = account
        self.mailbox = mailbox
        self.versions = tuple(
            (f.source, f.filename, f.mime, f.size, hashlib.sha256(f.data).hexdigest()) for f in files
        )

    @property
    def binding(self) -> tuple:
        return self.account, self.mailbox, self.versions


def prepare_attachment_review(executor: Any, arguments: dict) -> dict | None:
    """Resolve on a worker thread under the same policy the send will check again."""
    if not arguments.get("attachments"):
        return None
    if executor is None:
        return _refusal("attachment_workspace_unavailable", "Cannot verify the attachments. Nothing was sent.")
    account, identity, refusal = executor._email_account(arguments)
    if refusal:
        return refusal
    files, refusal = executor._email_attachments(arguments, account)
    if refusal:
        return refusal
    arguments["attachments"] = ReviewedAttachments(
        arguments["attachments"], identity, executor._mailbox_of(account), files,
    )
    return None


def reply_subject(subject: str, original_subject: str, prefixes: tuple[str, ...] = ("re",)) -> str:
    """The subject a reply carries: the given one, else the original's, with
    ONE reply marker. The marker added is the RFC 5322 §3.6.5 convention
    ("Re:"); the prefixes recognised as "already a reply" come from YAML."""
    subj = (subject or "").strip() or (original_subject or "").strip()
    if not subj:
        return "Re:"
    alt = "|".join(re.escape(p) for p in prefixes if p)
    if alt and re.match(rf"^\s*(?:{alt})\s*(?:\[\d+\])?\s*:", subj, re.IGNORECASE):
        return subj
    return f"Re: {subj}"


def split_recipients(value: str | list | None) -> list[str]:
    """``"a@x, b@y; c@z"`` → ``["a@x", "b@y", "c@z"]`` (a list passes through)."""
    if not value:
        return []
    if isinstance(value, list):
        parts = [str(v) for v in value]
    else:
        parts = re.split(r"[,;]", str(value))
    return [p.strip() for p in parts if p and p.strip()]
