"""
Mailchimp HTML email template for billionaires' crimes newsletter.

Produces table-based, inline-CSS email HTML that matches the site's visual
identity: paper (#f5f1ea) background, blood-red (#b91c1c) accents, near-black
ink (#0a0a0a) text, Georgia/serif display headings, mono labels.

Two rendering modes:

1. Legacy digest (render_digest_html / render_digest_text):
   Flat list of dossiers + threads + ledger callout.

2. Three-section newsletter (render_newsletter_html / render_newsletter_text):
   Subject lines MUST be Title Case.
   Sections:
     § 1 — Billionaire of the Week: one featured dossier, large hero card.
     § 2 — Featured Thread: one thematic thread paired to the BOTW.
     § 3 — Latest: new/updated dossiers + ledger callout since last issue.

Usage (newsletter mode):
    from agent.lib.mailchimp_template import (
        render_newsletter_html, render_newsletter_text,
        DossierItem, ThreadItem,
    )

    html = render_newsletter_html(
        subject="Billionaire of the Week: Bernard Arnault and the Luxury Labor Charges",
        intro="This week we profile Bernard Arnault.",
        billionaire_of_week=DossierItem("Bernard Arnault", "bernard-arnault",
                                        "LVMH empire built on labor violations and tax arbitrage."),
        botw_body="Full paragraph about Arnault for readers who don't click through.",
        featured_thread=ThreadItem("The Biggest Robbery in America", "wage-theft",
                                   "Wage theft by employers dwarfs all street theft — yet it rarely makes the news."),
        featured_thread_body="Full paragraph about wage theft thread.",
        latest_dossiers=[DossierItem(...)],
        charges_count=4,
        ledger_total=133,
    )

The HTML template is intentionally email-client safe:
- All styles are inline
- Table-based layout (no flexbox/grid)
- No web fonts (Georgia/serif fallback only)
- Logo via absolute HTTPS URL to billionairescrimes.com/icon-512.png
- Max-width 600px
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# ── colour palette ────────────────────────────────────────────────────────────
PAPER  = "#f5f1ea"
INK    = "#0a0a0a"
BLOOD  = "#b91c1c"
SMOKE  = "#44403c"
BONE   = "#d6cfc4"
WHITE  = "#ffffff"

SITE_URL  = "https://billionairescrimes.com"
LOGO_URL  = f"{SITE_URL}/icon-512.png"
LOGO_SIZE = 48   # display size in px (actual image is 512×512)

# CAN-SPAM requires a physical postal address in commercial email. Mailchimp
# fills this tag from the audience's contact fields at send time.
POSTAL_ADDRESS_TAG = "*|LIST:ADDRESSLINE|*"


# ── data types ────────────────────────────────────────────────────────────────

@dataclass
class DossierItem:
    name: str
    slug: str
    headline: str   # one-line summary, ≤120 chars


@dataclass
class ThreadItem:
    title: str
    slug: str
    description: str


# ── HTML helpers ──────────────────────────────────────────────────────────────

def _a(href: str, text: str, color: str = BLOOD) -> str:
    return (
        f'<a href="{href}" style="color:{color};text-decoration:underline;">'
        f"{text}</a>"
    )


def _mono(text: str, color: str = SMOKE) -> str:
    return (
        f'<span style="font-family:\'Courier New\',Courier,monospace;'
        f"font-size:10px;text-transform:uppercase;letter-spacing:0.12em;color:{color};\">"
        f"{text}</span>"
    )


# ── section renderers ─────────────────────────────────────────────────────────

def _header_html() -> str:
    return f"""
    <!-- HEADER -->
    <tr>
      <td style="background:{PAPER};border-bottom:2px solid {BLOOD};padding:24px 32px 20px;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0">
          <tr>
            <td style="vertical-align:middle;" width="{LOGO_SIZE + 12}">
              <a href="{SITE_URL}" style="display:block;">
                <img src="{LOGO_URL}" width="{LOGO_SIZE}" height="{LOGO_SIZE}"
                     alt="billionaires' crimes"
                     style="display:block;border:0;width:{LOGO_SIZE}px;height:{LOGO_SIZE}px;" />
              </a>
            </td>
            <td style="vertical-align:middle;padding-left:12px;">
              <a href="{SITE_URL}" style="text-decoration:none;">
                <span style="font-family:Georgia,'Times New Roman',serif;font-size:20px;font-weight:800;letter-spacing:-0.02em;color:{INK};">billionaires&rsquo;</span>
                <span style="font-family:Georgia,'Times New Roman',serif;font-size:20px;font-weight:800;letter-spacing:-0.02em;color:{BLOOD};">crimes</span><span
                  style="font-family:Georgia,'Times New Roman',serif;font-size:13px;font-weight:600;color:{SMOKE};">.com</span>
              </a>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _intro_html(intro: str) -> str:
    return f"""
    <!-- INTRO -->
    <tr>
      <td style="background:{PAPER};padding:28px 32px 4px;">
        <p style="margin:0 0 16px;font-family:Georgia,'Times New Roman',serif;font-size:16px;line-height:1.6;color:{INK};">
          {intro}
        </p>
      </td>
    </tr>"""


