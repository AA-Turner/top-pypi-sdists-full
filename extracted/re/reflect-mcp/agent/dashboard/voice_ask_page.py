# @scry.entry
# id: code.voice-ask-page~fcc31bb6
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:precompacted-page", "precompacted-page", "topic:ask-page", "ask-page", "scope:dashboard", "dashboard", "voice-ask-page", "topic:control-session", "control-session"]
# summary: >
#   Builds the page a /voice ask fork starts from: agent/runtime/state/ask-page.md,
#   written by plain code from the ask ledger alone (no model). Sections in order:
#   preamble (static, no counts), Earlier (one code-written day line per settled UTC day whose segments
#   were replaced: counts, directives, question numbers), Segments (runs of 12 exchanges, R4, from
#   running_context.py), Bridge lines (plain lines for exchanges out of the windows and in no segment,
#   at most 3,500 tokens: then one line per segment), Recent asks (the last 20 asks, each result capped
#   at 4,000 characters with [truncated]) and reflect chat (the last 20 exchanges), each section at most
#   10,000 and 13,000 tokens (R16): the newest whole, each older one of the window as one line; the newest
#   ask and the newest 3 exchanges are always whole. Pinned is last, then the line
#   (end of page). build_sections() returns the (name, text) list in that cache order; build_page() is its
#   join plus the sentinel; page_invariants check (d) fails a page whose end is cut. build_page() returns the text,
#   write_page() writes it by atomic rename, rebuild() syncs track updates into the ledger
#   first. When the page passes 50k tokens (characters / 4) it shrinks in steps and a line is
#   logged: results in Recent asks to 1,500 characters, then older reflect chat answers cut in the
#   middle (first 1,000 and last 3,000 characters, marker [middle cut, N characters]), then the chat
#   window narrows from 20 to 6. The newest 3 chat exchanges are never cut. page_invariants
#   returns the failing items of a page (a: open questions, b: newest chat exchanges, c: budget). There is one page per box, not one per control
#   session, so it carries across calls (design voice-precompacted-page, D2).
#   The Pinned section comes from voice_ask_pins (unconfirmed read-backs by time, open questions by number) and is
#   limited to Settings.pinned_tokens, 8,000 tokens at every page size (R15): the newest open questions whole, each older
#   one as an index line or a bare number; check (a) and pinned_question_numbers accept any of the three forms. Reflect chat lists the last 20 @reflect exchanges (ledger "chat" lines, not asks). A
#   /clear (ledger "clear" line) moves a cut-off: Earlier, Recent asks and Reflect chat start after it,
#   Pinned does not. The preamble holds the reply rules (already-answered, ask-only-open) and the
#   action-item flow rule (ACTION_ITEM_FLOW_RULE): an item the call covers is connected, not re-announced;
#   a failed test closes as didn't work and a new test item carries the post-fix check. The lean start
#   (voice_ask_lean) is at its preamble cap and does not carry the action-item rule.
#   Also: ask-page.md, build_page, write_page, rebuild, snapshot_page, last 20 asks,
#   pre-compacted page, fork start page, Earlier section, Recent asks section, Pinned section,
#   result cap 4000, page budget 50k tokens, atomic rename, preamble reply rules,
#   already-answered rule, three-outcome reply, Recorded Said-not-recorded Not-found,
#   ask only what's open, ALREADY_ANSWERED_RULE, ASK_ONLY_OPEN_RULE, question 962 963,
#   start-with clause, label opens the reply, action-item flow rule,
#   ACTION_ITEM_FLOW_RULE, connect covered item not re-announce, failed test closes
#   didn't work new test item post-fix check, a91a6cf0 72f5c82f.
# rationale: >
#   A fork that starts from a small page costs about a quarter of the input of a fork of the
#   whole control session, and the page is rebuilt by code so no summary model can drop or
#   invent an ask in stage 1.
# applies: >
#   changing what a voice ask fork reads first, changing the last-20 window, adding a page
#   section, debugging a fork that did not know an earlier ask
# seeded_questions:
#   - "What does a voice ask fork read first?"
#   - "How many asks does the page hold word for word?"
#   - "Where is ask-page.md written and how?"
#   - "How is the page kept under 50k tokens?"
#   - "What reply rules does the ask page preamble hold?"
#   - "already-answered three-outcome rule ask only what's open preamble"
#   - "How does an ask fork handle an action item the call already covers or a failed test?"
#   - "action-item flow rule connect covered item failed test closes didn't work"
# depends_on:
#   - "design.voice-precompacted-page~c854d536"
#   - "code.voice-ask-ledger~7669f4c4"
# @scry.entry.end
"""The page a /voice ask fork starts from (U2 of design voice-precompacted-page).

The page is built from the ask ledger alone. Nothing here calls a model.
"""

from __future__ import annotations

