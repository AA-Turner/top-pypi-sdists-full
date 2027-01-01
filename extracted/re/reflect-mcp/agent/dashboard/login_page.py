# @scry.entry
# id: code.dashboard-login-page~63f147d1
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dashboard", "dashboard", "topic:auth", "auth",
#        "topic:login", "login", "login-page", "topic:theming", "theming",
#        "topic:dashboard-react", "dashboard-react", "default-theme",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The HTML of the reflect dashboard's two login pages (the email form
#   and the code form), drawn with the React dashboard's token contract
#   under the login theme: style `editorial`, palette `default`, dark.
#   That was also the dashboard's default theme until 2026-12-24, when
#   the default moved to Phosphor glow with Phosphor Blue (question 787);
#   the login pages did not move, and question 873 asks whether they do
#   (design.reflect-dashboard-react-migration~5ce94ef1 sections 3, 7.6
#   and 11.1; React migration unit X1). The page is self-contained: its
#   stylesheet is in this module, with the login theme's token values
#   copied from dashboard-ui/src/theme (TOKENS, DERIVED), because a login
#   page is served before any session exists, the /ui/ asset route needs
#   a session, and the page must work when no bundle is built. The rules
#   below the token block use only var(--token) values, and the elements
#   carry the contract's slot names (surface, field, field-label, input,
#   button, notice, text-muted). tests/test_dashboard_login_page.py holds
#   the copied values equal to the theme sources, so a change to the
#   editorial style or the default palette fails that test until this
#   file follows. The text of
#   the page (labels, buttons, messages, title) is unchanged from the
#   page before the restyle and is what spec.reflect-dashboard-auth
#   describes. With no mailer there is no email form: one notice says to
#   use the emailed sign-in link (a demo box) or to contact whoever runs
#   the server. Also: no mailer, demo box login, login code not sent.
#   Inter is not loaded (its files are under /ui/): the font
#   stack falls back to the system sans. Also: login page CSS, sign in
#   page, OTP code form, login restyle, token stylesheet, default theme
#   snapshot, login dark palette, login_page.render, cutover X1.
# rationale: >
#   The login pages drew with the legacy dashboard's whole stylesheet,
#   which is deleted with the legacy dashboard (unit X2), and looked
#   unlike the React pages a user lands on after signing in. Design 11.1
#   lists the restyle as a condition of cutover.
# applies: >
#   changing the look or text of the login pages, changing the default
#   theme's palette or style, debugging a login page that looks unlike
#   the app, deleting the legacy dashboard CSS
# seeded_questions:
#   - "Where is the dashboard login page's HTML and CSS?"
#   - "Why does the login page not load the React bundle's stylesheet?"
#   - "Which theme do the login pages use?"
#   - "login page token values default theme"
#   - "test_dashboard_login_page fails after palette change"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""The login pages, drawn with the token contract under the login theme.