def _dossier_item_html(item: DossierItem, is_last: bool) -> str:
    border = f"border-bottom:1px solid {BONE};" if not is_last else ""
    url = f"{SITE_URL}/dossiers/{item.slug}"
    return f"""
    <tr>
      <td style="background:{WHITE};{border}padding:18px 20px;">
        {_mono("Dossier")}
        <h3 style="margin:6px 0 4px;font-family:Georgia,'Times New Roman',serif;font-size:17px;font-weight:800;color:{INK};">
          <a href="{url}" style="color:{INK};text-decoration:none;">{item.name}</a>
        </h3>
        <p style="margin:0 0 10px;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:{SMOKE};">
          {item.headline}
        </p>
        <a href="{url}"
           style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:12px;font-weight:700;
                  color:{WHITE};background:{BLOOD};text-decoration:none;padding:6px 14px;
                  letter-spacing:0.04em;">
          Read dossier &rarr;
        </a>
      </td>
    </tr>"""


def _thread_item_html(item: ThreadItem, is_last: bool) -> str:
    border = f"border-bottom:1px solid {BONE};" if not is_last else ""
    url = f"{SITE_URL}/threads/{item.slug}"
    return f"""
    <tr>
      <td style="background:{WHITE};{border}padding:18px 20px;">
        {_mono("Thread")}
        <h3 style="margin:6px 0 4px;font-family:Georgia,'Times New Roman',serif;font-size:17px;font-weight:800;color:{INK};">
          <a href="{url}" style="color:{INK};text-decoration:none;">{item.title}</a>
        </h3>
        <p style="margin:0 0 10px;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:{SMOKE};">
          {item.description}
        </p>
        <a href="{url}"
           style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:12px;font-weight:700;
                  color:{WHITE};background:{SMOKE};text-decoration:none;padding:6px 14px;
                  letter-spacing:0.04em;">
          Read thread &rarr;
        </a>
      </td>
    </tr>"""


def _section_label_html(label: str) -> str:
    return f"""
    <tr>
      <td style="background:{PAPER};padding:24px 32px 8px;">
        <p style="margin:0;font-family:'Courier New',Courier,monospace;font-size:10px;
                  text-transform:uppercase;letter-spacing:0.12em;color:{BLOOD};">{label}</p>
        <div style="border-top:1px solid {BONE};margin-top:6px;"></div>
      </td>
    </tr>"""


