# @scry.entry
# id: code.voice-ask-ledger~7669f4c4
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:ask-ledger", "ask-ledger", "topic:precompacted-page", "precompacted-page", "scope:dashboard", "dashboard", "topic:append-only", "append-only", "voice-ask-page"]
# summary: >
#   The ask ledger of /voice: one append-only file, agent/runtime/state/ask-ledger.jsonl,
#   with a whole copy of every finished ask, addendum and track update, one JSON line each.
#   There is one ledger per box, not one per control session or call, so it carries across
#   calls and sessions (design voice-precompacted-page, D2). Lines are written with one
#   os.write on an append-mode descriptor, so two jobs that finish together both land whole
#   and a crash leaves a readable file. Line kinds: ask, addendum, update, confirm (a
#   read-back confirmed). fold() reads the file back into asks in order, each with its
#   addenda, updates and read-back flags. Nothing here ever rewrites or deletes a line.
#   Also: ask-ledger.jsonl, voice ask ledger, append_ask, append_update, sync_updates,
#   fold, read-back flags, carried read-back, last 20 asks source, job store copy,
#   voice-jobs.json prunes at 24h, one os.write append, Entry 0018 record.
# rationale: >
#   The job store voice-jobs.json drops finished jobs after 24 hours, so the page of recent
#   asks needs a record that keeps them. The ledger copies the job's text, result and
#   read-back flags when it finishes, so nothing points into a store that prunes.
# applies: >
#   changing what a finished ask records, building the page from past asks, finding an ask
#   older than a day, adding a ledger line kind, checking what happened to a read-back
# seeded_questions:
#   - "Where are old voice asks kept after the job store drops them?"
#   - "What is in ask-ledger.jsonl?"
#   - "How does a track update reach the ledger?"
#   - "ask ledger append-only line kinds"
# depends_on:
#   - "design.voice-precompacted-page~c854d536"
# @scry.entry.end
"""The ask ledger of /voice: an append-only record of finished asks.

One file per box (never keyed by control session id, per D2 of the design
voice-precompacted-page). Each line is one JSON object with a ``kind``:

* ``ask``      a finished ask: text, result, status, call, flags, directives
* ``addendum`` a finished addendum; ``ask_id`` is the root ask's id
* ``update``   one track update posted onto an ask (agent/lib/ask_updates.py)
* ``confirm``  the originator confirmed the ask's read-back
* ``chat``     one typed @reflect line and Reflect's reply; it is not an
  ask, so :func:`fold` leaves it out and no ask list, count or
  notification sees it. The page shows it. Lines answered together are
  one row each: the first holds the reply and ``turn``, the others have
  no reply and ``answered_in`` (that turn); :func:`chat_groups` joins them.
* ``typed``    a line typed to reflect, written when it arrives (``at`` is
  the typed time, ``turn`` the chat turn). It waits for its answer until a
  chat line of that turn is written or a ``dropped`` row gives it up
  (:func:`waiting_lines`).
* ``clear``    the originator typed ``/clear``: the page starts after
  this line's time. Nothing before it is deleted.

A line is never rewritten or deleted. State that changes after an ask
finished (a read-back confirmed) is a new line, and :func:`fold` applies it.
"""

from __future__ import annotations

import calendar
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import answer_routing_asks
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

LEDGER_NAME = "ask-ledger.jsonl"
KINDS = ("ask", "addendum", "update", "confirm", "chat", "clear", "typed")
# A line typed to reflect counts as waiting for its answer this long at most.
WAITING_MAX_HOURS = 6

_lock = threading.Lock()
# Update ids already in the ledger, per file, so sync_updates is idempotent
# without reading the file on every call.
_seen_updates: dict[str, set[str]] = {}