``render()`` returns the whole document. ``app._login_page`` wraps it in
a response; the forms' fields and targets are spec.reflect-dashboard-auth's.
"""
from __future__ import annotations

import html
from urllib.parse import quote as _urlquote

# The login theme. No user is known before login, so the pages cannot
# use a saved theme. Until 2026-12-24 this was also the default theme
# (dashboard-ui/src/theme/default.json, design 7.6). The default then
# moved to Phosphor glow with Phosphor Blue for users with no saved
# theme (question 787, answer zf); that answer did not name the login
# pages, so they stay here until the originator answers question 873.
STYLE = "editorial"
PALETTE = "default"
MODE = "dark"

# Copied from dashboard-ui/src/theme/palettes/default.css and
# styles/editorial.css: every declaration of each file's first block.
# tests/test_dashboard_login_page.py compares both with the sources.
PALETTE_TOKENS: dict[str, str] = {
    "--color-bg": "#0f172a",
    "--color-card": "#1e293b",
    "--color-ink": "#e2e8f0",
    "--color-muted": "#64748b",
    "--color-line": "#334155",
    "--color-accent": "#3b82f6",
    "--color-ok": "#22c55e",
    "--color-warn": "#f59e0b",
    "--color-bad": "#ef4444",
}
STYLE_TOKENS: dict[str, str] = {
    "--font-body": "Inter, ui-sans-serif, system-ui, sans-serif",
    "--font-heading": "Inter, ui-sans-serif, system-ui, sans-serif",
    "--font-code": 'ui-monospace, "JetBrains Mono", monospace',
    "--font-numeric": "Inter, ui-sans-serif, system-ui, sans-serif",
    "--text-caption": "0.8125rem",
    "--text-body": "1rem",
    "--text-control": "1.0625rem",
    "--text-heading": "0.875rem",
    "--text-title": "1.375rem",
    "--radius-control": "10px",
    "--radius-surface": "14px",
    "--radius-pill": "999px",
    "--shadow-raised": "0 1px 3px color-mix(in oklab, var(--color-ink) 10%, transparent)",
    "--shadow-inset": "none",
    "--shadow-overlay": "0 12px 32px color-mix(in oklab, var(--color-ink) 18%, transparent)",
    "--border-width-rule": "1px",
    "--border-width-surface": "1px",
    "--border-width-control": "1px",
    "--spacing": "0.3125rem",
}
# The derived colours this page uses, with the formulas of
# dashboard-ui/src/theme/derived.css (compared by the same test).
DERIVED_TOKENS: dict[str, str] = {
    "--color-focus-ring": "var(--color-accent)",
    "--color-on-accent": "var(--color-bg)",
    "--color-ok-bg": "color-mix(in oklab, var(--color-ok) 14%, var(--color-card))",
    "--color-warn-bg": "color-mix(in oklab, var(--color-warn) 14%, var(--color-card))",
    "--color-bad-bg": "color-mix(in oklab, var(--color-bad) 14%, var(--color-card))",
}


def _token_block() -> str:
    decls = {**PALETTE_TOKENS, **DERIVED_TOKENS, **STYLE_TOKENS}
    return ":root{" + "".join(f"{k}:{v};" for k, v in decls.items()) + "}"


# Every value below is a token. The layout (one card, at most 360px
# wide, 12vh from the top) is the login page of the dashboard-v2 mock
# (agent/design/mocks/dashboard-v2, P.login); the slots draw as the
# React primitives of the same names do (dashboard-ui/src/ui).
RULES = """
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;min-height:100dvh;
  padding:0 16px calc(16px + env(safe-area-inset-bottom,0px));
  background:var(--color-bg);color:var(--color-ink);
  font-family:var(--font-body);font-size:var(--text-body);line-height:1.5}
[data-slot=surface]{width:100%;max-width:360px;margin:12vh auto 0;
  padding:calc(var(--spacing)*4);background:var(--color-card);
  border:var(--border-width-surface) solid var(--color-line);
  border-radius:var(--radius-surface);box-shadow:var(--shadow-raised)}
h1{margin:0 0 calc(var(--spacing)*3);font-family:var(--font-heading);
  font-size:var(--text-title);font-weight:600;line-height:1.2;letter-spacing:-.01em}
form{display:flex;flex-direction:column;gap:calc(var(--spacing)*3);margin:0}
[data-slot=field]{display:flex;flex-direction:column;gap:var(--spacing)}
[data-slot=field-label]{font-size:var(--text-caption);font-weight:600;color:var(--color-muted)}
[data-slot=input]{width:100%;min-height:44px;
  padding:calc(var(--spacing)*1.5) calc(var(--spacing)*2.5);
  font-family:var(--font-body);font-size:var(--text-control);
  color:var(--color-ink);background:var(--color-card);
  border:var(--border-width-control) solid var(--color-line);
  border-radius:var(--radius-control)}
[data-slot=input]::placeholder{color:var(--color-muted)}
[data-slot=input]:focus-visible{border-color:var(--color-accent)}
[data-slot=input][data-code]{font-family:var(--font-numeric);letter-spacing:.2em}
[data-slot=button]{display:inline-flex;align-items:center;justify-content:center;
  width:100%;min-height:44px;
  padding:calc(var(--spacing)*1.5) calc(var(--spacing)*3);
  font-family:var(--font-body);font-size:var(--text-body);font-weight:500;
  color:var(--color-on-accent);background:var(--color-accent);
  border:var(--border-width-control) solid var(--color-accent);
  border-radius:var(--radius-control);cursor:pointer}
[data-slot=button]:hover{opacity:.9}
:focus-visible{outline:2px solid var(--color-focus-ring);outline-offset:2px}
[data-slot=notice]{margin:0 0 calc(var(--spacing)*3);
  padding:calc(var(--spacing)*2) calc(var(--spacing)*2.5);
  font-size:var(--text-body);border-radius:var(--radius-control);
  border:var(--border-width-control) solid var(--color-line)}