import itertools
import logging
import os
import re
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_ask_pins, voice_ledger, voice_sent_drafts
from agent.dashboard.running_context import (  # noqa: F401 - re-exported
    BRIDGE_LINES_TOKENS, RECENT_ASKS, RECENT_CHATS, RUNNING_CONTEXT_TOKENS,
    _bridge_line, _one_line, _tokens, chat_id, render_running_context)
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

PAGE_NAME = "ask-page.md"
RESULT_CAP = 4000          # characters of a result shown on the page
SHRUNK_RESULT_CAP = 1500   # when the page passes the budget
PAGE_BUDGET_TOKENS = 50_000
NARROW_CHATS = 6           # the window, once asks and answers have shrunk and it is still over
NEWEST_CHATS = 3           # these chat exchanges are never cut
CHAT_CUT_HEAD = 1000       # a cut chat answer keeps its first 1,000 characters
CHAT_CUT_TAIL = 3000       # and its last 3,000, where its question block is

RESTART_HEADROOM_TOKENS = 150_000  # restart threshold = page budget + this
PINNED_RESERVE_TOKENS = 8_000      # preamble and Pinned: never cut, not scaled
PINNED_LIMIT_TOKENS = 8_000        # size limit of the Pinned section (R15)
SCALE_BASE_TOKENS = 42_000         # what the control page leaves for the rest
RECENT_ASKS_LIMIT_TOKENS = 10_000  # size limit of Recent asks (R16)
CHAT_LIMIT_TOKENS = 13_000         # size limit of the reflect chat section (R16)
LARGE_RESULT_CAP = 8_000           # result cap above the control size

_lock = threading.Lock()
_build_seq = itertools.count(1)          # the order builds started in
_written_seq: dict[str, int] = {}        # page path -> the newest build written there
_queue_lock = threading.Lock()
_queued: Optional[Future] = None         # a rebuild asked for and not yet started
_pool: Optional[ThreadPoolExecutor] = None


@dataclass(frozen=True)
class Settings:
    """What scales with the page budget (design running-context-page-final,
    "What scales with the limit"). ``settings_for("C")`` is today's page."""
    treatment: str
    page_tokens: int           # P: the budget build_page fits the page into
    restart_tokens: int        # R: the chat restarts past this (P + 150,000)
    recent_chats: int          # newest chat exchanges kept whole
    recent_asks: int           # recent asks word for word
    running_tokens: int        # size limit of the day lines plus Segments
    result_cap: int            # characters of a result shown on the page
    shrunk_result_cap: int = SHRUNK_RESULT_CAP
    pinned_tokens: int = PINNED_LIMIT_TOKENS   # the same at every page size
    recent_asks_tokens: int = RECENT_ASKS_LIMIT_TOKENS  # size limits (R16)
    chat_tokens: int = CHAT_LIMIT_TOKENS
    bridge_tokens: int = BRIDGE_LINES_TOKENS


PAGE_TOKENS_BY_TREATMENT = {"C": PAGE_BUDGET_TOKENS, "T1": 200_000,
                            "T2": 500_000, "T3": 800_000}


def settings_for(treatment: Optional[str]) -> Settings:
    """The settings of a page-size treatment (C, T1, T2, T3); anything else
    is C. With f = (P - 8,000) / 42,000: N and the recent asks are 20 f
    rounded, the running context limit is 0.24 P, the result cap is 4,000
    at C and 8,000 above it, and the restart threshold is P + 150,000. The
    size limits of Recent asks, reflect chat and Bridge lines are f times
    the control's."""
    name = treatment if treatment in PAGE_TOKENS_BY_TREATMENT else "C"
    p = PAGE_TOKENS_BY_TREATMENT[name]
    if name == "C":
        return Settings("C", p, p + RESTART_HEADROOM_TOKENS, RECENT_CHATS,
                        RECENT_ASKS, RUNNING_CONTEXT_TOKENS, RESULT_CAP)
    f = (p - PINNED_RESERVE_TOKENS) / SCALE_BASE_TOKENS
    n = round(20 * f)
    return Settings(name, p, p + RESTART_HEADROOM_TOKENS, n, n,
                    round(0.24 * p), LARGE_RESULT_CAP,
                    recent_asks_tokens=round(RECENT_ASKS_LIMIT_TOKENS * f),
                    chat_tokens=round(CHAT_LIMIT_TOKENS * f),
                    bridge_tokens=round(BRIDGE_LINES_TOKENS * f))


def page_file() -> Path:
    """The page. REFLECT_ASK_PAGE_FILE overrides it (tests); a dashboard
    that does not own the live voice state gets a private copy."""
    override = os.environ.get("REFLECT_ASK_PAGE_FILE")
    if override:
        return Path(override)
    live = resolve_project_root() / "agent" / "runtime" / "state" / PAGE_NAME
    try:
        from agent.dashboard import voice_state  # noqa: PLC0415
        return voice_state.path(live)
    except Exception:  # noqa: BLE001
        return live