def _ledger_callout_html(charges_count: Optional[int], ledger_total: Optional[int]) -> str:
    if ledger_total is None:
        return ""
    parts = []
    if charges_count is not None:
        parts.append(f"<strong style='color:{BLOOD};'>{charges_count}</strong> new charge{'s' if charges_count != 1 else ''} logged")
    parts.append(f"<strong style='color:{INK};'>{ledger_total}</strong> total entries in the public ledger")
    return f"""
    <tr>
      <td style="background:{PAPER};padding:20px 32px;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0"
               style="background:{WHITE};border:1px solid {BONE};padding:0;">
          <tr>
            <td style="border-left:3px solid {BLOOD};padding:14px 18px;">
              <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:14px;color:{SMOKE};">
                {" &mdash; ".join(parts)}.
                {_a(f"{SITE_URL}/dossiers", "View the full registry &rarr;")}
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _footer_html(unsubscribe_url: str) -> str:
    return f"""
    <!-- FOOTER -->
    <tr>
      <td style="background:{PAPER};border-top:1px solid {BONE};padding:24px 32px;">
        <p style="margin:0 0 8px;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:{SMOKE};line-height:1.6;">
          You&rsquo;re receiving this because you subscribed at
          {_a(SITE_URL, "billionairescrimes.com", SMOKE)}.
          Every claim in every dossier is sourced.
        </p>
        <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:{SMOKE};">
          {_a(unsubscribe_url, "Unsubscribe", SMOKE)}
          &nbsp;&middot;&nbsp;
          {_a(f"{SITE_URL}/about", "Mission", SMOKE)}
          &nbsp;&middot;&nbsp;
          {_a(f"{SITE_URL}/dossiers", "All dossiers", SMOKE)}
        </p>
        <p style="margin:8px 0 0;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:{SMOKE};line-height:1.6;">
          {POSTAL_ADDRESS_TAG}
        </p>
        <p style="margin:12px 0 0;font-family:'Courier New',Courier,monospace;font-size:10px;
                  text-transform:uppercase;letter-spacing:0.1em;color:{BONE};">
          &copy; billionairescrimes.com &mdash; a public-record project.
        </p>
      </td>
    </tr>"""


# ── public API ────────────────────────────────────────────────────────────────

def render_digest_html(
    subject: str,
    intro: str,
    dossiers: list[dict] | list[DossierItem],
    threads: list[dict] | list[ThreadItem] | None = None,
    charges_count: Optional[int] = None,
    ledger_total: Optional[int] = None,
    unsubscribe_url: str = "*|UNSUB|*",
) -> str:
    """
    Render a full HTML newsletter digest.

    ``dossiers`` accepts either DossierItem instances or dicts with keys
    ``name``, ``slug``, ``headline``.

    ``threads`` accepts either ThreadItem instances or dicts with keys
    ``title``, ``slug``, ``description``.

    Returns a complete HTML document string suitable for Mailchimp's
    ``html`` content field.
    """
    # normalise input types
    def _to_dossier(d: dict | DossierItem) -> DossierItem:
        if isinstance(d, DossierItem):
            return d
        return DossierItem(name=d["name"], slug=d["slug"], headline=d.get("headline", ""))

    def _to_thread(t: dict | ThreadItem) -> ThreadItem:
        if isinstance(t, ThreadItem):
            return t
        return ThreadItem(title=t["title"], slug=t["slug"], description=t.get("description", ""))

    dos = [_to_dossier(d) for d in dossiers]
    thr = [_to_thread(t) for t in (threads or [])]

    rows: list[str] = []
    rows.append(_header_html())
    rows.append(_intro_html(intro))

    if dos:
        rows.append(_section_label_html("New &amp; featured dossiers"))
        rows.append('<tr><td style="padding:0 32px;">')
        rows.append('<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border:1px solid {0};">'.format(BONE))
        for i, item in enumerate(dos):
            rows.append(_dossier_item_html(item, is_last=(i == len(dos) - 1)))
        rows.append("</table></td></tr>")

    if thr:
        rows.append(_section_label_html("Featured threads"))
        rows.append('<tr><td style="padding:0 32px;">')
        rows.append('<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border:1px solid {0};">'.format(BONE))
        for i, item in enumerate(thr):
            rows.append(_thread_item_html(item, is_last=(i == len(thr) - 1)))
        rows.append("</table></td></tr>")

    rows.append(_ledger_callout_html(charges_count, ledger_total))

    # CTA
    rows.append(f"""
    <tr>
      <td style="background:{PAPER};padding:8px 32px 28px;text-align:center;">
        <a href="{SITE_URL}"
           style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;
                  color:{WHITE};background:{INK};text-decoration:none;padding:12px 28px;
                  letter-spacing:0.05em;">
          READ ALL DOSSIERS &rarr;
        </a>
      </td>
    </tr>""")

    rows.append(_footer_html(unsubscribe_url))

    inner = "\n".join(rows)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>{subject}</title>
  <!--[if mso]>
  <noscript><xml><o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml></noscript>
  <![endif]-->
</head>
<body style="margin:0;padding:0;background:{SMOKE};font-family:Arial,Helvetica,sans-serif;">
  <!-- preheader (hidden) -->
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">{intro[:130]}&hellip;</div>
  <!-- wrapper -->
  <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{SMOKE};">
    <tr>
      <td align="center" style="padding:24px 12px;">
        <!-- email container, max 600px -->
        <table width="600" cellpadding="0" cellspacing="0" border="0"
               style="max-width:600px;width:100%;background:{PAPER};"
               class="email-container">
          {inner}
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_digest_text(
    intro: str,
    dossiers: list[dict] | list[DossierItem],
    threads: list[dict] | list[ThreadItem] | None = None,
    charges_count: Optional[int] = None,
    ledger_total: Optional[int] = None,
) -> str:
    """
    Render a plain-text fallback for the digest.
    Used as Mailchimp's ``plain_text`` content field.
    """
    def _to_dossier(d: dict | DossierItem) -> DossierItem:
        if isinstance(d, DossierItem):
            return d
        return DossierItem(name=d["name"], slug=d["slug"], headline=d.get("headline", ""))

    def _to_thread(t: dict | ThreadItem) -> ThreadItem:
        if isinstance(t, ThreadItem):
            return t
        return ThreadItem(title=t["title"], slug=t["slug"], description=t.get("description", ""))

    dos = [_to_dossier(d) for d in dossiers]
    thr = [_to_thread(t) for t in (threads or [])]

    lines: list[str] = []
    lines.append("billionaires' crimes — billionairescrimes.com")
    lines.append("=" * 50)
    lines.append("")
    lines.append(intro)
    lines.append("")

    if dos:
        lines.append("─── DOSSIERS ───")
        lines.append("")
        for item in dos:
            lines.append(f"▸ {item.name}")
            lines.append(f"  {item.headline}")
            lines.append(f"  {SITE_URL}/dossiers/{item.slug}")
            lines.append("")

    if thr:
        lines.append("─── THREADS ───")
        lines.append("")
        for item in thr:
            lines.append(f"▸ {item.title}")
            lines.append(f"  {item.description}")
            lines.append(f"  {SITE_URL}/threads/{item.slug}")
            lines.append("")

    if ledger_total is not None:
        stat_parts = []
        if charges_count is not None:
            stat_parts.append(f"{charges_count} new charge{'s' if charges_count != 1 else ''}")
        stat_parts.append(f"{ledger_total} total ledger entries")
        lines.append("─── LEDGER ───")
        lines.append(", ".join(stat_parts) + ".")
        lines.append(f"{SITE_URL}/dossiers")
        lines.append("")

    lines.append("─" * 50)
    lines.append(f"You're receiving this because you subscribed at {SITE_URL}.")
    lines.append("Unsubscribe: *|UNSUB|*")
    lines.append(POSTAL_ADDRESS_TAG)
    lines.append("© billionairescrimes.com — a public-record project.")

    return "\n".join(lines)


# ── three-section newsletter renderers ───────────────────────────────────────

def _botw_hero_html(item: DossierItem, body: str) -> str:
    """Billionaire of the Week hero card — larger treatment than the list cards."""
    url = f"{SITE_URL}/dossiers/{item.slug}"
    return f"""
    <tr>
      <td style="padding:0 32px;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0"
               style="border:1px solid {BONE};background:{WHITE};">
          <!-- red top bar -->
          <tr>
            <td style="background:{BLOOD};padding:0;height:4px;"></td>
          </tr>
          <tr>
            <td style="padding:24px 24px 20px;">
              {_mono("Billionaire of the Week")}
              <h2 style="margin:8px 0 6px;font-family:Georgia,'Times New Roman',serif;
                         font-size:22px;font-weight:800;letter-spacing:-0.02em;color:{INK};">
                <a href="{url}" style="color:{INK};text-decoration:none;">{item.name}</a>
              </h2>
              <p style="margin:0 0 12px;font-family:Arial,Helvetica,sans-serif;font-size:13px;
                        font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:{BLOOD};">
                {item.headline}
              </p>
              <p style="margin:0 0 20px;font-family:Georgia,'Times New Roman',serif;font-size:15px;
                        line-height:1.65;color:{INK};">
                {body}
              </p>
              <a href="{url}"
                 style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:12px;
                        font-weight:700;color:{WHITE};background:{BLOOD};text-decoration:none;
                        padding:9px 20px;letter-spacing:0.05em;">
                Read the full dossier &rarr;
              </a>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def _featured_thread_hero_html(item: ThreadItem, body: str) -> str:
    """Featured Thread hero card."""
    url = f"{SITE_URL}/threads/{item.slug}"
    return f"""
    <tr>
      <td style="padding:0 32px;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0"
               style="border:1px solid {BONE};background:{WHITE};">
          <!-- smoke top bar -->
          <tr>
            <td style="background:{SMOKE};padding:0;height:4px;"></td>
          </tr>
          <tr>
            <td style="padding:24px 24px 20px;">
              {_mono("Featured Thread")}
              <h2 style="margin:8px 0 6px;font-family:Georgia,'Times New Roman',serif;
                         font-size:20px;font-weight:800;letter-spacing:-0.02em;color:{INK};">
                <a href="{url}" style="color:{INK};text-decoration:none;">{item.title}</a>
              </h2>
              <p style="margin:0 0 12px;font-family:Arial,Helvetica,sans-serif;font-size:13px;
                        line-height:1.5;color:{SMOKE};">
                {item.description}
              </p>
              <p style="margin:0 0 20px;font-family:Georgia,'Times New Roman',serif;font-size:15px;
                        line-height:1.65;color:{INK};">
                {body}
              </p>
              <a href="{url}"
                 style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:12px;
                        font-weight:700;color:{WHITE};background:{SMOKE};text-decoration:none;
                        padding:9px 20px;letter-spacing:0.05em;">
                Read the thread &rarr;
              </a>
            </td>
          </tr>
        </table>
      </td>
    </tr>"""


