"""The page a demo box's emailed sign-in link opens.

The link only shows this page. The one button on it posts the token back
and signs the attendee in, so a mail scanner that fetches the link does
not spend the token (agent/lib/demo_link.py). Drawn with the login
page's tokens and stylesheet.
"""
from __future__ import annotations

import html

from agent.dashboard import login_page

TITLE = "reflect · open your box"

_MESSAGES = {
    "used": "This link was already used. Ask the host to send you a new one.",
    "expired": "This link has expired. Ask the host to send you a new one.",
    "invalid": "This link is not valid. Open the link from your email again, "
               "or ask the host to send you a new one.",
}


def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def render(*, outcome: str, token: str = "", email: str = "",
           head_links: str = "") -> str:
    """``outcome`` is ``ok`` (show the button) or a refusal reason."""
    if outcome == "ok":
        body = (
            f'<form method="post" action="/login/link" data-demo-link="ok">'
            f'<input type="hidden" name="t" value="{_esc(token)}">'
            f'<p style="margin:0">Signed in as <b>{_esc(email)}</b> once you tap the button.</p>'
            f'<button data-slot="button" data-variant="primary" type="submit">'
            f'Open my reflect box</button></form>'
        )
    else:
        msg = _MESSAGES.get(outcome, _MESSAGES["invalid"])
        body = (f'<div data-slot="notice" data-tone="bad" role="alert" '
                f'data-demo-link="{_esc(outcome)}">{_esc(msg)}</div>')
    return (
        f'<!doctype html><html lang="en" data-style="{login_page.STYLE}" '
        f'data-palette="{login_page.PALETTE}" data-mode="{login_page.MODE}" '
        f'style="color-scheme:{login_page.MODE}">'
        f'<head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f'<meta name="robots" content="noindex">'
        f'<meta name="color-scheme" content="{login_page.MODE}">'
        f'{head_links}<title>{TITLE}</title><style>{login_page.CSS}</style></head>'
        f'<body><main data-slot="surface"><h1>reflect</h1>{body}</main></body></html>'
    )