def ledger_file() -> Path:
    """The ledger. REFLECT_ASK_LEDGER_FILE overrides it (tests). A
    dashboard process that does not own the live voice state writes to a
    private copy, like the job store (voice_state.path)."""
    override = os.environ.get("REFLECT_ASK_LEDGER_FILE")
    if override:
        return Path(override)
    live = resolve_project_root() / "agent" / "runtime" / "state" / LEDGER_NAME
    try:
        from agent.dashboard import voice_state  # noqa: PLC0415
        return voice_state.path(live)
    except Exception:  # noqa: BLE001
        return live


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _append(row: dict) -> None:
    """Append one line with a single os.write on an append-mode
    descriptor: concurrent writers do not interleave, and a crash leaves
    either the whole line or none of it."""
    path = ledger_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(row, ensure_ascii=False, separators=(",", ":"))
            + "\n").encode("utf-8")
    fd = os.open(str(path), os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        size = os.fstat(fd).st_size
        if size and os.pread(fd, 1, size - 1) != b"\n":
            # A crash left a torn last line: end it, so this line is whole.
            data = b"\n" + data
        os.write(fd, data)
    finally:
        os.close(fd)


def read_rows(path: Optional[Path] = None) -> list[dict]:
    """Every readable line, oldest first. A line that is not whole JSON
    (a torn last line after a crash) is skipped. ``path`` reads another
    ledger file than this process's own."""
    path = path or ledger_file()
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows: list[dict] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("kind") in KINDS:
            rows.append(row)
    return rows


def append_job(job: dict, directives: Optional[list] = None,
               questions: Optional[list] = None) -> bool:
    """Append the finished job ``job`` (an ask or an addendum record of
    voice_page._jobs) as a full copy. Never raises; returns whether a
    line was written."""
    try:
        parent = job.get("parent") or ""
        row = {
            "kind": "addendum" if parent else "ask",
            "ask_id": parent or job.get("job_id") or "",
            "at": job.get("finished_at") or _iso_now(),
            "started_at": job.get("started_at") or "",
            "status": job.get("status") or "",
            "text": job.get("text") or "",
            "result": job.get("result") or "",
            "call": job.get("voice_session_id") or "",
            "read_back": bool(job.get("read_back")),
            "read_back_confirmed": bool(job.get("read_back_confirmed")),
            **({"backfilled": True} if job.get("backfilled") else {}),
            # The originator's own lines the page sent with it
            # (voice-said.js): kept so ask wording can be measured.
            **({"said": list(job["said"])} if job.get("said") else {}),
            # What started it, so an answer routing fork is told apart by a
            # field and not by its words (answer_routing_asks).
            "source": (answer_routing_asks.SOURCE
                       if answer_routing_asks.is_routing_job(job)
                       else job.get("via") or "page"),
            **({"answer_questions": list(job["answer_questions"])}
               if job.get("answer_questions") else {}),
            # How a new ask's fork started (fork, page or lean) and the size
            # of what came before the ask (null for a fork), so the arms
            # can be told apart.
            **({"start": job["start"], "start_chars": job.get("start_chars")}
               if job.get("start") else {}),
            "directives": list(directives or job.get("directives") or []),
            "pins": list(job.get("pins") or []),
            "questions": list(questions or job.get("questions") or []),
        }
        if parent:
            row["job_id"] = job.get("job_id") or ""
        else:
            row["fork_session_id"] = job.get("fork_session_id") or ""
        if not row["ask_id"]:
            return False
        with _lock:
            _append(row)
        return True
    except Exception as exc:  # noqa: BLE001 - the ledger never breaks an ask
        _log.warning("voice_ledger: ask line not written: %s", exc)
        return False


def append_confirm(ask_id: str) -> bool:
    """Record that the originator confirmed ask ``ask_id``'s read-back."""
    if not ask_id:
        return False
    try:
        with _lock:
            _append({"kind": "confirm", "ask_id": ask_id, "at": _iso_now()})
        return True
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ledger: confirm line not written: %s", exc)
        return False


def append_chat(text: str, reply: str, status: str = "done",
                session: str = "", at: str = "", turn: str = "",
                answered_in: str = "", progress: str = "",
                typed_at: str = "", directives: Optional[list] = None) -> bool:
    """Record one finished @reflect exchange. Never raises.

    ``turn`` is the chat turn's id. A line that a turn answered together with
    other lines is written with no reply and ``answered_in`` set to the id of
    the turn that holds the answer, so one answer is stored once.
    ``progress`` is the text the turn wrote before its answer (what it was
    checking), kept apart from ``reply``. ``directives`` is what the turn
    sent to tracks, ``[{track, subject, message_id}]``, in the field an ask
    row uses; a row written since unit R14 always has the field, empty when
    the turn sent nothing."""
    try:
        row = {"kind": "chat", "at": at or _iso_now(), "status": status,
               "text": text or "", "reply": reply or "",
               "session": session or "",
               "directives": [d for d in directives or [] if isinstance(d, dict)]}
        for key, val in (("turn", turn), ("answered_in", answered_in),
                         ("progress", progress), ("typed_at", typed_at)):
            if val:
                row[key] = val
        with _lock:
            _append(row)
        return True
    except Exception as exc:  # noqa: BLE001 - the ledger never breaks a chat
        _log.warning("voice_ledger: chat line not written: %s", exc)
        return False


def append_typed(turn: str, text: str, at: str = "", chat: str = "") -> bool:
    """Record one line typed to reflect when it arrives, before any answer. Never raises.

    ``at`` is the time it was typed. The line waits for its answer until a
    chat line with the same ``turn`` is written (``at`` there is the answer
    time, ``typed_at`` this one) or ``drop_typed`` gives it up. ``chat``
    names the reflect chat that holds it."""
    try:
        with _lock:
            _append({"kind": "typed", "turn": turn, "at": at or _iso_now(),
                     "status": "waiting", "text": text or "", "chat": chat or ""})
        return True
    except Exception as exc:  # noqa: BLE001 - the ledger never breaks a chat
        _log.warning("voice_ledger: typed line not written: %s", exc)
        return False


def drop_typed(turn: str) -> bool:
    """Record that typed line ``turn`` gets no answer. Never raises."""
    try:
        with _lock:
            _append({"kind": "typed", "turn": turn, "at": _iso_now(), "status": "dropped"})
        return True
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ledger: typed line not dropped: %s", exc)
        return False


def waiting_lines(rows: Optional[list[dict]] = None,
                  now: Optional[float] = None) -> list[dict]:
    """The typed lines reflect has not answered yet, oldest first: the
    ``typed`` rows with no chat line and no drop for their turn, typed in
    the last WAITING_MAX_HOURS."""
    rows = read_rows() if rows is None else rows
    closed = {r.get("turn") for r in rows if r.get("kind") == "chat"
              or (r.get("kind") == "typed" and r.get("status") != "waiting")}
    since = (time.time() if now is None else now) - WAITING_MAX_HOURS * 3600
    return [r for r in rows
            if r.get("kind") == "typed" and r.get("status") == "waiting"
            and r.get("turn") not in closed
            and (_secs(r.get("at") or "") or 0) >= since]


BATCH_WINDOW_S = 10    # old batch rows were written in the same second or two


def _secs(iso: str) -> Optional[float]:
    try:
        return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, TypeError):
        return None