def render_newsletter_html(
    subject: str,
    intro: str,
    billionaire_of_week: DossierItem | dict,
    botw_body: str,
    featured_thread: ThreadItem | dict,
    featured_thread_body: str,
    latest_dossiers: list[dict] | list[DossierItem] | None = None,
    charges_count: Optional[int] = None,
    ledger_total: Optional[int] = None,
    unsubscribe_url: str = "*|UNSUB|*",
) -> str:
    """
    Render the three-section newsletter format.

    Subject MUST be Title Case.
    Sections: Billionaire of the Week → Featured Thread → Latest.
    """
    def _to_dossier(d: dict | DossierItem) -> DossierItem:
        if isinstance(d, DossierItem):
            return d
        return DossierItem(name=d["name"], slug=d["slug"], headline=d.get("headline", ""))

    def _to_thread(t: dict | ThreadItem) -> ThreadItem:
        if isinstance(t, ThreadItem):
            return t
        return ThreadItem(title=t["title"], slug=t["slug"], description=t.get("description", ""))

    botw = _to_dossier(billionaire_of_week)
    ft   = _to_thread(featured_thread)
    latest = [_to_dossier(d) for d in (latest_dossiers or [])]

    rows: list[str] = []
    rows.append(_header_html())
    rows.append(_intro_html(intro))

    # § 1 — Billionaire of the Week
    rows.append(_section_label_html("§ 1 &mdash; Billionaire of the Week"))
    rows.append(_botw_hero_html(botw, botw_body))

    # § 2 — Featured Thread
    rows.append(_section_label_html("§ 2 &mdash; Featured Thread"))
    rows.append(_featured_thread_hero_html(ft, featured_thread_body))

    # § 3 — Latest
    if latest:
        rows.append(_section_label_html("§ 3 &mdash; Latest"))
        rows.append('<tr><td style="padding:0 32px;">')
        rows.append('<table width="100%" cellpadding="0" cellspacing="0" border="0" style="border:1px solid {0};">'.format(BONE))
        for i, item in enumerate(latest):
            rows.append(_dossier_item_html(item, is_last=(i == len(latest) - 1)))
        rows.append("</table></td></tr>")

    rows.append(_ledger_callout_html(charges_count, ledger_total))

    # CTA
    rows.append(f"""
    <tr>
      <td style="background:{PAPER};padding:8px 32px 28px;text-align:center;">
        <a href="{SITE_URL}"
           style="display:inline-block;font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;
                  color:{WHITE};background:{INK};text-decoration:none;padding:12px 28px;
                  letter-spacing:0.05em;">
          READ ALL DOSSIERS &rarr;
        </a>
      </td>
    </tr>""")

    rows.append(_footer_html(unsubscribe_url))

    inner = "\n".join(rows)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>{subject}</title>
  <!--[if mso]>
  <noscript><xml><o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml></noscript>
  <![endif]-->
