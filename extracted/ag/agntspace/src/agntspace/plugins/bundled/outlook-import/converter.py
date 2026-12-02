"""Outlook email → Markdown converter.

Pure functions (no I/O). Unit-testable against fixture email dicts produced
by ``com_client.parse_email`` / ``parse_categorized_list``.

An Outlook ``MailItem`` carries an HTML body (``HTMLBody``) and a plain-text
body (``Body``). We prefer the HTML body run through ``markdownify`` (already
a dependency, used by the OneNote converter) and fall back to the plain body
when HTML is absent or markdownify isn't installed.

The output is a single markdown file with YAML frontmatter (so the existing
KB ingest pipeline reads ``title`` / ``source`` / authoritative metadata) +
a human-readable header block (From / To / Date) + the converted body.
The file is dropped into the global ``inbox/`` and the inbox watcher routes
it to the ``main`` KB by default.

**The conversion itself lives in** ``integrations/email_markdown`` — this
module is now the COM-specific adapter (raw ``MailItem`` dict → ``EmailFields``)
plus the category matcher, which is genuinely COM-only. The extraction happened
when the Outlook add-in became the third email source, exactly as this file and
``m365_mail_converter`` both said it should.
"""

from __future__ import annotations

import logging

from agntspace.integrations.email_markdown import (
    ConvertedEmail,
    EmailFields,
    email_to_markdown,
)
from agntspace.integrations.email_markdown import (
    build_frontmatter as _build_frontmatter,
)

log = logging.getLogger(__name__)

# Provenance value written into the frontmatter — marks the COM-desktop origin.
SOURCE = "outlook"

__all__ = ["SOURCE", "ConvertedEmail", "build_frontmatter", "convert_email", "is_category_match"]


def is_category_match(categories: str, target: str) -> bool:
    """Exact category membership check.

    ``MailItem.Categories`` is a semicolon-delimited multi-value string
    (e.g. ``"Red Category; AgntSpace; Follow up"``). The COM DASL search
    uses ``LIKE '%target%'`` which can false-positive on a category whose
    NAME merely CONTAINS the target (e.g. ``"AgntSpaceArchive"``). This
    re-checks exact membership after the LIKE search so only genuinely
    tagged emails are ingested.

    Case-insensitive, whitespace-tolerant. Empty ``categories`` → False.
    """
    if not categories or not target:
        return False
    target_norm = target.strip().lower()
    return any(cat.strip().lower() == target_norm for cat in categories.split(";"))


def convert_email(raw: dict) -> ConvertedEmail:
    """Convert a raw COM email dict to a markdown file (frontmatter + body).

    ``raw`` keys (all optional; subject is recommended):
        subject, sender, sender_email, to, cc, received, message_id,
        categories, html_body, plain_body

    ``categories`` is read by the importer's selection logic, not by the
    converter — it is deliberately not carried into the frontmatter.
    """
    return email_to_markdown(
        EmailFields(
            subject=str(raw.get("subject") or ""),
            sender=str(raw.get("sender") or ""),
            sender_email=str(raw.get("sender_email") or ""),
            to=str(raw.get("to") or ""),
            cc=str(raw.get("cc") or ""),
            received=str(raw.get("received") or ""),
            message_id=str(raw.get("message_id") or ""),
            html_body=str(raw.get("html_body") or ""),
            plain_body=str(raw.get("plain_body") or ""),
        ),
        source=SOURCE,
    )


def build_frontmatter(
    *,
    subject: str,
    sender: str,
    sender_email: str,
    to: str,
    cc: str,
    received: str,
    message_id: str,
) -> str:
    """Emit the frontmatter block for a COM-imported email.

    Thin wrapper binding ``source=outlook``; the emitter lives in
    ``integrations/email_markdown``. Kept as a public function because the
    importer and its tests call it directly.
    """
    return _build_frontmatter(
        subject=subject,
        sender=sender,
        sender_email=sender_email,
        to=to,
        cc=cc,
        received=received,
        message_id=message_id,
        source=SOURCE,
    )
