# @scry.entry
# id: code.reflect-chat~16dda746
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "topic:overseer", "overseer", "topic:control-session", "control-session", "scope:dashboard", "dashboard"]
# summary: >
#   The server side of @reflect in the Overseer chat. A typed line addressed to Reflect skips the
#   Overseer's model and goes to one dedicated Claude control session, through
#   ControlSessionManager.send_message, the same machinery as /relay. A fresh session's first message
#   is the shared ask page (voice_ask_page) then the typed line, the way a voice ask fork starts.
#   Each finished exchange is a "chat" line in the ask ledger, which the page shows under Reflect
#   chat; fold() leaves it out, so it is never an ask and sends no ask notification. When the session's
#   context passes about 200,000 tokens (the last model call's input, from the session's usage event)
#   the next line starts a fresh session from the page, with the note "Started fresh from the page",
#   and the restart is logged to reflect-chat-restarts.jsonl. A line that is exactly /clear writes a
#   "clear" ledger line (the page starts after it; Pinned stays), starts a fresh session and answers
#   with what was cleared. Before a line runs, an ask note (reflect_ask_events.py: running asks' latest
#   progress, track updates and finishes since the last line) is put in front of it; no turn runs per event.
#   Turns run one at a time; a line typed while one runs waits in a queue.
#   POST /voice/reflect/convert (Convert to ask, reflect_convert.py) stops the running turn and
#   continues it in an ask that forks this session; the turn's row says "Moved to ask".
#   GET /voice/reflect/chat returns the newest turns for the page to draw and redraw; POST
#   /voice/reflect/send queues a turn. Each turn's seconds to first words and to result are logged to
#   agent/runtime/state/reflect-chat-turns.jsonl. Also: @reflect, reflect chat, To chip, Overseer
#   chat to Reflect, dedicated control session, reflect-chat-session.json, first words latency,
#   reflect-chat-turns.jsonl, /voice/reflect/send, /voice/reflect/chat, /clear, 200k restart, Started
#   fresh from the page, chat ledger kind, reflect-chat-restarts.jsonl, queue waiting turn.
# rationale: >
#   The originator wants to talk to Reflect from the Overseer chat the way they would in Claude Code,
#   with no model between them. A dedicated session keeps chat turns out of the context every voice
#   ask forks from (control session decision, 2026-12-21).
# applies: >
#   changing how @reflect lines are routed, adding a Reflect chat route, debugging a Reflect reply that
#   does not stream, reading first-words timings, changing the 200k restart or /clear
# seeded_questions:
#   - "Where does an @reflect line in the Overseer chat go?"
#   - "Which control session does Reflect chat use?"
#   - "Where are Reflect chat first-words timings logged?"
#   - "reflect-chat-turns.jsonl"
#   - "What does /clear do in the Reflect chat?"
#   - "When does the Reflect chat start a fresh session?"
# @scry.entry.end
"""@reflect in the Overseer chat: typed lines to a dedicated Claude control session.

Ask note. Before a line runs, reflect_ask_events.collect() builds a note of ask
events (format: "[ASK EVENTS as of <time> ..]" .. "[END ASK EVENTS]", one entry
per ask, oldest first) from the job store, voice-ask-updates.jsonl and the ledger.
Deduplication: one entry per ask holding its latest finish or progress and its
latest track update; addendum finishes fold into the parent ask. Caps: 300
characters an item, 6 asks, 2,400 characters; overflow is one line of ids. The
note is put in front of the typed line when the turn starts running. The
watermark (ask_events_through in reflect-chat-session.json) moves after the
session accepts the message, and resets on a fresh session or /clear. Events that
arrive while a turn runs wait for the next line; they are never injected into the
running turn, and no model turn runs for an event.
"""
from __future__ import annotations

import asyncio
import collections
import json
import logging
import time
import os
import re
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Request

_log = logging.getLogger(__name__)

MAX_LINE_CHARS = 20_000
SENT_IDS = 200          # page line ids kept for Retry
# A session whose last model call read this many tokens is replaced by a fresh
# one that starts from the page (REFLECT_CHAT_RESTART_TOKENS overrides it).
RESTART_TOKENS = 200_000
# The page-size weblab (design running-context-page-final): the treatment
# sets the page and, with it, the restart threshold (P + 150,000), recorded
# in the session file when the session starts. A treatment whose session the
# model refuses for length falls back to C and is not tried again for an hour.
PAGE_SIZE_FLAG = "reflect-chat-page-size"
PAGE_SIZE_RETRY_S = 3600
PAGE_SIZE_FALLBACK_MESSAGE = "page-size treatment failed, fell back to C"
_LENGTH_ERROR = re.compile(
    r"too long|too large|context (length|window|limit)|input length|exceed"
    r"|maximum|max_tokens|token limit|tokens? >|\b413\b|request_too_large",
    re.I)
CLEAR_COMMAND = "/clear"
RESTART_NOTE = "Started fresh from the page"
_CHAT_SEPARATOR = "\n\n----- END OF THE PAGE; THE ORIGINATOR'S TYPED LINE FOLLOWS -----\n\n"
# @scry.bind background-rule-prompt~0133fdd4 lesson.control-session-long-commands-nohup-not-foreground~80609df8 the long-command rule in this prompt
_CHAT_PREFACE = (
    "[REFLECT CHAT] You are reflect, in a chat the originator types to from the Overseer "
    "chat. Below is the shared ask page: the record of their earlier voice asks and of this "
    "chat, written by code. Use it as what you already know of the conversation; it is not "
    "a task. Write the product and entity name as 'reflect', all lowercase, "
    "including at the start of a sentence. Questions: when you put a question to the "
    "originator, mint it first with `reflect question mint` (give it `--option` for each "
    "choice, `--rec` for your recommendation and `--context`; for several questions at once "
    "use `--from -` with a JSON list) and write the question under the number and the "
    "option letters the registry returns. There is one counter for every question: never "
    "count up from the numbers you see on this page. When the question you mint replaces "
    "an open one (reworded or revised), add `--supersedes <number>` to the mint, which "
    "closes the old one in the same write; do not withdraw it separately. Every open question is listed "
    "under Pinned by its number, the page says which form each has, and `reflect question "
    "show <number>` prints any of them whole; when the originator answers one with its "
    "letters, record it with `reflect question answer <tokens>`, passing the letters exactly "
    "as given and no `--n`: the registry finds the open question that holds them. If it says "
    "NOTHING RECORDED, the answer is not on file: do not go on as if it were. The registry "
    "reads a run of letters greedily, longest open key first: `lv` is the key lv while a "
    "question holds it, and l then v only when none does; `l v` and `l;v` are always two. "
    "Then act on it. Comments, objections and new requirements in a design discussion are "
    "not a go to build: record no build option and send no build until their words say so. Long "
    "commands: a command that may run longer than 30 seconds (a video or audio conversion, "
    "a large build, a long test run, a big download, a benchmark) is never run in the "
    "foreground, because your turn would hold this chat and every line typed meanwhile would "
    "wait behind it. Start it in one quick Bash call as `nohup setsid sh -c '<command>; echo "
    "finished > <log file>.done' > <log file> 2>&1 &`, with the log file next to the output or "
    "under /tmp, then reply at once: say what you started, the exact path of its output, the "
    "path of its log file, and how the originator can tell it has finished (the .done file "
    "exists). Do not use the Bash tool's run_in_background for this: that task ends when your "
    "session disconnects, and nothing tells the originator when it finishes while you are "
    "idle. When a later line asks about the job, read the log file and the .done file. Their "
    "typed line follows the page.\n\n")
