# @scry.entry
# id: code.voice-ask-pins~3e9a7c15
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:ask-page", "ask-page", "topic:read-back", "read-back", "topic:pinned", "pinned", "scope:dashboard", "dashboard", "voice-ask-page", "pending-block"]
# summary: >
#   The Pinned section of the voice ask page (U5 of design voice-precompacted-page):
#   lists every ask whose read-back is unconfirmed and under 24 hours old, with ask id,
#   the draft's subject and track, when it was read back and whether it is carried (read
#   back in an earlier call than the current one), and every open numbered question. A
#   draft's PENDING block is listed whether or not the ask had the read-back flag (R20):
#   with its key points under 2 hours old (DRAFT_FULL_S), as one line to 24 hours, until
#   RESOLVED, until the same ask records a directive to the block's track, or until the
#   draft registry says the draft its draft: line names was sent or dropped by any
#   session (voice_sent_drafts). The
#   source is a fenced PENDING: block that a fork ends its reply with; code copies the
#   block, strips it from the result the Overseer speaks, and a later RESOLVED: block with
#   the same first line, a confirmation or 24 hours removes it. section() takes a size
#   limit in characters (R15 of design running-context-page-final, 8,000 tokens on the
#   page): the other parts are never shortened and the open registry decisions (never a request of kind do) fill what
#   is left, the newest whole, each older one as an index line (index_line: number, option
#   keys, recommended key, 120 characters), and the oldest as bare numbers in the Also open
#   line when index lines do not fit; question_forms() reads the three forms back from a
#   Pinned text. Also: pinned limit, index line, Also open, bare number, PENDING block,
#   RESOLVED block, pinned read-back, carried read-back, send it after a dropped call,
#   draft not recorded as sent, pending drafts,
#   open question pin, extract, section, read-back pending list.
# rationale: >
#   After a dropped call "send it" works only if something knows which draft it answers;
#   the job record's flags do not name the draft, so the fork writes its own descriptor and
#   code keeps it where every later fork reads it.
# applies: >
#   changing the PENDING block format, pinning another kind of open item, debugging a
#   read-back that was lost or never cleared
# seeded_questions:
#   - "How does the page know which draft a send it answers?"
#   - "What is a PENDING block?"
#   - "When does a pinned read-back go away?"
#   - "Is a draft sent from reflect chat still pinned as unsent?"
# depends_on:
#   - "design.voice-precompacted-page~c854d536"
# @scry.entry.end
"""Pinned items of the voice ask page: unconfirmed read-backs, drafts not
recorded as sent and open questions."""

from __future__ import annotations

import calendar
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_sent_drafts

_log = logging.getLogger(__name__)

PIN_MAX_AGE_S = 24 * 3600
BODY_CHARS = 700
# A draft younger than this is listed with its key points and named to the
# Overseer on reconnect; an older one is one line (R20).
DRAFT_FULL_S = 2 * 3600
_DRAFT_TRACK = re.compile(r"^directive to\s+`?([A-Za-z0-9_-]+)", re.IGNORECASE)

# A fenced block whose first non-blank content starts with PENDING: or RESOLVED:.
# The label may sit on the line after the opening fence, on the fence line itself
# (```PENDING: ...), and the closing fence may share the label's line.
_BLOCK = re.compile(
    r"```(?:[A-Za-z]*[ \t]*\n)?\s*((?:PENDING|RESOLVED):.*?)\s*```",
    re.DOTALL)


def _iso_age_s(iso: str, now: float) -> Optional[float]:
    try:
        return now - calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return None


def _parse(raw: str) -> dict:
    lines = raw.strip().splitlines()
    kind, _, rest = lines[0].partition(":")
    head = rest.strip()
    body_lines = lines[1:]
    if not head:
        while body_lines and not body_lines[0].strip():
            body_lines.pop(0)
        if body_lines:
            head = body_lines.pop(0).strip()
    return {"kind": kind.strip(), "head": head,
            "body": "\n".join(body_lines).strip()}


def extract(text: str) -> tuple[str, list[dict]]:
    """Split a fork's reply into the text to speak and the PENDING and
    RESOLVED blocks it ended with. The blocks leave the text, so the
    Overseer does not read them aloud."""
    blocks: list[dict] = []

    def _take(m: "re.Match[str]") -> str:
        blocks.append(_parse(m.group(1)))
        return ""

    clean = _BLOCK.sub(_take, text or "")
    return (re.sub(r"\n{3,}", "\n\n", clean).rstrip() if blocks else text), blocks


