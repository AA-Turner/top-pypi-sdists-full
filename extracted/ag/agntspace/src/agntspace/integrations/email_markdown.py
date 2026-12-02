"""Email → Markdown: the ONE converter, shared by every email source.

Three sources now feed emails into the vault inbox, and they must produce
byte-identical markdown so KB ingest, wiki compilation and the graph cannot
tell them apart:

    ``outlook``  — the COM desktop importer (``plugins/bundled/outlook-import``)
    ``m365``     — the Graph API importer (``integrations/m365_mail_importer``)
    ``addin``    — the Outlook add-in's single-email capture (``api/routes/email_clip``)

The first two carried a deliberately duplicated copy of these helpers, with a
docstring promising extraction "only if a 3rd email source appears". The add-in
is the third, so this module is that extraction. Both old converters now
delegate here and keep their public functions as thin wrappers.

**Frontmatter is emitted, never interpolated.** The previous copies hand-built
the YAML with an f-string plus a local ``_yaml_str`` escaper. That shape works
until a value holds something the escaper's author did not predict, and it was
already on the ``pending:`` allowlist of
``tests/arch/test_no_frontmatter_interpolation.py``. Emitting through
``dump_frontmatter_block`` removes two entries from that shrink-only ceiling and
means a subject like ``Re: "urgent" — 50% off\\nsomething`` cannot corrupt a file.

Deliberately NO ``source_url``: an email has no http URL and Rule 16 forbids
inventing one. ``message_id`` is the stable identity.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field

from agntspace.vault.reader import dump_frontmatter_block
from agntspace.vault.writer import title_to_filename

log = logging.getLogger(__name__)

__all__ = [
    "ConvertedEmail",
    "EmailFields",
    "build_frontmatter",
    "derive_email_filename",
    "email_to_markdown",
    "html_to_markdown",
    "strip_html",
]


@dataclass
class ConvertedEmail:
    """Result of a conversion.

    ``markdown`` is the complete file content: frontmatter block, a
    human-readable From/To/Date header (frontmatter is invisible in most
    renderers), then the body.
    """

    markdown: str
    warnings: list[str] = field(default_factory=list)


@dataclass
class EmailFields:
    """Source-agnostic email shape.

    Every source adapter normalizes into this before conversion, which is what
    makes the "differ only in ``source:``" property testable rather than
    aspirational. Recipient lists arrive pre-joined as ``Name <email>, ...``
    because that is the form all three sources can produce and the form the
    frontmatter stores.
    """

    subject: str = ""
    sender: str = ""
    sender_email: str = ""
    to: str = ""
    cc: str = ""
    received: str = ""
    message_id: str = ""
    html_body: str = ""
    plain_body: str = ""


def email_to_markdown(fields: EmailFields, *, source: str) -> ConvertedEmail:
    """Convert normalized email fields into a markdown file.

    ``source`` lands verbatim in the frontmatter so a reader can tell which
    path ingested a given email. It is the ONLY thing that differs between the
    three sources for identical input — locked by a cross-source test.
    """
    warnings: list[str] = []

    subject = _clean_inline(fields.subject) or "(no subject)"
    sender = _clean_inline(fields.sender)
    sender_email = _clean_inline(fields.sender_email)
    to = _clean_inline(fields.to)
    cc = _clean_inline(fields.cc)
    received = _clean_inline(fields.received)
    message_id = _clean_inline(fields.message_id)

    body_md, body_warnings = _body_markdown(fields.html_body, fields.plain_body)
    warnings.extend(body_warnings)

    frontmatter = build_frontmatter(
        subject=subject,
        sender=sender,
        sender_email=sender_email,
        to=to,
        cc=cc,
        received=received,
        message_id=message_id,
        source=source,
    )

    header_lines = [f"# {subject}", ""]
    meta_bits: list[str] = []
    if sender:
        meta_bits.append(
            f"**From:** {sender} <{sender_email}>" if sender_email else f"**From:** {sender}"
        )
    if to:
        meta_bits.append(f"**To:** {to}")
    if cc:
        meta_bits.append(f"**Cc:** {cc}")
    if received:
        meta_bits.append(f"**Date:** {received}")
    if meta_bits:
        header_lines.append("  \n".join(meta_bits))
        header_lines.append("")

    md = frontmatter + "\n".join(header_lines) + "\n" + body_md + "\n"
    return ConvertedEmail(markdown=md, warnings=warnings)


def build_frontmatter(
    *,
    subject: str,
    sender: str,
    sender_email: str,
    to: str,
    cc: str,
    received: str,
    message_id: str,
    source: str,
) -> str:
    """Emit the YAML frontmatter block for an imported email.

    Returns the block including both ``---`` fences and a trailing newline, so
    a caller can concatenate a body directly onto it.

    Optional fields are omitted rather than emitted empty: an absent ``cc:`` is
    honest, a ``cc: ""`` invites a downstream reader to render an empty Cc line.
    """
    meta: dict[str, str] = {
        "title": subject,
        "source": source,
        "entity_type": "source_summary",
        "author": "user",
    }
    if sender:
        meta["from"] = sender
    if sender_email:
        meta["from_email"] = sender_email
    if to:
        meta["to"] = to
    if cc:
        meta["cc"] = cc
    if received:
        meta["email_date"] = received
    if message_id:
        meta["message_id"] = message_id

    # dump_frontmatter_block returns the fenced block with NO trailing newline.
    # The single "\n" reproduces the byte shape both legacy converters emitted
    # (closing fence, newline, then straight into the "# Subject" header), so
    # nothing downstream sees a layout change from this consolidation.
    return dump_frontmatter_block(meta) + "\n"


def _body_markdown(html_body: str, plain_body: str) -> tuple[str, list[str]]:
    """Pick and convert the best available body. Returns ``(markdown, warnings)``.

    HTML wins when present because it carries the structure (lists, links,
    headings) the plain part flattens away. An HTML body that converts to
    nothing falls back to plain rather than producing an empty file.
    """
    html_body = html_body or ""
    plain_body = plain_body or ""

    if html_body.strip():
        md = html_to_markdown(html_body)
        if md:
            return (md, [])
        if plain_body.strip():
            return (plain_body.strip(), ["HTML body produced empty markdown; used plain body"])
        return (
            strip_html(html_body),
            ["HTML body produced empty markdown; stripped tags"],
        )
    if plain_body.strip():
        return (plain_body.strip(), [])
    return ("", ["email had no body content"])


def html_to_markdown(html: str) -> str:
    """Convert an HTML email body to markdown via ``markdownify``.

    ``markdownify`` is already a dependency (the OneNote converter uses it).
    Falls back to a tag-strip when it is somehow absent so an import error can
    never cost the user the email's content.
    """
    if not html or not html.strip():
        return ""
    try:
        from markdownify import markdownify  # type: ignore
    except ImportError:
        return strip_html(html)
    md = markdownify(html, heading_style="ATX", bullets="-")
    # Outlook's HTML is generous with empty paragraphs; collapse the runs.
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def strip_html(s: str) -> str:
    """Tag-strip fallback. Drops script/style wholesale, then decodes the
    handful of entities email bodies actually carry."""
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.DOTALL | re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", "", s)
    for ent, char in (
        ("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"),
        ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"),
    ):
        no_tags = no_tags.replace(ent, char)
    return re.sub(r"[ \t]*\n[ \t]*", "\n", re.sub(r"[ \t]+", " ", no_tags)).strip()


def _clean_inline(value: str) -> str:
    """Collapse whitespace for a value that must stay on one line."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