def voice_log_dir() -> Path:
    """The absolute state directory that holds the voice log
    (voice-turns.jsonl and the dated files). REFLECT_VOICE_LOG_DIR
    overrides it (tests). It is the live directory, not the private copy a
    dashboard without the live voice state writes the page to."""
    override = os.environ.get("REFLECT_VOICE_LOG_DIR")
    base = Path(override) if override else (
        resolve_project_root() / "agent" / "runtime" / "state")
    return base.resolve()


# The rule that sends a reader to the ledger before it says something
# cannot be found (R18). Fixed text, after the voice log rule.
ASK_LEDGER_RULE = """\
**Ask ledger.** This page shows older exchanges as a line, a summary or a day count. Their exact words are in the ask ledger, which holds every ask, addendum, track update and reflect chat line word for word. When the originator mentions something that is not on this page, or you need the words of an exchange the page shows only by its id, search the ledger before you answer:

`reflect ask search WORD [WORD ...] [--since YYYY-MM-DD] [--until YYYY-MM-DD]`

It prints every ask and chat exchange that holds all of the words, word for word, with its id and time. Put a phrase in quotes. To read exchanges by the ids on this page:

`reflect ask search --id ID [--id ID ...]`

Do not say that something cannot be found, or was never discussed, until this search has come back with no match. Then say which words and which dates you searched. Something that was said aloud and never became an ask is in the voice log, above."""


# The chat's and an ask's way to a quick mock (question 944): the command does
# the theme, the size, the saving and the delivery.
HYPERMOCK_RULE = """\
**Quick mocks.** For a hypermock, or a quick rough mock of a widget or page, run `reflect hypermock "<their words>" --caller chat` yourself and give them the link it prints. It takes about half a minute. A careful mock still goes to a track."""

# The three-outcome reply rule for a typed "I think we already answered
# that" (unit U2 of design check-already-answered, question 962 br). The
# same text on the full page and the lean start (voice_ask_lean), so every
# ask fork and the reflect chat answer a claim the same way. Wording is
# tightened to fit the lean preamble's 3,500-character cap; meaning kept.
# The label must open the reply: U3 classes a check result by its first
# words (U2 readback ruling, design commit c4753238a1).
ALREADY_ANSWERED_RULE = """\
**Already-answered.** When the originator says something was already answered, decided, said or done: check it, change nothing, never run `reflect question answer`. Search in order: the registry record of the question and the same ask's others; his voice-log lines from the posing ask to now; `reflect ask search` for number and words, all dates; his messages to the posing track, only if a track posed it or he names a channel. Start your reply with one of "Recorded:" (answer, when, delivered?), "Said, not recorded:" (his words+time, option pointed to, what's open, letters to say) or "Not found:" (what you searched; re-pose the question whole)."""

# A question written from the originator's own statement asks only what
# his words left open (question 963 bo). It shapes questions; it records
# no answer. The same rule is in agent/includes/questions-from-registry.md.
ASK_ONLY_OPEN_RULE = """\
**Ask only what's open.** A question written from the originator's statement quotes his words+time in its context as settled and asks only what they left open; never re-ask the settled part or offer a contradicting option. It records no answer: only his saying the letters does."""

# The action-item flow rules for an ask fork and the reflect chat (bug
# a91a6cf0 + addendum 72f5c82f, 2026-12-28). Rule 1: an item the current
# call already covers is connected to that context, not announced as new.
# Rule 2: a failed test attempt closes the item as "didn't work" with what
# happened recorded; a new test item carries the post-fix check. The full
# ask page carries ACTION_ITEM_FLOW_RULE. The lean start (voice_ask_lean) is
# already at its 3,500-char preamble cap, so it does not carry this rule; the
# Overseer prompt (voice_page.py, Report notices) carries the full prose and is
# the surface that announces items on a call.
ACTION_ITEM_FLOW_RULE = """\
**Action items.** An item this call already covers is connected, not announced as new or dropped: name its number and its status against what was said, and don't re-request an act already attempted. A failed test attempt closes the item as didn't work with what happened recorded; a new test item carries the post-fix check."""


