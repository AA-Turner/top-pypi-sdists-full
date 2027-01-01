# @scry.entry
# id: code.ask-email~4dabce0d
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:notifications", "notifications", "topic:email", "email", "topic:voice-asks", "voice-asks", "scope:lib", "lib"]
# summary: >
#   Sends the email for a voice ask event: a track update on an ask
#   (ask_updates) or the ask finishing (ask_completed). A user gets it only
#   when notify_prefs.allows(email channel, that kind) is true, which is
#   off by default for both: no ask email existed before the per-kind
#   Notifications switches, so none starts until the user turns it on.
#   A failed send is logged and never raised. Also: ask email, email for
#   ask updates, email when an ask finishes, notify.email.ask_updates,
#   notify.email.ask_completed.
# rationale: >
#   The Notifications sheet gives email the same Ask updates and Ask
#   completed switches as push; a switch that controls nothing would
#   mislead, so this is the email those switches control.
# applies: >
#   changing what an ask event emails, debugging why no ask email arrived
# seeded_questions:
#   - "Does an ask finishing send an email?"
#   - "notify.email.ask_completed"
# @scry.entry.end
"""Email for a voice ask event, gated by the user's per-kind switches."""
from __future__ import annotations

import html
import logging
from pathlib import Path

from agent.lib import notify_prefs
from agent.lib.dashboard_url import dashboard_url

logger = logging.getLogger("reflect.ask_email")


def recipients(root: Path, kind: str, waits_on_you: bool = False) -> list[str]:
    from agent.lib.users import inbox_emails  # noqa: PLC0415
    return sorted(e for e in inbox_emails()
                  if notify_prefs.allows(root, e, "email", kind, waits_on_you=waits_on_you))


def send(root: Path, kind: str, title: str, text: str, path: str, *, mailer=None,
         waits_on_you: bool = False) -> list[str]:
    """Email each user whose switches allow it. Returns the addresses sent to."""
    try:
        to = recipients(root, kind, waits_on_you)
        if not to:
            return []
        if mailer is None:
            from agent.lib.mailer import MailerClient  # noqa: PLC0415
            mailer = MailerClient.for_brand("reflecttech")
        link = f"{dashboard_url(root)}{path}"
        body = " ".join((text or "").split())
        sent = []
        for addr in to:
            mailer.send(
                to=addr, subject=f"[reflect] {title}",
                text=f"{body}\n\n{link}\n",
                html=f"<p>{html.escape(body)}</p><p><a href=\"{html.escape(link)}\">Open the ask</a></p>",
                from_addr="reflect@reflecttech.ai", from_name="reflection", tags=["reflect-ask"])
            sent.append(addr)
        return sent
    except Exception as exc:  # noqa: BLE001
        logger.warning("ask_email: send failed: %s", exc)
        return []