# ── filename derivation ───────────────────────────────────────────────────

_DATE_COMPACT_RE = re.compile(r"(\d{4})\D?(\d{2})\D?(\d{2})\D?(\d{2})?\D?(\d{2})?")


def _received_compact(received: str) -> str:
    """Turn an ISO-ish received timestamp into ``YYYYMMDD-HHMM`` for a filename.

    Falls back to ``00000000-0000`` when unparseable so the filename is still
    well-formed — a missing date must not cost the user the email.
    """
    m = _DATE_COMPACT_RE.search(received or "")
    if not m:
        return "00000000-0000"
    y, mo, d = m.group(1), m.group(2), m.group(3)
    return f"{y}{mo}{d}-{m.group(4) or '00'}{m.group(5) or '00'}"


def derive_email_filename(subject: str, received: str, uid: str) -> str:
    """Deterministic, collision-free filename STEM (no ``.md``).

    Shape: ``email-<YYYYMMDD-HHMM>-<slug>-<uidhash6>``.

    The ``uidhash6`` (sha1 of the Message-ID, or the subject as fallback)
    guarantees uniqueness without a filesystem probe — two emails with the same
    subject received in the same minute still get distinct files.

    **Idempotent by construction**, and that is load-bearing beyond tidiness:
    re-deriving for the SAME email yields the SAME name, which is how the
    add-in route detects that an email was already captured instead of writing
    a second copy. The COM importer relies on the same property (its state-key
    skip means it never re-writes anyway).
    """
    slug = title_to_filename(subject) or "no-subject"
    # Keep the slug short so the full path stays well under OS path limits.
    slug = slug[:60].rstrip("-") or "no-subject"
    digest = hashlib.sha1((uid or subject).encode("utf-8")).hexdigest()[:6]
    return f"email-{_received_compact(received)}-{slug}-{digest}"