def voice_log_rule() -> str:
    """The rule that says where the voice log is and how to search it for
    spoken lines (R13). The same text on every page, except the directory."""
    d = str(voice_log_dir())
    return (
        "**Voice log.** What the originator and the Overseer said aloud "
        f"is in `{d}/voice-turns.jsonl` (today, UTC) and in "
        f"`{d}/voice-turns-YYYY-MM-DD.jsonl` (one file for each earlier "
        "day). Each line is one JSON object. Almost all of the lines are "
        "`vad` and `vol` level readings and are not speech: skip them. "
        "The spoken lines are the ones whose `kind` is `user_transcript` "
        "(the originator) or `agent_response` (the Overseer); the words "
        "are in `text` and the UTC time is in `srv`. To find something "
        "that was said, filter on those two kinds first and search "
        "second:\n\n"
        "`grep -h -E '\"kind\": \"(user_transcript|agent_response)\"' "
        f"{d}/voice-turns*.jsonl | grep -i 'WORD' | "
        "jq -r '\"\\(.srv) \\(.kind) \\(.text)\"'`\n\n"
        "The files sort oldest first, so the output is in time order. To "
        "read one day, name that day's file in place of "
        "`voice-turns*.jsonl`. Use this when the call summary is not "
        "enough: for exact words, for something said earlier than the "
        "summary covers, or for an earlier day. A file can be 40 MB, so "
        "never open a whole file. Rows of other kinds that have a `text` "
        "field (`inject`, `context`, `agent_partial`, `rec_result`) are "
        "not speech.")


def _capped(text: str, cap: int) -> str:
    text = text or ""
    return text if len(text) <= cap else text[:cap] + " [truncated]"


def _cut_middle(text: str) -> str:
    """A cut that keeps both ends. A chat answer ends with its question
    blocks (number, context, option letters), so the end is the part a
    session starting from the page needs; the start says what it is about."""
    text = text or ""
    if len(text) <= CHAT_CUT_HEAD + CHAT_CUT_TAIL:
        return text
    gone = len(text) - CHAT_CUT_HEAD - CHAT_CUT_TAIL
    return (text[:CHAT_CUT_HEAD] + f"\n\n[middle cut, {gone} characters]\n\n"
            + text[-CHAT_CUT_TAIL:])


def _superseded_asks(asks: list[dict]) -> set[str]:
    """The asks (their addenda's questions included) whose every registry
    question was superseded (question 851). Empty when the registry cannot
    be read."""
    try:
        from agent.dashboard import voice_asks_index as index  # noqa: PLC0415
        jobs = {str(ad.get("job_id")): {"parent": a["ask_id"]}
                for a in asks for ad in a.get("addenda") or []}
        posed = index.questions_by_ask(jobs)
        return {ask for ask, qs in posed.items() if index.all_superseded(qs)}
    except Exception as exc:  # noqa: BLE001 - a registry fault never blocks a page
        _log.warning("voice_ask_page: superseded asks not read: %s", exc)
        return set()


def _result_text(line: dict, cap: int) -> str:
    """An ask's or addendum's result cut to ``cap``, led by a note for each
    draft it names that has been sent or dropped, which is never cut."""
    full = line.get("result") or "(none)"
    noted = voice_sent_drafts.annotate(full)
    return noted[:len(noted) - len(full)] + _capped(full, cap)


def _ask_block(a: dict, cap: int, superseded: bool = False) -> list[str]:
    head = f"### Ask {a['ask_id']}, {a.get('at') or '?'}, {a.get('status') or '?'}"
    if superseded and a.get("status") != "running":
        head += ", Superseded"
    out = [head, "", "The originator's ask:", "", a.get("text") or "", "",
           "Result:", "", _result_text(a, cap), ""]
    for ad in a.get("addenda") or []:
        out += [f"Addendum {ad.get('job_id') or ''}, {ad.get('at') or '?'}, "
                f"{ad.get('status') or '?'}:", "", ad.get("text") or "", "",
                "Result:", "", _result_text(ad, cap), ""]
    ups = a.get("updates") or []
    if ups:
        out.append("Track updates:")
        out.append("")
        for u in ups:
            out.append(f"- {u.get('track') or 'a track'}, "
                       f"{u.get('at') or '?'}: {u.get('text') or ''}")
        out.append("")
    return out


def _chat_block(c: dict, cut: bool) -> list[str]:
    lines = [t for t in (c.get("lines") or [c.get("text") or ""])]
    out = [f"### reflect chat, {c.get('at') or '?'}, {c.get('status') or '?'}", ""]
    if len(lines) == 1:
        out += ["The originator typed to reflect:", "", lines[0], ""]
    else:
        out += [f"The originator typed these {len(lines)} lines to reflect "
                "while it was answering; reflect answered them together:", ""]
        for t in lines:
            out += [t, ""]
    out += ["reflect answered:", "", (_cut_middle if cut else str)(c.get("reply") or "(none)"), ""]
    return out


WAITING_SHOWN = 10    # unanswered typed lines listed, newest kept


def _waiting_block(w: dict) -> str:
    """One line typed to reflect that has no answer yet, with the time it was typed."""
    return "\n".join([f"### reflect chat, {w.get('at') or '?'}, waiting", "",
                      "The originator typed to reflect (sent to reflect, not answered yet):", "",
                      w.get("text") or "", ""]) + "\n"


