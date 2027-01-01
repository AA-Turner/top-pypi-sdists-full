# @scry.entry
# id: code.tour-air~32d59bd1
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   The tour air log and its readers: read_events(root, day, after,
#   older_than_s) with a cursor and a publisher delay, dropped wakes
#   removed, a hushed wake's focus and plan removed, and each focus or
#   plan checked again as it is read; render_text gives a day as plain
#   text; append writes <date>.jsonl and <date>.txt under
#   agent/runtime/state/tour/air. An event's "full" (the whole file
#   around an edit) is taken off before it is logged and kept by
#   agent/lib/tour_full.py.
#   Also: air feed event types start activity stats edit write command
#   call commit end drop focus plan hush.
# rationale: >
#   The page, the publisher and the originator read one log through one
#   function, so a dropped wake is filtered everywhere.
# applies: >
#   building the /tour control room, building the publisher, reading the
#   air log
# seeded_questions:
#   - "How do I read air feed events?"
#   - "tour air log read_events format"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""The air log of tour mode: what may be shown, one JSON event a line.

``read_events`` is how a page or a publisher reads it. ``render_text`` is
a day of it as plain text. The log lives in ``agent/runtime/state/tour/``
(design.tour-mode-stream~125687f0); only agent/runtime/tour_exporter.py
writes it.

Event: ``{seq, at, type, wake, track, instance, ...}`` with type one of
start, activity, stats, edit, write, command, call, commit, end, drop,
focus, plan, hush. ``focus`` and ``plan`` carry ``text``, empty to clear
the line; ``hush`` withdraws the wake's focus and plan.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

from agent.lib import tour_full
from agent.lib.tour_marks import Marks
from agent.lib.tour_text import held_by

STATE_REL = Path("agent") / "runtime" / "state" / "tour"
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def air_dir(project_root: Path) -> Path:
    return Path(project_root) / STATE_REL / "air"


def _day_events(path: Path) -> list[dict]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    events = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _screened(project_root: Path, events: list[dict]) -> list[dict]:
    """Focus and plan texts pass the checks again as they are read, so a
    word held later clears a line already logged."""
    if not any(e.get("type") in ("focus", "plan") and e.get("text") for e in events):
        return events
    try:
        marks = Marks.load(project_root)
    except Exception:  # noqa: BLE001 — cannot check, so show no text
        marks = None
    return [
        {**e, "text": ""} if e.get("type") in ("focus", "plan") and e.get("text")
        and (marks is None or held_by(str(e["text"]), marks)) else e
        for e in events
    ]


def _visible(project_root: Path, events: list[dict], later: list[list[dict]],
             newest: str | None) -> list[dict]:
    """``events`` without what a drop or a hush (in them or in a later
    day) took back, each focus and plan checked again."""
    ends = [(e.get("type"), e.get("wake"))
            for batch in (events, *later)
            for e in batch if e.get("type") in ("drop", "hush")]
    dropped = {wake for kind, wake in ends if kind == "drop"}
    hushed = {wake for kind, wake in ends if kind == "hush"}
    return _screened(project_root, [
        e for e in events
        if e.get("type") == "drop"
        or (e.get("wake") not in dropped
            and not (e.get("type") in ("focus", "plan") and e.get("wake") in hushed)
            and (e.get("type") == "hush" or newest is None
                 or e.get("at", "") <= newest))
    ])


def read_events(project_root: Path, day: str | None = None, after: int = 0,
                older_than_s: float = 0, now: dt.datetime | None = None) -> list[dict]:
    """One UTC day of the air log, oldest first.

    ``after`` returns events with a higher ``seq`` (a cursor).
    ``older_than_s`` holds back newer events (the publisher's delay).
    Nothing of a dropped wake is returned except its ``drop`` event, also
    what was logged before the drop. A wake with a ``hush`` event loses
    its ``focus`` and ``plan`` events; its others stay.
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    day = day or now.strftime("%Y-%m-%d")
    folder = air_dir(project_root)
    events = _day_events(folder / f"{day}.jsonl")
    later = sorted(p for p in folder.glob("*.jsonl") if p.stem > day)
    newest = (now - dt.timedelta(seconds=older_than_s)).strftime(STAMP) if older_than_s else None
    return [e for e in _visible(project_root, events, [_day_events(p) for p in later], newest)
            if e.get("seq", 0) > after]


def read_span(project_root: Path, days: list[str]) -> list[dict]:
    """Several UTC days, oldest first, each file read once. ``days`` is in
    order and ends with today, so a later drop is among them."""
    folder = air_dir(project_root)
    events = [e for day in days for e in _day_events(folder / f"{day}.jsonl")]
    return _visible(project_root, events, [], None)


def _counts(e: dict) -> str:
    return (f"{e.get('turns', 0)} turns, {e.get('elapsed_s', 0) // 60} min, "
            f"{e.get('files', 0)} files +{e.get('added', 0)} -{e.get('removed', 0)}, "
            f"tests {e.get('passed', 0)} passed {e.get('failed', 0)} failed")


def _indent(text: str, mark: str = "    ") -> str:
    return "".join(f"\n{mark}{line}" for line in str(text).splitlines())


def _body(e: dict) -> str:
    kind = e.get("type")
    cut = " (cut)" if e.get("cut") else ""
    if kind == "start":
        return "started"
    if kind == "activity":
        return f"{e.get('word')}: {e['name']}" if e.get("name") else str(e.get("word"))
    if kind == "stats":
        return _counts(e)
    if kind == "end":
        return f"ended: {_counts(e)}"
    if kind == "edit":
        return (f"edit {e.get('repo')}/{e.get('path')}{cut}"
                f"{_indent(e.get('old', ''), '  - ')}{_indent(e.get('new', ''), '  + ')}")
    if kind == "write":
        return f"write {e.get('repo')}/{e.get('path')}{cut}{_indent(e.get('content', ''))}"
    if kind == "command":
        out = e.get("output")
        return (f"$ {e.get('command')}{cut}"
                f"{_indent(out) if out else ''}{'  [failed]' if e.get('error') else ''}")
    if kind == "call":
        where = f" {e['repo']}/{e.get('path', '')}" if e.get("repo") else ""
        args = f" {e['args']}" if e.get("args") else ""
        out = e.get("output")
        return f"{e.get('tool')}{where}{args}{cut}{_indent(out) if out else ''}"
    if kind == "commit":
        return f"commit in {e.get('repo')}: {e.get('subject')}"
    if kind == "focus":
        return f"focus: {e['text']}" if e.get("text") else "focus cleared"
    if kind == "plan":
        return f"plan:{_indent(e['text'])}{cut}" if e.get("text") else "plan cleared"
    if kind == "hush":
        return "focus and plan withdrawn"
    return "dropped from the feed"


def render_text(events: list[dict]) -> str:
    return "".join(
        f"{e.get('at', '')[11:19]} {e.get('track', '?')}[{e.get('instance', 0)}] "
        f"{_body(e)}\n"
        for e in events
    )


def append(project_root: Path, events: list[dict]) -> None:
    """Add events (with ``seq`` and ``at`` set) to their day's files."""
    if not events:
        return
    folder = air_dir(project_root)
    folder.mkdir(parents=True, exist_ok=True)
    # The whole-file change never enters the log (agent/lib/tour_full.py),
    # and is stored first so a reader of the event finds it.
    for event in events:
        full = event.pop("full", None)
        if full is not None:
            tour_full.keep(project_root, event, full)
        if event["type"] == "drop":
            tour_full.forget(project_root, event["wake"])
    tour_full.prune(project_root, max(e["at"][:10] for e in events))
    for day in sorted({e["at"][:10] for e in events}):
        batch = [e for e in events if e["at"][:10] == day]
        with (folder / f"{day}.jsonl").open("a", encoding="utf-8") as f:
            f.write("".join(json.dumps(e) + "\n" for e in batch))
        text = folder / f"{day}.txt"
        if any(e["type"] in ("drop", "hush") for e in batch):
            # Rewrite so the plain text holds nothing of what was withdrawn.
            tmp = text.with_suffix(".txt.tmp")
            tmp.write_text(render_text(read_events(project_root, day)), encoding="utf-8")
            os.replace(tmp, text)
        else:
            with text.open("a", encoding="utf-8") as f:
                f.write(render_text(batch))