_PINNED_PREFIX = re.compile(r"^(?:- )?ask [0-9a-z]{8}: ")


def _key(head: str) -> str:
    # A trailing period is dropped: Pinned prints one after a draft's first
    # line, and a fork may copy it into its RESOLVED block.
    # "Ask 1a2b3c4d: " is what Pinned prints before a draft's first line.
    return _PINNED_PREFIX.sub("", " ".join(head.lower().split())).rstrip(".")


def _is_directive(block: dict) -> bool:
    return block["head"].lower().startswith("directive to")


def _sent_after(head: str, later: list[dict]) -> bool:
    """True when one of the ask's ledger lines written after a draft's block
    records a directive to the block's track."""
    m = _DRAFT_TRACK.match(head)
    if not m:
        return False
    track = m.group(1).lower()
    return any(str((d or {}).get("track") or "").lower() == track
               for line in later for d in line.get("directives") or [])


def _live_blocks(asks: list[dict], now: float) -> list[dict]:
    """PENDING blocks not resolved, not confirmed and under 24 hours old,
    each with the ask id, the time it was written, ``sent``: the ask
    sent a directive to a draft's track after writing the block, and
    ``closed``: the draft registry says the draft was sent or dropped,
    by whichever session. A newer block of one draft replaces the older."""
    live: dict[str, dict] = {}
    for a in asks:
        lines = [a, *a.get("addenda", [])]
        for i, src in enumerate(lines):
            for b in src.get("pins") or []:
                k = _key(b.get("head") or "")
                if not k:
                    continue
                if b.get("kind") == "RESOLVED":
                    live.pop(k, None)
                else:
                    draft_id = voice_sent_drafts.block_draft_id(b)
                    for old in [o for o, v in live.items() if draft_id and
                                voice_sent_drafts.block_draft_id(v) == draft_id]:
                        del live[old]
                    live[k] = {**b, "ask_id": a["ask_id"],
                               "at": src.get("at") or "",
                               "call": src.get("call") or a.get("call") or "",
                               "confirmed": bool(a.get("read_back_confirmed")),
                               "sent": _sent_after(b["head"], lines[i + 1:])}
    out = []
    for b in live.values():
        age = _iso_age_s(b["at"], now)
        if age is None or age > PIN_MAX_AGE_S:
            continue
        if _is_directive(b) and b["confirmed"]:
            continue
        out.append(b)
    closed = (voice_sent_drafts.closed_drafts()
              if any(_is_directive(b) for b in out) else {})
    for b in out:
        b["closed"] = _is_directive(b) and voice_sent_drafts.block_closed(b, closed)
    return out


def pending_read_backs(asks: list[dict], now: Optional[float] = None,
                       current_call: Optional[str] = None) -> list[dict]:
    """The unconfirmed read-backs: dicts with ask_id, head (the draft's
    first line, or "" when the fork wrote no PENDING block), at, carried
    and body. current_call is the /voice session id of the call now
    running; it defaults to the call of the newest ask."""
    now = time.time() if now is None else now
    call = current_call
    if call is None:
        call = next((a.get("call") for a in reversed(asks) if a.get("call")), "")
    live = [b for b in _live_blocks(asks, now) if _is_directive(b)]
    blocks = {b["ask_id"]: b for b in live if not b["closed"]}
    # An ask whose every draft was sent or dropped waits for nothing.
    done = {b["ask_id"] for b in live if b["closed"]} - set(blocks)
    out = []
    for a in asks:
        if not a.get("read_back") or a.get("read_back_confirmed"):
            continue
        if a["ask_id"] in done:
            continue
        age = _iso_age_s(a.get("at") or "", now)
        if age is None or age > PIN_MAX_AGE_S:
            continue
        b = blocks.get(a["ask_id"], {})
        out.append({"ask_id": a["ask_id"], "head": b.get("head", ""),
                    "body": b.get("body", ""), "at": a.get("at") or "",
                    "carried": bool(a.get("call") and call and a["call"] != call)})
    return out


