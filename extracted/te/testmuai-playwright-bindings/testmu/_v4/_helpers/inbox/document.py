"""One email as an HTML document: the page every host shows for it.

A header strip (From, Subject, Received, attachments; all HTML-escaped), then the email's
HTML, or its text in a ``<pre>``. ``STAMP_TEST_IDS_JS``, run once the page has loaded, gives
every element without a ``data-testid`` one built from its position (``email-0-2-1``), so a
read's recorded locators name the element, not the value it held, and the same template
gives the same ids on every host and every run.
"""

from __future__ import annotations

import html
import re
from urllib.parse import quote

from .session import Email, format_time

EMAIL_ORIGIN = "https://inbox.kane.local"

_BODY_OPEN = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
_HEADER_STYLE = (
    "font:13px/1.5 system-ui,sans-serif;color:#222;background:#f4f4f4;"
    "border-bottom:1px solid #ccc;padding:8px 12px;margin:0 0 8px 0"
)


# Gives each element under <body> without a data-testid one from its child-index path.
STAMP_TEST_IDS_JS = """() => {
  const path = (el) => {
    const parts = [];
    for (let node = el; node && node !== document.body; node = node.parentElement) {
      parts.unshift(Array.prototype.indexOf.call(node.parentElement.children, node));
    }
    return "email-" + parts.join("-");
  };
  for (const el of document.body ? document.body.querySelectorAll("*") : []) {
    if (!el.hasAttribute("data-testid")) el.setAttribute("data-testid", path(el));
  }
}"""


def email_url(email_id: str) -> str:
    return f"{EMAIL_ORIGIN}/email/{quote(email_id, safe='')}"


def _size(n: int) -> str:
    # One decimal, a tie going to the even tenth (1280 B is "1.2 KB"); the TS binding does the same.
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def _header_strip(email: Email) -> str:
    rows = [
        ("From", email.sender),
        ("Subject", email.subject),
        ("Received", format_time(email.received_at)),
    ]
    if email.attachments:
        rows.append(("Attachments", ", ".join(f"{name} ({_size(size)})"
                                              for name, size in email.attachments)))
    lines = "".join(f"<div><b>{label}:</b> {html.escape(value)}</div>" for label, value in rows)
    return f'<div data-kane-header style="{_HEADER_STYLE}">{lines}</div>'


def build_email_document(email: Email) -> str:
    """The header strip, then the email's HTML (or its text in a <pre>).

    The strip goes right after the email's own <body> tag when it has one, so the
    email's doctype and head stay first.
    """
    header = _header_strip(email)
    if not email.html:
        return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body>"
                f"{header}<pre style=\"white-space:pre-wrap;font:14px/1.5 monospace\">"
                f"{html.escape(email.text)}</pre></body></html>")
    match = _BODY_OPEN.search(email.html)
    if match:
        return email.html[:match.end()] + header + email.html[match.end():]
    return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body>"
            f"{header}{email.html}</body></html>")