def chat_exchanges_shown(chats: list[dict],
                         window: int) -> list[tuple[dict, bool]]:
    """The reflect chat exchanges of the window, oldest first, each with
    whether it is protected from any cut and from being shown as one line:
    the newest NEWEST_CHATS are."""
    recent = chats[-window:] if window else []
    return [(c, i >= len(recent) - NEWEST_CHATS) for i, c in enumerate(recent)]


def _window_line(kind: str, row: dict) -> str:
    """The one line of a window's ask or chat exchange that is not whole."""
    return _bridge_line({"kind": kind, "at": row.get("at") or "", "row": row,
                         "id": row.get("ask_id") if kind == "ask"
                         else chat_id(row)})


def _filled(heading: str, lines: list[str], blocks: list[list[str]],
            limit_tokens: int, floor: int) -> str:
    """A window's section within its size limit (R16): the newest k entries
    whole (``blocks``) and each older one as its line (``lines``), oldest
    first, k the largest that fits. At least ``floor`` entries are whole,
    even when the section then passes its limit."""
    n = len(blocks)
    floor = min(floor, n)
    whole = [sum(len(part) + 1 for part in b) for b in blocks]
    short = [len(line) + 1 for line in lines]
    head = len(heading) + 2            # the heading and the blank line
    size_whole, size_short, k = sum(whole), 0, n
    # one more character: the blank line after the one-line entries
    while k > floor and (head + size_short + (k < n) + size_whole) // 4 > limit_tokens:
        size_whole -= whole[n - k]
        size_short += short[n - k]
        k -= 1
    out = [heading, ""] + (lines[:n - k] + [""] if k < n else [])
    for b in blocks[n - k:]:
        out += b
    return "\n".join(out) + "\n"


END_OF_PAGE = "(end of page)"
PINNED_HEADING = "## Pinned (code-written, exact)"

# The introduction names the sections in the order they appear and holds
# no count, date or window size, so its bytes are the same for every
# ledger and the start of the page can be reused from one build to the next.
PREAMBLE = (
    "# Voice ask page\n\n"
    "This page is the record of the originator's earlier voice asks, "
    "written by code from the ask ledger. Its sections come in this "
    "order: this introduction; Earlier, which has one line for each "
    "older settled UTC day (a day that ended and is over) whose "
    "segments were replaced, with its counts, "
    "directives and question numbers, an index whose exact words stay in "
    "the ledger; Segments, which has each run of 12 earlier exchanges "
    "(asks and reflect chat lines, oldest first) as a line of ids, "
    "directives and question numbers followed by a summary or, when none "
    "was written, the plain lines of its exchanges; Bridge lines, which "
    "has one plain line for each exchange that is out of the recent "
    "windows and not yet in a segment, or one line for a whole segment "
    "of them when they are too many; Recent asks, which has the latest "
    "asks, oldest first, the newest word for word with their addenda and "
    "track updates and each older one as one line, as the latest typed "
    "exchanges are in the next section; reflect chat; Call summary (only while "
    "a voice call is recent); and Pinned, which is the "
    "last section. A result longer than the cap is cut and ends with "
    "[truncated]. reflect chat lists the lines the originator typed "
    "straight to reflect (@reflect) and reflect's answers; those are not "
    "asks. Lines typed together are listed once, above the one answer "
    "reflect gave them. When the page is over its budget, an older "
    "reflect answer is cut in the middle: its beginning and its end stay, "
    "with a line [middle cut, N characters] between. The end is where "
    "its questions are. Pinned lists what is still open: read-backs the "
    "originator has not confirmed, in the order they were read back, then "
    "every open question, in order of number: the newest whole and, when "
    "they do not all fit, each older one as one line or as a number. "
    "`reflect question show <n>` prints the whole block of any open "
    "question. The page ends with "
    "a last line that reads end of page, in parentheses; a page without "
    "that line is missing its end.\n\n")


