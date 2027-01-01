# @scry.entry
# id: code.notify-prefs~140913d8
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:notifications", "notifications", "topic:email", "email",
#        "topic:settings", "settings", "scope:reflect-mcp", "inbox-notifier"]
# summary: >
#   Per-user notification switches, stored in the dashboard's per-user
#   settings store (agent/runtime/state/dashboard-settings.json).
#   notify.email_inbox says whether the inbox notifier emails this user
#   when a message lands in the originator inbox; missing means on.
#   filter_recipients() drops every address whose switch is off; the
#   inbox notifier calls it before sending. notify.push is the iPhone push
#   switch (push_on, set_push), independent of email: turning one off
#   never changes the other.
#   Also: email notifications off, turn off inbox email, notify_email,
#   notification settings, Notifications section, unsubscribe inbox email,
#   notify.email_inbox, opt out email.
# rationale: >
#   The originator asked on 2026-12-19 for a Settings switch that turns off
#   inbox notification emails; before this the only way was editing
#   users.yaml by hand.
# applies: >
#   turning off inbox emails for a user, adding a push notification switch,
#   debugging why a user got no inbox email
# seeded_questions:
#   - "How does a user turn off inbox notification emails?"
#   - "notify.email_inbox setting"
#   - "Why did a user in the inbox group get no email?"
# @scry.entry.end
"""Per-user notification switches (Settings > Notifications)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

EMAIL_INBOX_ID = "notify.email_inbox"
PUSH_ID = "notify.push"
PUSH_ASK_UPDATES_ID = "notify.push_ask_updates"
OPTIONS = (("on", "On"), ("off", "Off"))
DEFAULT = "on"


def saved_value(root: Path, email: str | None) -> str | None:
    """The stored value, "off" only; None when the user never turned it off."""
    from agent.dashboard import user_settings
    value = user_settings.get(root, email).get(EMAIL_INBOX_ID)
    return value if value == "off" else None


def email_inbox_on(root: Path, email: str | None) -> bool:
    return saved_value(root, email) != "off"


def set_email_inbox(root: Path, email: str, value: str) -> None:
    """Save on or off; on is the default, so saving it clears the entry."""
    from agent.dashboard import user_settings
    user_settings.put(root, email, {EMAIL_INBOX_ID: "off" if value == "off" else None})


def filter_recipients(root: Path, recipients: Iterable[str]) -> set[str]:
    """The recipients whose inbox email switch is on."""
    return {r for r in recipients if email_inbox_on(root, r)}


def push_saved_value(root: Path, email: str | None) -> str | None:
    """The stored push value, "off" only; None when never turned off."""
    from agent.dashboard import user_settings
    value = user_settings.get(root, email).get(PUSH_ID)
    return value if value == "off" else None


def push_on(root: Path, email: str | None) -> bool:
    """Whether this user gets iPhone push notifications. Separate from the
    email switch: neither one reads or changes the other."""
    return push_saved_value(root, email) != "off"


def set_push(root: Path, email: str, value: str) -> None:
    """Save on or off; on is the default, so saving it clears the entry."""
    from agent.dashboard import user_settings
    user_settings.put(root, email, {PUSH_ID: "off" if value == "off" else None})


def push_ask_updates_on(root: Path, email: str | None) -> bool:
    """Whether a track update on a voice ask also pushes. A sub-switch of
    the push switch: it never turns pushes on when notify.push is off."""
    return kind_on(root, email, "push", "ask_updates")


def set_push_ask_updates(root: Path, email: str, value: str) -> None:
    """Save on or off; on is the default, so saving it clears the entry."""
    from agent.dashboard import user_settings
    user_settings.put(root, email, {PUSH_ASK_UPDATES_ID: "off" if value == "off" else None})


# ── per-kind switches (Settings > Notifications > Change) ────────────────
#
# Each channel (push, email) has a master switch (notify.push,
# notify.email_inbox) and one switch per kind of item. A kind's switch is
# stored only when it differs from its default, like the masters.
# "Needs you" and "Blocked only" are filters, not kinds: each narrows every
# kind's items, and when both are on an item passes both. Needs you keeps
# only items whose next step is the originator's (needs_you below). Blocked
# only keeps blocked work, whoever it waits on, and requests and decisions.

CHANNELS = ("push", "email")
FILTERS = ("needs_you", "blocked_only")
KINDS = ("reports", "readbacks", "requests", "ask_updates", "ask_completed",
         "standing", "alarm", *FILTERS)
# A kind with no email: alarms (agent/lib/alarms.py) only push. They are
# system failures, so the two filters do not narrow them.
PUSH_ONLY = ("alarm",)
# Items off by default: the two filters, push read-backs (no
# push was ever sent for a read-back, so none starts now), and email for
# asks (no ask email existed).
_DEFAULT_OFF = {("push", "readbacks"), ("email", "ask_updates"),
                ("email", "ask_completed")}
_LEGACY_IDS = {("push", "ask_updates"): PUSH_ASK_UPDATES_ID}
# Inbox message kinds: read-backs and requests have their own switch;
# decisions and deploy requests are asks for the originator's action, so
# they go under Requests; broadcast and followup notes are plain
# information, so they go under Reports.
_REQUEST_KINDS = ("request", "decision", "deploy-request")


def pref_id(channel: str, kind: str) -> str:
    """The settings id for one switch (a legacy id where one exists)."""
    if channel not in CHANNELS or kind not in KINDS:
        raise KeyError(f"{channel}/{kind}")
    return _LEGACY_IDS.get((channel, kind)) or f"notify.{channel}.{kind}"


def pref_default(channel: str, kind: str) -> str:
    if kind in FILTERS or (channel, kind) in _DEFAULT_OFF:
        return "off"
    return "on"


def kind_on(root: Path, email: str | None, channel: str, kind: str) -> bool:
    from agent.dashboard import user_settings
    saved = user_settings.get(root, email).get(pref_id(channel, kind))
    return (saved if saved in ("on", "off") else pref_default(channel, kind)) == "on"


def set_kind(root: Path, email: str, channel: str, kind: str, value: str) -> None:
    """Save on or off; the default value clears the entry."""
    from agent.dashboard import user_settings
    value = "on" if value == "on" else "off"
    user_settings.put(root, email, {
        pref_id(channel, kind): None if value == pref_default(channel, kind) else value})


def master_on(root: Path, email: str | None, channel: str) -> bool:
    return push_on(root, email) if channel == "push" else email_inbox_on(root, email)


def standing_tracks(root: Path) -> frozenset[str]:
    """Tracks whose config.yaml sets ``standing_alert: true``: their job is
    to contact the originator (scouts, validators, auditors)."""
    out = set()
    for cfg in (root / "agent" / "runtime" / "tracks").glob("*/config.yaml"):
        try:
            for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
                key, _, val = line.partition(":")
                if key.strip() == "standing_alert" and val.split("#")[0].strip().lower() in ("true", "yes"):
                    out.add(cfg.parent.name)
        except OSError:
            continue
    return frozenset(out)


def categorize(fm: dict, standing: frozenset[str] = frozenset()) -> tuple[str, bool]:
    """(kind, blocked) of an originator-inbox message from its frontmatter.
    ``blocked`` is what the Blocked only filter keeps: a Blocked notice,
    whoever it waits on, or a request, decision or deploy request."""
    from agent.lib import blocked_notice
    kind = str(fm.get("kind", "")).strip().lower()
    blocked = kind in _REQUEST_KINDS or blocked_notice.is_blocked(str(fm.get("subject", "")))
    if kind == "readback":
        return "readbacks", blocked
    if kind in _REQUEST_KINDS:
        return "requests", blocked
    if str(fm.get("from", "")).strip() in standing:
        return "standing", blocked
    return "reports", blocked


# A read-back waits on the originator only when it says it holds for them.
_HOLDS_FOR_YOU = re.compile(
    r"\b(?:await(?:s|ing)?|wait(?:s|ing)? (?:for|on)|block(?:ed|ing) (?:on|until))"
    r" (?:you\b|your\b|the originator)", re.I)
_QUESTION_REF = re.compile(r"(?:\bquestions? |\bq)(\d+)\b", re.I)


def open_question_numbers(root: Path) -> frozenset[int]:
    """The numbers of the registry's open questions; empty when unreadable."""
    try:
        from agent.lib import questions
        return frozenset(int(q["n"]) for q in questions.list_questions("open", root=root)["questions"])
    except Exception:  # noqa: BLE001 - a filter must not stop a send
        return frozenset()


