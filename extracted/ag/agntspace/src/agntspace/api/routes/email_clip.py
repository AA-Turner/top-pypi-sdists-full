"""POST /api/email-clip — receive one email from the AgntSpace Outlook add-in.

The add-in reads the open message through Office.js and posts it here. This
route converts it with the SHARED email converter (``integrations/email_markdown``)
so an email captured from the add-in is byte-identical to the same email pulled
by the COM importer or the Graph importer — only ``source:`` differs. It then
writes the markdown into the vault inbox, where the existing watcher picks it up
within ~30s and routes it through the normal ingest pipeline.

Mirrors ``api/routes/clip.py`` (the browser web-clipper) in shape: an external
client, a small typed payload, a vault-inbox write carrying a ``trust_reason``,
and a Rule-13 activity event so the agent knows the user did this.

**Attachments are opt-in** (a checkbox in the task pane, off by default) because
they need the higher ``ReadWriteMailbox`` Outlook permission. Every attachment
that is NOT saved is reported back by name with a reason — Rule 20/26: a silent
drop would let the user believe a contract PDF reached the vault when it did not.

**Idempotent.** ``derive_email_filename`` is a pure function of
(subject, received, message_id), so re-clipping the same email resolves to the
same inbox filename. The route reports ``already_captured`` instead of writing a
second copy — the add-in's most likely misuse is clicking Save twice.
"""
from __future__ import annotations

import base64
import binascii
import logging
import re
from pathlib import PurePosixPath

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.automation.raw_watcher import supported_extensions
from agntspace.integrations.email_markdown import (
    EmailFields,
    derive_email_filename,
    email_to_markdown,
)
from agntspace.vault.writer import title_to_filename

log = logging.getLogger(__name__)

router = APIRouter(prefix="/email-clip", tags=["outlook-addin"])

# Provenance marker in the frontmatter. Distinguishes a deliberate one-email
# capture from the two bulk importers, which matters when the user asks "why is
# this email in my vault?".
SOURCE = "addin"

TRUST_REASON = "outlook_addin"

# Attachment caps. Deliberately generous enough for real business mail (a deck,
# a signed contract, a few photos) and small enough that one click cannot dump
# hundreds of megabytes into the vault. A rejected attachment is always REPORTED,
# never silently skipped.
MAX_ATTACHMENTS = 20
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 MB per file
MAX_TOTAL_ATTACHMENT_BYTES = 25 * 1024 * 1024  # 25 MB per email

# Body caps mirror the web-clipper's, scaled for mail: a long thread with quoted
# history is routinely larger than a web page.
MAX_BODY_CHARS = 400_000