def _render_sections(asks: list[dict], cap: int, pinned: str,
                     chats: Optional[list[dict]] = None,
                     now: Optional[float] = None, cut_chats: bool = False,
                     window: int = RECENT_CHATS,
                     running: Optional[list[tuple[str, str]]] = None,
                     recent_asks: int = RECENT_ASKS,
                     call: Optional[tuple[str, str]] = None,
                     settings: Optional[Settings] = None,
                     waiting_lines: Optional[list[dict]] = None
                     ) -> list[tuple[str, str]]:
    """The page as ``(name, text)`` sections in the cache order: the parts
    that change least come first and Pinned, which changes most, comes
    last. Each text ends with a newline, so the page is their join
    followed by the end-of-page line. ``running`` is the day lines,
    Segments and bridge lines sections (``render_running_context``).
    ``call`` is the Call summary section (``call_summary.section``) while a
    voice call is current; it goes just before Pinned. ``settings`` give
    the size limits of Recent asks and reflect chat (none: the control's)."""
    cfg = settings or settings_for("C")
    recent = asks[-recent_asks:]
    if running is None:
        running = render_running_context(None, now=now)
    if recent:
        replaced = _superseded_asks(recent)
        recent_text = _filled(
            "## Recent asks", [_window_line("ask", a) for a in recent],
            [_ask_block(a, cap, a["ask_id"] in replaced) for a in recent],
            cfg.recent_asks_tokens, floor=1)
    else:
        recent_text = "## Recent asks\n\n(no asks yet)\n\n"
    heading = "## reflect chat (typed lines, not asks)"
    if chats:
        shown = chat_exchanges_shown(chats, window)
        chat_text = _filled(
            heading, [_window_line("chat", c) for c, _p in shown],
            [_chat_block(c, cut_chats and not protected)
             for c, protected in shown],
            cfg.chat_tokens, floor=NEWEST_CHATS)
    else:
        chat_text = heading + "\n\n(no reflect chat lines)\n\n"
    if waiting_lines:
        if not chats:
            chat_text = heading + "\n\n"
        chat_text += "".join(_waiting_block(w) for w in waiting_lines[-WAITING_SHOWN:])

    pinned_lines = [PINNED_HEADING, "", pinned.strip() or "(nothing is pinned)", ""]

    def text(lines: list[str]) -> str:
        return "\n".join(lines) + "\n"

    return [("preamble", PREAMBLE + voice_log_rule() + "\n\n"
             + ASK_LEDGER_RULE + "\n\n" + HYPERMOCK_RULE + "\n\n"
             + ALREADY_ANSWERED_RULE + "\n\n" + ASK_ONLY_OPEN_RULE + "\n\n"
             + ACTION_ITEM_FLOW_RULE + "\n\n"),
            *running,
            ("Recent asks", recent_text),
            ("reflect chat", chat_text),
            *([call] if call else []),
            ("Pinned", text(pinned_lines))]


def build_sections(rows: Optional[list[dict]] = None,
                   current_call: Optional[str] = None,
                   now: Optional[float] = None,
                   start_step: int = 0,
                   running_budget: Optional[int] = None,
                   settings: Optional[Settings] = None,
                   with_call: bool = True,
                   waiting: bool = True
                   ) -> list[tuple[str, str]]:
    """The page as a list of ``(name, text)`` sections, in this order:
    preamble, day lines, Segments, bridge lines, Recent asks, reflect chat,
    Call summary (only while a voice call is current), Pinned. The Call
    summary is read from the voice log and the stored summaries, is the
    same for every page size and is never cut; ``with_call`` False leaves
    it out (the benchmark, whose pages are of past times). ``running_budget`` is the size limit, in tokens, of the day
    lines plus the Segments.
    ``build_page`` is their join followed by ``(end of page)``. ``rows``
    are the ledger's rows (read from the file when not given).
    ``current_call`` is the /voice session id of the call that reads the
    page (it decides which read-backs are carried); it defaults to the
    call of the newest ask. Over the budget the page shrinks in steps and
    a line is logged: results in Recent asks, then older chat answers
    (cut in the middle), then the chat window. ``start_step`` 1 starts at
    the asks-shrunk step (the restart check's rebuild). ``settings`` are
    the page-size treatment's (``settings_for``); none is the control's,
    which is today's page. ``running_budget`` overrides the settings'
    running context limit."""
    cfg = settings or settings_for("C")
    if running_budget is None:
        running_budget = cfg.running_tokens
    rows = voice_ledger.read_rows() if rows is None else rows
    all_asks = voice_ledger.fold(rows)
    # /clear moves a cut-off: Earlier, Recent asks and Reflect chat start
    # after it. Pinned does not, so an open question or an unconfirmed
    # read-back survives it. The ledger itself is never cut.
    cut = voice_ledger.cleared_at(rows)
    asks = [a for a in all_asks if (a.get("at") or "") > cut] if cut else all_asks
    chats = voice_ledger.chat_groups(
        [r for r in rows if r.get("kind") == "chat"
         and (r.get("at") or "") > cut])
    pinned = ""
    try:
        # The limit is of the whole Pinned section as the page prints it:
        # its heading, the text and the blank lines around it.
        pinned = voice_ask_pins.section(
            all_asks, now, current_call, state_dir=page_file().parent,
            limit_chars=cfg.pinned_tokens * 4 - len(PINNED_HEADING) - 4)
    except Exception as exc:  # noqa: BLE001 - a pin bug never blocks a page
        _log.warning("voice_ask_page: pinned section failed: %s", exc)
    call = None
    if with_call:
        try:
            from agent.dashboard import call_summary  # noqa: PLC0415
            call = call_summary.section(now)
        except Exception as exc:  # noqa: BLE001 - a voice log fault never blocks a page
            _log.warning("voice_ask_page: call summary section failed: %s", exc)
    running = render_running_context(rows, running_budget, now,
                                     recent_asks=cfg.recent_asks,
                                     recent_chats=cfg.recent_chats,
                                     bridge_budget=cfg.bridge_tokens)
    lines = [w for w in voice_ledger.waiting_lines(rows, now)
             if (w.get("at") or "") > cut] if waiting else []
    # The shrink order: results in Recent asks first (to the cap, then to
    # 1,500 characters), then older chat answers are cut in the middle, then
    # the chat window narrows. The newest 3 chat exchanges are never cut.
    ladder = [(cfg.result_cap, False, cfg.recent_chats),
              (cfg.shrunk_result_cap, False, cfg.recent_chats),
              (cfg.shrunk_result_cap, True, cfg.recent_chats),
              (cfg.shrunk_result_cap, True, NARROW_CHATS)]
    for step, (cap, cut, window) in enumerate(ladder[start_step:], start_step):
        sections = _render_sections(asks, cap, pinned, chats, now, cut,
                                    window, running, cfg.recent_asks, call,
                                    cfg, lines)
        if _tokens(_join(sections)) <= cfg.page_tokens:
            break
    if step:
        _log.warning("voice_ask_page: page is over %d tokens at the cap; "
                     "shrink step %d (results %d characters, chat answers %s, "
                     "chat window %d), now about %d tokens", cfg.page_tokens,
                     step, cap, "cut" if cut else "whole", window,
                     _tokens(_join(sections)))
    limits = {"Recent asks": cfg.recent_asks_tokens,
              "reflect chat": cfg.chat_tokens,
              "bridge lines": cfg.bridge_tokens}
    for name, section in sections:
        if name in limits and _tokens(section) > limits[name]:
            _log.warning("voice_ask_page: %s is about %d tokens, over its "
                         "limit of %d: what is never shortened is longer",
                         name, _tokens(section), limits[name])
    return sections