# The page draws this many of the newest turns.
SHOW_TURNS = 40
MAX_STEPS = 200
SESSION_TITLE = "reflect chat"
DEFAULT_NAME = "reflect"


def _ask_events():
    from agent.dashboard import reflect_ask_events  # noqa: PLC0415
    return reflect_ask_events


def _speech():
    from agent.dashboard import reflect_speech  # noqa: PLC0415
    return reflect_speech


def start_chat_ask(sid: str, line: str, message: str) -> str:
    """Start the ask that continues a chat turn (Convert to ask)."""
    from agent.dashboard import voice_page  # noqa: PLC0415
    return voice_page.create_chat_ask(sid, line, message)


def live_ask_sources() -> tuple:
    """The running dashboard's job store (its live copy) and the track-update log."""
    from agent.dashboard import voice_page  # noqa: PLC0415
    from agent.lib import ask_updates  # noqa: PLC0415
    return voice_page.jobs_snapshot(), ask_updates.updates_by_ask()


def answered_since_last_turn(sid: str) -> str:
    """The chat's "Answered since your last turn" block: answers recorded
    since session ``sid`` last composed a turn, its own left out."""
    from agent.lib import question_session  # noqa: PLC0415
    return question_session.answered_since(
        f"chat-{sid}", own_session=sid,
        root=os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None)


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# A reply's last text, after the last tool call, is its answer when it is at least this long; the
# text before it is progress ("Checking...", "Found..."). A shorter last text ("Done.") is no answer
# on its own, so the whole reply is the answer and nothing is split.
MIN_ANSWER_CHARS = 40


def _add_text(t: dict, text: str) -> None:
    t["reply"] = (t["reply"] + "\n\n" if t["reply"] else "") + text


def _add_step(t: dict, name: str, summary: str) -> None:
    """A tool call: the reply so far is progress, whatever follows may be the answer."""
    t["_cut"] = len(t["reply"])
    if len(t["steps"]) < MAX_STEPS:
        t["steps"].append({"name": name, "summary": summary})


def _add_directives(t: dict, ev: dict) -> None:
    """The directives a tool call of the turn sent to tracks (the tool event's
    ``directives``, control_loop._tool_event), kept for the turn's ledger row."""
    for d in ev.get("directives") or []:
        if isinstance(d, dict) and d.get("track"):
            t.setdefault("_directives", []).append(
                {"track": str(d["track"]), "subject": str(d.get("subject") or ""), "message_id": ""})


def split_progress(reply: str, cut: int) -> tuple[str, str]:
    """(progress, answer) of a reply whose last tool call came after ``cut`` characters."""
    if not reply or not cut or cut >= len(reply):
        return "", reply
    answer = reply[cut:].lstrip("\n")
    if len(answer) < MIN_ANSWER_CHARS:
        return "", reply
    return reply[:cut].rstrip(), answer


def _apply_joins(ev: dict, main: dict, by_tag: dict) -> None:
    """Settle the lines that joined a turn, from its ``joins`` event.

    A line the turn answered in the same result ("joined") shows the reply of
    the segment that answered it; a line answered by a result of its own
    ("queued": the model finished the first answer, then took the line)
    already has its reply from tagged events and only gets its label.
    """
    owners = {l.get("seg"): l.get("tag") for l in ev.get("lines", []) if l.get("join") == "queued"}
    for l in ev.get("lines", []):
        t = by_tag.get(str(l.get("tag") or ""))
        if t is None:
            continue
        t["join"] = l.get("join") or "joined"
        if t["join"] != "joined":
            t.pop("group", None)  # it got an answer of its own
        if t["join"] == "joined":
            src = main if not l.get("seg") else by_tag.get(str(owners.get(l.get("seg")) or ""), main)
            t["reply"] = src["reply"]
            t["steps"] = list(src["steps"])
            t["group"] = src["id"]  # the turn whose answer this line shares
        if t["status"] in ("waiting", "running"):
            t["status"] = "error" if main["error"] else "done"
            t["error"] = t["error"] or main["error"]