</head>
<body style="margin:0;padding:0;background:{SMOKE};font-family:Arial,Helvetica,sans-serif;">
  <!-- preheader (hidden) -->
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">{intro[:130]}&hellip;</div>
  <!-- wrapper -->
  <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{SMOKE};">
    <tr>
      <td align="center" style="padding:24px 12px;">
        <!-- email container, max 600px -->
        <table width="600" cellpadding="0" cellspacing="0" border="0"
               style="max-width:600px;width:100%;background:{PAPER};"
               class="email-container">
          {inner}
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_newsletter_text(
    intro: str,
    billionaire_of_week: DossierItem | dict,
    botw_body: str,
    featured_thread: ThreadItem | dict,
    featured_thread_body: str,
    latest_dossiers: list[dict] | list[DossierItem] | None = None,
    charges_count: Optional[int] = None,
    ledger_total: Optional[int] = None,
) -> str:
    """Plain-text fallback for the three-section newsletter."""
    def _to_dossier(d: dict | DossierItem) -> DossierItem:
        if isinstance(d, DossierItem):
            return d
        return DossierItem(name=d["name"], slug=d["slug"], headline=d.get("headline", ""))

    def _to_thread(t: dict | ThreadItem) -> ThreadItem:
        if isinstance(t, ThreadItem):
            return t
        return ThreadItem(title=t["title"], slug=t["slug"], description=t.get("description", ""))

    botw = _to_dossier(billionaire_of_week)
    ft   = _to_thread(featured_thread)
    latest = [_to_dossier(d) for d in (latest_dossiers or [])]

    lines: list[str] = []
    lines.append("billionaires' crimes — billionairescrimes.com")
    lines.append("=" * 50)
    lines.append("")
    lines.append(intro)
    lines.append("")

    lines.append("─── § 1 — BILLIONAIRE OF THE WEEK ───")
    lines.append("")
    lines.append(f"▸ {botw.name}")
    lines.append(f"  {botw.headline}")
    lines.append(f"  {botw_body}")
    lines.append(f"  {SITE_URL}/dossiers/{botw.slug}")
    lines.append("")

    lines.append("─── § 2 — FEATURED THREAD ───")
    lines.append("")
    lines.append(f"▸ {ft.title}")
    lines.append(f"  {ft.description}")
    lines.append(f"  {featured_thread_body}")
    lines.append(f"  {SITE_URL}/threads/{ft.slug}")
    lines.append("")

    if latest:
        lines.append("─── § 3 — LATEST ───")
        lines.append("")
        for item in latest:
            lines.append(f"▸ {item.name}")
            lines.append(f"  {item.headline}")
            lines.append(f"  {SITE_URL}/dossiers/{item.slug}")
            lines.append("")

    if ledger_total is not None:
        stat_parts = []
        if charges_count is not None:
            stat_parts.append(f"{charges_count} new charge{'s' if charges_count != 1 else ''}")
        stat_parts.append(f"{ledger_total} total ledger entries")
        lines.append("─── LEDGER ───")
        lines.append(", ".join(stat_parts) + ".")
        lines.append(f"{SITE_URL}/dossiers")
        lines.append("")

    lines.append("─" * 50)
    lines.append(f"You're receiving this because you subscribed at {SITE_URL}.")
    lines.append("Unsubscribe: *|UNSUB|*")
    lines.append(POSTAL_ADDRESS_TAG)
    lines.append("© billionairescrimes.com — a public-record project.")

    return "\n".join(lines)