def _join(sections: list[tuple[str, str]]) -> str:
    return "".join(text for _name, text in sections) + END_OF_PAGE + "\n"


def build_page(rows: Optional[list[dict]] = None,
               current_call: Optional[str] = None,
               now: Optional[float] = None,
               start_step: int = 0,
               running_budget: Optional[int] = None,
               settings: Optional[Settings] = None,
               with_call: bool = True, waiting: bool = True) -> str:
    """The page text: the join of ``build_sections`` followed by the line
    ``(end of page)``."""
    return _join(build_sections(rows, current_call, now, start_step,
                                running_budget, settings, with_call, waiting))


def _chat_whole_on_page(text: str, c: dict) -> bool:
    """Whether the page holds this exchange's typed lines and its answer
    whole, or cut in the middle with the first CHAT_CUT_HEAD and the last
    CHAT_CUT_TAIL characters (the end, where the question block is, kept)."""
    for line in c.get("lines") or [c.get("text") or ""]:
        if line and line not in text:
            return False
    reply = c.get("reply") or ""
    if not reply or reply in text:
        return True
    return (len(reply) > CHAT_CUT_HEAD + CHAT_CUT_TAIL
            and _cut_middle(reply) in text)


def pinned_question_numbers(text: str) -> set[int]:
    """The numbers of the open registry questions the Pinned section of a
    page lists, in any of its three forms (whole, index line, Also open).
    Empty when the page has no Pinned section."""
    body = text or ""
    if PINNED_HEADING not in body:
        return set()
    pinned = body.split(PINNED_HEADING, 1)[1]
    return {n for n, _form in voice_ask_pins.question_forms(pinned)}


# A cut result ends its line with " [truncated]"; a cut chat answer has the
# marker alone on a line. The preamble names both markers inside a sentence.
_CUT_MARK = re.compile(r"\S \[truncated\]$|^\[middle cut, \d+ characters\]$", re.M)