def needs_you(root: Path, fm: dict, text: str = "", name: str = "") -> bool:
    """Whether the next step on an originator-inbox message is the originator's.

    1. A Blocked notice: only when what it waits on is the originator, as
       the Inbox's "Blocked on you" filter judges it (blocked_notice.classify).
    2. A request, decision or deploy request: yes.
    3. ``waiting_on`` names the originator: yes.
    4. A read-back that says it waits for you: yes.
    5. The subject or summary names an open registry question: yes.
    Anything else: no.
    """
    from agent.lib import blocked_notice
    subject = str(fm.get("subject", ""))
    summary = str(fm.get("summary", ""))
    kind = str(fm.get("kind", "")).strip().lower()
    waiting_on = blocked_notice.entries(fm.get("waiting_on"))
    body = text.split("\n---", 1)[-1] if text.startswith("---") else text
    if blocked_notice.is_blocked(subject):
        tracks = root / "agent" / "runtime" / "tracks"
        return blocked_notice.classify(
            subject=subject, summary=summary, body=body, waiting_on=waiting_on,
            tie=blocked_notice.read_ties(root).get(name),
            tracks=[d.name for d in tracks.glob("*") if d.is_dir()]).on_you
    if kind in _REQUEST_KINDS or blocked_notice.names_originator(waiting_on):
        return True
    if kind == "readback" and _HOLDS_FOR_YOU.search(body):
        return True
    named = {int(n) for n in _QUESTION_REF.findall(f"{subject}\n{summary}")}
    return bool(named) and bool(named & open_question_numbers(root))


def allows(root: Path, email: str | None, channel: str, kind: str,
           blocked: bool = False, waits_on_you: bool = False) -> bool:
    """Whether this user gets a ``kind`` item on ``channel``: the channel's
    master switch, the kind's switch, and each filter that is on."""
    if not master_on(root, email, channel) or not kind_on(root, email, channel, kind):
        return False
    if not blocked and kind_on(root, email, channel, "blocked_only"):
        return False
    return waits_on_you or not kind_on(root, email, channel, "needs_you")