form [data-slot=notice],[data-slot=notice]:last-child{margin:0}
[data-slot=notice][data-tone=bad]{color:var(--color-bad);background:var(--color-bad-bg);border-color:var(--color-bad)}
[data-slot=notice][data-tone=warn]{color:var(--color-warn);background:var(--color-warn-bg);border-color:var(--color-warn)}
[data-slot=notice][data-tone=ok]{color:var(--color-ok);background:var(--color-ok-bg);border-color:var(--color-ok)}
[data-slot=text-muted]{margin:0;text-align:center;font-size:var(--text-caption);color:var(--color-muted)}
[data-slot=text-muted] a{display:inline-flex;align-items:center;justify-content:center;
  min-width:44px;min-height:44px;color:var(--color-accent)}
"""

CSS = _token_block() + RULES

TITLE = "reflect · sign in"

# Shown in place of the email form when this server has no mailer.
LINK_SIGN_IN = (
    "You sign in to this box with the link that was emailed to its owner. "
    "Open the link in that email. If it has expired or was already used, "
    "ask your host to send a new one.")
NO_MAILER = (
    "This server is not set up to send login codes by email. "
    "Contact the person who runs it.")


def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def _notice(tone: str, text: str) -> str:
    role = "alert" if tone == "bad" else "status"
    return (f'<div data-slot="notice" data-tone="{tone}" role="{role}">'
            f'{_esc(text)}</div>')


def render(*, error: str = "", email: str = "", next_url: str = "/",
           otp_id: str = "", info: str = "", has_bearer: bool = True,
           has_link: bool = False, head_links: str = "") -> str:
    """The email form, or the code form when ``otp_id`` is set.

    With no mailer (``has_bearer`` false) no code can be sent, so there is
    no email form: the page says how to sign in instead. ``has_link``
    says this box takes an emailed sign-in link (a demo box). A code form
    is drawn whenever ``otp_id`` is set, because a code was sent.

    ``head_links`` is trusted markup (the icon links); every other
    argument is escaped here.
    """
    err_html = _notice("bad", error) if error else ""
    info_html = _notice("ok", info) if info else ""

    if otp_id:
        body = (
            f'{info_html}'
            f'<form method="post" action="/login/verify">'
            f'<input type="hidden" name="otp_id" value="{_esc(otp_id)}">'
            f'<input type="hidden" name="next" value="{_esc(next_url)}">'
            f'<label data-slot="field">'
            f'<span data-slot="field-label">6-digit code from your email</span>'
            f'<input data-slot="input" data-code name="code" type="text" '
            f'inputmode="numeric" pattern="[0-9]{{6}}" '
            f'autocomplete="one-time-code" autofocus required placeholder="123456">'
            f'</label>'
            f'{err_html}'
            f'<button data-slot="button" data-variant="primary" type="submit">Verify code</button>'
            f'<p data-slot="text-muted">'
            f'<a href="/login?next={_esc(_urlquote(str(next_url), safe="/"))}">Start over</a></p>'
            f'</form>'
        )
    elif not has_bearer:
        body = err_html + (_notice("info", LINK_SIGN_IN) if has_link
                           else _notice("warn", NO_MAILER))
    else:
        body = (
            f'{err_html}'
            f'<form method="post" action="/login">'
            f'<input type="hidden" name="next" value="{_esc(next_url)}">'
            f'<label data-slot="field">'
            f'<span data-slot="field-label">Email address</span>'
            f'<input data-slot="input" name="email" type="email" autocomplete="email" '
            f'autofocus required value="{_esc(email)}" placeholder="you@example.com">'
            f'</label>'
            f'<button data-slot="button" data-variant="primary" type="submit">Send login code</button>'
            f'</form>'
        )

    return (
        f'<!doctype html><html lang="en" data-style="{STYLE}" '
        f'data-palette="{PALETTE}" data-mode="{MODE}" style="color-scheme:{MODE}">'
        f'<head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f'<meta name="robots" content="noindex">'
        f'<meta name="color-scheme" content="{MODE}">'
        f'{head_links}'
        f'<title>{TITLE}</title><style>{CSS}</style></head>'
        f'<body><main data-slot="surface">'
        f'<h1>reflect</h1>'
        f'{body}'
        f'</main></body></html>'
    )
