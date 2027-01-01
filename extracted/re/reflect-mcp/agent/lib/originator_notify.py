# @scry.entry
# id: code.originator-notify~175563b2
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:notifications", "notifications", "topic:email", "email", "topic:push-notifications", "push-notifications", "topic:schedule-checks", "schedule-checks", "scope:lib", "lib"]
# summary: >
#   Sends the originator one push and one email with a given subject and
#   body, with no wake and no message to any track: what a checked
#   schedule with `notify: originator` does when it passes. The push
#   follows the push switch. The email goes to every inbox user, also
#   with inbox email off: that switch is for inbox messages, and this
#   email is asked for by name. A failed email is tried three times and
#   then the same words are written to the originator's inbox. Also:
#   reminder, schedule reminder, push and email without a wake, q1496.
# rationale: >
#   A dated reminder is evaluated once on its day, so a send that fails
#   there is retried at once and then left where it can be seen.
# applies: >
#   changing what a schedule's push or email looks like, debugging a
#   reminder that did not arrive, telling the originator something from
#   code without a wake
# seeded_questions:
#   - "How can a schedule send a push and an email without a wake?"
#   - "What happens when a reminder email fails?"
# @scry.entry.end
"""One push and one email to the originator, from code."""

from __future__ import annotations

import html
import logging
import time
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import yaml

from agent.lib import apns, push_events, users
from agent.lib.dashboard_url import dashboard_url
from agent.lib.md_render import render_markdown_email
from agent.lib.secret_redact import redact

logger = logging.getLogger("reflect.originator_notify")

# Seconds waited before each try of one email.
MAIL_WAITS = (0, 2, 5)


def _mail_one(mailer, addr: str, subject: str, body: str, link: str) -> bool:
    for wait in MAIL_WAITS:
        time.sleep(wait)
        try:
            mailer.send(
                to=addr, subject=f"[reflect] {subject}",
                text=f"{body or subject}\n\n{link}\n",
                html=(f"{render_markdown_email(body or subject)}"
                      f'<p><a href="{html.escape(link)}">Open in reflect</a></p>'),
                from_addr="reflect@reflecttech.ai", from_name="reflection",
                tags=["reflect-schedule"])
            return True
        except Exception as exc:  # noqa: BLE001 - tried again, then the inbox
            logger.warning("originator_notify: email failed: %s", exc)
    return False


def _email(subject: str, body: str, link: str) -> tuple[int, int]:
    """(emails wanted, emails sent)."""
    wanted = sorted(users.inbox_emails())
    if not wanted:
        return 0, 0
    from agent.lib.mailer import MailerClient  # noqa: PLC0415

    mailer = MailerClient.for_brand("reflecttech")
    return len(wanted), sum(_mail_one(mailer, a, subject, body, link)
                            for a in wanted)


def _inbox_message(root: Path, subject: str, body: str, now: datetime) -> str:
    """The same words in the originator's inbox; returns the file name."""
    folder = root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y-%m-%dT%H-%M-%SZ")
    front = yaml.safe_dump({
        "schema_version": 1, "id": str(uuid.uuid4()), "from": "scheduler",
        "to": "originator", "at": stamp, "kind": "report", "subject": subject,
        "summary": (body or subject)[:500],
    }, sort_keys=False, allow_unicode=True, width=10_000)
    name = f"{stamp}-schedule-notice-{uuid.uuid4().hex[:8]}.md"
    tmp = folder / f".{name}.tmp"
    tmp.write_text(f"---\n{front}---\n\n{body or subject}\n", encoding="utf-8")
    tmp.replace(folder / name)
    return name


def send(root: Path, subject: str, body: str, *, now: datetime, track: str,
         ident: str) -> str:
    """Send one push and one email. Returns what went out: "push and
    email", "push", "email", or the name of the inbox message written
    because an email failed or there was nobody to reach."""
    subject = " ".join(redact(subject)[0].split())[:200]
    body = redact(body)[0]
    path = f"/t/{quote(track)}"
    pushed = False
    try:
        out = push_events.notify_originators(
            root, "reminder", subject, body or subject, path,
            collapse_id=f"sched:{track}/{ident}"[:64], send=apns.send_push)
        pushed = "sent" in out.values()
    except Exception as exc:  # noqa: BLE001 - the email still goes
        logger.warning("originator_notify: push failed: %s", exc)
    try:
        wanted, mailed = _email(subject, body, f"{dashboard_url(root)}{path}")
    except Exception as exc:  # noqa: BLE001
        logger.warning("originator_notify: email not attempted: %s", exc)
        wanted, mailed = 1, 0
    if mailed < wanted or not (mailed or pushed):
        return _inbox_message(root, subject, body, now)
    return " and ".join(
        word for word, ok in (("push", pushed), ("email", mailed)) if ok)
