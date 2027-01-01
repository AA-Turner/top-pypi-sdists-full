# @scry.entry
# id: code.demo-box-sign-in-email-html~9f4bf404
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:email", "email", "topic:demo-boxes", "demo-boxes", "topic:reflecttech", "reflecttech"]
# summary: >
#   The HTML of the demo box sign-in email, in the design of the
#   reflecttech.ai session sign-up email: purple header with the rt mark and
#   a white reflecttech.ai link, grey sheet, white rounded panel with the
#   purple button. One light design with no dark style. A Python port of
#   src/lib/session-signup-html.ts in the reflecttech.ai repo; nothing is
#   imported from it. Also: sign_in_email_html, demo sign-in email design,
#   "Your Reflect box is ready" styling.
# rationale: >
#   Attendees got their sign-up email from reflecttech.ai in this design, so
#   a plain demo email looks like it is from another product.
# applies: >
#   restyling the demo box sign-in email, changing the reflecttech.ai sign-up
#   email design and keeping the demo email matched to it
# seeded_questions:
#   - "Where is the demo box sign-in email HTML?"
#   - "demo sign-in email reflecttech.ai design"
# @scry.entry.end
"""The demo box sign-in email, drawn like the reflecttech.ai sign-up email.

The colours, sizes and header are copied from ``code.signup-thank-you-email-html``
(reflecttech.ai repo, src/lib/session-signup-html.ts). No dark style and no
color-scheme tag, on purpose: the mail app handles dark mode.
"""
from __future__ import annotations

import html

SANS = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
PURPLE = "#4f4fd9"
INK = "#1c1c24"
MUTED = "#5f6072"
LINE = "#dfe0e8"
SHEET = "#f3f4f7"
FOOT = "#f8f8fb"


def _table(inner: str, attrs: str = "") -> str:
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"'
            f'{" " + attrs if attrs else ""}>{inner}</table>')


# The white "rt" square, built from a table cell so no image is needed.
_MARK = (
    '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
    '<td align="center" valign="middle" width="36" height="36" style="width:36px;height:36px;'
    f'background-color:#ffffff;border-radius:7px;font-family:{SANS};font-size:20px;'
    'font-weight:800;line-height:36px;color:#22222b">'
    f'r<span style="color:{PURPLE}">t</span></td></tr></table>')

# Mail apps turn a bare domain name into a blue link. Making it a link
# ourselves, white on both the link and its text, keeps it as designed.
_BRAND = ('<a href="https://reflecttech.ai" style="color:#ffffff;text-decoration:none">'
          '<span style="color:#ffffff;text-decoration:none">reflecttech.ai</span></a>')

_HEADER = (
    f'<tr><td class="pad" style="padding:18px 32px;border-radius:16px 16px 0 0;background-color:{PURPLE}">'
    + _table(f'<tr><td width="36">{_MARK}</td>'
             f'<td style="padding-left:12px;font-size:17px;font-weight:700;color:#ffffff">{_BRAND}</td></tr>')
    + "</td></tr>")

_STYLE = """<style>
@media (max-width:480px){
.outer{padding:0!important}
.pad{padding-left:20px!important;padding-right:20px!important}
.pad .pad{padding-left:18px!important;padding-right:18px!important}.btn{display:block!important;text-align:center!important}
}
</style>"""


def sign_in_email_html(*, title: str, name: str, url: str, lead: str, button: str,
                       note: str) -> str:
    """The whole page. Every argument is plain text and is escaped here."""
    esc_title, esc_name, esc_lead, esc_button, esc_note = (
        html.escape(s) for s in (title, name, lead, button, note))
    panel = _table(
        '<tr><td class="pad" style="padding:22px 24px">'
        f'<a class="btn" href="{html.escape(url, quote=True)}" style="display:inline-block;'
        f'padding:12px 20px;border-radius:8px;background-color:{PURPLE};color:#ffffff;'
        f'font-size:16px;font-weight:600;text-decoration:none">{esc_button}</a></td></tr>'
        '<tr><td class="pad" style="border-top:1px solid;border-radius:0 0 14px 14px;'
        f'padding:14px 24px;font-size:15px;line-height:1.5;background-color:{FOOT};'
        f'border-color:{LINE};color:{MUTED}">{esc_note}</td></tr>',
        f'style="border:1px solid;border-radius:14px;border-collapse:separate;'
        f'background-color:#ffffff;border-color:{LINE}"')
    body = (f'<div style="padding:22px 0 20px;font-size:17px;line-height:1.55;color:{INK}">'
            f"Hi {esc_name},<br>{esc_lead}</div>\n{panel}")
    card = _table(
        f'{_HEADER}\n<tr><td class="pad" style="padding:4px 32px 28px;'
        f'border-radius:0 0 16px 16px;background-color:{SHEET}">{body}</td></tr>')
    column = _table(f"\n<tr><td>\n{card}\n</td></tr>\n", 'style="max-width:600px;text-align:left"')
    page = _table(
        '\n<tr><td class="outer" align="center" style="padding:28px 16px">\n'
        '<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0"><tr><td><![endif]-->\n'
        f"{column}\n<!--[if mso]></td></tr></table><![endif]-->\n</td></tr>\n",
        'style="background-color:#ffffff"')
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{esc_title}</title>\n{_STYLE}\n</head>\n"
        f'<body style="margin:0;padding:0;font-family:{SANS};background-color:#ffffff;color:{INK}">\n'
        f"{page}\n</body>\n</html>\n")
