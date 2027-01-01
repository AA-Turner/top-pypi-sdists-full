# @scry.entry
# id: code.push-notifier-scan~faacf3f7
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:push-notifications", "push-notifications", "topic:inbox-notifier", "inbox-notifier", "topic:ios", "ios", "scope:runtime", "runtime", "topic:dispatch", "dispatch"]
# summary: >
#   The dispatcher's push scan, run each tick beside the inbox email
#   notifier. It finds two of the four push events: a track waiting on
#   the originator (an originator-inbox message of kind request or
#   decision, a subject starting "Blocked:", or a followup in a track's
#   blocked-on-trigger/ folder with waiting_on: originator) and a report
#   back from a directive (an inbox message of kind report). The third,
#   a voice ask finishing, is sent by the dashboard when the ask ends
#   (notify_ask_done). A record, push-sent.jsonl, keeps each item from
#   being pushed twice, and the first run only records what already
#   exists, so deploying never floods the phone. A scan opens and parses
#   only the inbox messages whose key is not recorded, and records each
#   push right after sending it. Each push links the
#   page that shows the item: /inbox?m=<message> (the Inbox view with
#   that message open), /f/<track>/<followup>, or /asks?ask=<id> for
#   an ask (question 1005: the tap opens the Asks page, where the ask
#   has its question buttons and directive cards; the ask email links
#   there too). It is independent of the email notifier's
#   record and of the email switch. Also: push scan, push-sent.jsonl,
#   notify_new_pushes, notify_ask_done, notify_ask_update, three push
#   events, blocked on originator push, report push, voice ask
#   finished push, deep link url, bootstrap no flood, q1005, ask push
#   opens Asks page, /asks?ask=.
# rationale: >
#   Reads the same inbox the email notifier reads but keeps its own
#   record, so turning email off or on never changes what push does and
#   the other way round.
# applies: >
#   changing which events send a push, changing a push's text or link,
#   debugging a push sent twice or not at all, adding a push event
# seeded_questions:
#   - "Which events send an iOS push notification?"
#   - "Where does a tapped push notification go?"
#   - "Why did the phone get no push for a report?"
#   - "Where does an ask push open, the Asks page or Your ask?"
#   - "push-sent.jsonl"
#   - "q1005 ask push deep link /asks?ask="
# @scry.entry.end
"""Push events found by scanning: inbox messages and blocked followups."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import quote

from agent.lib import apns, notify_prefs, push_events
from agent.lib.inbox_protocol import read_kind

logger = logging.getLogger("reflect.push")

WAITING_KINDS = ("request", "decision")
REPORT_KINDS = ("report",)
PER_TICK_CAP = 20


def _root() -> Path:
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    return resolve_project_root()


def sent_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "push-sent.jsonl"


def _seen(root: Path) -> Optional[set[str]]:
    """Keys already handled; None when the record does not exist yet."""
    try:
        text = sent_path(root).read_text()
    except OSError:
        return None
    out = set()
    for line in text.splitlines():
        try:
            out.add(str(json.loads(line)["key"]))
        except (ValueError, KeyError, TypeError):
            continue
    return out


def _record(root: Path, keys: list[str]) -> None:
    p = sent_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as fh:
        for k in keys:
            fh.write(json.dumps({"key": k}) + "\n")


def _frontmatter(text: str) -> dict:
    from agent.lib.inbox_notifier import _parse_frontmatter  # noqa: PLC0415
    fm = _parse_frontmatter(text)
    return fm if isinstance(fm, dict) else {}


def classify(fm: dict) -> Optional[str]:
    """"waiting", "report" or None for an inbox message's frontmatter."""
    kind = read_kind(fm.get("kind"))
    subject = str(fm.get("subject", "")).strip()
    if kind in WAITING_KINDS or subject.lower().startswith("blocked:"):
        return "waiting"
    if kind in REPORT_KINDS:
        return "report"
    return None


def _waiting_title(track: str, fm: dict) -> str:
    """Title of a "waiting" inbox message. "needs you" is for a message that
    asks the originator for something: kind request or decision, or a
    frontmatter ``waiting_on: originator``. A ``Blocked:`` report only says
    the track parked its work, often on another track, so it is "is blocked"."""
    kind = str(fm.get("kind", "")).strip().lower()
    from agent.lib import blocked_notice  # noqa: PLC0415
    waiting_on = blocked_notice.entries(fm.get("waiting_on"))
    if kind in WAITING_KINDS or blocked_notice.names_originator(waiting_on):
        return f"{track} needs you"
    return f"{track} is blocked"