def _near(a: str, b: str) -> bool:
    x, y = _secs(a), _secs(b)
    return x is not None and y is not None and abs(y - x) <= BATCH_WINDOW_S


def chat_groups(rows: Optional[list[dict]] = None) -> list[dict]:
    """The chat lines as exchanges: ``{at, status, session, reply, progress,
    lines, directives}``, oldest first, one per answer. ``directives`` is
    every directive the exchange's rows hold.

    A row written with ``answered_in`` joins the exchange of that turn. An
    older row has no turn id; a run of consecutive older rows of one session
    that carry the same reply, written within ten seconds of each other, is
    one exchange, because each typed line of a batch was stored with the
    whole reply. Nothing in the ledger is changed.
    """
    rows = read_rows() if rows is None else rows
    groups: list[dict] = []
    by_turn: dict[str, dict] = {}
    late: list[dict] = []
    for r in rows:
        if r.get("kind") != "chat":
            continue
        if r.get("answered_in"):
            late.append(r)
            continue
        reply = r.get("reply") or ""
        last = groups[-1] if groups else None
        if (last is not None and last["_old"] and not r.get("turn") and reply
                and last["reply"] == reply
                and last["session"] == (r.get("session") or "")
                and _near(last["_last_at"], r.get("at") or "")):
            last["lines"].append(r.get("text") or "")
            last["directives"].extend(r.get("directives") or [])
            last["_last_at"] = r.get("at") or ""
            continue
        g = {"at": r.get("at") or "", "status": r.get("status") or "",
             "session": r.get("session") or "", "reply": reply,
             "progress": r.get("progress") or "", "lines": [r.get("text") or ""],
             "directives": list(r.get("directives") or []),
             "_old": not r.get("turn"), "_last_at": r.get("at") or ""}
        groups.append(g)
        if r.get("turn"):
            by_turn[r["turn"]] = g
    for r in late:
        g = by_turn.get(r["answered_in"])
        if g is None:  # its answer is not in the ledger (before a /clear, say)
            g = {"at": r.get("at") or "", "status": r.get("status") or "",
                 "session": r.get("session") or "", "reply": "",
                 "progress": "", "lines": [], "directives": [], "_old": False}
            groups.append(g)
            by_turn[r["answered_in"]] = g
        g["lines"].append(r.get("text") or "")
        g["directives"].extend(r.get("directives") or [])
    for g in groups:
        g.pop("_old", None)
        g.pop("_last_at", None)
    return groups


