"""Repeat rules for tasks.

A task stores one RFC-5545 rule and one current due date. Completing it
does not create another file: the next date is computed here and the same
task stays open. Calendar expansion is a different job — this module only
answers "what is the next due date?".

Presets are fixed RFC strings (the calendar CLI uses the same kind of
shorthand). The words a person sees are translated in the UI.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from dateutil.rrule import rrulestr

from agntspace.infra.timezone import local_today
from agntspace.integrations.calendar_recurrence import (
    RecurrenceError,
    normalize_rrule,
    validate_rrule,
)

# arch:deterministic — preset ids expand to RFC-5545; the labels live in i18n
PRESETS: dict[str, str] = {
    "daily": "FREQ=DAILY",
    "weekdays": "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR",
    "weekly": "FREQ=WEEKLY",
    "monthly": "FREQ=MONTHLY",
    "yearly": "FREQ=YEARLY",
    "annually": "FREQ=YEARLY",
}

_COUNT = re.compile(r"COUNT=(\d+)", re.IGNORECASE)

_LABELS = {  # arch:deterministic — inverse of PRESETS
    "FREQ=DAILY": "daily",
    "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR": "weekdays",
    "FREQ=WEEKLY": "weekly",
    "FREQ=MONTHLY": "monthly",
    "FREQ=YEARLY": "yearly",
}


def resolve_recurrence(raw: str) -> str:
    """Return the stored rule. Empty means the task does not repeat.

    A preset id (``daily``, ``weekdays``, …) becomes its RFC string. Anything
    else must already be a usable rule. Raises :class:`RecurrenceError`.
    """
    text = (raw or "").strip()
    if not text:
        return ""
    preset = PRESETS.get(text.lower())
    if preset:
        return preset
    return validate_rrule(text)


def consume_count(rule: str) -> str:
    """The same rule with one occurrence spent.

    ``COUNT`` is counted from the current due date, so leaving the number
    unchanged would start a new series on every completion and the task
    would never finish. A rule without ``COUNT`` is returned unchanged.
    ``COUNT=1`` is left as-is: there is no next date, so nothing is stored.
    """
    match = _COUNT.search(rule or "")
    if not match:
        return rule
    left = int(match.group(1)) - 1
    if left < 1:
        return rule
    return f"{rule[:match.start(1)]}{left}{rule[match.end(1):]}"


def recurrence_label(rule: str) -> str:
    """Short English name for prompts and the CLI. Empty when it does not repeat.

    An unrecognised rule is returned as stored so a custom rule is still visible.
    """
    text = (rule or "").strip()
    if not text:
        return ""
    preset = PRESETS.get(text.lower())
    if preset:
        text = preset
    else:
        text = normalize_rrule(text)
    if text.lower() == "annually":
        return "yearly"
    return _LABELS.get(text, text)


def _as_date(raw: str) -> date | None:
    text = (raw or "").strip()[:10]
    if len(text) != 10:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def next_due(rule: str, *, due: str, today: date | str) -> str | None:
    """The next due date strictly after the occurrence being finished.

    Completing early still finishes the scheduled date: the next one is after
    that due date, not after today. An overdue series skips the missed days:
    the next date is after today. ``None`` means the rule has no further date
    (``UNTIL`` / ``COUNT``), so the task stays done.
    """
    stored = resolve_recurrence(rule)
    if not stored:
        return None
    today_d = today if isinstance(today, date) else date.fromisoformat(str(today)[:10])
    anchor = _as_date(due) or today_d
    after_day = anchor if anchor >= today_d else today_d
    start = datetime(anchor.year, anchor.month, anchor.day)
    after = datetime(after_day.year, after_day.month, after_day.day)
    try:
        parsed = rrulestr(stored, dtstart=start)
        nxt = parsed.after(after, inc=False)
    except (ValueError, TypeError) as exc:
        raise RecurrenceError(f"Unusable recurrence rule: {exc}") from exc
    if nxt is None:
        return None
    return nxt.date().isoformat()


def completed_on(task: dict, day: str) -> bool:
    """True when this task was finished on ``day``.

    A repeating task does not stay ``done``: the completion is ``last_completed``
    and the status is the next occurrence. A one-off completion is ``status ==
    done`` plus ``completed``.
    """
    on = (day or "")[:10]
    if len(on) != 10:
        return False
    if str(task.get("status") or "") == "done" and str(task.get("completed") or "")[:10] == on:
        return True
    return str(task.get("last_completed") or "")[:10] == on


def schedule_suffix(task: dict, *, day: str = "") -> str:
    """Prompt fragment. Empty when the task has neither a due date nor a repeat."""
    due = str(task.get("due") or "").strip()[:10]
    label = recurrence_label(str(task.get("recurrence") or ""))
    bits: list[str] = []
    if len(due) == 10:
        bits.append(f"due {due}")
    if label:
        bits.append(f"repeats {label}")
    stamp = str(task.get("last_completed") or "")[:10]
    if label and len(stamp) == 10 and str(task.get("status") or "") != "done":
        on = (day or local_today())[:10]
        if stamp == on:
            bits.append(f"completed {on}")
    if not bits:
        return ""
    return ", " + ", ".join(bits)


def completion_suffix(task: dict) -> str:
    """Extra clause for a completion line. Empty for a one-off or a finished series."""
    label = recurrence_label(str(task.get("recurrence") or ""))
    if not label or str(task.get("status") or "") == "done":
        return ""
    due = str(task.get("due") or "").strip()[:10]
    nxt = f", next due {due}" if len(due) == 10 else ""
    return f"; repeats {label}{nxt}"