def page_invariants(text: str, rows: Optional[list[dict]] = None,
                    state_dir: Optional[Path] = None,
                    settings: Optional[Settings] = None) -> list[dict]:
    """The checks a restart runs on the page before it starts a session
    from it (design running-context-page-final, "What the restart reads",
    item 4). Returns the failing items, each ``{"check": "a"|"b"|"c"|"d",
    "item": text}``; an empty list means the page passes.

    a. the number of every open registry question is in Pinned, in one of
       its three forms: whole (a block), an index line, or a number in the
       Also open line (R15);
    b. each of the newest NEWEST_CHATS reflect chat exchanges has its text
       whole, and every other exchange of the window is on the page whole
       or as its one line (R16);
    c. the page is under the budget and no result was cut;
    d. Pinned is whole and the page ends with the line ``(end of page)``:
       a consumer that clips the end of the page clips Pinned first.
    """
    cfg = settings or settings_for("C")
    failing: list[dict] = []
    body = text or ""
    if not body.rstrip("\n").endswith("\n" + END_OF_PAGE):
        failing.append({"check": "d", "item":
                        f"the page does not end with the line {END_OF_PAGE}"})
    elif PINNED_HEADING not in body:
        failing.append({"check": "d", "item": "the Pinned section is missing"})
    elif "\n## " in body.split(PINNED_HEADING, 1)[1]:
        failing.append({"check": "d", "item": "another section follows Pinned"})
    try:
        listed = pinned_question_numbers(body)
        for v in sorted(voice_ask_pins._open_registry_questions(),
                        key=lambda v: int(v["n"])):
            if int(v["n"]) not in listed:
                failing.append({"check": "a", "item":
                                f"open registry question {int(v['n'])} is not in Pinned"})
    except Exception as exc:  # noqa: BLE001 - a registry fault is not a page fault
        _log.warning("voice_ask_page: question check skipped: %s", exc)
    rows = voice_ledger.read_rows() if rows is None else rows
    cut = voice_ledger.cleared_at(rows)
    chats = voice_ledger.chat_groups(
        [r for r in rows if r.get("kind") == "chat" and (r.get("at") or "") > cut])
    shown = chat_exchanges_shown(chats, cfg.recent_chats)
    for c, newest in shown:
        if not (_chat_whole_on_page(text, c)
                or (not newest and _window_line("chat", c) in text)):
            lines = c.get("lines") or [c.get("text") or ""]
            failing.append({"check": "b", "item":
                            f"reflect chat exchange {c.get('at') or '?'} lost text: "
                            f"typed {_one_line(lines[0], 40)!r}, answer starts "
                            f"{_one_line(c.get('reply') or '', 40)!r}"})
    if _tokens(text) > cfg.page_tokens:
        failing.append({"check": "c", "item":
                        f"page is about {_tokens(text)} tokens, over {cfg.page_tokens}"})
    elif _CUT_MARK.search(text):
        failing.append({"check": "c", "item": "a result or an answer on the page was cut"})
    return failing


def write_page(rows: Optional[list[dict]] = None) -> str:
    """Build the page and write it by atomic rename, so a reader gets a
    whole file. Returns the text."""
    seq = next(_build_seq)
    text = build_page(rows)
    path = page_file()
    with _lock:
        if seq < _written_seq.get(str(path), 0):
            return text  # a build that started later is on disk already
        _written_seq[str(path)] = seq
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    return text


def rebuild() -> bool:
    """Copy waiting track updates into the ledger, then rewrite the page.
    Never raises (a page bug must not break an ask). A rebuild never
    touches a fork that is running: a fork read its snapshot at start.

    It also wakes the summary writer's runner (unit R7), which works in
    its own daemon thread: the rebuild does not wait for it, and neither
    the rebuild nor ``snapshot`` ever calls a model."""
    try:
        voice_ledger.sync_updates()
        write_page()
        ok = True
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ask_page: page not rebuilt: %s", exc)
        ok = False
    try:
        from agent.dashboard import summary_runner  # noqa: PLC0415
        summary_runner.kick()
    except Exception as exc:  # noqa: BLE001 - the writer never breaks a rebuild
        _log.warning("voice_ask_page: summary runner not started: %s", exc)
    return ok


def rebuild_soon() -> Future:
    """``rebuild`` on one background thread, for a caller that must answer
    first (a line typed to reflect). A build takes most of a second and
    would otherwise hold the dashboard's event loop. Calls made while one
    is waiting to start share it: it reads the ledger after they wrote."""
    global _queued, _pool
    with _queue_lock:
        if _queued is None:
            if _pool is None:
                _pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ask-page")
            _queued = _pool.submit(_run_queued)
        return _queued


def _run_queued() -> bool:
    global _queued
    with _queue_lock:
        _queued = None
    return rebuild()


def wait_rebuilds(timeout: float = 30.0) -> None:
    """Return once every rebuild asked for with ``rebuild_soon`` has run."""
    if _pool is not None:
        _pool.submit(lambda: None).result(timeout)


def snapshot(current_call: Optional[str] = None, start_step: int = 0,
             settings: Optional[Settings] = None, waiting: bool = True) -> str:
    """The page as it is now: what a fork reads at start. Rebuilt from
    the ledger so it is current even if a rebuild was missed; falls back
    to the file when the ledger cannot be read. ``settings`` is only the
    reflect chat's (a treatment's); a fork passes none and gets the
    control page, whatever weblab treatment is set. ``waiting`` False leaves
    out the typed lines reflect has not answered (reflect's own page)."""
    try:
        voice_ledger.sync_updates()
        return build_page(current_call=current_call, start_step=start_step,
                          settings=settings, waiting=waiting)
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ask_page: snapshot rebuilt from file: %s", exc)
        try:
            return page_file().read_text(encoding="utf-8")
        except OSError:
            return ""