def append_clear(at: str = "") -> str:
    """Record ``/clear``: the page starts after this time. Returns the
    time written ("" when the line could not be written)."""
    at = at or _iso_now()
    try:
        with _lock:
            _append({"kind": "clear", "at": at})
        return at
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ledger: clear line not written: %s", exc)
        return ""


def cleared_at(rows: Optional[list[dict]] = None) -> str:
    """The time of the newest ``clear`` line, or "" when there is none."""
    rows = read_rows() if rows is None else rows
    return max((r.get("at") or "" for r in rows if r.get("kind") == "clear"),
               default="")


def sync_updates() -> int:
    """Copy every track update (agent/lib/ask_updates.py) that the ledger
    does not hold yet into it. Safe to call as often as wanted. Returns
    how many lines it wrote."""
    from agent.lib import ask_updates  # noqa: PLC0415
    try:
        updates = ask_updates.read_updates()
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ledger: updates unreadable: %s", exc)
        return 0
    key = str(ledger_file())
    wrote = 0
    with _lock:
        seen = _seen_updates.get(key)
        if seen is None:
            seen = {r.get("update_id") for r in read_rows()
                    if r.get("kind") == "update"}
            _seen_updates[key] = seen
        for u in updates:
            uid = u.get("id")
            if not uid or uid in seen:
                continue
            try:
                _append({"kind": "update", "ask_id": u.get("ask_id") or "",
                         "update_id": uid, "at": u.get("at") or _iso_now(),
                         "track": u.get("track") or "",
                         "text": u.get("text") or ""})
            except OSError as exc:
                _log.warning("voice_ledger: update line not written: %s", exc)
                break
            seen.add(uid)
            wrote += 1
    return wrote


def fold(rows: Optional[list[dict]] = None,
         routing: bool = False) -> list[dict]:
    """The ledger as asks, in the order they finished. Answer routing forks
    are left out unless ``routing`` is true: nobody asked them.

    Each item is the ask's ``ask`` line plus ``addenda`` (their lines),
    ``updates`` (update lines, oldest first), ``read_back_confirmed``
    (true when the ask line, a ``confirm`` line or an addendum line says
    so) and ``last_at`` (the newest time of any of its lines). A line for
    an ask the ledger holds no ``ask`` line of is dropped. An ask written
    twice (a re-run of the same id) keeps its newest line.
    """
    rows = read_rows() if rows is None else rows
    asks: dict[str, dict] = {}
    order: list[str] = []
    for r in rows:
        if r["kind"] != "ask":
            continue
        if not routing and answer_routing_asks.is_routing_row(r):
            continue
        aid = r.get("ask_id") or ""
        if aid not in asks:
            order.append(aid)
        asks[aid] = {**r, "addenda": [], "updates": [],
                     "last_at": r.get("at") or ""}
    for r in rows:
        a = asks.get(r.get("ask_id") or "")
        if a is None or r["kind"] == "ask":
            continue
        if r["kind"] == "addendum":
            a["addenda"].append(r)
            if r.get("read_back_confirmed"):
                a["read_back_confirmed"] = True
        elif r["kind"] == "update":
            a["updates"].append(r)
        elif r["kind"] == "confirm":
            a["read_back_confirmed"] = True
        if (r.get("at") or "") > a["last_at"]:
            a["last_at"] = r["at"]
    return [asks[i] for i in order]


_TERMINAL = ("done", "error", "cancelled", "timeout", "turn_limit")


def backfill(jobs: dict) -> int:
    """Copy the finished jobs of the job store into a ledger that does not
    exist yet, oldest first, each marked ``backfilled``. It runs once, when
    the dashboard starts with no ledger: the store keeps only the last 24
    hours, so those asks are the only history there is. A ledger that
    exists is never touched. Returns how many lines it wrote."""
    path = ledger_file()
    try:
        if path.exists() and path.stat().st_size > 0:
            return 0
    except OSError:
        return 0
    done = [j for j in jobs.values()
            if j.get("status") in _TERMINAL and j.get("job_id")]
    done.sort(key=lambda j: j.get("finished_at") or j.get("started_at") or "")
    wrote = 0
    for j in done:
        if append_job({**j, "backfilled": True}):
            wrote += 1
    if wrote:
        _log.info("voice_ledger: backfilled %d jobs from the job store", wrote)
    return wrote
