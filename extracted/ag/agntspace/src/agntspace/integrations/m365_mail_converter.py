"""Microsoft Graph message → Markdown converter (Phase 2).

Pure functions (no I/O). Consumes a Graph ``message`` resource (the shape
``M365GraphClient.get_message`` returns) and normalizes it into the shared
``EmailFields`` shape, then hands off to ``integrations/email_markdown`` for the
actual conversion. Only the ``source:`` value distinguishes the result from the
COM importer's (``m365`` vs ``outlook``) so the user can see which path ingested
a given email.

This module used to carry its own copy of the HTML/escaping helpers, with a
docstring promising to "extract a shared ``email_markdown`` module only if a 3rd
email source appears". The Outlook add-in is that third source, so the extraction
happened and this file is now purely the Graph adapter. A cross-source shape test
locks the frontmatter against drift.

Graph message shape (relevant fields):
    {
      "subject": "...",
      "from": {"emailAddress": {"name": "...", "address": "..."}},
      "toRecipients": [{"emailAddress": {"name": "...", "address": "..."}}],
      "ccRecipients": [...],
      "receivedDateTime": "2026-06-01T10:00:00Z",
      "internetMessageId": "<...@...>",
      "categories": ["AgntSpace"],
      "body": {"contentType": "html"|"text", "content": "..."}
    }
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

# Provenance value in the frontmatter — distinguishes the cloud-Graph origin
# from the COM-desktop origin ("outlook").
SOURCE = "m365"
_SOURCE = SOURCE  # back-compat alias; older code referenced the private name.

__all__ = ["SOURCE", "ConvertedEmail", "build_frontmatter", "graph_message_to_markdown"]


def _graph_sender(msg: dict) -> tuple[str, str]:
    """Extract ``(name, email)`` from a Graph message's ``from`` field."""
    frm = msg.get("from") if isinstance(msg, dict) else None
    addr = frm.get("emailAddress") if isinstance(frm, dict) else None
    if not isinstance(addr, dict):
        return ("", "")
    return (str(addr.get("name", "") or ""), str(addr.get("address", "") or ""))


def _graph_recipients(msg: dict, key: str) -> str:
    """Join a Graph recipient list (``toRecipients``/``ccRecipients``) into a
    single ``Name <email>, ...`` string."""
    items = msg.get(key) if isinstance(msg, dict) else None
    if not isinstance(items, list):
        return ""
    parts: list[str] = []
    for it in items:
        addr = it.get("emailAddress") if isinstance(it, dict) else None
        if not isinstance(addr, dict):
            continue
        name = str(addr.get("name", "") or "").strip()
        email = str(addr.get("address", "") or "").strip()
        if name and email and name != email:
            parts.append(f"{name} <{email}>")
        elif email:
            parts.append(email)
        elif name:
            parts.append(name)
    return ", ".join(parts)


def _graph_bodies(msg: dict) -> tuple[str, str]:
    """Split the Graph ``body`` into ``(html, plain)`` for the shared converter.

    Graph carries ONE body with a ``contentType`` discriminator rather than the
    two parallel bodies COM exposes, so exactly one of the two slots is filled
    and the shared body-selection logic then behaves identically for both
    sources.
    """
    body = msg.get("body") if isinstance(msg, dict) else None
    if not isinstance(body, dict):
        return ("", "")
    content = str(body.get("content", "") or "")
    ctype = str(body.get("contentType", "") or "").lower()
    if ctype == "html":
        return (content, "")
    return ("", content)


def graph_message_to_markdown(msg: dict) -> ConvertedEmail:
    """Convert a Graph message resource to a markdown file (frontmatter + body)."""
    if not isinstance(msg, dict):
        msg = {}
    name, email = _graph_sender(msg)
    html_body, plain_body = _graph_bodies(msg)
    return email_to_markdown(
        EmailFields(
            subject=str(msg.get("subject", "") or ""),
            sender=name,
            sender_email=email,
            to=_graph_recipients(msg, "toRecipients"),
            cc=_graph_recipients(msg, "ccRecipients"),
            received=str(msg.get("receivedDateTime", "") or ""),
            message_id=str(msg.get("internetMessageId", "") or ""),
            html_body=html_body,
            plain_body=plain_body,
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
    """Emit the frontmatter block for a Graph-imported email.

    Thin wrapper binding ``source=m365``; the emitter lives in
    ``integrations/email_markdown``.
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