class ReflectChat:
    """One dedicated control session and the queue of turns sent to it.

    ``mgr`` is a ControlSessionManager (``create_session``, ``get_session``,
    ``send_message``, ``events_path``). ``state_dir`` holds the session file
    and the timing log.
    """

    def __init__(self, mgr: Any, state_dir: Path, name: str = DEFAULT_NAME,
                 idle_timeout: Optional[int] = None,
                 restart_tokens: Optional[int] = None,
                 events_source: Optional[Callable[[], tuple]] = None,
                 answers_source: Optional[Callable[[str], str]] = None,
                 ask_source: Optional[Callable[[str, str, str], str]] = None,
                 treatment_source: Optional[Callable[[], str]] = None) -> None:
        self.mgr = mgr
        # () -> (jobs, track updates by ask); None leaves the ask note out.
        self.events_source = events_source
        # sid -> the "Answered since your last turn" block, or "". None
        # (a chat built by a test) adds nothing and reads no registry.
        self.answers_source = answers_source
        # (sid, line, message) -> ask id, for Convert to ask; None refuses it.
        self.ask_source = ask_source
        self.state_dir = Path(state_dir)
        self.name = name
        self.idle_timeout = idle_timeout
        # () -> the box's page-size treatment; None reads the weblab flag.
        self.treatment_source = treatment_source
        # A threshold given here or in REFLECT_CHAT_RESTART_TOKENS beats the
        # treatment's (P + 150,000); with neither, the session's own is used.
        self._restart_override: Optional[int] = restart_tokens
        if restart_tokens is None:
            try:
                env = os.environ.get("REFLECT_CHAT_RESTART_TOKENS")
                self._restart_override = int(env) if env else None
            except ValueError:
                self._restart_override = None
        self.restart_tokens = (self._restart_override
                               if self._restart_override is not None else RESTART_TOKENS)
        self._tokens: dict[str, int] = {}
        self._turns: list[dict] = []
        self._loaded_for: Optional[str] = None
        self._queue: collections.deque = collections.deque()
        self._worker: Optional[asyncio.Task] = None
        # The turn running now, and the lines that joined it (turn id -> turn).
        self._current: Optional[dict] = None
        self._joined: dict[str, dict] = {}
        self._by_client: dict[str, dict] = {}   # the page's id for a line -> its turn
        # A restart check that failed asks for the next page with its asks shrunk.
        self._shrink_next_page = False
        self._lost_dropped = False

    # ------------------------------------------------------------ session

    @property
    def _session_file(self) -> Path:
        # "reflect" keeps the file the first build wrote; any other name has its own.
        if self.name == DEFAULT_NAME:
            return self.state_dir / "reflect-chat-session.json"
        return self.state_dir / f"{self.name}-session.json"

    @property
    def _timing_file(self) -> Path:
        return self.state_dir / "reflect-chat-turns.jsonl"

    @property
    def _sends_file(self) -> Path:
        return self.state_dir / "reflect-chat-sends.jsonl"

    @property
    def _uses_page(self) -> bool:
        """Only the Reflect chat shares the ask page; a named chat keeps its own history."""
        return self.name == DEFAULT_NAME

    @property
    def _restart_file(self) -> Path:
        return self.state_dir / "reflect-chat-restarts.jsonl"

    @property
    def _fallback_file(self) -> Path:
        return self.state_dir / "reflect-chat-page-size-fallback.json"

    def _threshold(self, stored: Optional[dict] = None) -> int:
        """The restart threshold of the live session: the override if there
        is one, else the one recorded when the session started (P + 150,000
        of its treatment), else the control's 200,000."""
        if self._restart_override is not None:
            return self._restart_override
        stored = self._stored() if stored is None else stored
        try:
            return int(stored.get("restart_tokens") or RESTART_TOKENS)
        except (TypeError, ValueError):
            return RESTART_TOKENS

    def _treatment_now(self) -> str:
        """The box's page-size treatment now (C when unset, unknown or unreadable)."""
        if not self._uses_page:
            return "C"
        try:
            if self.treatment_source is not None:
                name = self.treatment_source()
            else:
                from agent.dashboard import weblab  # noqa: PLC0415
                from agent.lib.root import resolve_project_root  # noqa: PLC0415
                name = weblab.box_default(resolve_project_root(), PAGE_SIZE_FLAG)
        except Exception as exc:  # noqa: BLE001 - a flag fault means control
            _log.warning("[reflect-chat] page-size treatment unreadable: %s", exc)
            return "C"
        return name if name in ("C", "T1", "T2", "T3") else "C"

    def _pick_treatment(self) -> str:
        """The treatment a new session starts with: the box's, unless it
        failed within the last hour (then C)."""
        name = self._treatment_now()
        if name == "C":
            return name
        try:
            failed = float(json.loads(self._fallback_file.read_text(encoding="utf-8")).get("at") or 0)
        except (OSError, ValueError, AttributeError):
            failed = 0.0
        if failed and time.time() - failed < PAGE_SIZE_RETRY_S:
            return "C"
        return name

    def _log_restart(self, reason: str, old: Optional[str], new: str, tokens: int,
                     old_stored: Optional[dict] = None) -> None:
        row = {"at": _now_iso(), "name": self.name, "reason": reason, "old_session": old or "",
               "new_session": new, "context_tokens": tokens, "threshold": self._threshold(old_stored)}
        if old:
            try:
                row["old_log"] = str(self.mgr.events_path(old))
            except Exception:  # noqa: BLE001 - the log path is a pointer, not a requirement
                pass
        _log.info("[reflect-chat] restart %s", json.dumps(row))
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with open(self._restart_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
        except OSError as exc:
            _log.warning("[reflect-chat] restart not logged: %s", exc)

    def _append_restart_row(self, row: dict) -> None:
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with open(self._restart_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
        except OSError as exc:
            _log.warning("[reflect-chat] restart row not logged: %s", exc)

    def _restart_check(self, old: str, tokens: int, treatment: str = "C") -> None:
        """Rebuild the page and run page_invariants on it before the restart
        starts a session from it. Writes one ``restart-check`` line to
        reflect-chat-restarts.jsonl. The restart is never refused: a page
        that fails is logged loudly and rebuilt with the asks shrunk (the
        next first message reads that page). Never raises."""
        from agent.dashboard import voice_ask_page  # noqa: PLC0415
        row = {"at": _now_iso(), "kind": "restart-check", "name": self.name,
               "old_session": old, "context_tokens": tokens, "ok": True,
               "failed": [], "treatment": treatment}
        try:
            cfg = voice_ask_page.settings_for(treatment)
            voice_ask_page.rebuild()
            text = voice_ask_page.build_page(settings=cfg)
            failed = voice_ask_page.page_invariants(text, settings=cfg)
            row["ok"] = not failed
            row["failed"] = failed
            row["page_tokens"] = len(text) // 4
            if any(f.get("check") in ("a", "b", "d") for f in failed):
                row["reason"] = "restart-check failed"
                row["rebuilt"] = "asks shrunk"
                self._shrink_next_page = True
                _log.warning("[reflect-chat] restart-check failed: %s",
                             json.dumps(failed))
        except Exception as exc:  # noqa: BLE001 - the check never stops a restart
            row.update(ok=False, reason="restart-check errored", error=str(exc))
            _log.warning("[reflect-chat] restart-check errored: %s", exc)
        self._append_restart_row(row)

    def _stored(self) -> dict:
        try:
            data = json.loads(self._session_file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def session_id(self, create: bool = True) -> Optional[str]:
        """The dedicated session's id; made on first use (or once the old one is gone).

        A session an earlier build made did not start from the page, so it is
        replaced once (a fresh session reads the page first)."""
        stored = self._stored()
        sid = stored.get("session_id")
        if sid and self.mgr.get_session(sid) is not None:
            if stored.get("from_page") or not self._uses_page:
                self._apply_idle_timeout(sid)
                return sid
            if not create:
                return sid
            old, tokens = sid, self.context_tokens(sid)
            new = self._fresh_session(keep_view=True)
            self._log_restart("session did not start from the page", old, new, tokens, stored)
            return new
        if not create:
            return None
        return self._fresh_session()

    def context_tokens(self, sid: Optional[str] = None) -> int:
        """Tokens the session's last model call read, from its newest usage event
        (0 when it has none yet)."""
        sid = sid or self._stored().get("session_id") or ""
        if not sid:
            return 0
        if sid in self._tokens:
            return self._tokens[sid]
        n = 0
        try:
            for line in reversed(Path(self.mgr.events_path(sid)).read_text(encoding="utf-8").splitlines()):
                if '"usage"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("t") == "usage":
                    n = int(ev.get("context_tokens") or 0)
                    break
        except OSError:
            n = 0
        self._tokens[sid] = n
        return n

    def _build_note(self, sid: str) -> dict:
        """The ask note for the line about to run. Never raises: no note beats a failed turn."""
        empty = {"note": "", "through": "", "seen": []}
        if self.events_source is None or not self._uses_page:
            return empty
        try:
            from agent.dashboard import reflect_ask_events  # noqa: PLC0415
            jobs, updates = self.events_source()
            stored = self._stored()
            since = stored.get("ask_events_through") if stored.get("session_id") == sid else None
            return reflect_ask_events.collect(jobs, updates, since or None, stored.get("ask_events_seen"))
        except Exception as exc:  # noqa: BLE001
            _log.warning("[reflect-chat] ask note not built: %s", exc)
            return empty

    def _answered_note(self, sid: str) -> str:
        """What the originator answered since this session's last turn
        (question 848, step 5). Never raises: no note beats a failed turn."""
        if self.answers_source is None:
            return ""
        try:
            return self.answers_source(sid) or ""
        except Exception as exc:  # noqa: BLE001
            _log.warning("[reflect-chat] answered note not built: %s", exc)
            return ""

    def _save_watermark(self, through: str, seen: list) -> None:
        """Keep the time the note was built, once the session took the message."""
        if not through:
            return
        data = self._stored()
        data["ask_events_through"] = through
        data["ask_events_seen"] = seen
        try:
            tmp = self._session_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(data), encoding="utf-8")
            tmp.replace(self._session_file)
        except OSError as exc:
            _log.warning("[reflect-chat] watermark not saved: %s", exc)

    def _has_history(self, sid: str) -> bool:
        """Whether the session has taken a line yet (its log holds a user event)."""
        try:
            for line in Path(self.mgr.events_path(sid)).read_text(encoding="utf-8").splitlines():
                try:
                    if json.loads(line).get("t") == "user":
                        return True
                except ValueError:
                    continue
        except OSError:
            return False
        return False

    def _apply_idle_timeout(self, sid: str) -> None:
        """This chat's own idle timeout, when it has one (else the manager's applies)."""
        if self.idle_timeout is not None and hasattr(self.mgr, "set_idle_timeout"):
            self.mgr.set_idle_timeout(sid, self.idle_timeout)

    def _fresh_session(self, keep_view: bool = False,
                       treatment: Optional[str] = None) -> str:
        """A new session. It records the page-size treatment it starts with
        and that treatment's restart threshold (P + 150,000), and keeps
        that threshold for its whole life: switching the treatment later
        does not restart it; the next restart picks the new size."""
        from agent.dashboard import voice_ask_page  # noqa: PLC0415
        treatment = treatment or self._pick_treatment()
        cfg = voice_ask_page.settings_for(treatment)
        title = SESSION_TITLE if self.name == DEFAULT_NAME else f"{self.name} chat"
        sid = self.mgr.create_session(title)["session_id"]
        self._apply_idle_timeout(sid)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._session_file.with_suffix(".tmp")
        tmp.write_text(json.dumps({"session_id": sid, "created_at": _now_iso(), "from_page": True,
                                   "page_size_treatment": cfg.treatment,
                                   "page_tokens": cfg.page_tokens,
                                   "restart_tokens": cfg.restart_tokens}),
                       encoding="utf-8")
        tmp.replace(self._session_file)
        self._tokens[sid] = 0
        if not keep_view:
            # Lines still waiting run in the new session, so they stay in view.
            self._turns = [t for t in self._turns if t["status"] == "waiting"]
        # (A restart keeps the chat on screen; only the model starts from the page.)
        self._loaded_for = sid
        return sid

    def _restart_if_full(self) -> Optional[str]:
        """Past the token threshold, start a fresh session from the page.
        Returns the note to show the originator, or None."""
        sid = self._stored().get("session_id")
        if not sid or self.mgr.get_session(sid) is None:
            return None
        tokens = self.context_tokens(sid)
        old_stored = self._stored()
        if not self._uses_page or tokens < self._threshold(old_stored):
            return None
        treatment = self._pick_treatment()
        self._restart_check(sid, tokens, treatment)
        new = self._fresh_session(keep_view=True, treatment=treatment)
        self._log_restart("context passed the threshold", sid, new, tokens, old_stored)
        return RESTART_NOTE

    def clear(self) -> dict:
        """The /clear command: the page starts after now (Recent asks, Earlier and
        Reflect chat go; Pinned stays), and the session is a fresh one. The ledger
        keeps every line. Returns the turn that confirms it."""
        from agent.dashboard import voice_ask_page, voice_ask_pins, voice_ledger  # noqa: PLC0415
        rows = voice_ledger.read_rows()
        prev = voice_ledger.cleared_at(rows)
        asks = [a for a in voice_ledger.fold(rows) if (a.get("at") or "") > prev]
        chats = [r for r in rows if r.get("kind") == "chat" and (r.get("at") or "") > prev]
        all_asks = voice_ledger.fold(rows)
        backs = voice_ask_pins.pending_read_backs(all_asks)
        drafts = voice_ask_pins.pending_drafts(all_asks, backs=backs)
        qs = voice_ask_pins.open_questions(all_asks)
        old_stored = self._stored()
        old = old_stored.get("session_id")
        tokens = self.context_tokens(old) if old else 0
        at = voice_ledger.append_clear()
        voice_ask_page.rebuild()
        new = self._fresh_session()
        self._turns = [t for t in self._turns if t["status"] == "waiting"]
        self._log_restart("/clear", old, new, tokens, old_stored)

        def n(k: int, one: str, many: str) -> str:
            return f"{k} {one if k == 1 else many}"
        pinned = []
        if backs:
            pinned.append(n(len(backs), "unconfirmed read-back", "unconfirmed read-backs"))
        if drafts:
            pinned.append(n(len(drafts), "draft not recorded as sent",
                            "drafts not recorded as sent"))
        if qs:
            pinned.append(n(len(qs), "open question", "open questions"))
        reply = ("Cleared: this reflect session, "
                 f"{n(len(asks), 'recent ask', 'recent asks')} and "
                 f"{n(len(chats), 'reflect chat line', 'reflect chat lines')} are off the page. "
                 + (("Pinned stays: " + " and ".join(pinned) + ".") if pinned else "Nothing was pinned.")
                 + " The ask record is kept; the page starts after this point.")
        turn = {"id": uuid.uuid4().hex[:8], "text": CLEAR_COMMAND, "status": "done", "at": at or _now_iso(),
                "reply": reply, "steps": [], "error": "", "note": "", "cleared": True}
        self._turns.append(turn)
        return self._view(turn)

    # -------------------------------------------------------------- turns

    def _load_turns(self, sid: str) -> None:
        """Rebuild the turn list from the session's log (after a restart or a new session)."""
        self._drop_lost_lines()
        if self._loaded_for == sid:
            return
        self._loaded_for = sid
        keep = [t for t in self._turns if t["status"] in ("waiting", "running")]
        turns: list[dict] = []
        cur: Optional[dict] = None
        by_tag: dict[str, dict] = {}  # lines that joined a running turn
        try:
            lines = Path(self.mgr.events_path(sid)).read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("t")
            if kind == "user" and ev.get("join") and cur is not None:
                said = _speech().strip_instruction(ev.get("text", ""))
                joined = {"id": f"log-{len(turns)}", "text": said, "status": "running",
                          "at": ev.get("ts", ""), "reply": "", "steps": [], "error": "", "note": "",
                          "join": "joined", "group": cur["id"]}  # until "joins" says otherwise
                turns.append(joined)
                by_tag[str(ev.get("tag") or "")] = joined
                continue
            if kind == "user":
                said = ev.get("text", "")
                if _CHAT_SEPARATOR in said:  # the first line of a session carries the page
                    said = said.partition(_CHAT_SEPARATOR)[2]
                said = _ask_events().strip_note(said)  # and may carry an ask note
                said, via = _speech().strip_instruction(said), ""
                if said != ev.get("text", "") and ev.get("text", "").endswith(_speech().SPOKEN_INSTRUCTION):
                    via = "voice"
                cur = {"id": f"log-{len(turns)}", "text": said, "status": "running",
                       "at": ev.get("ts", ""), "reply": "", "steps": [], "error": "", "note": ""}
                if via:
                    cur["via"] = via
                turns.append(cur)
            elif cur is None:
                continue
            elif kind == "joins":
                _apply_joins(ev, cur, by_tag)
            elif kind == "assistant":
                tgt = by_tag.get(str(ev.get("tag") or ""), cur)
                _add_text(tgt, ev.get("text", ""))
            elif kind == "tool":
                tgt = by_tag.get(str(ev.get("tag") or ""), cur)
                _add_step(tgt, ev.get("name", ""), ev.get("summary", ""))
            elif kind == "error":
                cur["error"] = ev.get("text", "") or "error"
            elif kind == "moved":
                cur["moved_ask"] = str(ev.get("ask_id") or "")
            elif kind == "done":
                cur["status"] = "error" if cur["error"] else "done"
                for j in by_tag.values():
                    if j["status"] == "running":
                        j["status"] = cur["status"]
                        j["error"] = j["error"] or cur["error"]
                by_tag = {}
        for t in turns:
            if t["status"] == "running":  # the log ends with no done: the process stopped under it
                t["status"] = "error"
                t["error"] = t["error"] or "The dashboard restarted during this turn."
        self._turns = turns + keep

    def sent(self, client_id: str) -> Optional[dict]:
        """The view of the line a page already sent with this id, so a Retry
        after a lost reply does not queue the line a second time."""
        turn = self._by_client.get(client_id) if client_id else None
        return self._view(turn) if turn else None

    def remember(self, client_id: str, turn_id: str) -> None:
        turn = next((t for t in reversed(self._turns) if t["id"] == turn_id), None)
        if not client_id or turn is None:
            return
        self._by_client[client_id] = turn
        while len(self._by_client) > SENT_IDS:
            del self._by_client[next(iter(self._by_client))]

    def log_send(self, row: dict) -> None:
        """How long the server held one send, by step (reflect-chat-sends.jsonl)."""
        _log.info("[reflect-chat] send %s", json.dumps(row))
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with open(self._sends_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
        except OSError as exc:
            _log.warning("[reflect-chat] send time not written: %s", exc)

    def enqueue(self, text: str, via: Optional[str] = None) -> dict:
        """Queue one line for Reflect. Returns the turn (status waiting, or running when idle).
        ``via`` is "voice" for a line the originator spoke on a call: Reflect is then asked to end
        its reply with a SPOKEN: line, which the view cuts off and the page reads aloud."""
        if self._uses_page and text.strip().lower() == CLEAR_COMMAND:
            self._load_turns(self.session_id())
            return self.clear()
        sid = self.session_id()
        self._load_turns(sid)
        note = self._restart_if_full() or ""
        turn = {"id": uuid.uuid4().hex[:8], "text": text, "status": "waiting", "at": _now_iso(),
                "reply": "", "steps": [], "error": "", "note": note, "_sent": time.monotonic()}
        if via == "voice":
            turn["via"] = "voice"
        self._turns.append(turn)
        self._queue.append(turn)
        self._record_typed_line(turn)
        loop = asyncio.get_running_loop()
        if self._current is not None and hasattr(self.mgr, "inject_line"):
            # Reflect is answering: offer the line to that turn. It stays
            # queued (and shows "queued") unless the turn takes it.
            turn["join"] = "queued"
            loop.create_task(self._try_join(turn))
        if self._worker is None or self._worker.done():
            self._worker = loop.create_task(self._run_queue())
        return self._view(turn)

    async def _try_join(self, turn: dict) -> None:
        """Send a queued line into the turn that is running. When the turn takes
        it, the line leaves the queue and its reply comes from that turn; when
        it cannot, the line waits in the queue as before."""
        if self._current is None or turn["status"] != "waiting":
            return
        sent = (_speech().with_instruction(turn["text"]) if turn.get("via") == "voice"
                else turn["text"])
        self._joined[turn["id"]] = turn  # before the await: its events may follow at once
        took = None
        try:
            took = await self.mgr.inject_line(self.session_id(), sent, tag=turn["id"])
        except Exception as exc:  # noqa: BLE001 - the queue takes it
            _log.warning("[reflect-chat] line %s did not join: %s", turn["id"], exc)
        if took != "joined":
            self._joined.pop(turn["id"], None)
            return
        try:
            self._queue.remove(turn)
        except ValueError:
            pass
        turn["status"] = "running"
        turn["join"] = "joined"
        if self._current is not None:
            turn["group"] = self._current["id"]  # the answer it can jump to, until "joins" settles it

    async def _run_queue(self) -> None:
        while self._queue:
            turn = self._queue.popleft()
            if turn.get("join") == "joined":  # the running turn took it
                continue
            try:
                await self._run_turn(turn)
            except Exception as exc:  # noqa: BLE001 - one bad turn must not stop the queue
                _log.error("[reflect-chat] turn %s failed: %s", turn["id"], exc)
                turn["status"] = "error"
                turn["error"] = turn["error"] or str(exc)
                self._drop_typed_line(turn["id"])

    def _compose(self, sid: str, turn: dict) -> tuple[dict, str, bool]:
        """The ask note and the message to send for this turn in session
        ``sid``, and whether the message starts with the page."""
        built = self._build_note(sid)
        sent = built["note"] + self._answered_note(sid) + (
            _speech().with_instruction(turn["text"]) if turn.get("via") == "voice" else turn["text"])
        page_first = self._uses_page and not self._has_history(sid)
        if page_first:
            # A fresh session reads the page first, like a voice ask fork.
            sent = self._page_start() + sent
        return built, sent, page_first

    def _page_refused(self, sid: str, turn: dict, page_first: bool) -> bool:
        """Whether the model refused a treatment's first message for length:
        the first message of a session on a treatment above C, which failed
        with a length error before any answer or step."""
        if not page_first or turn["reply"] or turn["steps"] or not turn["error"]:
            return False
        stored = self._stored()
        if stored.get("session_id") != sid or stored.get("page_size_treatment", "C") == "C":
            return False
        return bool(_LENGTH_ERROR.search(turn["error"]))

    def _fall_back_to_control(self, sid: str, turn: dict) -> str:
        """The treatment's session start failed: log it, keep the treatment
        from being tried again for an hour, and start a new session on the
        control page. The originator is never left with a dead chat."""
        stored = self._stored()
        row = {"at": _now_iso(), "kind": "page-size-fallback", "name": self.name,
               "treatment": stored.get("page_size_treatment", ""),
               "message": PAGE_SIZE_FALLBACK_MESSAGE, "error": turn["error"],
               "old_session": sid}
        _log.warning("[reflect-chat] %s", json.dumps(row))
        self._append_restart_row(row)
        try:
            self._fallback_file.write_text(json.dumps({"at": time.time()}), encoding="utf-8")
        except OSError as exc:
            _log.warning("[reflect-chat] fallback time not saved: %s", exc)
        new = self._fresh_session(keep_view=True, treatment="C")
        turn["error"] = ""
        return new

    async def _run_turn(self, turn: dict) -> None:
        sid = self.session_id()
        started = time.monotonic()
        turn["status"] = "running"
        if self.ask_source is not None:
            # The page offers Convert to ask only where the server says so: a new
            # bundle can be live before the dashboard has the route.
            turn["can_convert"] = True
        first: Optional[float] = None
        built, sent, page_first = self._compose(sid, turn)
        self._current = turn
        try:
            for attempt in (1, 2):
                taken = False
                async for ev in self.mgr.send_message(sid, sent):
                    if not taken:  # the session took the message: the note is delivered
                        taken = True
                        self._save_watermark(built["through"], built["seen"])
                    kind = ev.get("t")
                    # A later segment of the turn answers a line that joined it.
                    tgt = self._joined.get(str(ev.get("tag") or ""), turn)
                    if kind == "usage":
                        self._tokens[sid] = int(ev.get("context_tokens") or 0)
                    elif kind == "assistant" and ev.get("text"):
                        if first is None and tgt is turn:
                            first = time.monotonic()
                        _add_text(tgt, ev["text"])
                    elif kind == "tool":
                        _add_step(tgt, ev.get("name", ""), ev.get("summary", ""))
                        _add_directives(tgt, ev)
                    elif kind == "joins":
                        _apply_joins(ev, turn, self._joined)
                    elif kind == "error":
                        turn["error"] = ev.get("text", "") or "error"
                if attempt == 1 and self._page_refused(sid, turn, page_first):
                    sid = self._fall_back_to_control(sid, turn)
                    built, sent, page_first = self._compose(sid, turn)
                    continue
                break
        finally:
            converting = turn.get("_converting")
            if converting is not None:  # Convert to ask stopped this turn
                await converting.wait()
            self._current = None
            joined, self._joined = list(self._joined.values()), {}
        turn["status"] = "error" if turn["error"] else "done"
        turn.pop("can_convert", None)
        for j in joined:  # a line the turn took but never reported on ends with the turn
            if j["status"] in ("waiting", "running"):
                j["status"] = turn["status"]
                j["error"] = j["error"] or turn["error"]
        end = time.monotonic()
        self._log_timing(turn, sid, started, first, end)
        # On a thread, in one call: the answer first, then the lines that share it. Shielded, so
        # a cancelled worker still writes them.
        await asyncio.shield(asyncio.get_running_loop().run_in_executor(
            None, lambda: [self._record(t, sid) for t in (turn, *joined)]))

    def _record_typed_line(self, turn: dict) -> None:
        """Put the line in the ask ledger as it arrives and rebuild the page, so a call and
        an ask see it before reflect answers. ``_record`` writes the answer. Never raises."""
        if not self._uses_page:
            return
        try:
            from agent.dashboard import voice_ask_page, voice_ledger  # noqa: PLC0415
            if voice_ledger.append_typed(turn["id"], turn["text"], at=turn["at"], chat=self.name):
                voice_ask_page.rebuild_soon()  # the send answers first; a build takes ~1 s
        except Exception as exc:  # noqa: BLE001 - a page bug never breaks a chat turn
            _log.warning("[reflect-chat] typed line not put on the page: %s", exc)

    def _drop_typed_line(self, turn_id: str) -> None:
        """This line gets no answer: stop listing it as waiting. Never raises."""
        if not self._uses_page:
            return
        try:
            from agent.dashboard import voice_ask_page, voice_ledger  # noqa: PLC0415
            if voice_ledger.drop_typed(turn_id):
                voice_ask_page.rebuild()
        except Exception as exc:  # noqa: BLE001
            _log.warning("[reflect-chat] typed line not dropped: %s", exc)

    def _drop_lost_lines(self) -> None:
        """Once per process: the queue lives in memory, so a line an earlier process left
        waiting is never answered."""
        if self._lost_dropped or not self._uses_page:
            return
        self._lost_dropped = True
        try:
            from agent.dashboard import voice_ledger  # noqa: PLC0415
            here = {t["id"] for t in self._turns}
            for row in voice_ledger.waiting_lines():
                if row.get("chat") == self.name and row.get("turn") not in here:
                    self._drop_typed_line(row["turn"])
        except Exception as exc:  # noqa: BLE001
            _log.warning("[reflect-chat] lost lines not dropped: %s", exc)

    def _page_start(self) -> str:
        """The page, as the start of a fresh session's first message, built
        with the settings of the treatment the session started with."""
        from agent.dashboard import voice_ask_page  # noqa: PLC0415
        step = 1 if self._shrink_next_page else 0
        self._shrink_next_page = False
        cfg = voice_ask_page.settings_for(self._stored().get("page_size_treatment"))
        # Without the waiting lines: this session gets them from its own queue.
        return (_CHAT_PREFACE + voice_ask_page.snapshot(start_step=step, settings=cfg, waiting=False)
                + _CHAT_SEPARATOR)

    def _record(self, turn: dict, sid: str) -> None:
        """Put the finished exchange in the ask ledger as a chat line and rebuild the
        page. It is not an ask: fold() leaves it out. A line the turn answered together
        with the lines before it is stored without a reply, linked to the turn that holds
        it (``answered_in``). The progress lines of a reply are stored apart from its
        answer. The row holds the directives the turn's tool calls sent to tracks
        (running context design, unit R14). Never raises."""
        if not self._uses_page:
            return
        try:
            from agent.dashboard import voice_ask_page, voice_ledger  # noqa: PLC0415
            shown = _speech().view_fields(turn).get("reply", turn["reply"])
            answered_in = turn.get("group") if turn.get("join") == "joined" else ""
            if answered_in:
                reply, progress = "", ""
                if turn["error"]:
                    reply = ""  # the error is stored with the turn that holds the answer
            else:
                progress, answer = split_progress(shown, int(turn.get("_cut") or 0))
                reply = answer or (f"(error: {turn['error']})" if turn["error"] else "")
                if turn.get("moved_ask"):
                    moved = f"(moved to ask {turn['moved_ask']})"
                    progress, reply = "\n\n".join(p for p in (progress, answer) if p), moved
            if voice_ledger.append_chat(turn["text"], reply, turn["status"], sid,
                                        turn=turn["id"], answered_in=answered_in or "",
                                        progress=progress, typed_at=turn.get("at") or "",
                                        directives=turn.get("_directives") or []):
                voice_ask_page.rebuild()
        except Exception as exc:  # noqa: BLE001 - a page bug never breaks a chat turn
            _log.warning("[reflect-chat] exchange not put on the page: %s", exc)

    def _log_timing(self, turn: dict, sid: str, started: float, first: Optional[float], end: float) -> None:
        sent = turn["_sent"]

        def secs(a: float, b: Optional[float]) -> Optional[float]:
            return None if b is None else round(b - a, 3)

        row = {
            "at": turn["at"], "name": self.name, "turn": turn["id"], "session": sid, "status": turn["status"],
            "queued_s": secs(sent, started),
            "first_words_s": secs(sent, first), "result_s": secs(sent, end),
            "first_words_run_s": secs(started, first), "result_run_s": secs(started, end),
            "steps": len(turn["steps"]), "reply_chars": len(turn["reply"]),
        }
        _log.info("[reflect-chat] %s", json.dumps(row))
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with open(self._timing_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
        except OSError as exc:
            _log.warning("[reflect-chat] timing not written: %s", exc)

    # --------------------------------------------------------------- view

    @staticmethod
    def _view(turn: dict) -> dict:
        view = {k: v for k, v in turn.items() if not k.startswith("_")}
        view.update(_speech().view_fields(turn))  # a voice line's reply loses its SPOKEN: line
        return view

    def turn(self, turn_id: str) -> Optional[dict]:
        """One turn's view by id (None when it is not in the list)."""
        for t in self._turns:
            if t["id"] == turn_id:
                return self._view(t)
        return None

    def snapshot(self) -> dict:
        sid = self.session_id()
        self._load_turns(sid)
        turns = [self._view(t) for t in self._turns[-SHOW_TURNS:]]
        return {"session_id": sid, "busy": any(t["status"] in ("waiting", "running") for t in turns),
                "turns": turns}


_chat: Optional[ReflectChat] = None


def get_chat(mgr: Any = None, state_dir: Optional[Path] = None) -> ReflectChat:
    global _chat
    if _chat is None:
        if mgr is None:
            from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415
            mgr, state_dir = _ctrl.mgr, _ctrl._STATE_DIR
        _chat = ReflectChat(mgr, state_dir, events_source=live_ask_sources,
                            answers_source=answered_since_last_turn,
                            ask_source=start_chat_ask)
    return _chat


def _record_typed(window_id_fn: Callable[[], str], turn: dict, text: str, page: str) -> None:
    """Write a line typed to Reflect into the Overseer chat's display record as a typed ``you``
    row, with the turn's id so the page can tell it from the turn log's copy. Never raises."""
    try:
        from agent.dashboard import voice_display  # noqa: PLC0415
        ctrl = window_id_fn()
        if not ctrl:
            return
        voice_display.append(ctrl, [{
            "role": "you", "text": text, "ts": time.time(), "typed": True, "turn": turn["id"],
            "origin": page, "key": voice_display.row_key("you", text, "", turn["id"])}])
    except Exception as exc:  # noqa: BLE001 - a record failure never fails the send
        _log.warning("[reflect-chat] typed line not recorded: %s", exc)


def register_routes(app, authed_fn: Callable, denied_fn: Callable, *,
                    chat_fn: Callable[[], ReflectChat] = get_chat,
                    user_of: Optional[Callable[[Request], str]] = None,
                    root: Optional[Path] = None,
                    policy_fn: Optional[Callable[[Request], dict]] = None,
                    tts: Optional[Callable] = None,
                    key_fn: Optional[Callable[[], str]] = None,
                    llm: Optional[Callable] = None,
                    window_id_fn: Optional[Callable[[], str]] = None) -> None:
    """GET /voice/reflect/chat, POST /voice/reflect/send {text, via?}, POST /voice/reflect/speak {turn_id},
    GET /voice/reflect/chime.wav.

    ``policy_fn(request)`` is this user's {arm, replies, chime} (reflect_speech.policy): the weblab arm
    (C, T1, T2 or off), the "Read Reflect's replies aloud" switch and the chime switch. The chat route
    returns it as ``speech`` for the page; the speak route answers 403 unless the arm is T1 or T2 with
    the switch on. None means T1 with everything on (tests). ``tts``, ``key_fn`` and ``llm`` replace
    the ElevenLabs call, its key and the Haiku call (tests).

    ``window_id_fn()`` is the id of the Overseer chat's control session. With it, a line typed to
    Reflect is written to that chat's display record the moment it is sent, so a reload draws it."""
    from fastapi.responses import FileResponse, JSONResponse  # noqa: PLC0415

    def _policy(request: Request) -> dict:
        if policy_fn is None:
            return {"arm": "T1", "replies": True, "chime": True}
        try:
            return policy_fn(request)
        except Exception as exc:  # noqa: BLE001 - a broken settings file means no speech
            _log.warning("[reflect-chat] speech policy not read: %s", exc)
            return {"arm": "off", "replies": False, "chime": False}

    @app.get("/voice/reflect/chat")
    async def reflect_chat_state(request: Request):
        """The Reflect chat's newest turns, for drawing and redrawing the chat."""
        if not authed_fn(request):
            return denied_fn(request)
        snap = chat_fn().snapshot()
        snap["speech"] = _policy(request)
        return JSONResponse(snap)

    @app.post("/voice/reflect/send")
    async def reflect_chat_send(request: Request):
        """Queue one typed line for Reflect. {turn} at once; the reply is read from the chat route.
        ``via: "voice"`` marks a line spoken on a call: its reply ends with a SPOKEN: line."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        started = time.monotonic()
        text = str((body or {}).get("text") or "").strip()[:MAX_LINE_CHARS] if isinstance(body, dict) else ""
        if not text:
            return JSONResponse({"error": "text required"}, status_code=400)
        via = str(body.get("via") or "") if isinstance(body, dict) else ""
        chat = chat_fn()
        client_id = str(body.get("id") or "")[:64]
        again = chat.sent(client_id)
        if again is not None:
            return JSONResponse({"turn": again, "session_id": chat.session_id()})
        turn = chat.enqueue(text, via="voice" if via == "voice" else None)
        queued = time.monotonic()
        chat.remember(client_id, turn.get("id") or "")
        if via != "voice" and window_id_fn is not None and turn.get("id") \
                and text.lower() != CLEAR_COMMAND:
            # A spoken line is already in the call's transcript rows; a typed one is written nowhere else.
            _record_typed(window_id_fn, turn, text, str(body.get("page") or "")[:120])
        done = time.monotonic()
        chat.log_send({"at": _now_iso(), "turn": turn.get("id") or "",
                       "enqueue_ms": round((queued - started) * 1000),
                       "record_ms": round((done - queued) * 1000),
                       "total_ms": round((done - started) * 1000)})
        return JSONResponse({"turn": turn, "session_id": chat.session_id()})

    @app.post("/voice/reflect/convert")
    async def reflect_chat_convert(request: Request):
        """Stop the running turn {turn} and continue it in an ask. 409 when it has finished."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        turn_id = str((body or {}).get("turn") or "") if isinstance(body, dict) else ""
        if not turn_id:
            return JSONResponse({"error": "turn required"}, status_code=400)
        from agent.dashboard import reflect_convert  # noqa: PLC0415
        result = await reflect_convert.convert(chat_fn(), turn_id)
        return JSONResponse(result, status_code=409 if "error" in result else 200)

    @app.get("/voice/reflect/chime.wav")
    async def reflect_chime(request: Request):
        """The short local chime the page plays when Reflect's answer lands and is not read aloud."""
        if not authed_fn(request):
            return denied_fn(request)
        path = Path(__file__).parent / "static" / "voice" / "reflect-chime.wav"
        return FileResponse(path, media_type="audio/wav", headers={"Cache-Control": "private, max-age=86400"})

    @app.post("/voice/reflect/speak")
    async def reflect_chat_speak(request: Request):
        """Reflect's spoken reply for one finished voice turn, as MP3 in Reflect's voice. T1 speaks the
        SPOKEN: line, T2 a Haiku rewrite of the whole answer (the stripped answer when Haiku fails).
        Answers 204 when there is nothing speakable, 403 when this user's arm or switch is off and
        503 {error: "unavailable"} when the voice cannot be made (the text row stays)."""
        if not authed_fn(request):
            return denied_fn(request)
        pol = _policy(request)
        sp = _speech()
        if not sp.reads_aloud(pol):
            return JSONResponse({"error": "off"}, status_code=403)
        try:
            body = await request.json()
        except ValueError:
            body = None
        turn_id = str((body or {}).get("turn_id") or "") if isinstance(body, dict) else ""
        view = chat_fn().turn(turn_id) if turn_id else None
        if view is None:
            return JSONResponse({"error": "no such turn"}, status_code=404)
        from fastapi import Response  # noqa: PLC0415
        if view.get("via") != "voice" or view.get("status") != "done":
            return Response(status_code=204)
        from agent.lib.root import resolve_project_root  # noqa: PLC0415
        base = root or resolve_project_root()
        arm = pol["arm"]
        info = await asyncio.to_thread(sp.text_for, arm, view, llm)
        text = info.get("text") or ""
        if not text:
            return Response(status_code=204)
        email = user_of(request) if user_of else None
        voice = sp.voice_id_for(base, email)
        try:
            made = await sp.speak(base, text, voice, tts=tts, key_fn=key_fn,
                                  max_chars=sp.MAX_FULL_CHARS if arm == "T2" else sp.MAX_SPOKEN_CHARS)
        except sp.SpeechUnavailable as exc:
            _log.warning("[reflect-chat] speech unavailable: %s", exc.reason)
            sp.log_reply(base, {"event": "reply_unavailable", "arm": arm, "turn": turn_id, "reason": exc.reason})
            return JSONResponse({"error": "unavailable"}, status_code=503)
        sp.log_reply(base, {"event": "reply_audio", "arm": arm, "turn": turn_id, "chars": made.chars,
                            "credits": made.credits, "cached": made.cached, "model": made.model, "ms": made.ms,
                            "source": info.get("source"),
                            "reason": info.get("reason", ""), "haiku_ms": info.get("ms", 0),
                            "tokens_in": info.get("tokens_in", 0), "tokens_out": info.get("tokens_out", 0)})
        return FileResponse(made.path, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})
