# @scry.entry
# id: code.action-request-lines~65fef4e5
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "waiters",
#        "shared-acts", "scope:dashboard", "dashboard"]
# summary: >
#   What waits on a request, in words: one line per followup the registry
#   holds as a waiter and that has not left, with its title (the directive's
#   subject), track, plan unit, finished or stopped work, criteria and
#   links to the commitment, thread and ask. One renderer for the Action
#   Items card, the question cards (Asks, inbox, Questions) and the spoken
#   and printed question. Also: waiting on this, waiter list, shared act,
#   dashboard-restart request, Nothing waits on this, strip the old body
#   sentence, followup title, waiting_html.
# rationale: >
#   The restart request's page said each line below was a followup and
#   drew no line: the list was text written once at mint, and waiters join
#   later.
# applies: >
#   drawing what waits on a question or action item, changing the words of
#   a waiter line, adding a surface that shows a request
# seeded_questions:
#   - "What waits on question N and how is it drawn?"
#   - "waiter lines request card followup title"
# depends_on:
#   - "code.action-request-waiters~2f082a87"
# @scry.entry.end
"""The lines that say which followups wait on a request."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai

#: What a shared act's body said until 2026-12-30. It was written at mint and
#: promised lines the text never held, so no surface shows it.
PROMISE = "Each line below is one followup that waits on it."
NOTHING = "Nothing waits on this."

_WORK = {"finished": "finished work to check", "stopped": "work stopped"}
_STAMPS = re.compile(r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ-?")


def strip_promise(text: str) -> str:
    """``text`` without the sentence that promised lines under it."""
    if PROMISE not in (text or ""):
        return text or ""
    return text.replace(PROMISE, "").strip()


def _field(text: str, key: str) -> str:
    m = re.search(rf"^{key}:[ \t]*(.+?)[ \t]*$", text, re.M)
    if not m:
        return ""
    value = m.group(1)
    if len(value) > 1 and value[0] == value[-1] == '"':
        try:
            return str(json.loads(value))
        except ValueError:
            return value[1:-1]
    return value.strip("'")


def _title(text: str, name: str) -> str:
    """The followup in plain words: its directive's subject, else its
    heading, else the words of its file name."""
    subject = _field(text, "subject")
    if subject:
        return subject
    words = lambda s: _STAMPS.sub("", s).removesuffix(".md").replace("-", " ").strip()  # noqa: E731
    head = re.search(r"^# (?:Followup: )?(.+?)\s*$", text, re.M)
    if head and not _STAMPS.match(head.group(1)):
        return head.group(1)
    return words(name) or name


def _unit(text: str) -> str:
    """"tour-mode U9" for a followup that came from a plan unit."""
    unit, plan = _field(text, "unit"), _field(text, "plan")
    if not unit:
        return ""
    slug = plan.partition(".")[2].partition("~")[0]
    return f"{slug} {unit}".strip()


def rows(tracks_dir: Path, waiters: list[dict], known: Optional[dict] = None) -> list[dict]:
    """One row per waiter that has not left. ``known`` maps a followup
    reference (no "fu:") to where it was already found."""
    out = []
    for w in waiters or []:
        if w.get("left") and not w.get("moved"):
            continue
        ref = str(w.get("followup") or "").removeprefix("fu:")
        track, _, name = ref.partition("/")
        where = (known or {}).get(ref) or ai._followup_where(tracks_dir, f"fu:{ref}") or {}
        text = ""
        if where.get("path"):
            try:
                text = Path(where["path"]).read_text(errors="replace")
            except OSError:
                pass
        out.append({"track": track, "name": name, "followup": ref, "title": _title(text, name),
                    "unit": _unit(text), "work": w.get("work") or "",
                    "criteria": w.get("criteria") or "", "ask_id": w.get("ask_id") or "",
                    "path": where.get("path"), "done": where.get("state") == "done",
                    "msg_id": _field(text, "msg_id")})
    return out


def heading(found: list[dict], open_: bool = True) -> str:
    verb = "Waiting" if open_ else "Waited"
    if not found:
        return NOTHING if open_ else "Nothing waited on this."
    return f"{verb} on this: {len(found)} followup{'' if len(found) == 1 else 's'}"


def _escaped(text: str) -> str:
    """Words that stay words inside a line of Markdown."""
    return re.sub(r"([\\\[\]*_`<>])", r"\\\1", " ".join(text.split()))


def _who(row: dict) -> str:
    return f"**{row['track']}**" + (f", {row['unit']}" if row["unit"] else "")


def markdown(found: list[dict], threads: Optional[dict] = None) -> str:
    """A list, one item per row: who, the work as a link to its commitment,
    then the criteria and the ways to its thread and ask. ``threads`` maps
    (track, message stem) to a thread id."""
    out = []
    for r in found:
        title = _escaped(r["title"])
        work = f"[{title}](/f/{r['track']}/{r['name']})" if r["path"] else title
        line = f"- {_who(r)}: {work}"
        if r["work"] in _WORK:
            line += f" ({_WORK[r['work']]})"
        if r["criteria"]:
            line += f". Checks: {_escaped(r['criteria'])}"
        more = []
        if thread := (threads or {}).get((r["track"], r["msg_id"])):
            more.append(f"[thread](/th/{thread})")
        if r["ask_id"]:
            more.append(f"[ask {r['ask_id']}](/asks?ask={r['ask_id']})")
        if r["done"]:
            more.append("already closed")
        out.append(line + (f"\n  {' · '.join(more)}" if more else ""))
    return "\n".join(out)


def plain(found: list[dict], open_: bool = True) -> str:
    """The same as sentences, for a voice read and the terminal."""
    if not found:
        return heading(found, open_)
    said = [f"{r['track']}{', ' + r['unit'] if r['unit'] else ''}: {r['title']}"
            + (" (already closed)" if r["done"] else "") for r in found]
    return f"{heading(found, open_)}. " + "; ".join(said) + "."


def lists_waiters(view: dict) -> bool:
    """Whether a question's card says what waits on it: a request for the
    originator to act or decide, not a reminder or a plain question."""
    return bool(view.get("need_type")) and view.get("need_type") != "reminder"


def card_markdown(tracks_dir: Path, view: dict) -> str:
    """A question card's block: the heading with its list under it."""
    if not lists_waiters(view):
        return ""
    open_ = view.get("state") == "open"
    found = rows(tracks_dir, view.get("waiters") or [])
    head = heading(found, open_)
    return f"{head}\n\n{markdown(found)}" if found else head


def spoken(tracks_dir: Path, view: dict) -> str:
    """The sentence a read of the question adds; "" when it lists nothing."""
    if not lists_waiters(view):
        return ""
    return plain(rows(tracks_dir, view.get("waiters") or []), view.get("state") == "open")