# ── smoke test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    sample_dossiers = [
        DossierItem("Elon Musk", "elon-musk", "Market manipulation, SEC violations, Twitter/X acquisition irregularities."),
        DossierItem("Harlan Crow", "harlan-crow", "Undisclosed Supreme Court gifts to Justice Clarence Thomas spanning two decades."),
        DossierItem("Peter Thiel", "peter-thiel", "Palantir mass-surveillance contracts, PayPal Mafia political financing, citizenship arbitrage."),
    ]
    sample_threads = [
        ThreadItem("The War on the Working Class", "war-on-the-working-class",
                   "Four decades of policy designed to hollow out the middle class."),
    ]

    html = render_digest_html(
        subject="this week on billionaires' crimes — 3 new dossiers",
        intro="Three new dossiers landed this week. Every claim sourced.",
        dossiers=sample_dossiers,
        threads=sample_threads,
        charges_count=5,
        ledger_total=53,
    )
    text = render_digest_text(
        intro="Three new dossiers landed this week. Every claim sourced.",
        dossiers=sample_dossiers,
        threads=sample_threads,
        charges_count=5,
        ledger_total=53,
    )

    if "--text" in sys.argv:
        print(text)
    else:
        print(html)
        print(f"\n<!-- plain_text preview: {len(text)} chars -->", file=sys.stderr)
        print(f"<!-- html length: {len(html)} chars -->", file=sys.stderr)