def pending_drafts(asks: list[dict], now: Optional[float] = None,
                   backs: Optional[list[dict]] = None) -> list[dict]:
    """The draft directives described to the originator and not recorded as
    sent (R20), oldest first, whatever the ask asked: the live PENDING
    blocks of a draft, less the ones the read-backs list prints (``backs``,
    from pending_read_backs). ``recent`` is true under DRAFT_FULL_S."""
    now = time.time() if now is None else now
    if backs is None:
        backs = pending_read_backs(asks, now)
    printed = {(r["ask_id"], _key(r["head"])) for r in backs if r["head"]}
    out = [{**b, "recent": _iso_age_s(b["at"], now) < DRAFT_FULL_S}
           for b in _live_blocks(asks, now)
           if _is_directive(b) and not b["sent"] and not b["closed"]
           and (b["ask_id"], _key(b["head"])) not in printed]
    return sorted(out, key=lambda b: b["at"])


def open_questions(asks: list[dict], now: Optional[float] = None) -> list[dict]:
    now = time.time() if now is None else now
    return [b for b in _live_blocks(asks, now) if not _is_directive(b)]


def _age_text(iso: str, now: float) -> str:
    age = _iso_age_s(iso, now)
    if age is None:
        return "an unknown time ago"
    mins = int(age // 60)
    return f"{mins} minutes ago" if mins < 120 else f"{int(age // 3600)} hours ago"


def chat_session_ids(state_dir: Path) -> set[str]:
    """Every session id the reflect chat has used: the current one and each
    one a restart left behind. A question the registry holds as posed by
    one of these came from the reflect chat."""
    ids: set[str] = set()
    try:
        cur = json.loads((state_dir / "reflect-chat-session.json").read_text("utf-8"))
        if cur.get("session_id"):
            ids.add(str(cur["session_id"]))
    except (OSError, ValueError, AttributeError):
        pass
    try:
        lines = (state_dir / "reflect-chat-restarts.jsonl").read_text("utf-8").splitlines()
    except OSError:
        lines = []
    for ln in lines:
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        for k in ("old_session", "new_session"):
            if isinstance(row, dict) and row.get(k):
                ids.add(str(row[k]))
    return ids


def _open_registry_questions() -> list[dict]:
    """Every open registry decision, newest first, as the registry's views.
    A request to do something (kind ``do``) is not pinned: it would add its
    text to every ask's page.
    REFLECT_ASK_QUESTIONS_ROOT points the read at another root (tests).
    Empty when the registry cannot be read."""
    try:
        from agent.lib import questions as Q  # noqa: PLC0415
        found = Q.list_questions(
            "open", kind="decide",
            root=os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None)
    except Exception:  # noqa: BLE001 - a registry fault never blocks a page
        return []
    return list(found["questions"])


def chat_open_questions(state_dir: Path, limit: int = 15) -> list[dict]:
    """Open registry questions the reflect chat posed, newest first, as the
    registry's views (number, text, context, recommendation, options)."""
    ids = chat_session_ids(state_dir)
    if not ids:
        return []
    mine = [v for v in _open_registry_questions()
            if v.get("by", {}).get("session") in ids]
    return mine[:limit]


_QUESTION_N = re.compile(r"^\s*question\s+(\d+)\b", re.IGNORECASE)
_BLOCK_KEY = re.compile(r"^\s*(?:[-*]\s*)?`?([a-z]{1,3})`?[).:]\s", re.MULTILINE)

PIN_CONTEXT_CHARS = 600   # a pinned question's context is cut here
NOT_REGISTERED = "not registered, answer by letter may not resolve"


def _block_keys(q: dict) -> set[str]:
    """The option letters a PENDING question block lists."""
    return set(_BLOCK_KEY.findall(q.get("body") or ""))


def _unregistered(qs: list[dict], registry: list[dict]) -> list[dict]:
    """PENDING question blocks the registry does not stand behind. A block
    that names a number the registry holds open, with no option letters or
    the registry's own, is shown from the registry and is dropped here. A
    block whose letters differ from the registry's, or whose number is not
    an open registry question, is kept: it is flagged when listed. A
    number below the registry's count that names a legacy ask question is
    not affected."""
    held = {int(v["n"]): {o["key"] for o in v.get("options") or []}
            for v in registry}
    out = []
    for q in qs:
        m = _QUESTION_N.match(q.get("head") or "")
        if m and int(m.group(1)) in held:
            keys = _block_keys(q)
            if not keys or keys == held[int(m.group(1))]:
                continue
        out.append(q)
    return out


def _pinned_view(v: dict) -> dict:
    """The registry's view with its context cut at PIN_CONTEXT_CHARS. The
    number, text, options with keys and recommendation are never cut."""
    ctx = v.get("context") or ""
    if len(ctx) <= PIN_CONTEXT_CHARS:
        return v
    return {**v, "context": ctx[:PIN_CONTEXT_CHARS].rstrip() + " [cut]"}


QUESTIONS_HEAD = "Open questions for the originator, in order of number"
ALSO_OPEN = "Also open: "
INDEX_QUESTION_CHARS = 120   # an index line holds this much of the question


def index_line(v: dict) -> str:
    """An open question as one line: its number, every option key, the
    recommended key when it has one, and the first INDEX_QUESTION_CHARS
    characters of the question. ``- 124 [kj kl ur; rec kj] Should ...``"""
    keys = " ".join(str(o["key"]) for o in v.get("options") or [])
    rec = f"; rec {v['rec']}" if v.get("rec") else ""
    q = " ".join(str(v.get("q") or "").split())
    if len(q) > INDEX_QUESTION_CHARS:
        q = q[:INDEX_QUESTION_CHARS].rstrip() + " ..."
    return f"- {int(v['n'])} [{keys}{rec}] {q}".rstrip()


def _limited_head(count: int, whole: int) -> list[str]:
    """The head line and the count line of the questions when Pinned is
    filled to its limit (R15)."""
    shown = ("none is shown whole" if not whole else
             f"{whole} of them, the newest, {'is' if whole == 1 else 'are'} "
             "shown whole")
    return [
        f"{QUESTIONS_HEAD} (from the question registry). Every open "
        "question is listed: the newest whole, with the option letters the "
        "originator answers with, and each older one as one line (`- number "
        "[option letters; rec recommended letter] start of the question`) "
        f"or as a number in the line that starts `{ALSO_OPEN.strip()}`. "
        "`reflect question show <n>` and `reflect question answer <tokens>` "
        "use the registry:", "",
        f"{count} questions are open and {shown}. `reflect question show "
        "<number>` prints the whole block of any open question.", ""]


def _limited_lines(blocks: list[tuple[int, str, str]], whole: int,
                   bare: int) -> list[str]:
    """The questions in the limited form, lowest number first: the oldest
    ``bare`` as numbers in the Also open line, the newest ``whole`` as
    blocks, each one between as an index line. ``blocks`` holds ``(number,
    block, index line)`` in order of number."""
    count = len(blocks)
    out = _limited_head(count, whole)
    if bare:
        out += [ALSO_OPEN + ", ".join(str(n) for n, _b, _i in blocks[:bare]), ""]
    lines = [i for _n, _b, i in blocks[bare:count - whole]]
    if lines:
        out += [*lines, ""]
    for _n, block, _i in blocks[count - whole:]:
        out += [block, ""]
    return out


def _size(lines: list[str]) -> int:
    return len("\n".join(lines).rstrip())


def _question_lines(views: list[dict], fixed: Optional[list[str]] = None,
                    limit_chars: Optional[int] = None) -> list[str]:
    """The open registry questions of Pinned, lowest number first.

    With no limit, or when they all fit, every question is whole (R2) and
    the text is what it was before there was a limit. Otherwise (R15) the
    section is filled to ``limit_chars``, which counts ``fixed``, the lines
    of Pinned above the questions, too:

    1. the largest number of the newest questions are whole for which an
       index line for every other question still fits;
    2. when index lines for all of them do not fit, none is whole and the
       oldest become bare numbers in the Also open line, oldest first,
       until the rest fit as index lines;
    3. a number is never left off: when the bare numbers alone pass the
       limit they are all written and one warning is logged.
    """
    from agent.lib import questions as Q  # noqa: PLC0415
    fixed = fixed or []
    ordered = sorted(views, key=lambda v: int(v["n"]))
    blocks = [(int(v["n"]), Q.render_block(_pinned_view(v)).rstrip(),
               index_line(v)) for v in ordered]
    out = [f"{QUESTIONS_HEAD} (from the "
           "question registry; each is complete, with the option letters "
           "the originator answers with. `reflect question show <n>` and "
           "`reflect question answer <tokens>` use the registry):", ""]
    for _n, block, _i in blocks:
        out += [block, ""]
    if limit_chars is None or _size(fixed + out) <= limit_chars:
        return out

    count = len(blocks)
    # Sizes by sums, so 2,000 questions are not rendered 2,000 times. A
    # line costs its length plus the newline that joins it; the last
    # newline and the empty line after it are stripped (the 2 below).
    cost_fixed = sum(len(x) + 1 for x in fixed)
    whole_from = [0] * (count + 1)      # cost of blocks[i:] whole
    for i in range(count - 1, -1, -1):
        whole_from[i] = whole_from[i + 1] + len(blocks[i][1]) + 2
    index_to = [0] * (count + 1)        # cost of blocks[:i] as index lines
    number_to = [0] * (count + 1)       # characters of blocks[:i] as numbers
    for i in range(count):
        index_to[i + 1] = index_to[i] + len(blocks[i][2]) + 1
        number_to[i + 1] = number_to[i] + len(str(blocks[i][0])) + 2

    def size(whole: int, bare: int) -> int:
        total = cost_fixed + sum(len(x) + 1 for x in _limited_head(count, whole))
        if bare:
            total += len(ALSO_OPEN) + number_to[bare] - 2 + 2
        if count - whole > bare:
            total += index_to[count - whole] - index_to[bare] + 1
        return total + whole_from[count - whole] - 2

    whole, bare = 0, 0
    for k in range(count - 1, -1, -1):
        if size(k, 0) <= limit_chars:
            whole = k
            break
    else:
        bare = count
        for b in range(1, count + 1):
            if size(0, b) <= limit_chars:
                bare = b
                break
    # The sums are exact for lines that end in a letter; a real render
    # settles a line that ends in white space.
    lines = _limited_lines(blocks, whole, bare)
    while _size(fixed + lines) > limit_chars and (whole or bare < count):
        whole, bare = (whole - 1, bare) if whole else (0, bare + 1)
        lines = _limited_lines(blocks, whole, bare)
    if _size(fixed + lines) > limit_chars:
        why = (f"the lines above the questions alone are {_size(fixed)} "
               "characters, and they are never shortened"
               if _size(fixed) > limit_chars else
               f"the numbers alone of {count} open questions do not fit, and "
               "a number is never left off")
        _log.warning("voice_ask_pins: Pinned is %d characters, over its "
                     "limit of %d: %s", _size(fixed + lines), limit_chars, why)
    return lines


_FORM_WHOLE = re.compile(r"\*\*(\d+)\. ")
_FORM_INDEX = re.compile(r"- (\d+) \[")


def question_forms(pinned: str) -> list[tuple[int, str]]:
    """The open registry questions a Pinned section lists, in the order it
    lists them, each as ``(number, form)``: ``whole`` (a block), ``index``
    (an index line) or ``bare`` (a number in the Also open line). Reads the
    text under the head line of the questions only, so a read-back or a
    PENDING question above it is not counted."""
    at = (pinned or "").find(QUESTIONS_HEAD)
    if at < 0:
        return []
    found: list[tuple[int, str]] = []
    for line in pinned[at:].splitlines():
        if line.startswith(ALSO_OPEN):
            found += [(int(n), "bare") for n in re.findall(r"\d+", line)]
            continue
        m = _FORM_WHOLE.match(line)
        if m:
            found.append((int(m.group(1)), "whole"))
            continue
        m = _FORM_INDEX.match(line)
        if m:
            found.append((int(m.group(1)), "index"))
    return found


def pinned_question_blocks(registry: Optional[list[dict]] = None) -> list[tuple[int, str]]:
    """Every open registry question as ``(number, block)``, the block exactly
    as the Pinned section prints it. The restart check looks for these."""
    from agent.lib import questions as Q  # noqa: PLC0415
    views = _open_registry_questions() if registry is None else registry
    return [(int(v["n"]), Q.render_block(_pinned_view(v)).rstrip()) for v in views]


def previous_session(state_dir: Optional[Path]) -> Optional[dict]:
    """The reflect chat session a restart or /clear left behind most
    recently: ``{"session": id, "log": path}``, from
    reflect-chat-restarts.jsonl. None when no session was left behind."""
    if state_dir is None:
        return None
    try:
        lines = (Path(state_dir) / "reflect-chat-restarts.jsonl"
                 ).read_text("utf-8").splitlines()
    except OSError:
        return None
    for ln in reversed(lines):
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        if (isinstance(row, dict) and row.get("old_session")
                and row.get("kind") != "restart-check"
                and row.get("name", "reflect") == "reflect"):
            sid = str(row["old_session"])
            return {"session": sid, "log": str(
                row.get("old_log") or f"agent/runtime/state/ctrl-{sid}.jsonl")}
    return None


def section(asks: list[dict], now: Optional[float] = None,
            current_call: Optional[str] = None,
            state_dir: Optional[Path] = None,
            limit_chars: Optional[int] = None) -> str:
    """The text under ``## Pinned``. Empty when nothing is pinned.

    ``limit_chars`` is the size limit of this text in characters (R15). The
    previous-session pointer, the read-backs, the drafts and the PENDING
    questions the registry does not hold are never shortened; the open
    registry questions get what is left (``_question_lines``). None is no limit."""
    now = time.time() if now is None else now
    out: list[str] = []
    prev = previous_session(state_dir)
    if prev:
        out.append(f"Previous reflect chat session: {prev['session']}. Its "
                   f"log is {prev['log']}; read it for what this page does "
                   "not hold.")
        out.append("")
    backs = pending_read_backs(asks, now, current_call)
    if backs:
        out.append("Read-backs waiting for the originator's confirmation "
                   "(a \"send it\" answers one of these):")
        out.append("")
        for r in sorted(backs, key=lambda r: r["at"] or ""):
            what = r["head"] or "(the fork wrote no PENDING block; see the ask below)"
            out.append(f"- Ask {r['ask_id']}: {what}. Read back {r['at']} "
                       f"({_age_text(r['at'], now)}). "
                       f"carried: {'yes' if r['carried'] else 'no'}")
            if r["body"]:
                out.append("  " + r["body"][:BODY_CHARS].replace("\n", "\n  "))
        out.append("")
    drafts = pending_drafts(asks, now, backs)
    if drafts:
        out.append("Drafts described to the originator and not recorded as "
                   "sent. Before you send one, look in the track's inbox and "
                   "followups for its subject. When you send it or find it "
                   "sent, end your reply with a fenced block `RESOLVED: <the "
                   "same first line>`:")
        out.append("")
        for d in drafts:
            out.append(f"- Ask {d['ask_id']}: {d['head']}. Described {d['at']} "
                       f"({_age_text(d['at'], now)}). Not recorded as sent.")
            if d["recent"] and d["body"]:
                out.append("  " + d["body"][:BODY_CHARS].replace("\n", "\n  "))
        out.append("")
    registry = _open_registry_questions()
    qs = _unregistered(open_questions(asks, now), registry)
    if qs:
        out.append("Open questions for the originator in a PENDING block "
                   f"({NOT_REGISTERED}):")
        out.append("")
        for q in qs:
            out.append(f"- Ask {q['ask_id']}: {q['head']}. Posed {q['at']} "
                       f"({_age_text(q['at'], now)}). {NOT_REGISTERED}.")
            if q["body"]:
                out.append("  " + q["body"][:BODY_CHARS].replace("\n", "\n  "))
        out.append("")
    if registry:
        out += _question_lines(registry, out, limit_chars)
    return "\n".join(out).rstrip()


def reconnect_note(asks: list[dict], now: Optional[float] = None,
                   current_call: Optional[str] = None) -> Optional[str]:
    """One line for each unconfirmed read-back and each draft under
    DRAFT_FULL_S not recorded as sent, for the Overseer when a call
    connects (voice_context.restore). Context only: the Overseer says
    nothing of it unless the originator refers to it. None when there is
    neither. An older draft is not named, so a "send it" on a new call is
    not matched to a draft from the day before."""
    now = time.time() if now is None else now
    backs = pending_read_backs(asks, now, current_call)
    drafts = [d for d in pending_drafts(asks, now, backs) if d["recent"]]
    if not backs and not drafts:
        return None
    what_happened = (
        "reflect described these drafts to the originator and has no "
        "confirmation or send recorded for them."
        if drafts else
        "reflect read these drafts back to the originator and they have not "
        "confirmed them.")
    lines = [
        f"[PENDING READ-BACKS] {what_happened} This is background. "
        "Do not mention it or say it aloud unless the originator refers to "
        "a draft, for example by saying \"send it\". Then add their words "
        "to the ask named below with add_to_reflect_ask, using its ask id. "
        "If more than one is waiting and they do not say which, ask which "
        "one, naming each by subject."]
    for r in backs:
        what = r["head"] or "a draft (no subject recorded)"
        where = "read back in an earlier call" if r["carried"] else "read back in this call"
        lines.append(f"- ask {r['ask_id']}: {what}; {where}, "
                     f"{_age_text(r['at'], now)}")
    for d in drafts:
        lines.append(f"- ask {d['ask_id']}: {d['head']}; described "
                     f"{_age_text(d['at'], now)}, not recorded as sent")
    return "\n".join(lines)