class EmailAttachment(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field("", max_length=255)
    # base64 of the raw bytes. Office.js hands us base64 already, so decoding
    # here and re-encoding nothing is the shortest honest path.
    content_base64: str = Field(..., max_length=40_000_000)


class EmailClipRequest(BaseModel):
    subject: str = Field("", max_length=1024)
    sender: str = Field("", max_length=512)
    sender_email: str = Field("", max_length=512)
    to: str = Field("", max_length=4096)
    cc: str = Field("", max_length=4096)
    received: str = Field("", max_length=128)
    message_id: str = Field("", max_length=998)  # RFC 5322 line-length ceiling
    html_body: str = Field("", max_length=MAX_BODY_CHARS)
    text_body: str = Field("", max_length=MAX_BODY_CHARS)
    note: str = Field("", max_length=4096)
    attachments: list[EmailAttachment] = Field(default_factory=list)


class SkippedAttachment(BaseModel):
    name: str
    reason: str


def _safe_attachment_name(name: str) -> str:
    """Reduce an attachment name to a leaf filename that cannot traverse.

    Office.js gives us whatever the sender named the file. Three separate
    hazards: a path separator (``../``, ``foo/bar``), a Windows-illegal
    character, and a leading dot that would hide the file. ``PurePosixPath``
    strips directory components, ``title_to_filename`` handles the rest
    (it is the vault's one filename sanitizer — reserved device names included).

    Note the extension is preserved deliberately: it is what the ingest
    pipeline dispatches on.
    """
    leaf = PurePosixPath(str(name or "").replace("\\", "/")).name
    stem, dot, ext = leaf.rpartition(".")
    if not dot:
        stem, ext = leaf, ""
    safe_stem = title_to_filename(stem)[:80].strip() or "attachment"
    safe_ext = re.sub(r"[^A-Za-z0-9]", "", ext)[:12].lower()
    return f"{safe_stem}.{safe_ext}" if safe_ext else safe_stem


def _decode_attachments(
    attachments: list[EmailAttachment],
) -> tuple[list[tuple[str, bytes]], list[SkippedAttachment]]:
    """Decode + filter attachments against the caps and the ingest pipeline's
    real capability. Returns ``(accepted, skipped)``.

    The supported-extension set comes from ``supported_extensions()`` — the
    watcher's own set — rather than a list typed into this file. Rule 26: a
    capability claim is measured, not restated. Four hand-kept copies of that
    list had already drifted apart once.
    """
    accepted: list[tuple[str, bytes]] = []
    skipped: list[SkippedAttachment] = []
    running_total = 0
    allowed = set(supported_extensions())

    for index, att in enumerate(attachments):
        display = att.name or f"attachment {index + 1}"

        if len(accepted) >= MAX_ATTACHMENTS:
            skipped.append(SkippedAttachment(
                name=display,
                reason=f"only the first {MAX_ATTACHMENTS} attachments are saved",
            ))
            continue

        safe_name = _safe_attachment_name(att.name)
        suffix = PurePosixPath(safe_name).suffix.lower()
        if suffix not in allowed:
            # Deliberately does NOT inline the accepted-format list. It is 38
            # entries long; repeating it once per rejected attachment turns the
            # saved markdown into a wall of text nobody reads, which is its own
            # way of hiding the message. The full list is still MEASURED and
            # still reported — once, as `accepted_formats` on the response,
            # where the task pane shows it while the user is deciding.
            reason = (
                f"the ingest pipeline cannot read {suffix} files"
                if suffix
                else "the file has no extension, so the ingest pipeline cannot read it"
            )
            skipped.append(SkippedAttachment(name=display, reason=reason))
            continue

        try:
            raw = base64.b64decode(att.content_base64, validate=True)
        except (binascii.Error, ValueError):
            skipped.append(SkippedAttachment(
                name=display, reason="the attachment data was not valid base64",
            ))
            continue

        if not raw:
            skipped.append(SkippedAttachment(name=display, reason="the attachment was empty"))
            continue
        if len(raw) > MAX_ATTACHMENT_BYTES:
            skipped.append(SkippedAttachment(
                name=display,
                reason=(
                    f"{len(raw) // (1024 * 1024)} MB exceeds the "
                    f"{MAX_ATTACHMENT_BYTES // (1024 * 1024)} MB per-file limit"
                ),
            ))
            continue
        if running_total + len(raw) > MAX_TOTAL_ATTACHMENT_BYTES:
            skipped.append(SkippedAttachment(
                name=display,
                reason=(
                    f"the email's attachments exceed the "
                    f"{MAX_TOTAL_ATTACHMENT_BYTES // (1024 * 1024)} MB total limit"
                ),
            ))
            continue

        running_total += len(raw)
        accepted.append((safe_name, raw))

    return accepted, skipped


def _attachment_section(saved: list[str], skipped: list[SkippedAttachment]) -> str:
    """Render the attachment manifest appended to the email markdown.

    Both halves are rendered. A user reading the file months later must be able
    to see that an attachment existed and was NOT saved — otherwise the file
    silently misrepresents the email it claims to be.
    """
    if not saved and not skipped:
        return ""
    lines = ["", "## Attachments", ""]
    for name in saved:
        # Relative wikilink-free reference: the sibling file lands in the same
        # inbox dir and is ingested as its own source.
        lines.append(f"- `{name}`")
    for item in skipped:
        lines.append(f"- ~~{item.name}~~ — not saved: {item.reason}")
    lines.append("")
    return "\n".join(lines)


# The Outlook add-in task pane (extensions/outlook-addin/) is this route's
# user-facing surface, installed from the /extension page.
@router.post("")  # ui-exempt:external-client — Outlook add-in task pane
async def email_clip(body: EmailClipRequest, request: Request) -> dict:
    """Capture one email (and optionally its attachments) into the vault inbox."""
    writer = getattr(request.app.state, "vault_writer", None)
    reader = getattr(request.app.state, "vault_reader", None)
    if writer is None or reader is None:
        raise HTTPException(status_code=503, detail="Vault not configured")

    fields = EmailFields(
        subject=body.subject,
        sender=body.sender,
        sender_email=body.sender_email,
        to=body.to,
        cc=body.cc,
        received=body.received,
        message_id=body.message_id,
        html_body=body.html_body,
        plain_body=body.text_body,
    )

    stem = derive_email_filename(body.subject, body.received, body.message_id)
    target_path = f"inbox/{stem}.md"

    # Idempotency. Same email → same stem, so an existing file means this email
    # was already captured and is still waiting for the watcher. Reported as a
    # success with already_captured=True: from the user's point of view the
    # email IS in the vault, which is what they asked for.
    if reader.exists(target_path):
        return {
            "ok": True,
            "already_captured": True,
            "path": target_path,
            "filename": f"{stem}.md",
            "attachments_saved": [],
            "attachments_skipped": [],
            "warnings": [],
        }

    accepted, skipped = _decode_attachments(body.attachments)

    converted = email_to_markdown(fields, source=SOURCE)
    markdown = converted.markdown
    if body.note:
        # The user's note is why they saved this email — it belongs above the
        # quoted mail, not buried under a long thread.
        marker = "\n"
        head, sep, tail = markdown.partition(marker + "# ")
        if sep:
            heading_end = tail.find("\n\n")
            if heading_end != -1:
                markdown = (
                    head + sep + tail[: heading_end + 2]
                    + f"> **Note:** {body.note}\n\n"
                    + tail[heading_end + 2 :]
                )

    saved_names: list[str] = []
    for name, raw in accepted:
        attachment_path = f"inbox/{stem}-att-{name}"
        try:
            await writer.awrite_bytes(attachment_path, raw, trust_reason=TRUST_REASON)
        except Exception as exc:  # noqa: BLE001
            log.exception("email-clip: attachment write failed for %s", name)
            skipped.append(SkippedAttachment(
                name=name, reason=f"the file could not be written to the vault: {exc}",
            ))
            continue
        saved_names.append(f"{stem}-att-{name}")

    markdown += _attachment_section(saved_names, skipped)

    try:
        await writer.awrite(target_path, markdown, trust_reason=TRUST_REASON)
    except Exception as exc:  # noqa: BLE001
        log.exception("email-clip: write failed: %s", exc)
        raise HTTPException(
            status_code=500, detail=f"Failed to save email: {exc}",
        ) from exc

    # Rule 13 — the agent must know the user did this.
    try:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            activity.log(
                category="user",
                action="email_clipped",
                summary=f"Saved email from Outlook: {body.subject or '(no subject)'}",
                details={
                    "path": target_path,
                    "sender": body.sender_email or body.sender,
                    "message_id": body.message_id,
                    "attachments_saved": len(saved_names),
                    "attachments_skipped": len(skipped),
                    "has_note": bool(body.note),
                },
                importance="low",
            )
    except Exception:  # noqa: BLE001
        pass  # never break the capture path on a broken activity logger

    return {
        "ok": True,
        "already_captured": False,
        "path": target_path,
        "filename": f"{stem}.md",
        "attachments_saved": saved_names,
        "attachments_skipped": [item.model_dump() for item in skipped],
        # Measured from the watcher's own set, not retyped (Rule 26). Sent once
        # per response rather than repeated in every rejection reason.
        "accepted_formats": list(supported_extensions()),
        "warnings": converted.warnings,
    }