def _inbox_dir(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks" / "originator" / "inbox"


def _inbox_names(root: Path) -> list[str]:
    """The message files in the originator's inbox, sorted, none opened."""
    try:
        return sorted(f.name for f in _inbox_dir(root).iterdir()
                      if f.is_file() and f.suffix == ".md")
    except OSError:
        return []


def _inbox_items(root: Path, names: list[str]) -> list[tuple[tuple[str, str, str, str, str], dict, str]]:
    """(item, frontmatter, text) for each named message that can be read; an
    item is (key, kind, title, body, url). ``kind`` is "waiting", "report",
    "readback" or "" (not pushed). Each file is opened and parsed once: pass
    only the messages the scan has not handled."""
    out = []
    for name in names:
        try:
            text = (_inbox_dir(root) / name).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        fm = _frontmatter(text)
        kind = classify(fm)
        if kind is None and str(fm.get("kind", "")).strip().lower() == "readback":
            kind = "readback"
        track = str(fm.get("from", "")).strip() or "a track"
        subject = str(fm.get("subject", "")).strip() or name
        title = (_waiting_title(track, fm) if kind == "waiting"
                 else f"{track} read back" if kind == "readback" else f"{track} reported")
        item = (f"msg:{name}", kind or "", title, subject, f"/inbox?m={quote(name, safe='')}")
        out.append((item, fm, text))
    return out


def _followup_items(root: Path) -> list[tuple[str, str, str, str, str]]:
    tracks = root / "agent" / "runtime" / "tracks"
    out = []
    for d in sorted(tracks.glob("*/followup/blocked-on-trigger/*.md")):
        try:
            fm = _frontmatter(d.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if str(fm.get("waiting_on", "")).strip().lower() != "originator":
            continue
        if d.parent.parent.parent.is_symlink():  # listed under its new name
            continue
        track = d.parent.parent.parent.name
        needs = str(fm.get("needs", "")).strip() or d.stem
        out.append((f"fu:{track}/{d.name}", "waiting", f"{track} needs you", needs,
                    f"/f/{quote(track)}/{quote(d.name)}"))
    return out


def _source_text(root: Path, key: str, fallback: str, text: Optional[str] = None) -> str:
    """The whole text behind a scanned item (its message or followup file,
    frontmatter removed), for the Haiku push summary. ``text`` is the file's
    content when the scan has already read it. ``fallback`` when the file
    cannot be read."""
    if text is None:
        if key.startswith("fu:") and "/" in key:
            track, name = key[3:].split("/", 1)
            path = (root / "agent" / "runtime" / "tracks" / track / "followup"
                    / "blocked-on-trigger" / name)
        else:
            return fallback
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return fallback
    if text.startswith("---"):
        parts = text.split("\n---", 1)
        if len(parts) == 2:
            text = parts[1].lstrip("-").lstrip()
    return f"{fallback}\n\n{text}".strip() if fallback else text.strip()


def notify_new_pushes(root: Optional[Path] = None, *, send: Callable = apns.send_push,
                      now: Optional[float] = None, stats: Optional[dict] = None) -> int:
    """One scan. Returns how many pushes were attempted. The first run
    records what exists, opening no inbox message, and sends nothing. A
    later run opens only the messages whose key is not recorded. ``stats``,
    when given, is filled as the scan goes: ``files`` (inbox messages
    listed), ``fresh`` (of those, not yet handled), ``sent``."""
    root = root or _root()
    stats = {} if stats is None else stats
    names = _inbox_names(root)
    stats.update(files=len(names), fresh=0, sent=0)
    followups = _followup_items(root)
    seen = _seen(root)
    if seen is None:
        keys = [f"msg:{n}" for n in names] + [i[0] for i in followups]
        stats["fresh"] = len(names)
        _record(root, keys)
        logger.info("push: first run, recorded %d item(s), sent none", len(keys))
        return 0
    new_names = [n for n in names if f"msg:{n}" not in seen]
    stats["fresh"] = len(new_names)
    parsed = _inbox_items(root, new_names)
    read = {item[0]: (fm, text) for item, fm, text in parsed}
    fresh = [item for item, _, _ in parsed] + [i for i in followups if i[0] not in seen]
    pushed = ("waiting", "report", "readback")
    sendable = [i for i in fresh if i[1] in pushed][:PER_TICK_CAP]
    # Items that are none of these (broadcast, followup) are recorded and skipped.
    skipped = [i[0] for i in fresh if i[1] not in pushed]
    if skipped:
        _record(root, skipped)
    standing = notify_prefs.standing_tracks(root) if sendable else frozenset()
    for key, kind, title, body, url in sendable:
        fm, text = read.get(key, (None, None))
        # An item with no message is a followup blocked on the originator.
        cat, blocked = notify_prefs.categorize(fm, standing) if fm is not None else ("requests", True)
        # An item with no message is a commitment blocked on the originator.
        yours = (notify_prefs.needs_you(root, fm, text or "", key.partition(":")[2])
                 if fm is not None else True)
        push_events.notify_originators(
            root, kind, title, body, url, collapse_id=key[:64], send=send, now=now,
            source=_source_text(root, key, body, text),
            gate=lambda r, e, c=cat, b=blocked, y=yours: notify_prefs.allows(r, e, "push", c, b, y))
        # Recorded right after its push, so a scan that is cut off later
        # does not send it again.
        _record(root, [key])
        stats["sent"] += 1
    push_events.flush_suppressed(root, send=send, now=now)
    return len(sendable)


ASK_DONE_TITLE = "Your ask finished"
ASK_QUESTION_TITLE = "Your ask has an open question"

# A numbered question block: a line like "**427. What should ...?**" (bold
# optional), followed later by at least two lettered option lines such as
# "- ue) Make one ..." or "a) ...".
_NUMBERED_Q = re.compile(r"^\s*\*{0,2}\d+\.\s.*\?\s*\*{0,2}\s*$")
_OPTION = re.compile(r"^\s*(?:[-*]\s*)?\*{0,2}`?\(?[a-z]{1,2}`?\)\*{0,2}\s+\S")
_ASKS_BACK = re.compile(r"^(?:say|tell me|reply|answer|confirm)\b", re.IGNORECASE)


def result_has_open_question(result: str) -> bool:
    """Whether a finished ask's result asks the originator something.
    Two shapes count: (1) a numbered question block, a line "N. ...?"
    followed by two or more lettered option lines; (2) a read-back whose
    last paragraph ends with a question, or ends with an instruction to
    answer ("Say \"send it\"...") right after a question sentence. A
    question in quoted text or in the middle of the result does not count."""
    text = str(result or "").strip()
    if not text:
        return False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _NUMBERED_Q.match(line) and sum(1 for later in lines[i + 1:] if _OPTION.match(later)) >= 2:
            return True
    paragraph = re.split(r"\n\s*\n", text)[-1]
    flat = re.sub(r"[*_`]", "", " ".join(paragraph.split()))
    if flat.endswith("?") or flat.endswith('?"') or flat.endswith("?\u201d"):
        return True
    sentences = re.split(r"(?<=[.!?])\s+", flat)
    return (len(sentences) >= 2 and bool(_ASKS_BACK.match(sentences[-1]))
            and sentences[-2].rstrip('"\u201d').endswith("?"))


def notify_ask_done(job: dict, root: Optional[Path] = None, *,
                    send: Callable = apns.send_push) -> None:
    """The dashboard calls this when a voice ask ends with status done.
    Addenda and unfinished asks send nothing."""
    if job.get("parent") or job.get("status") != "done":
        return
    root = root or _root()
    result = " ".join(str(job.get("result") or "").split())
    text = str(job.get("text") or "")
    asks_you = result_has_open_question(str(job.get("result") or ""))
    title = ASK_QUESTION_TITLE if asks_you else ASK_DONE_TITLE
    push_events.notify_originators(
        root, "ask", title, result or text, f"/asks?ask={job.get('job_id', '')}",
        collapse_id=f"ask:{job.get('job_id', '')}", send=send,
        source=str(job.get("result") or text),
        gate=lambda r, e: notify_prefs.allows(r, e, "push", "ask_completed", waits_on_you=asks_you))
    from agent.lib import ask_email  # noqa: PLC0415
    ask_email.send(root, "ask_completed", title, result or text,
                   f"/asks?ask={job.get('job_id', '')}", waits_on_you=asks_you)



def notify_ask_update(row: dict, root: Optional[Path] = None, *,
                      send: Callable = apns.send_push) -> dict[str, str]:
    """A track posted an update to a voice ask (reflect ask update).
    Pushes "<track>: <text>", linking the ask on /asks (question 1005:
    a tap opens the Asks page, where the ask can be answered). It counts
    against the same rate limit as every push, and honours both the
    push switch and the "Track updates on asks" switch. A fresh update
    has not been read aloud yet, so there is no spoken check to make."""
    root = root or _root()
    track = str(row.get("track") or "").strip() or "A track"
    ask = str(row.get("ask_id") or "")
    out = push_events.notify_originators(
        root, "ask_update", f"{track} on your ask", str(row.get("text") or ""),
        f"/asks?ask={ask}", collapse_id=f"askupd:{row.get('id', ask)}", send=send,
        source=str(row.get("text") or ""),
        gate=lambda r, e: notify_prefs.allows(r, e, "push", "ask_updates"))
    from agent.lib import ask_email  # noqa: PLC0415
    ask_email.send(root, "ask_updates", f"{track} on your ask", str(row.get("text") or ""),
                   f"/asks?ask={ask}")
    return out

