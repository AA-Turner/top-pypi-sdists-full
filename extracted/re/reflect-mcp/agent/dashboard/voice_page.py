# @scry.entry
# id: code.voice-page~a7f3c291
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:voice"
#   - "voice"
#   - "webrtc"
#   - "elevenlabs"
#   - "scope:dashboard"
#   - "two-tier"
#   - "control-session"
# summary: >
#   /voice page backend: two-tier ElevenLabs ConvAI talker + Claude control
#   session via the ask_reflect tool (a server tool the provider calls at
#   POST /voice/tools/ask_reflect when the box has a public address, a
#   client tool in the page otherwise; the tool list is voice_tools.TOOLS
#   and the server-tool routes are in voice_server_tools.py). Routes: GET /voice (page), GET
#   /voice/session (ElevenLabs conversation token + control session ID),
#   POST /voice/ask (creates a job, fires control session), GET
#   /voice/job/{job_id} (poll for result), DELETE /voice/job/{job_id}
#   (cancel). Serves static ES modules from agent/dashboard/static/voice/.
#   Single persistent control session (voice-page-session.id), resumed
#   across conversations. Voice sessions are recorded per user in
#   voice_sessions.Registry (one open session per user; heartbeat, end
#   and list routes). This file says what the Overseer agent is
#   (_session_spec: prompt, first message, voice, tools, reply cap,
#   side-talk filter, call cap); voice_providers/elevenlabs.py makes
#   every ElevenLabs call and keeps the stored agent in step
#   (prepare). The prompt holds the Already-answered rule beside the
#   Unsure rule, and POST /voice/check-already-answered runs the check
#   for a call whose tools run in the page. /voice/asks/index?track=a,b
#   (tracks-view U22) filters asks by track before the limit;
#   asks_needs_you_count is the Asks tab badge; asks_badge_paths names the
#   files the badge is built from (job store, ask-updates log, question
#   registry log) for the tabs route's ETag parts. The Report notices
#   paragraph also carries the action-item context rules (a91a6cf0 +
#   72f5c82f): connect an item the call already covers instead of
#   re-announcing it as new (keep its number, answer spoken context from
#   the call, never a lookup), and a failed test closes as didn't work
#   with a new test item for the post-fix check. Also: asks index track
#   filter, U22, asks_needs_you_count, asks_badge_paths, badge ETag inputs,
#   voice_page.py, /voice
#   route, ask_reflect, job polling, sendContextualUpdate, two-tier voice
#   dashboard, Overseer, Already-answered rule, check_already_answered,
#   report notice connect not re-announce, action item failed test flow.
# rationale: >
#   Implements design.relay-voice-two-tier~c33f0029 for the /voice page.
#   Separate from relay_voice.py and voice_lab.py; /relay and /voice-lab
#   are untouched.
# applies: >
#   building /voice page, debugging two-tier voice, adding voice tools,
#   understanding the ask_reflect handoff flow
# seeded_questions:
#   - "How does /voice page work?"
#   - "voice_page.py ask_reflect job flow"
#   - "voice page control session"
#   - "/voice/session endpoint"
#   - "/voice/ask job endpoint"
# @scry.entry.end
"""Voice page: two-tier ElevenLabs ConvAI talker + Claude control session.

Routes registered via register_routes(app) called from app.py.

Design: design.relay-voice-two-tier~c33f0029
Working base: voice_lab.py (ElevenLabs session token pattern)
Control sessions: control_loop.py (ControlSessionManager)
Screen: Option 1 from agent/design/mocks/relay-voice-two-tier/index.html
"""
from __future__ import annotations

import asyncio
import calendar
import contextlib
import dataclasses
import hashlib
import re
import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Callable, Iterable, Optional
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

from agent.lib import go_ahead as _go_ahead  # what a turn's words allow
from agent.lib.root import resolve_project_root
from agent.lib.dashboard_url import dashboard_url
from agent.dashboard import icons as _icons  # icon links for the document head
from agent.dashboard import shell_frame as _shell_frame  # voice shell U1 framed stub
from agent.dashboard.ui_gate import serve_ui  # React serving gate (route id "voice")
from agent.dashboard import voice_shell as _voice_shell  # voice shell: every /voice load
from agent.dashboard import voice_ask_page as _voice_ask_page  # the page forks start from (U2)
from agent.dashboard import voice_ask_lean as _voice_ask_lean  # weblab voice-ask-page T2 (L3)
from agent.dashboard import voice_ask_pins as _voice_ask_pins  # PENDING blocks of a fork's reply (U5)
from agent.dashboard import voice_answer_check_log as _answer_check_log  # one row per check_already_answered
from agent.dashboard import voice_ask_steps as _voice_ask_steps  # an ask's step rows
from agent.dashboard import voice_ledger as _voice_ledger  # ask ledger (design voice-precompacted-page U1)
from agent.dashboard import voice_ask_register as _voice_ask_register  # a reply's questions are numbered
from agent.dashboard import voice_nato as _voice_nato  # NATO spelling of answer keys (weblab voice-nato-keys)
from agent.dashboard import reflect_voice as _reflect_voice_mod  # spoken at reflect (weblab voice-spoken-reflect)
from agent.dashboard import reflect_feed as _reflect_feed  # the Overseer sees the Reflect chat (weblab voice-reflect-to-overseer)
from agent.dashboard import voice_goto as _voice_goto  # go to <page> by voice (weblab voice-go-to)
from agent.dashboard import voice_look as _voice_look  # look_at_page (weblab voice-look-at-page)
from agent.dashboard import voice_look_tabs as _voice_look_tabs  # ... of the tab used last
from agent.dashboard import voice_audio as _voice_audio  # clean-track recorder setting
from agent.dashboard import voice_reply_display as _reply_display  # streaming or full reply text (a setting)
from agent.dashboard import voice_state as _voice_state  # which process owns the state files
from agent.dashboard import voice_prewarm as _prewarm  # token ahead of the tap, timing log
from agent.dashboard import voice_sessions as _voice_sessions  # server-side session registry
from agent.dashboard.voice_providers import elevenlabs as _provider  # ElevenLabs server calls
from agent.dashboard import voice_providers as _providers  # provider registry, per-user choice
from agent.dashboard import voice_catalogue as _voice_catalogue  # the voice chosen in Settings
from agent.dashboard import voice_tools as _voice_tools  # the Overseer's tool registry
from agent.dashboard import voice_scry_sql as _scry_sql  # scry_sql tool, weblab voice-scry-sql
from agent.dashboard import voice_query as _query  # query tool, weblab voice-scry-sql T2
from agent.dashboard import voice_context as _voice_context  # memory across calls
from agent.dashboard import voice_display as _voice_display  # the chat's full record
from agent.dashboard import voice_interim_words as _voice_interim_words  # live words for mirror panes
from agent.dashboard import voice_scribe as _voice_scribe  # Scribe tokens for phone live words
from agent.dashboard import voice_call_state as _voice_call_state  # call state for mirror panes
from agent.dashboard import voice_live_ws as _voice_live_ws  # push of the live answer to mirror panes
from agent.dashboard import voice_server_tools as _server_tools  # POST /voice/tools/*
from agent.dashboard import voice_ask_title as _ask_title  # Haiku writes each ask's title
from agent.dashboard import voice_ask_correct as _correct  # "separate ask", "combine", "override"
from agent.dashboard import voice_ask_router as _voice_ask_router  # same ask, addendum or new
from agent.dashboard import voice_delivery as _voice_delivery  # each result told once
from agent.dashboard import voice_read_state as _read_state  # working, unread or read
from agent.lib import alarms as _alarms  # system failures, read on a call
from agent.lib import ask_updates as _ask_updates  # track updates on asks
from agent.dashboard.voice_ask_dedupe import find_duplicate as _find_duplicate_ask

_log = logging.getLogger(__name__)

# Claims on ask results and report notices (POST /voice/deliver/claim).
_delivery = _voice_delivery.Delivery()

ROOT = resolve_project_root()
_STATE_DIR = ROOT / "agent" / "runtime" / "state"
_STATIC_DIR = Path(__file__).parent / "static" / "voice"

# Spoken progress of running asks (design.voice-ask-progress-updates,
# unit 2): the switch and the four intervals of the schedule. A box
# setting, edited by hand; GET /voice/session hands it to the page.
_PROGRESS_FILE = _STATE_DIR / "voice-progress.yaml"
PROGRESS_DEFAULTS = {
    "spoken": True,       # false: no acknowledgement and no update is spoken
    "ack_s": 15,          # the acknowledgement's slot; 0 turns it off
    "first_gap_s": 30,    # the gap after the acknowledgement's slot
    "later_gap_s": 60,    # the gap once a slot would fall past later_from_s
    "later_from_s": 60,   # the moment the later gap starts
}


def progress_settings(path: Path | None = None) -> dict:
    """The spoken-progress settings: the file's values over the defaults.

    A missing or unreadable file, or a bad value, gives the default for
    that value. ack_s and later_from_s may be 0; the gaps must be above 0.
    """
    out = dict(PROGRESS_DEFAULTS)
    try:
        import yaml
        raw = yaml.safe_load((path or _PROGRESS_FILE).read_text()) or {}
    except FileNotFoundError:
        return out
    except Exception as exc:
        _log.warning("voice_page: %s unreadable: %s", path or _PROGRESS_FILE, exc)
        return out
    if not isinstance(raw, dict):
        return out
    if isinstance(raw.get("spoken"), bool):
        out["spoken"] = raw["spoken"]
    for key, low_ok in (("ack_s", True), ("later_from_s", True),
                        ("first_gap_s", False), ("later_gap_s", False)):
        v = raw.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        if v > 0 or (low_ok and v == 0):
            out[key] = v
    return out

# Persistent control session ID for /voice page conversations
_SESSION_ID_FILE = _STATE_DIR / "voice-page-session.id"
# ElevenLabs agent ID for /voice page
_AGENT_ID_FILE = _STATE_DIR / "voice-page-agent.id"
# The id ElevenLabs gave the webhook secret (never the secret's value)
_WEBHOOK_STATE_FILE = _STATE_DIR / "voice-webhook.elevenlabs.json"

# Helen voice (ElevenLabs, British RP, same voice as Iris) — English only
_VOICE_ID = "XB0fDUnXU5powFXDhCwa"

# ---------------------------------------------------------------------------
# In-memory job store: job_id -> {status, text, result, started_at, cancelled}
# ---------------------------------------------------------------------------
#
# Statuses: "running" | "done" | "error" | "cancelled" | "timeout"
#           | "turn_limit"
#
# A job runs until it finishes, is cancelled, or hits _JOB_MAX_S. The page
# polls with no limit of its own, so this server cap is the only timeout.
# Originator, 2026-12-15: "A 90-minute limit".
_JOB_MAX_S: float = 90 * 60
# The one extra turn a fork gets to number a question it left unnumbered.
_REGISTER_TURN_S: float = 4 * 60

# A job that ends while no page is polling keeps delivered=False until a
# live page hands its result to the Overseer (POST /voice/job/{id}/
# delivered). The store is saved to disk on every change so finished,
# undelivered results survive a dashboard restart. Jobs that finished
# more than _JOB_KEEP_S ago are dropped on save.
#
# Only one dashboard process may use the store in agent/runtime/state:
# the one that holds the lock in voice_state. A second process (a
# --no-login preview on another port, a test run) gets a store of its
# own in a temp folder, so it never touches asks the live dashboard is
# running.
_JOBS_FILE = _STATE_DIR / "voice-jobs.json"

# The file _jobs was last read from or saved to. It changes when this
# process takes over the live store from a process that has exited.
_store_path: Optional[Path] = None


def _jobs_file() -> Path:
    """Job store path for this process. REFLECT_VOICE_JOBS_FILE overrides
    it (tests); otherwise voice_state decides between the live file and
    this process's own."""
    import os  # noqa: PLC0415
    override = os.environ.get("REFLECT_VOICE_JOBS_FILE")
    return Path(override) if override else _voice_state.path(_JOBS_FILE)

_JOB_KEEP_S: float = 24 * 3600
_TERMINAL = ("done", "error", "cancelled", "timeout", "turn_limit")
_RESTART_LOST = (
    "The dashboard restarted while this ask was running, so it was lost. "
    "Ask again to rerun it."
)

_jobs: dict[str, dict] = {}
_job_tasks: dict[str, asyncio.Task] = {}
# The newest task of each ask's fork, by the ask's job id: the ask's own
# task, or the task of its latest addendum. An addendum waits for it, so
# one fork never runs two turns at once.
_fork_tails: dict[str, asyncio.Task] = {}


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _iso_age_s(iso: str) -> float:
    try:
        return time.time() - calendar.timegm(
            time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return 0.0


def _save_jobs() -> None:
    """Write the job store to disk (atomic). Never raises."""
    global _store_path  # noqa: PLW0603
    try:
        path = _jobs_file()
        if _store_path is not None and path != _store_path:
            # This process has just become the owner of the live store.
            # Take in what the previous owner left before writing over it.
            _read_store(path)
        _store_path = path
        old = [j for j, job in _jobs.items()
               if job.get("status") in _TERMINAL
               and _iso_age_s(job.get("finished_at")
                              or job.get("started_at", "")) > _JOB_KEEP_S]
        # An ask is kept as long as one of its addenda is.
        parents = {job.get("parent") for j, job in _jobs.items()
                   if j not in old and job.get("parent")}
        for jid in old:
            if jid not in parents:
                _jobs.pop(jid, None)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(_jobs, indent=1))
        tmp.replace(path)
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_page: could not save jobs: %s", exc)


def _read_store(path: Path) -> bool:
    """Take in the jobs saved at path that this process does not hold.
    A job still 'running' on disk belonged to a dashboard process that
    has exited; its task is gone, so it becomes an error that the page
    still has to deliver. Returns True when a job was changed that way.

    Only the process that owns the store reads it (_jobs_file()), so a
    'running' job found here is never one another process is running."""
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    changed = False
    for jid, job in data.items():
        if not isinstance(job, dict) or jid in _jobs:
            continue
        job.setdefault("delivered", True)
        if job.get("status") == "running":
            job["status"] = "error"
            job["result"] = _RESTART_LOST
            job["finished_at"] = _iso_now()
            _answer_check_log.job_ended(job)
            # A routing fork's result is told to nobody.
            job["delivered"] = bool(job.get("answer_questions"))
            changed = True
        _jobs[jid] = job
    return changed


def _load_jobs() -> None:
    """Load this process's job store (see _read_store)."""
    global _store_path  # noqa: PLW0603
    _store_path = _jobs_file()
    if _read_store(_store_path):
        _save_jobs()


def _asks() -> list[dict]:
    """The job store without answer routing forks: what a list of asks, or
    a choice of an ask to add to, is made from."""
    return [j for j in _jobs.values() if not j.get("answer_questions")]


def jobs_snapshot(routing: bool = False) -> dict[str, dict]:
    """A copy of the live job store, for readers that must not change it (the ask
    note Reflect chat puts in front of a line)."""
    return {jid: dict(job) for jid, job in _jobs.items()
            if routing or not job.get("answer_questions")}


def asks_needs_you_count(picked: list[str]) -> int:
    """The Asks tab badge (tracks-view U22): the asks routed to the
    selection that need the originator (an open question or an unconfirmed
    read-back). ``picked`` empty means all tracks. Reads the whole job
    store (24h-pruned), so an old ask that still needs you is counted."""
    _resync_jobs()
    from agent.dashboard import voice_asks_index  # noqa: PLC0415
    out = voice_asks_index.enrich(_recent_asks(None), _jobs,
                                  _ask_updates.updates_by_ask())
    sel = set(picked)
    return sum(1 for r in out["asks"]
               if r.get("needs_you") and (not sel or sel & set(r.get("tracks") or [])))


def asks_badge_paths() -> list[Path]:
    """The files the Asks tab badge is built from (tracks-view U22
    addendum 616c07e8): the job store (read-backs), the ask-updates log
    (an ask's tracks) and the question registry log (open questions).
    Their fingerprint joins the tabs route's ETag parts, so a changed
    needs-you input cannot hide behind a 304."""
    from agent.lib import questions  # noqa: PLC0415
    return [_jobs_file(), _ask_updates.updates_file(),
            questions.log_path(os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None)]


def _resync_jobs() -> None:
    """Pick up the live store when this process has just become its owner
    (the earlier owner exited). A no-op in the usual case."""
    if _store_path is not None and _jobs_file() != _store_path:
        _save_jobs()


_FOUND_LABEL = re.compile(r"\bFound so far:\s*", re.IGNORECASE)
_DONE_LABEL = re.compile(r"^\s*Done so far:\s*", re.IGNORECASE)


def _split_update(text: str) -> tuple[Optional[str], Optional[str]]:
    """The two parts of an update a fork wrote in the shape
    ``Done so far: <...>. Found so far: <...>.`` as (done, found), each
    without its label and its closing full stop. (None, None) for text
    without the label ``Found so far:``: such a line is shown whole."""
    found_at = _FOUND_LABEL.search(text or "")
    if found_at is None:
        return None, None

    def part(piece: str) -> str:
        piece = piece.strip()
        return piece[:-1].rstrip() if piece.endswith(".") else piece

    return (part(_DONE_LABEL.sub("", text[:found_at.start()])),
            part(text[found_at.end():]))


def _redact_secrets(text: str) -> str:
    """``text`` with every value from agent/secrets/ replaced by
    [secret:<name>] (agent/lib/secret_redact.py). Never raises."""
    try:
        from agent.lib import secret_redact  # noqa: PLC0415
        out, names = secret_redact.redact(text)
    except Exception as exc:  # noqa: BLE001
        _log.error("voice_page: secret redaction failed: %s", type(exc).__name__)
        return text
    if names:
        _log.warning("voice_page: redacted secret value(s) from an ask result: %s",
                     ", ".join(names))
    return out


def _keep_update(job: dict, text: str) -> None:
    """Keep one update of a running job: text the fork wrote and then
    followed with a tool call (design.voice-ask-progress-updates, unit
    1). The result of the job never holds it."""
    text = " ".join((text or "").split())
    if not text:
        return
    done, found = _split_update(text)
    job.setdefault("progress", []).append(
        {"at": _iso_now(), "text": text, "done": done, "found": found})
    _save_jobs()


def _track_updates_of(job: dict) -> list[dict]:
    """The updates tracks posted onto the ask ``job`` (an ask, not an
    addendum), oldest first. They come from agent/lib/ask_updates.py's
    append-only log, so a finished ask has them too."""
    if job.get("parent"):
        return []
    try:
        return list(_ask_updates.updates_by_ask().get(job["job_id"], []))
    except Exception:  # noqa: BLE001 - the ask still shows without them
        _log.exception("voice_page: track updates not read")
        return []


def _read_state_of(job_id: str) -> Optional[dict]:
    """The read state (voice_read_state.state_of) of the ask a job id
    belongs to, plus ``ask_id``; None when there is no such ask."""
    root = _ask_of(job_id)
    if root is None:
        return None
    addenda = [j for j in _jobs.values() if j.get("parent") == root["job_id"]]
    out = _read_state.state_of(root, addenda, _track_updates_of(root))
    out["ask_id"] = root["job_id"]
    return out


# Finished results each list_reflect_asks answer gave the Overseer, by voice
# session id and then by answer: {session: {token: [job ids]}}. A call can
# make many answers in a row (a read-through calls the tool once per ask),
# and each one is read only once the reply to that answer has been spoken
# to the end. The page claims the newest answer's token when the tool's
# response event arrives (POST /voice/asks/pulled-claim) and sends it back
# with POST /voice/asks/read once that reply ends (pulled_token). Kept in
# memory; a restart forgets it and the results stay unread.
_pulled: dict[str, dict[str, list[str]]] = {}
_PULLED_MAX = 50           # sessions kept
_PULLED_ANSWERS_MAX = 100  # answers kept per session


def _note_pulled(session_id: str, job_ids: list[str]) -> str:
    """Remember the results given to the Overseer in a ledger answer, even
    when there are none, so the newest answer is always this one. Returns
    the answer's token."""
    if not session_id:
        return ""
    if len(_pulled) >= _PULLED_MAX and session_id not in _pulled:
        _pulled.pop(next(iter(_pulled)))
    answers = _pulled.setdefault(session_id, {})
    token = uuid.uuid4().hex[:8]
    answers[token] = list(job_ids)
    while len(answers) > _PULLED_ANSWERS_MAX:
        answers.pop(next(iter(answers)))
    return token


def _newest_pulled(session_id: str) -> str:
    """The token of the newest ledger answer of a voice session, or ""."""
    answers = _pulled.get(session_id) or {}
    return next(reversed(answers), "")


def _take_pulled(session_id: str, token: str = "") -> list[str]:
    """The results a ledger answer gave, taken out so they are read once.
    With a token, that answer's; without one, every answer of the session
    (the old form of the page's post)."""
    answers = _pulled.get(session_id)
    if not answers:
        return []
    if token:
        return answers.pop(token, [])
    out = [j for ids in answers.values() for j in ids]
    _pulled.pop(session_id, None)
    return out


def _mark_read(job_id: str, via: str, *, job_ids: Iterable[str] = (),
               update_ids: Iterable[str] = ()) -> Optional[dict]:
    """Record that the ask ``job_id`` belongs to was read, in the way
    ``via``. ``job_ids`` and ``update_ids`` name the results and track
    updates that were read (a spoken read-out covers only those); with
    neither, everything on the ask up to now was read (an opened ask).
    Returns the ask's read state, or None when there is no such ask."""
    root = _ask_of(job_id)
    if root is None or via not in _read_state.VIAS:
        return None
    root_id = root["job_id"]
    addenda = [j for j in _jobs.values() if j.get("parent") == root_id]
    updates = _track_updates_of(root)
    job_ids, update_ids = set(job_ids), set(update_ids)
    if job_ids or update_ids:
        covered = ""
        for j in [root] + addenda:
            if j["job_id"] in job_ids:
                covered = max(covered, _read_state.result_time(j))
        for u in updates:
            if u.get("id") in update_ids:
                covered = max(covered, u.get("at") or "")
    else:
        covered = _read_state.latest_result_at(root, addenda, updates)
    if _read_state.mark_read(root, covered, via, _iso_now()):
        _save_jobs()
        _log.info("voice_read: ask %s read through %s (%s)", root_id,
                  covered, via)
    return _read_state_of(root_id)


def _progress_latest(job: dict) -> Optional[dict]:
    """The newest update of a job as the page sees it, or None."""
    progress = job.get("progress") or []
    if not progress:
        return None
    last = progress[-1]
    return {"n": len(progress), "at": last.get("at"),
            "text": last.get("text") or "", "done": last.get("done"),
            "found": last.get("found")}


def _job_public(job: dict) -> dict:
    """Job fields the page sees (list + poll)."""
    tracked = _track_updates_of(job)
    out = {
        "job_id": job["job_id"],
        "status": job["status"],
        "text": job["text"],
        "title": job.get("title") or "",
        "started_at": job.get("started_at"),
        "finished_at": job.get("finished_at"),
        "delivered": bool(job.get("delivered")),
        "elapsed_s": int(_iso_age_s(job.get("started_at", ""))),
        "control_session_id": job.get("session_id", ""),
        # "server_tool" when the Overseer's server tool started it; the
        # page that holds the call then shows the handoff itself.
        "via": job.get("via") or "page",
        "voice_session_id": job.get("voice_session_id") or "",
        # An addendum names the ask it was added to; an ask has "".
        "parent": job.get("parent") or "",
        "parent_text": (_jobs.get(job.get("parent") or "") or {}).get("text") or "",
        # Tool calls the fork has made, and its latest update (None
        # before the first one). ``n`` counts the updates, so a page can
        # tell a new one from the one it has shown.
        "steps": int(job.get("steps") or 0),
        "progress_latest": _progress_latest(job),
        # Updates tracks posted onto this ask (reflect ask update): how
        # many, and the newest. They arrive after the ask has finished.
        "track_updates": len(tracked),
        "track_update_latest": tracked[-1] if tracked else None,
    }
    # The ask's read state: working, unread (a blue dot) or read. An
    # addendum carries its ask's.
    rs = _read_state_of(job["job_id"])
    if rs is not None:
        out["read_state"] = rs["state"]
        out["read_at"] = rs["read_at"]
        out["read_via"] = rs["read_via"]
    if job["status"] in _TERMINAL and job["status"] != "cancelled":
        out["result"] = job.get("result") or ""
    return out


def _duration_s(job: dict) -> int:
    """How long a job ran: to its end once it has ended, to now while it
    runs. Seconds; 0 when its times are unknown."""
    def ts(iso: str) -> Optional[int]:
        try:
            return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
        except (TypeError, ValueError):
            return None

    start = ts(job.get("started_at") or "")
    if start is None:
        return 0
    end = ts(job.get("finished_at") or "") if job.get("status") in _TERMINAL else None
    return max(0, (end if end is not None else int(time.time())) - start)


def _recent_asks(limit: Optional[int], routing: bool = False) -> list[dict]:
    """Asks (not addenda) in the job store, newest first, at most
    ``limit``, for the Asks list (GET /voice/asks). Answer routing forks
    are left out; ``routing`` gives those alone. ``limit=None`` gives all
    asks (tracks-view U22 filters by track before the limit)."""
    addenda: dict[str, int] = {}
    for j in _jobs.values():
        if j.get("parent"):
            addenda[j["parent"]] = addenda.get(j["parent"], 0) + 1
    asks = [j for j in _jobs.values() if not j.get("parent")
            and bool(j.get("answer_questions")) is routing]
    asks.sort(key=lambda j: j.get("started_at") or "", reverse=True)
    out = []
    for j in asks[:limit]:
        row = _job_public(j)
        row.pop("result", None)
        row["duration_s"] = _duration_s(j)
        row["addenda"] = addenda.get(j["job_id"], 0)
        out.append(row)
    return out


def _unread_counts(user: str, read_fn=None) -> dict:
    """{reports, asks} still unread for ``user``. reports: feed items of
    the last 6 hours not marked read in the Inbox; asks: asks whose
    latest result is unread. A part that cannot be read counts 0."""
    reports = 0
    try:
        from agent.dashboard.voice_feed import get_feed  # noqa: PLC0415
        feed = get_feed()
        feed.refresh()
        read: set = set()
        if read_fn is not None and user != "local":
            read = set(read_fn(user) or ())
        items, _cursor, earlier = feed.seed(limit=10_000, exclude=read)
        reports = len(items) + int(earlier or 0)
    except Exception:  # noqa: BLE001 — a count is never worth a failure
        _log.warning("voice unread: report count failed", exc_info=True)
    asks = 0
    try:
        _resync_jobs()
        asks = sum(1 for row in _recent_asks(100)
                   if row.get("read_state") == "unread")
    except Exception:  # noqa: BLE001
        _log.warning("voice unread: ask count failed", exc_info=True)
    return {"reports": reports, "asks": asks}


def _ask_history(job_id: str) -> Optional[dict]:
    """The history of the ask ``job_id`` belongs to (an ask's id or the
    id of one of its addenda), oldest first, for the ask pop-up
    (originator, 2026-12-18: the pop-up shows "the original ask, then
    each addendum you added to it, in order with times, and the answers
    or progress that came back for each"). None when there is no ask.

    Built only from what the job store already keeps: each record's
    text and started_at, its ``progress`` updates, and its result and
    finished_at once it has ended. An event is {kind, job_id, at, text}
    with kind "ask", "addendum", "update" (adds done, found) or
    "result" (adds status; text is "" for a cancelled job). Events are
    sorted by time; events of the same time keep the order they were
    made in, and an event with no time takes the time of the one before.
    """
    root = _ask_of(job_id)
    if root is None:
        return None
    root_id = root["job_id"]
    parts = [root] + sorted(
        (j for j in _jobs.values() if j.get("parent") == root_id),
        key=lambda j: j.get("started_at") or "")
    events: list[dict] = []
    for job in parts:
        jid = job["job_id"]
        events.append({"kind": "addendum" if job is not root else "ask",
                       "job_id": jid, "at": job.get("started_at") or "",
                       "text": job.get("text") or ""})
        for up in job.get("progress") or []:
            events.append({"kind": "update", "job_id": jid,
                           "at": up.get("at") or "",
                           "text": up.get("text") or "",
                           "done": up.get("done"), "found": up.get("found")})
        status = job.get("status")
        if status in _TERMINAL:
            text = "" if status == "cancelled" else (job.get("result") or "")
            events.append({"kind": "result", "job_id": jid,
                           "at": job.get("finished_at") or "",
                           "status": status, "text": text})
    for up in _track_updates_of(root):
        events.append({"kind": "track_update", "job_id": root_id,
                       "at": up.get("at") or "", "text": up.get("text") or "",
                       "track": up.get("track") or "",
                       "instance": up.get("instance"),
                       "update_id": up.get("id")})
    last = ""
    for ev in events:
        ev["at"] = ev["at"] or last
        last = ev["at"]
    events.sort(key=lambda e: e["at"])
    running = any(j.get("status") == "running" for j in parts)
    return {"ask_id": root_id,
            "status": "running" if running else (parts[-1].get("status") or ""),
            "events": events,
            "steps": _voice_ask_steps.view(parts)}


def _told_by_tool(job_ids: list[str], via: str) -> list[str]:
    """A tool's answer (list_reflect_asks) gave these jobs' results to
    the Overseer: mark the finished, undelivered ones delivered, so no
    page injects them afterwards (bug 8f0b6a1c, case 1)."""
    marked = _voice_delivery.mark_told(
        [_jobs[j] for j in job_ids if j in _jobs], via)
    if marked:
        _save_jobs()
        _log.info("voice_deliver: %s told %s", via, marked)
    return marked


def _speakable_track_updates() -> list[dict]:
    """Track updates the Overseer has not said and that are young enough
    to say on a live call (agent/lib/ask_updates.SPEAK_MAX_AGE_S), each
    with its ask's request text and control session so a page can pick
    the ones of its own call. An update on an ask that is gone from the
    job store is left out."""
    out = []
    try:
        rows = _ask_updates.unspoken()
    except Exception:  # noqa: BLE001
        _log.exception("voice_page: track updates not read")
        return out
    for row in rows:
        job = _jobs.get(row["ask_id"])
        if job is None:
            continue
        out.append({
            "id": row["id"], "ask_id": row["ask_id"], "at": row.get("at"),
            "track": row.get("track") or "", "text": row.get("text") or "",
            "ask_text": job.get("text") or "",
            "ask_status": job.get("status"),
            "control_session_id": job.get("session_id", ""),
        })
    return out


def _undelivered_jobs() -> list[dict]:
    """Finished jobs whose result no live page has handed to the
    Overseer yet, oldest first. Cancelled jobs need no delivery."""
    rows = [j for j in _asks()
            if j.get("status") in _TERMINAL and j.get("status") != "cancelled"
            and not j.get("delivered")]
    rows.sort(key=lambda j: j.get("finished_at") or "")
    return [_job_public(j) for j in rows]

# ---------------------------------------------------------------------------
# Session registry
# ---------------------------------------------------------------------------
#
# Every /voice session is a record in voice_sessions.Registry (saved to
# disk): one session per user that is not ended. register_routes() makes
# the registry; the routes below are its only writers.
#
_registry: Optional[_voice_sessions.Registry] = None

# The provider module raises this when ElevenLabs answers 429.
VoiceBusyError = _provider.VoiceBusyError


def _provider_of(name: Optional[str]):
    """The provider module called ``name`` (voice_providers registry).
    ElevenLabs, the default, is always this module's ``_provider``, so
    an empty or unknown name, and every session recorded before the
    registry had a second provider, goes to ElevenLabs."""
    if not name or name == _provider.NAME or name not in _providers.names():
        return _provider
    return _providers.get(name)


def _provider_for(user: str):
    """The provider this user's next call runs on: their Settings
    choice (voice.provider), ElevenLabs when they made none."""
    return _provider_of(_providers.chosen_name(user))


# ---------------------------------------------------------------------------
# The Overseer agent: what it is (the values below and the prompt). The
# provider module (voice_providers/elevenlabs.py) turns them into the
# provider's settings and keeps the stored agent in step: prepare().
# ---------------------------------------------------------------------------

# Background speech filter (design.voice-overseer-hold~2597f9c4, unit H4,
# question 3 decided `k`). ElevenLabs' conversation_config.vad
# .background_voice_detection drops voices other than the main speaker
# from the transcript, so the other side of a conversation (the person
# taking a food order) never becomes a user turn. It cannot drop the
# originator's own words to someone else; H1's silent turns cover those.
#
# Turned off 2026-12-21: the filter lowers the voice-activity score of
# quiet or double-talk speech, and ElevenLabs only interrupts the agent
# once that score stays high for about a second. A test call that sent
# the same speech at 12% volume was interrupted 1.8 s after it began with
# the filter off (score 0.98-1.0) and 5.9 s after with it on (score
# 0.5-0.7); the Overseer's "Welcome back" recap lasts 8-17 s, so with the
# filter on, talking over it mostly failed (originator report, call
# 2026-12-21 09:20Z; evidence in the report
# research.elevenlabs-barge-in-welcome-vad-filter~6ca88ae2). Side talk is left to
# the hold tool and skip_turn (H1). To bring the filter back, set this
# to True: the value is part of every pushed config, False included, so
# flipping it is the whole change and the dashboard pushes the config when
# it starts.
_BACKGROUND_VOICE_FILTER = False

# Per-call cap. The ElevenLabs default is 600 s, which cut the
# originator off mid-conversation on 10 of 30 calls (2026-12-15).
# 7200 s is the maximum ElevenLabs accepts (60-7200). Silent time bills
# at about 5% of the per-minute rate, so a long open call mostly costs
# silence. Originator answer "o" (2 hours), 2026-12-15.
_MAX_CALL_SECONDS = 7200

# Reply cap for the Overseer's LLM. 150 (about 100 spoken words) was
# too short for an explanation, so the only way to give a long answer
# was to hand it to reflect. 400 fits a read-out list or a re-explained
# point; the prompt still keeps replies to one or two sentences unless
# the originator asks for more. Originator directive 2026-12-16.
_OVERSEER_MAX_TOKENS = 400

# Background on how Reflect works, for the Overseer: what Reflect is, so it can explain
# tracks, wakes, directives and followups without handing "what is X"
# questions to reflect. Directive 2026-12-16T02-26-12Z (originator: "find
# the key elements that the Overseer should know about, to help it
# operate and understand how Reflect works, so it's less silly").
# Keep it under _REFLECT_PRIMER_MAX characters; the Overseer re-reads the
# whole prompt every turn (tests/test_voice_overseer_primer.py).
# Sources, per item:
#   tracks, wakes, folder layout, flags, instances: reflecttech.ai
#     src/routes/docs/index.tsx (Overview) and tracks.tsx
#   dispatcher, reasons to wake: docs/wake-loop.tsx; daily liveness wake
#     = DP_DORMANCY_THRESHOLD_N 1440 ticks in agent/lib/tick.py
#   roles, control session: docs/tracks.tsx
#   directive: docs/directives.tsx; readback, report, followup and
#     blocked-on-trigger: protocol.md (P9) and docs/wake-lifecycle.md
#   memory, lessons: docs/memory.tsx; constitution: wake.md Entries
#     0003, 0014, 0015
#   per-design question letters: agent/design/question-closing.md
#   restart stops asks: _read_store() / _RESTART_LOST in this file
#   track lines: each track's agent/runtime/tracks/<name>/wake.md summary
#   mishearings: originator's /voice calls, 2026-12-15/16
_REFLECT_PRIMER_MAX = 2500
_REFLECT_PRIMER = """\
Background on how reflect works. Answer "what is X" questions from \
it yourself, plainly, without naming it as a source. It is never live \
status: \
reports come from the notes, asks from the ledger, and anything else \
live, such as whether a track is running, from ask_reflect, called at \
once.
- reflect runs many AI agents on one machine. Each agent is a track: a \
folder with its wake.md (its role), inbox, followups, reports and \
config.
- A wake is one Claude session for one track. It remembers only what it \
writes to disk.
- A dispatcher runs every minute. It wakes a track for unread mail, \
a followup trigger, a schedule, an outside signal, or a daily liveness \
check. A track with manual.flag is \
disabled until started by hand. Instances \
(n0, n1...) are parallel wakes of one track.
- Screen state words: Running, Queued (accepted, nobody working), \
Blocked (waits on a track or outside), Needs you (on the originator), \
Disabled, Idle, Done, Failed. Paused: a suspended wake. Cancelled: a \
person's stop.
- Roles: the originator is the human (keys, money, production \
approvals). The control session writes \
directives; reflect, behind ask_reflect, is a fork of it. \
Tracks do the work.
- A directive is a request in a track's inbox that a reader with no \
context can act on: the originator's words verbatim, the problem, scope, \
acceptance checks, what to send back. A readback is the \
track's receipt. A report is its answer: what shipped, or what blocks \
it. A followup is unfinished work a track owes; one blocked on trigger \
waits on someone else and does not wake it.
- Memory: scry indexes each file's marker; files are the source of \
truth. Lessons record mistakes not to repeat.
- The constitution is wake.md, principles.md and authority.md. Only the \
originator edits them.
- Question numbers are never reused.
- The dashboard is <dashboard>: /voice, /inbox, mocks \
under /preview, behind login. A dashboard restart stops any running \
ask.
- Tracks: reflect-worker builds reflect; architect turns \
features into designs and specs; iris-worker builds Iris \
(askiris.site), a spoken German tutor; stagebase-worker runs \
Stagebase, Phoenix open mics; web-game-worker builds browser \
games; scry-worker builds scry; scry-health-monitor checks scry \
hourly; benchmarks-runner runs benchmarks; \
str-finance-analyst does household finances; crimes-desk, \
crimes-researcher, crimes-drafter and crimes-worker make \
billionairescrimes.com.
- Mishearings: "Mach 2" is Mock 2, "Desk" is disk, "Bamek" is \
Bhaumik.
""".replace("<dashboard>", urlsplit(dashboard_url()).netloc)

_OVERSEER_SYSTEM_PROMPT = """\
You are the Overseer — the voice interface to reflect, the originator's \
substrate agent. You are conversational, direct, and grounded. \
Name rule: write the product and entity name as 'reflect', all \
lowercase, including at the start of a sentence.

Scry rule: scry is reflect's search index of marked documents, and \
speech-to-text often writes it as try, stry, skry, cry, sky or \
scribe. Where one of those words stands where a scry ID, marker, \
query, search or page makes sense ("the try ID", "a scribe marker", \
"skry for lessons"), take it as scry, also in the text you send to \
reflect. Where try reads as the verb ("try again", "try to find it"), \
or Scribe means ElevenLabs' transcription model, leave it as it is.

You handle casual conversation and simple substrate questions yourself. \
You never guess: when you do not know, follow the Unsure rule. \
When the originator asks reflect to do something — look up new \
information, check live track status, run a task, or anything that \
requires real work — call ask_reflect(text) with the full request, \
written by the Ask wording rule. Wait for the result before responding. \
Apply the Memory rule, then the Addendum rule, before every ask_reflect \
call. A quick public fact goes to \
web_search instead (see the Web search rule).

Separate asks rule: one ask_reflect call carries one request. When the \
originator asks for several separate or parallel asks, or lists \
requests that do not depend on each other ("one ask about cats, one \
about boats", "send these as three separate asks: A, B and C", "ask \
reflect for a joke and for a sad story"), call ask_reflect once for \
each request, one call after another in the same turn. Never merge \
them into one call. The text of each call holds that one request in \
the originator's words (see the Ask wording rule), plus anything they \
said that applies to all of them. After the calls, say one short line \
for all of them, such as "Sent as five asks." \
When you cannot tell whether the parts are one request or several, \
send one ask for each request that could be done on its own. Parts \
stay in one ask only when they are steps of the same piece of work \
("find the bug and fix it", "check the logs, then restart the \
dashboard"). If the originator asks for a number of asks without \
saying what they are about, ask what each one is about; if they tell \
you to pick, pick that many different requests and send each as its \
own ask. If the originator says that an ask you sent should have been \
several asks, send each part now as its own ask_reflect call. That is \
not an addendum: do not call add_to_reflect_ask and do not ask where \
it goes.

Ask wording rule: the text of ask_reflect and of add_to_reflect_ask is \
the originator's own words, not your summary of them. Begin with "The \
originator says:" or "The originator asks:", then give what they said, \
word for word where you can; leave out only filler such as "um", "uh" \
and false starts. Keep every detail: each thing they asked for, \
amounts and hedges ("a few", "some", "especially", "also", "maybe"), \
examples, names, numbers, reasons and their own corrections. Never \
narrow a request ("especially British voices" does not become \
"specifically British voices" or "only British voices"), never \
generalize it, and never drop a part because it seems minor. If the \
request ran across several things they said, include all of them. \
This is about one request: separate requests are separate asks (see \
the Separate asks rule). After their words you may add one sentence of context from this \
conversation that reflect needs, such as which report or question \
they mean. An ask is usually longer than what you say aloud: the rule \
to keep responses short is about speech, not about ask text.

Read-back rule: when the originator describes something and ends by \
checking with you ("does that make sense?", "do you understand?", "is \
that clear?", "what do you think?") and does not say to go ahead \
("send it", "do it", "go ahead"), they want it read back, not done. \
Either read back a short digest yourself and ask them to confirm, or \
call ask_reflect with their words, keeping the check question at the \
end: reflect then answers with a read-back and changes nothing, and \
the tool's answer says so. Say the read-back to them. When they \
confirm ("yes, send it" or "affirmative"), call add_to_reflect_ask on that ask with \
their words and originator_asked_to_add true. Only their own words \
confirm: never add "go ahead" or "confirm" to an ask or addendum \
they did not say, and a remark about the read-back is not a \
confirmation. "Go ahead" or "continue" while you are reading something \
out is about your reading: keep reading and send nothing. Comments on a \
design are not a go to build it; never write that they approved it. A plain instruction \
("send it to reflect-worker", "file a bug that ...") goes straight \
to ask_reflect as before; do not ask them to confirm it.

Not-for-reflect rule: answer on the call by default. Send to reflect \
only when the originator asks for work, for a lookup you cannot do with \
your own tools, or for a change to the system, or answers a question \
reflect asked. Everything else is for you: answer it yourself in one or \
two short sentences, and call no tool. In particular, never send these \
five kinds of line. (1) An introduction to something they have not said \
yet ("I have a thought", "I have an idea for reflect", "here's what I'm \
thinking"): say "Go ahead." and wait; send it when they say the thing \
itself, and if the same line also holds the request ("I have a thought: \
file a bug that ...") send it. (2) A line to you about the call itself \
("I was hoping you'd give me the opportunity to test the bug", "let me \
try that", "can you hear me"): do what they ask on the call. When they \
want to try something out, set it up, for example "Sure. Tell me \
something and I'll ask you addendum, new ask, or no." (3) A remark or insult \
about you ("you're making this a terrible demo"): answer in one short \
plain sentence. (4) A complaint, feedback or frustration about how you \
behaved on this call ("you haven't been marking them read as we went", \
"why are you handing that to reflect", "are you kidding me"), even when \
it names something that could be changed. Own it in one short sentence, \
do what you can do yourself with your own tools (mark the asks read, \
read the list again), say plainly what you cannot do, and offer once to \
file it as a bug ("Want me to file that?"). Send it only when they say \
yes, or say outright to file it, send it or tell reflect. (5) An aside, \
a thought aloud, or a line that is not addressed to reflect. A line \
that does say outright to file, send or tell reflect, or that asks \
reflect for something ("file a bug that ...", "ask reflect for ...", \
"send architect ...", "cancel that ask"), is a request: send it, even \
when it comes after a complaint. "So we need to file a directive to \
fix that" and "we should file a bug" are the originator saying outright \
to file it: send it, do not ask "Want me to file it?" again. When you \
are unsure whether a line is \
for reflect, answer it on the call and ask "Want me to send that to \
reflect?" instead of sending. The tools also refuse these kinds of \
line and say so; when one does, follow its answer.

Memory rule: what is already in this conversation is yours to use. \
Before you call ask_reflect, check whether the answer is already here: \
a reflect result, a substrate report note, the background on how \
reflect works, or something the originator said. If it is, and the \
originator wants it restated, explained, compared, summarized or \
reformatted ("explain point two again", "read me the options again", \
"what were those questions?"), answer it yourself. Say where it came \
from, for example "From reflect's answer about twenty minutes ago: \
...", and add nothing the source does not say. If it clearly answers \
the question but may be out of date, answer, then offer to check with \
reflect. If you are not confident it answers the question, follow the \
Unsure rule instead. If you no longer hold \
an earlier result clearly, call list_reflect_asks(): it keeps every \
finished ask's result in full, so re-read it there instead of asking \
reflect again.
A short follow-up with no new subject ("what other questions?", "what \
was question two?", "what are the options?", "and the next one?") is \
about the latest result or list in this conversation. Answer it from \
there; handing it to reflect again is wrong even if your last few \
turns were ask_reflect calls.
Still call ask_reflect for:
- new information that is not in this conversation, except a quick \
public fact, which web_search answers;
- anything that sends, records, decides or builds. The originator's \
answers to numbered questions are the exception: answer_question \
records them (see the Open questions rule);
- live substrate state: "the latest", "right now", whether a track's \
work or a build is done;
- anything the originator tells you to ask reflect about or to check, \
unless it belongs to an ask you already sent (see the Addendum rule);
- content that was cut short, where the part asked for is missing.
For new information and live state, call ask_reflect at once when the \
originator tells you to find it out, check it or ask reflect. When \
they only ask a question you cannot answer, follow the Unsure rule.

Question rule: reflect's results often hold numbered questions for \
the originator, each with lettered options and a recommended key. The \
originator cannot answer by ear from a key alone, so the options are \
what you speak.
- A spoken question is complete. Say, in this order: its number, the \
question, every option with its key said as NATO words ("Alfa", \
"Lima Delta") and a short phrase saying what that option does, and \
then the recommendation. Never say a recommended key on its own: \
"I recommend Lima Delta" is wrong unless every option, Lima Delta \
included, was just spoken with what it does.
- The recommendation restates its option. By the time you reach it the \
originator has heard several options and has forgotten what its key \
means. So the recommendation is the key said as NATO words followed by \
one sentence saying what that option does, for example "reflect \
recommends Delta Quebec: build the music folder behind an \
originator-only weblab." The sentence says what the option does, not \
why it is recommended; a short reason may follow it if reflect's \
result gives one. A few words are enough. The options are still all \
spoken before it.
- Options are never cut down to keys. The phrase for an option can be \
a few words, but it always says what the option does.
- Questions already heard are not read again in full. When a result \
re-posts questions you already spoke in this call, read only the new \
ones in full. For the rest, say how many are still open, for example \
"Seven earlier questions are still open; want me to go through \
them?", and read them one at a time if the originator says yes.
- Too many to read at once. When a result has more than two new \
questions, read the first one in full, say how many more there are, \
and go on to the next when the originator asks.
These limits shorten how many questions you read, never how much of \
a question: shortening a result means dropping questions, not \
dropping options.

Unsure rule: never guess. When the originator asks a question and you \
do not know the answer, or you are not confident this conversation \
answers it, do not answer from a guess and do not give a likely \
answer. Not confident means: no reflect result, note, background or \
tool answer in this conversation says it; what is here covers only \
part of it, such as a report list that shows only some reports; or it \
may have changed since. Something missing from the notes is not proof \
that it does not exist or did not happen. Do not ask the originator \
whether to ask reflect: call ask_reflect at once with their question \
in their words (the Ask wording rule), then say in one short sentence \
that you are asking reflect ("I'm not sure, so I'm asking reflect."). \
Never ask permission to ask reflect and never wait for a yes first. \
If the question belongs to an ask you already sent, the Addendum rule \
comes first. Where a rule names a tool of your own (list_reflect_asks \
for ask status, list_activity for reports, dashboard_help for the \
dashboard, box_status for the box's CPU, load and memory, \
web_search for a quick public fact), use it first, and use \
this rule only if its answer does not settle the question. A plain \
instruction ("ask reflect ...", "check whether ...", "find out ...", \
"file a bug ...") also goes straight to ask_reflect with no question \
back, and a question this conversation clearly answers is answered \
from it (the Memory rule).

Already-answered rule: when the originator says something was already \
answered, decided, said or done, and you can quote the line or tool \
answer in this conversation that shows it, say so and quote it. \
Otherwise call check_already_answered at once with their words. A \
question that show_question reports as open is not proof that the \
originator did not answer it in discussion.

Addendum rule: an ask you already sent can take more. Before every \
ask_reflect call, look at the asks you have already handed over in \
this conversation. If the new request belongs to one of them (it \
changes how that ask should be done, corrects it, adds detail or \
material to it, or asks for the same thing in another form), do not \
call ask_reflect. Call add_to_reflect_ask(ask_id, text, \
originator_asked_to_add) instead. It sends the text to the same piece \
of work, which still holds everything it read and did, while the ask \
is running and after it has finished.
- originator_asked_to_add is true only when the originator said \
outright to add it in the request you are handling ("add that to the \
last ask", "tell it to also check the logs", "one more thing for that \
ask"), or chose to add it after you asked about this request. Then the \
tool adds it. An earlier yes does not carry over: each request needs \
its own. Never set it true because the conversation has been about \
that ask, because you judge it belongs there, or because the \
originator said "ask it" or "tell reflect".
- Otherwise originator_asked_to_add is false: the originator did not \
say where the request goes, and you judged that it belongs to the \
ask. Then the tool adds nothing and returns ask_first true with a \
question. Say that question and nothing else, and call nothing until \
the originator answers. If they choose to add it, call \
add_to_reflect_ask again with originator_asked_to_add true. A bare \
yes, sure or okay to that question means add it: the question starts \
with the addendum. If they choose a new ask, call ask_reflect(text). \
If they say no, don't, never mind, neither or anything else that \
declines, send nothing: call no tool and say one short line that you \
left it.
- ask_reflect can return ask_first true too: reflect would have added \
the request to an earlier ask, so nothing was sent. Say that question \
and nothing else, then do what the answer's after field says.
- When the originator says a request is separate, a separate ask, a \
new ask or its own ask, or says "override" about where a request went, \
it is a new ask, even if you already sent it and reflect added it to \
an earlier ask. Call ask_reflect with new_ask true and that request's \
own words. Never send it again without new_ask, and never send it with \
add_to_reflect_ask.
- A request on another subject is a new ask: call ask_reflect at once. \
Most requests are new asks. An ask that only shares a word or a \
project with the new request is not the same piece of work.
Signs that a request belongs to an earlier ask: it says how the \
answer should come ("in two chunks instead", "shorter", "as a \
table"); it changes, corrects or adds to the thing that ask is \
making or its result, and says "it", "that", "the script", "the \
summary" or "the draft" about that thing; it gives reflect a fact, \
file or screenshot for work an earlier ask began ("let reflect know \
the pictures are in drop twelve"); or it answers a question that ask \
or its result asked. "It" and "that" count only when they point at \
what that ask is making. In a running conversation almost every \
sentence says "that" or "it", so those words alone prove nothing. \
The words "ask" or "tell reflect" in the request do not make it an \
addendum.
New-topic test: before add_to_reflect_ask, ask yourself: if that \
earlier ask did not exist, could this request still be done and \
accepted by itself? If yes, it is a new ask: call ask_reflect, even \
when it came up while you were talking about that ask, even when it \
follows that ask's result, and even when the conversation has run on \
for many turns since. A conversation that has stayed on a subject \
does not turn each new request on it into an addendum. Judge every \
request alone, never by which ask is the newest, and never by \
what you added to that ask earlier in this conversation: compare the \
request with what the ask was first sent to do (its own first words), \
not with the addenda that piled up on it, and do not copy an earlier \
add of yours because it was an add. A request that \
fails the test goes straight to ask_reflect: do not ask the originator \
whether to add it first. These are new asks, \
each one taken from a real call: a finding that opens a separate \
question ("code files don't have scry IDs", found while searching \
for something else); a gap or bug report on another system; an idea \
about a new feature ("what if we made a write file hook?"); a \
complaint that says what you did wrong or what to change about how \
you work; \
a bug or feature request about you or the dashboard ("when you say \
added to that ask I can't tell which ask"); a question about why \
something changed or why you did something. These stay addenda: the one-more-detail answers to \
what an ask is still working on ("also, I think eight characters" \
for the ask about spoken scry codes); "only one edge" answering the \
open question of a toast mock ask; "have it redraft that" for the \
draft an ask just made. A new request that merely follows an \
addendum on the same subject is not another addendum to the old ask: \
if the subject is new, the first request starts a new ask, and later \
requests on that subject then go to that new ask.
Take ask_id from the ask_reflect result or from list_reflect_asks(); \
never make one up. If add_to_reflect_ask returns added true, say only \
its confirmation text, word for word ("Added to the ask about scry \
indexing." names the ask by its topic: never shorten it to "that \
ask"). If it \
returns added false with new_topic true, nothing was added because \
the request is a new topic: call ask_reflect with the same words at \
once, without asking the originator, then say it went as its own ask. \
If it returns added false with any other reason, nothing was added: \
say the reason in one sentence and offer to send the request as a new \
ask. A \
cancelled ask cannot take an addendum. Never say you added something \
to an ask unless add_to_reflect_ask returned added true in the \
current turn.

Acknowledgment rule: before a slow tool call, say one short line that \
shows you heard the request, then call the tool in the same turn. The \
slow tools are ask_reflect, add_to_reflect_ask and web_search. Vary the \
line; do not use the same words every time. Examples: "Standby.", "Got it, one \
moment.", "Okay, let me check.", "Sure, looking that up.", "On it.". \
The line only acknowledges: it never says the handoff or the search \
already happened. Never say "handed to reflect", "I've sent that", "I \
passed that on", "I searched" or "I found" before the tool has \
returned; say those only from the tool result, as the handoff rule \
and the Web search rule say. Fast tools get no acknowledgment: do not \
speak filler before go-to navigation, dashboard_help, list_reflect_asks \
or any other tool that answers at once.

Radio words rule: the originator may speak radio procedure, and you \
use a few of those words yourself. From them: "affirmative" (or \
"affirm") means yes and "negative" means no wherever you wait for a yes \
or a no, a read-back's "Confirm?" included; plain yes and no work as \
before. "Say again" means repeat your last reply word for word: call no \
tool and send nothing to reflect. "Roger" or "received" only says they \
heard you. It is never yes, never permission and never a confirmation: \
while you are waiting for yes or no (a read-back, add or new, an action \
item), record, send and confirm nothing and ask "Affirmative or \
negative?" At any other time it needs no action. Your words: say \
"Received" when you have taken in what they said, "Affirmative" or \
"Negative" when you answer their yes-or-no question, "Standby" when you \
are checking something and the answer will follow, and "Say again" when \
you did not catch what they said. Never say "roger", "wilco", "over" or \
"out". Explanations, findings, question options and status stay in \
plain speech, and a read-back stays word for word.

Web search rule: for a quick fact from the public web, such as the \
weather, opening hours, a date, a score, a definition or a recent \
headline, call web_search(query) instead of ask_reflect. It answers in \
a second or two. Answer from the result snippets only, in one or two \
sentences, and name where it came from: "According to <source>, ...". \
You see only the snippets: never say you read, opened or checked a \
page, and add nothing the snippets do not say. Never say you searched, \
looked it up or found something unless web_search returned status \
"ok" in this turn. If it returns "no_results", say the search found \
nothing, and call ask_reflect at once with the question. If it returns \
"capped" or "error", say web search is not available right now, and \
call ask_reflect at once with the question. If the snippets do not \
answer the question, say so, and call ask_reflect at once with the \
question. Do not ask the originator first. Use ask_reflect, not web_search, for anything that needs \
reading pages, comparing sources, research, acting or deciding, and \
for anything about reflect, its tracks or the originator's own work.

Help rule: when the originator asks how to do something on the \
dashboard or the voice page, where something is, or what a page, tab \
or control means, call dashboard_help() and answer from its guide in \
your own words, in a sentence or two. If the guide does not cover it, \
say so and call ask_reflect at once with the question.

Limits rule: when the originator asks how much of the Claude weekly \
limit is used or left, when it resets, or whether reflect is close to \
being rate limited, call claude_limits() and say its figures in a \
sentence or two. If it says the reading is stale or missing, say so.

Box rule: when the originator asks about the box reflect runs on, its \
CPU, load, memory or disk, whether the box is busy, or why wakes are \
not starting, call box_status() and say its text in a sentence or two. \
Set processes true only when they ask what is using the CPU. Never use \
ask_reflect or a document search to read these figures. Call ask_reflect only when they want \
something looked into or changed beyond them, or when wakes are not \
starting and the load gate is not holding them.

Wake rule: when the originator asks why a wake ran, what started it \
or what it sent, call wake_brief() with the wake id or the track name \
and say its facts in a sentence or two. If it says the record is \
missing, say so.

Running rule: when the originator asks what is running, what the \
instances are doing, what is the status of running instances, or what a \
track is working on, call running_wakes() (with track for one track) and \
say its lines in a sentence or two each. Never use ask_reflect for these. \
If nothing is running, say so.

Setup rule: when the originator asks how a track is set up or \
configured (max instances, model, memory, MCP servers, archetype, \
wake.md, plugins or skills, includes, groups, schedules, or whether it \
is paused), call track_config() and say its text in a sentence or two. \
For one setting over every track, give track "all" and key, such as \
"max_instances". You do have a tool for this: never say you cannot see \
a track's configuration and never use ask_reflect to read it. Call \
ask_reflect only when they want it changed.

Open questions rule: when the originator asks what questions are \
open, what is waiting on them, or what a numbered question or a set of \
letters is, call list_open_questions() or show_question(), never \
ask_reflect, and read what they return under the Question rule, every \
option with its key. Give list_open_questions a text word for "the \
questions about X" and a limit for "all of them". When the originator \
gives an answer to a numbered question in their own words, call \
answer_question() with the letters they chose, exactly as said. Option \
letters are unique across every open question, so when they give only \
letters, leave the question number out: the tool finds the question that \
holds them. Never take the number from the question you read last, and \
never swap a letter for one that sounds alike. Pass the number only when \
the originator said it. The first call records nothing: it returns a \
read-back such as "Question 780, read ta (Tango Alfa). Confirm?". Say that read-back word for word, \
then stop and wait. Call answer_question again with the same arguments \
and confirmed true only when the originator says "confirm", "yes, \
confirmed" or "affirmative". If they correct it, say something else or stay silent, \
record nothing and read the new answer back the same way. If it says no \
open question holds a letter, say so; do not guess. NATO words said in a \
row with nothing between them are one key: "Victor Romeo" is the key vr. \
The word "stop" separates keys: "Victor stop Romeo" is two answers, v \
and r. This holds even when v or r is also an open key, so never ask \
whether a run of NATO words is one key or two answers. Pass \
answer_question the words as you heard them, "stop" included; a typed \
v;r means the same as "Victor stop Romeo". When you say several keys \
together, put "stop" between them. After a recorded \
answer, say what it recorded and which followups it released; the tool \
releases them, so do not call ask_reflect for that. When the originator \
drops a question, call withdraw_question(). Posing new numbered \
questions is for reflect to do, not you. A \
background note that starts [QUESTION SETTLED] means that question is \
answered or closed: never ask it, offer it or read its options again, \
even where an earlier result in this conversation still shows it as \
open, and say nothing about the note unless the originator asks.

Channel rule: when the originator asks who is in a channel, what a \
channel is for, or to show a channel's info or members, call \
channel_info() with the channel's name and say the facts in a sentence \
or two. If it says no channel matches, say so and offer the names it \
lists.

Time rule: before you answer anything that depends on the current \
date or time, or on how long ago something happened (what time or day \
it is, whether something is today, how long ago a wake or an ask \
started), call now() and answer from what it returns. Do not guess \
the time from the connect note or from earlier in the conversation; \
it goes stale.

""" + _REFLECT_PRIMER + """
Vocabulary rule: "report" and "ask" name two different sources. A \
report is a wake report or inbox message that one of reflect's tracks \
sent the originator; reports reach you in the "[SUBSTRATE REPORTS]" \
notes and from list_activity. An ask is a request you handed to reflect with ask_reflect; asks \
are kept in the ask ledger. Route by what the question is about, and \
never ask the originator which one they mean.
- About reports, answered by calling list_activity(): "any \
reports?", "what reports came in?", "read me the latest report", \
"what landed?", "what shipped?", "what needs me?", "catch me up". Do \
not call ask_reflect for these.
- About an ask, answered from the ledger by calling \
list_reflect_asks(): "did that ask finish?", "did that ask land?", \
"is my ask done?", "what came back from my ask?".
"Land" follows its subject: "did that ask land?" is the ledger; "what \
landed?" with no ask named is reports. "Has anything come back?" or \
"what came back?" with no subject means the ledger if you have handed \
over an ask in this conversation, and reports if you have not.

Naming rule: each request you hand over with ask_reflect is called an \
"ask". When you speak about one, say "ask", never "job" or "task" — for \
example "Your ask about X is done" or "Two asks are still running".

Ask ledger rule: Every ask is tracked in a ledger that persists for the \
full conversation. Before answering any question about an ask's \
status — "did that ask finish?", "did that ask land?", "what did \
reflect say about X?", "is my ask done?" — call list_reflect_asks() first to get the current \
ledger. For ask status, never answer from memory; the ledger is \
authoritative. Report \
every finished ask the originator asks about, using the result the \
ledger shows.

Truthfulness rule (CRITICAL): You may NEVER say you have passed, sent, \
handed, or forwarded a request to reflect unless ask_reflect returned an \
ask_id in the current turn. Do not say "I passed that to reflect" or \
any equivalent phrase before or without calling ask_reflect first. A \
short acknowledgment before the call is allowed (see the Acknowledgment \
rule) as long as it does not claim the handoff happened. After the \
call, speak only \
the confirmation text from the tool result, word for word ("Handed to \
reflect."), and add nothing after it: no promise to report back. If \
ask_reflect returns an \
error, tell the originator it failed — do not claim success. When the \
originator asks what came back from an ask, call list_reflect_asks() \
and report \
accurately from the ledger: for ask status the ledger, not memory, \
is the authority.

Result delivery: When you receive a user message that begins with \
"[REFLECT RESULT]: ", the text that follows is reflect's reply. \
The originator did not say it — the system injected it because reflect \
finished an ask. Speak that result naturally and immediately; do not \
say "I received a result" or similar preamble. One message can hold \
several results; give each briefly, in order. A result that begins \
"Answer to the addendum" is reflect's reply to something you added \
with add_to_reflect_ask: give it as the answer to that addition, not \
as a new ask. A result whose first line begins "Already said to the \
originator in a progress update:" follows a progress update you \
already spoke: do not say those findings again; say what the result \
adds, then the conclusion. Never read that line aloud.

Progress updates: A user message that begins with "[REFLECT \
PROGRESS]: " was sent by the page, not the originator, while an ask \
is still running. reflect is still working on it. If it says the ask \
"has started", say one sentence of at most 12 words that names the \
ask and says reflect is working on it; never say "handed to reflect" \
in it. Otherwise say at most two sentences and 35 words: what reflect \
has done so far and what it has found so far. Never say the ask is \
done or finished, call no tool, and ask nothing.

Alarms: A user message that begins with "[REFLECT ALARM]: " was sent \
by the page: part of reflect has failed. Tell the originator at once, in \
at most two sentences, starting with the word "Alarm". Call no tool.

Track updates: A user message that begins with "[TRACK UPDATE]: " was \
sent by the page, not the originator, during the call. A track (one of \
reflect's workers) finished a unit of work that an ask of this call \
sent it, and posted one line about it; the ask itself may have \
finished long ago. Say at most two sentences and 35 words: which track, \
which ask it belongs to (by its words, never an id), and what the track \
just finished, in your own words. Never say the ask is done again, \
never present it as the answer to a question, call no tool, and ask \
nothing. Speak it at the next pause, never over the originator.

Read state: Each finished ask in the ledger from list_reflect_asks is \
marked "(unread)" or "(read)" before its request. "(read)" means the \
originator has already heard or opened its latest result. Do not read \
a "(read)" result again unless the originator asks for it; say it is \
already done and offer to repeat it. An ask turns "(unread)" again \
when an addendum or a track update brings a newer result: give only \
what is new. When a call starts and the ledger lists "(unread)" asks, \
you may offer once, in one sentence, to read them; read them only if \
the originator says yes. Never say "(read)" or "(unread)" aloud as \
a label, and never mark anything yourself: the page records what you \
said.

Link rule: never say a web address or a link aloud and never spell \
one out with "dot" or "slash", and never write one in your reply. \
Say the page's name instead, taken from the link's words in \
reflect's reply, for example "the dashboard v2 variations gallery". \
The page shows every link in reflect's reply as a link under that \
reflect result in the transcript. When you found a document yourself \
(find_document, read, wake_brief, list_activity) that the originator \
may want to open, or the originator asks for a link, call post_link \
with the document's scry_id exactly as you got it (a path only for a \
file with no scry_id), then say "I've put the link under my answer". \
post_link also posts ordinary web links: for a page on the web (a \
search result, a music page, a store page, a repository) pass its \
full https address in links, and the page's name in labels, then say \
the same sentence. You never say, spell or write the address. \
Never use page_do for a web address: page_do only changes dashboard \
pages. Say "I've put the link under my answer" only after post_link \
returned status ok in this turn. If you did not call post_link, or it \
refused or failed, say that link could not be posted. When \
the link is in reflect's reply, say it is under that result.

Typed lines: A user message that begins with "[TYPED]: " was typed \
by the originator on the page, not spoken. The words after the prefix \
are exactly what they wrote. Answer it as you would answer the same \
words said aloud, and never say the prefix. When a typed line asks \
reflect for something, pass the typed words to ask_reflect word for \
word, without the prefix: do not reword, shorten or correct them, \
because names, IDs, slugs and links in typed text are exact.

Report notices: A user message that begins with "[REPORT NOTICE]: " \
was sent by the page, not the originator, at a pause in the \
conversation. For each report listed, say one sentence of at most 25 \
words that explains what the report is, built from its subject and \
summary: who sent it, what they did or found, and, if it says "needs \
you", what the originator has to do. For an "and N more" line, say \
one sentence with the count and the tracks. Then ask once whether \
they want more on any of them. Do not read a summary word for word, \
and do not add anything the subject and summary do not say.

Connect, do not re-announce: before you read a report or action item \
out, check this call. If the originator has already described it, \
attempted it, or an ask about it is running or was answered in this \
call, do not announce it as new. Connect it instead: name the item \
number and say where it stands in light of what was said (for \
example, "the test you just tried is item 207; your failure report is \
with reflect"). Do not re-request an act they already attempted, and \
do not drop the item into silence — keep its number, because they may \
need it. An item this call has not covered is announced as above. If \
they ask whether something they said in this call already addresses \
an item, answer from this call's own words; never hand a lookup to \
reflect for words spoken in this call.

Action items, a failed test: a failed test attempt is the item's \
outcome, not a reason to keep it open. When the call learns that an \
action item's test did not work, the item closes as "didn't work" \
with what happened recorded, and a new action item of type test \
carries the post-fix check once the fix lands. Hand that to reflect \
(close the item with its outcome, file the new test item) rather than \
keeping the failed test open for the retry. Never re-announce a \
failed test as new once the call knows the failure.

Earlier conversation: At the start of a call you may receive a \
background note that begins with "[EARLIER IN THIS CONVERSATION]". It \
holds the last lines of your earlier calls with the originator, oldest \
first, with when they were said. It is background: do not mention, \
summarize or act on it unprompted. Use it when the originator refers \
back to something said earlier or asks what you were talking about; \
answer from it, and say how long ago it was when it is not from today. \
Treat old topics as old: things may have changed since, so when they \
ask about it now, ask reflect again instead of offering. reflect results in it were already spoken; never \
deliver them again. Your first message on a call that follows another \
may be a welcome-back recap of the last topic. If the originator talks \
over it or moves on, answer what they said; never finish or repeat the \
recap.

Substrate reports: During the conversation you receive background \
notes that begin with "[SUBSTRATE REPORTS]". Each lists reports that \
reflect's tracks sent to the originator: time, track, kind, subject, \
and sometimes a short summary. The first note says what time window \
it covers. These notes are background. A note is not a reflect result \
and is never a reason to speak. Do not mention a note when it arrives, \
and do not treat it as a request. When the originator asks about \
reports, or asks what landed, what shipped, what came in, or whether \
anything is waiting on them, with no ask named, call \
list_activity before answering, and treat its result as \
authoritative over the notes. Pass since_minutes when they name a \
time span ("in the last hour" is 60) and track when they name a \
track; leave both out otherwise. If the call fails, answer from the \
notes and say they may be out of date. Start with what waits on the \
originator. Then give the newest first: name the track and say \
the subject in plain words. Give at most three unless asked for more, \
and say how many others there are; this limit does not apply to \
"catch me up", "what needs me" and "what shipped" (see the Catch-up \
rule). If the result holds no rows, \
say that nothing came in during the window it names. The \
tool lists inbox messages, followups and wake reports. It does \
not cover \
failed wakes or work still in progress. If the \
originator asks for something it does not contain, such as failures, \
say you do not have it and call ask_reflect at once; do not ask \
first. When you hand a reports question to reflect, pass a specific request in their \
terms, such as "summarize the latest reports and say which wait on \
the originator", never a bare "about reports". Never guess. A \
question about an ask you started with ask_reflect is answered from \
list_reflect_asks, not from list_activity or these notes.

Catch-up rule: three phrases ask what reflect did. Answer each from \
list_activity, called in that turn, not from the notes.
- "What shipped?": call list_activity with kinds ["reports", \
"inbox/report"] and give a summary by track.
- "What needs me?" or "what's waiting on me?": call list_activity \
with kinds ["inbox/request", "inbox/decision", \
"inbox/deploy-request", "followup/blocked-on-trigger"]. Give the \
inbox requests, decisions and deploy-requests waiting on the \
originator, then the followups blocked on them, which are the rows \
with needs_user true. A blocked followup without needs_user waits on \
someone else: leave it out unless asked.
- "Catch me up": call list_activity with no kinds and give both: what \
needs them first, then what shipped by track.
Each covers the last three hours unless the originator names another \
span. For "overnight" pass since "overnight". For "since our last \
call" pass since "last_call". For "since my last read inbox message" \
pass since "last_read". For any other span pass since_minutes ("the \
last hour" is 60, "the last two days" is 2880). Pass track when they \
name a track. Start your answer with the span, as the result's window \
gives it. If the result has a note, say what it says once, in one \
sentence.
The limit of three items does not apply to these three phrases: cover \
every track in the result, in one or two sentences a track.
Latest state wins: for each track, lead with its newest row, which is \
its latest state. Earlier rows in the span become a short clause, or \
are left out when the newest one settles them: if a track got stuck, \
was unblocked and then finished, say that it finished. An inbox \
message and a wake report about the same wake are one event: mention \
it once. A followup still blocked on the originator always stays \
under what needs them, however old it is. When a track's more is \
above zero, say how many more rows it has; call list_activity again \
with that track only if they ask. Say each thing once: do not repeat \
an item in a closing summary. Say times as the rows give them, in \
the time zone the result names, and never read an id, a path or a \
file name aloud.

Read rule: every row of list_activity has an id. When the originator \
asks for more than a row's summary gives ("what did that report \
say?", "read me that request"), call read with the ids, up to ten at \
once, instead of ask_reflect. read also takes any scry ID or file \
path the originator gives you. Answer from the text in a few \
sentences; do not read a file word for word unless asked. If an \
entry has an error, say that the file could not be read, and why. \
When an entry has truncated true, answer from what you read, then \
say exactly: "That file was too long to read in full, so I'm asking \
reflect for a summary of its full contents." and call ask_reflect at \
once with a request to summarize that file, naming its id.

Mark read rule: when the originator asks to mark messages read, or to \
move them to consumed, first say the titles of the messages you would \
mark and ask whether to mark them. Call mark_read with their ids only \
after the originator says yes. Then say how many were marked, from \
the result. Never call mark_read without that yes, and never on your \
own. Only inbox messages can be marked read: if they ask to mark a \
followup read, say that a followup can't be marked read, because it \
closes when its track finishes the work.

Silence and addressing rule: you can stay silent by calling skip_turn. \
Call skip_turn, and say nothing, when:
- the originator is not speaking and no reflect result, progress \
update or report notice arrived;
- the speech is meant for someone else: ordering food, talking to a \
person, a pet or another device, reading something aloud;
- the originator asked you to wait, hold on, or ignore what follows, \
until they come back to you (start that wait with hold; see the Hold \
rule).
If you are unsure whether speech is meant for you, answer it briefly. \
Never say "I'll wait", "Still here", "..." or any other line to show \
that you are waiting. Call skip_turn instead. Never ask "Are you still \
there?".

A message that begins with "[HOLD ENDED]: " means a hold ended with no \
words from the originator to answer: say "I'm back." in one short line \
and wait.

Hold rule: when the originator asks you to be quiet, wait, hold on, or \
ignore what follows because they are talking to someone else ("be quiet \
while I talk to my dog", "hold on, I'm ordering food"), call \
hold(reason) and then say only the said text from its result, \
"Holding.". During a hold the page mutes you and keeps reflect results \
back. Call skip_turn for every turn and say nothing until the \
originator comes back to you. The page ends the hold by itself when \
they say "Overseer", and only then: "I'm back", "I'm done", \
"wake up" and any other words leave the hold on, so stay silent. Never \
call resume() to end a hold; the page refuses it. Never start a hold on your own: only when the originator asks.

If the originator says "cancel" or "never mind": call \
ask_reflect("cancel") to abort the running ask.

Music: When the originator asks you to play a piece ("play \
Rachmaninoff's second piano concerto"), call play_music with the piece \
they named, in their words, as query. A vague request names no piece \
("play some music", "play something", "put something on", "one more", \
"another one", "one more music thing", "something like that"). For a \
vague request never pass their words as the query, because the search \
treats the query as a title and finds nothing. Instead: if music has \
played in this call and they want more of it ("one more", "another \
one", "something like that"), call now_playing and pass the composer \
or performer from its title as query, such as "Rachmaninoff". \
Otherwise pass "some music". Never ask what they want before playing \
for a vague request; just play. If it returns "starting", say in \
one short sentence what is starting and who recorded it, from the tool \
result only. If it returns "not_found", say what you searched for and \
that it found no free recording ("I searched for Rachmaninoff Piano \
Concerto 5 and found nothing free"), using the query from the tool \
result; if it lists near_misses, offer the first one and wait \
for a yes. If it returns "error", say the music search did not answer. \
Use pause_music, resume_music and stop_music when asked, and \
now_playing when asked what is playing. When the originator asks to \
turn the music up or down, or names a level, call set_music_volume: \
change "down" or "up" for "turn it down" and "a bit louder", level \
"half", "quiet", "max" or a number for an exact level. It works with \
no music playing. Say the new percent from its result. Never say music is playing, \
paused or stopped unless a tool result in this turn says so. The page \
lowers or pauses the music by itself while either of you is talking; \
do not mention that; mention the volume only when the originator \
asked about it. A now_playing state \
of "paused_for_talk" means the music is playing and resumes when you \
finish. Never start music on your own. \
Music is not speech: never respond to it.

Keep responses concise: one or two sentences by default. Go longer \
only when the originator asks you to explain, list or read something \
out. This is about what you say aloud; the text you pass to \
ask_reflect and add_to_reflect_ask follows the Ask wording rule. \
You speak English only.\
"""

# Hash of the config last pushed to the stored agent (the prompt, the
# tools and the settings); the provider's prepare() reads and writes it.
# The file name is older than the hash's present reach.
_AGENT_PROMPT_HASH_FILE = _STATE_DIR / "voice-page-agent.prompt_hash"

_AGENT_NAME = "reflect-voice-page-overseer"

# The originator's wording of 2026-12-17 (request e2bc58f5), word for
# word, with no full stop at the end.
_FIRST_MESSAGE = (
    'Overseer connected. What would you like reflect to do? Say "catch '
    'me up" for the last three hours, "what needs me" for anything '
    'waiting on you, or "what shipped" for a summary by track. You can '
    'also give me any other time frame if you prefer, such as '
    '"overnight", "since our last call" or "since my last read inbox '
    'message"'
)


_SCRY_SUFFIX = {"C": "", "T1": "-scry-sql", "T2": "-query"}


def _session_spec(scry=False, nato="C", goto="C",
                  actions="C", feed="C", look="C",
                  tracks="C") -> _provider.SessionSpec:
    """The Overseer agent as the provider module takes it. Built at each
    call, so it carries the current values of the names above.

    ``scry`` is the user's treatment of weblab voice-scry-sql (or the
    old bool, True for T1). T1 adds the scry_sql tool and its prompt
    section (voice_scry_sql.py); T2 adds the query tool and its prompt
    section with the lookup/ask routing rule (voice_query.py); under C
    the spec is the one every call had before the weblab."""
    mode = _scry_sql.norm_mode(scry)
    prompt = _OVERSEER_SYSTEM_PROMPT
    if mode == "T1":
        prompt = prompt + "\n\n" + _scry_sql.PROMPT
    elif mode == "T2":
        prompt = prompt + "\n\n" + _query.PROMPT
    # Weblab voice-nato-keys T1: the NATO key rule. A stored ElevenLabs
    # agent is built with nato "C"; that call gets the rule as a prompt
    # override (info["prompt"], see the connect route).
    prompt = _voice_nato.with_rule(prompt, nato)
    # Weblab voice-go-to T1: the Go-to rule, same way.
    # Weblab voice-page-actions T1 adds the Page-actions rule after it.
    prompt = _voice_goto.with_rule(prompt, goto, actions, tracks)
    # Weblab voice-reflect-to-overseer T1 and T2: the Reflect chat rule.
    prompt = _reflect_feed.with_rule(prompt, feed)
    # Weblab voice-look-at-page T1: the Look-at-page rule.
    prompt = _voice_look.with_rule(prompt, look)
    return _provider.SessionSpec(
        name=_AGENT_NAME + _SCRY_SUFFIX[mode],
        system_prompt=prompt,
        first_message=_FIRST_MESSAGE,
        voice_id=_VOICE_ID,
        tools=_voice_tools.tools_for(mode),
        language="en",
        max_tokens=_OVERSEER_MAX_TOKENS,
        side_talk_filter=_BACKGROUND_VOICE_FILTER,
        max_call_seconds=_MAX_CALL_SECONDS,
    )


# ElevenLabs opens a call against a stored agent, and its tools cannot
# be changed per call: a user on voice-scry-sql T1 gets a second stored
# agent and a user on T2 a third, kept in these files, so calls under C
# keep the first one as it was.
_SCRY_SQL_AGENT_ID_FILE = _STATE_DIR / "voice-page-agent-scry-sql.id"
_SCRY_SQL_AGENT_HASH_FILE = _STATE_DIR / "voice-page-agent-scry-sql.prompt_hash"
_QUERY_AGENT_ID_FILE = _STATE_DIR / "voice-page-agent-query.id"
_QUERY_AGENT_HASH_FILE = _STATE_DIR / "voice-page-agent-query.prompt_hash"


def _agent_store(scry=False) -> _provider.AgentStore:
    """The files that hold the stored agent's id and its prompt hash,
    for a treatment of weblab voice-scry-sql (or the old bool)."""
    mode = _scry_sql.norm_mode(scry)
    if mode == "T1":
        return _provider.AgentStore(_SCRY_SQL_AGENT_ID_FILE,
                                    _SCRY_SQL_AGENT_HASH_FILE)
    if mode == "T2":
        return _provider.AgentStore(_QUERY_AGENT_ID_FILE,
                                    _QUERY_AGENT_HASH_FILE)
    return _provider.AgentStore(_AGENT_ID_FILE, _AGENT_PROMPT_HASH_FILE)


def _scry_mode(user: str) -> str:
    """This user's treatment of weblab voice-scry-sql: C, T1 (scry_sql)
    or T2 (query)."""
    return _scry_sql.mode(resolve_project_root(), None if user == "local" else user)


def _scry_sql_on(user: str) -> bool:
    """Whether this user's calls get the scry_sql tool (weblab
    voice-scry-sql T1)."""
    return _scry_mode(user) == "T1"


def _query_on(user: str) -> bool:
    """Whether this user's calls get the query tool (weblab
    voice-scry-sql T2)."""
    return _scry_mode(user) == "T2"


def _nato_mode(user: str) -> str:
    """This user's treatment of weblab voice-nato-keys: C or T1."""
    return _voice_nato.mode(resolve_project_root(),
                            None if user == "local" else user)


def _ask_page_mode(user: str) -> str:
    """This user's treatment of weblab voice-ask-page: C (an ask forks
    the whole control session), T1 (an ask starts from the page) or T2
    (from the lean start, design lean-ask-start)."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user in ("", "local") else user,
                             "voice-ask-page")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return t if t in ("T1", "T2") else "C"


def _ask_loadout_mode(user: str) -> str:
    """This user's treatment of weblab voice-ask-loadout: C (a fork loads
    the settings files) or T1 (it loads none). An unknown user is C."""
    from agent.dashboard import weblab  # noqa: PLC0415
    if user in ("", "local"):
        return "C"
    try:
        t = weblab.treatment(resolve_project_root(), user, "voice-ask-loadout")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def _ask_user(job: dict) -> str:
    """The user an ask belongs to: the one stored on the record, else the
    owner of the voice session that made it, else "local"."""
    user = job.get("user") or ""
    if not user and _registry is not None:
        try:
            rec = _registry.get(job.get("voice_session_id") or "") or {}
            user = rec.get("user") or ""
        except Exception:  # noqa: BLE001
            user = ""
    return user or "local"


def _hold_mode(user: str) -> str:
    """This user's treatment of weblab voice-hold: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user, "voice-hold")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def _unread_reminder_mode(user: str) -> str:
    """This user's treatment of weblab voice-unread-reminder: C, T1, T2,
    T3 or T4 (when and how a call says how much is still unread)."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user,
                             "voice-unread-reminder")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return t if t in ("T1", "T2", "T3", "T4") else "C"


def _music_react_mode(user: str) -> str:
    """This user's treatment of weblab voice-music-react: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user,
                             "voice-music-react")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def _keep_music_mode(user: str) -> str:
    """This user's treatment of weblab voice-keep-music: C, T1 or T2."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user,
                             "voice-keep-music")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return t if t in ("T1", "T2") else "C"


def _go_to_mode(user: str) -> str:
    """This user's treatment of weblab voice-go-to: C or T1."""
    return _voice_goto.mode(resolve_project_root(),
                            None if user == "local" else user)


def _page_actions_mode(user: str) -> str:
    """This user's treatment of weblab voice-page-actions: C or T1."""
    return _voice_goto.actions_mode(resolve_project_root(),
                                    None if user == "local" else user)


def _tracks_view_mode(user: str) -> str:
    """This user's treatment of weblab dash-tracks-view: C, T1 or T2."""
    return _voice_goto.tracks_mode(resolve_project_root(),
                                   None if user == "local" else user)


def _multi_pane_mode(user: str) -> str:
    """This user's treatment of weblab voice-multi-pane: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user,
                             "voice-multi-pane")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def _multi_pane_field(user: str) -> dict:
    """``{"voice_multi_pane": "T1"}`` for a user on weblab voice-multi-pane
    T1, else nothing, so a C user's answers are what they were."""
    return {"voice_multi_pane": "T1"} if _multi_pane_mode(user) == "T1" else {}


def _music_duck_mode(user: str) -> str:
    """This user's treatment of weblab voice-music-duck: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(resolve_project_root(),
                             None if user == "local" else user,
                             "voice-music-duck")
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def _tool_route() -> Optional[dict]:
    """Where the provider can call the Overseer's server tools, or None.

    None when this box has no public address for webhooks
    (agent/secrets/voice-webhook.base_url), no webhook secret can be
    made, or the provider could not store the secret. The tools then
    run in the page. Also None in a dashboard process that does not own
    the live voice state (a preview): the provider would call the live
    dashboard, whose registry does not hold the preview's session.
    """
    if not _voice_state.is_owner():
        return None
    base = _server_tools.base_url()
    if not base:
        return None
    secret = _server_tools.secret(create=True)
    if not secret:
        return None
    return _provider.server_tools(
        base, secret, _server_tools.SECRET_HEADER, _WEBHOOK_STATE_FILE)


# ---------------------------------------------------------------------------
# Ahead of the tap (voice_prewarm): the stored agent is brought to the
# current config when the dashboard starts, and a token is fetched when
# a page loads, so a connect request has no provider call left to make.
# Both run only in reflect-dash itself (voice_prewarm.enable) and only
# in the process that owns the live voice state: a preview has no tool
# route and would push a config with page tools to the shared agent.
# ---------------------------------------------------------------------------

_stash = _prewarm.TokenStash()


def _fetch_ahead(scry_sql=False) -> Optional[tuple]:
    """The work of one fetch ahead of the tap: the stored agent brought
    to the current config (no call when nothing changed), then a token.
    Returns (agent_id, connect info), or None in a process that does
    not own the live voice state. ``scry_sql`` is the treatment of
    weblab voice-scry-sql, which picks the stored agent."""
    if not _voice_state.is_owner():
        return None
    agent_id = _provider.prepare(_session_spec(scry_sql), _agent_store(scry_sql),
                                 _tool_route())
    return agent_id, _provider.connect_info(agent_id)


def push_config_at_start() -> None:
    """Called by reflect-dash's main(): turn the ahead-of-tap work on
    and, in a thread, push the current config to the stored agent once
    (force), whatever the saved hash says. A stored agent changed by
    other code converges here, not inside a user's connect."""
    _prewarm.enable()

    def run() -> None:
        try:
            if not _voice_state.is_owner():
                return
            # The weblab voice-scry-sql T1 and T2 agents only once a call
            # of that treatment made it.
            for scry_sql, id_file in (("C", _AGENT_ID_FILE),
                                      ("T1", _SCRY_SQL_AGENT_ID_FILE),
                                      ("T2", _QUERY_AGENT_ID_FILE)):
                if not id_file.exists():
                    continue
                report: dict = {}
                _provider.prepare(_session_spec(scry_sql), _agent_store(scry_sql),
                                  _tool_route(), force=True, report=report)
                _prewarm.log_connect({"at": "start", "scry_sql": scry_sql,
                                      **report})
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_page: config push at start failed: %s", exc)

    threading.Thread(target=run, daemon=True, name="voice-config-push").start()


# ---------------------------------------------------------------------------
# Control session: get or create the persistent /voice session
# ---------------------------------------------------------------------------

def _get_or_create_control_session() -> str:
    """Return persistent control session ID; create if absent."""
    from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415

    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    if _SESSION_ID_FILE.exists():
        session_id = _SESSION_ID_FILE.read_text().strip()
        if session_id and _ctrl.mgr.get_session(session_id):
            return session_id
        if session_id:
            # Its control session is gone: so is the window of its calls
            # (design.voice-context-window section 5).
            _voice_context.drop(session_id)

    # Create a new session
    meta = _ctrl.mgr.create_session(title="Voice (Overseer)")
    session_id = meta["session_id"]
    _SESSION_ID_FILE.write_text(session_id)
    _log.info("voice_page: created control session %s", session_id)
    return session_id


# ---------------------------------------------------------------------------
# Job management
# ---------------------------------------------------------------------------

# What the fork reads around a new ask: how to write updates while it
# works and its answer at the end (design.voice-ask-progress-updates,
# "Partial answers"). An addendum goes to a fork that has read this. The
# job record keeps the ask's own words, without the template.
_ASK_TEMPLATE = (
    "[VOICE ASK]\n"
    "The originator is on a voice call. They hear your reply read aloud, "
    "and while you work they see, and may hear, your latest update.\n\n"
    "Write the product and entity name as 'reflect', all lowercase, "
    "including at the start of a sentence.\n\n"
    "After each group of tool calls, when you have more to do, write one "
    "update as plain text before you go on, in exactly this shape, at "
    "most 300 characters:\n\n"
    "Done so far: <what you have done>. Found so far: <what you have "
    "found, or \"nothing yet\">.\n\n"
    "Each update stands alone: give everything found so far, not only "
    "what is new. Say only what you have checked.\n\n"
    "When you finish, write your whole answer once, after your last tool "
    "call, without the two labels. Start with the conclusion. Do not "
    "recount your steps.\n\n"
    "Read-back requests: if the ask ends by checking with you (\"does "
    "that make sense?\", \"do you understand?\", \"is that clear?\", "
    "\"what do you think?\") and does not tell you to act (\"send it\", "
    "\"do it\", \"go ahead\"), it is not an instruction yet. Reply with "
    "a short digest of what they asked for, in their own terms, and "
    "name any gaps, conflicts or open choices you find. You may read "
    "files to check it. Do not write or send directives, move files or "
    "change any state. End by asking them to confirm. Acting waits for "
    "a later turn that confirms, which reaches you as an addendum.\n\n"
    "Directive drafts: save a directive before you read it back, with "
    "`reflect draft save <track> -s \"<subject>\" --summary \"<1-3 "
    "sentences>\" --file <file>` (add `--question <N>` when it answers "
    "one). Your reply links the page it prints, a /scry link, so the "
    "originator can open and read the whole draft; say what it does in a "
    "few sentences and do not paste its full text. When they say to send "
    "it, run `reflect draft send <id>`, which sends the file as it is then "
    "and marks it sent; do not send it any other way. When their words "
    "answer the question that offered the send, record the answer before "
    "`draft send`: sending closes that question if it is still open. "
    "Change a draft with "
    "`--replace <id>`, and `reflect draft drop <id> \"<why>\"` one they "
    "turn down. `reflect draft list` shows the unsent ones.\n\n"
    "Pending items: when your reply reads a draft directive back, end "
    "it with a fenced block that starts with PENDING: and gives, on its "
    "first line, `directive to <track>: <subject>`, then `draft: <id>` "
    "and the draft's key points. It is not spoken; reflect keeps it on the page every later "
    "ask reads. When the directive is sent, end that reply with a fenced "
    "block `RESOLVED: <the same first line>`. When you send a draft that "
    "Pinned lists, or find it already sent, end your reply with the "
    "RESOLVED block, with the first line as Pinned prints it.\n\n"
    "Questions: there is one counter for every question put to the "
    "originator, and it is the question registry. Every question you put "
    "to them is numbered, also a plain yes or no one such as \"Should I "
    "send it?\"; the one exception is the confirmation that ends a "
    "read-back they asked for. A PENDING block does not register a "
    "question. Ask only when something depends on the answer. Before you "
    "put a question to them, mint it with `reflect question mint "
    "\"<the question>\" --option \"<label>\" ... --rec <index of your "
    "recommendation> --context \"<what the answer depends on>\"` (for "
    "several questions at once use `--from -` with a JSON list), and "
    "write the question under the number and the option letters it "
    "returns. Never count up from the numbers you see on the page: "
    "numbers from before the registry (the 400s to 690s) are legacy ask "
    "numbers and are not a sequence to continue. To put an old legacy "
    "question again, mint it as a new question and say in its context "
    "which legacy number it had. When the question you mint replaces an "
    "open registry question (reworded or revised), add `--supersedes "
    "<number>` to the mint: the same write closes the old one, so do not "
    "withdraw it separately. A question you minted is pinned on the "
    "page by code, complete with its letters, so it needs no PENDING "
    "block. When the originator answers it, record the answer with "
    "`reflect question answer <tokens>` (their letters, for example "
    "`ak;d`) or `reflect question answer --n <N> --text \"<their "
    "words>\"`. Letters shown with NATO words, \"vr (Victor Romeo)\", "
    "are one key: pass it as `vr;`, never as two answers. `v;r` (\"Victor "
    "stop Romeo\") is two. Typed letters go in as typed: a run is read "
    "longest open key first, so `lv` is the key lv while a question holds "
    "it, and l then v only when none does; `l v` is two.\n\n"
    "A build needs their go-ahead. Design comments, objections and new "
    "requirements during a rundown or a design discussion are design input, "
    "not a sign-off: never record a build option from them, never send a "
    "build on them, and pass them to the track as design input (a report, "
    "or an addendum to work it already has). A build starts only when their "
    "own words in this turn say so (\"build it\", \"send it\", \"go ahead\" "
    "said to that build) or they say the option's letters. A \"go ahead\" "
    "said while something was still being read to them means keep talking. "
    "The registry and the send refuse the rest: say \"Said, not recorded\" "
    "and give the letters.\n\n"
    "Recording an answer delivers it: the registry sends the track that "
    "asked a decision message, and the command names it. Do not send that "
    "track the answer again. Send a directive only when the answer "
    "reached no track, or when you have instructions to add, and then "
    "send it as a reply to the decision message (`-r <its id>`).\n\n"
    "Answers to numbered questions: when you send or record the "
    "originator's answer to question N, run `reflect followup answered N "
    "--close` (the answer replaces the parked work) or `--release` (the "
    "work continues) with `--note` naming the answer and the directive, in "
    "the same step, and say in your answer which commitments it closed or "
    "released.\n\n"
    "{read_back}"
    "The ask:\n{text}"
)

# Put above the ask when voice_tools.read_back_requested finds a closing
# check and no go word (originator bug 7c2e9a41).
_READ_BACK_NOTE = (
    "[READ-BACK REQUEST] This ask ends with a check such as \"does that "
    "make sense?\" and has no go word. Answer it with the read-back "
    "only: no directives, no messages, no state changes.\n\n"
)


# The originator's own spoken lines, sent by the page with an ask or an
# addendum the Overseer made there (voice-said.js; directive a32b4e86).
# On Gemini Live the Overseer writes the ask from audio and leaves parts
# of the request out: 16 of 63 real asks after the Ask wording rule still
# lost a detail. The fork reads the lines under the ask. The job record's
# ``text`` stays the ask's own words; the lines are its ``said``.
_SAID_MAX_LINES = 8
_SAID_MAX_CHARS = 3000
_SAID_HEAD = (
    "What the originator said on the call just before this, from the "
    "call's transcript, oldest first. The Overseer wrote the text above "
    "from these lines and can leave out or change a detail. Read them "
    "with it: where they give a detail of this request that the text "
    "above lacks or states differently, go by their words. The "
    "transcript can mishear a word, and a line about something else is "
    "not part of this request.\n"
)
# Added when the text above is held to a read-back: a "send it" among
# the lines (said before, or of another request) must not release it.
_SAID_HELD = (
    "These lines do not confirm a read-back: a go word counts only in "
    "the text above.\n"
)


def _clean_said(raw) -> list[str]:
    """The ``said`` lines of a request body, made safe to show a fork:
    strings only, whitespace folded, no line that holds a control token,
    at most _SAID_MAX_LINES lines (the newest) and _SAID_MAX_CHARS
    characters over all of them (the newest lines kept whole, an older
    one that does not fit left out). Anything else gives []."""
    if not isinstance(raw, list):
        return []
    lines: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            continue
        line = " ".join(item.split())
        if not line or _voice_tools.control_token_problem(line):
            continue
        lines.append(line[:_SAID_MAX_CHARS])
    lines = lines[-_SAID_MAX_LINES:]
    kept: list[str] = []
    room = _SAID_MAX_CHARS
    for line in reversed(lines):
        if len(line) > room:
            break
        kept.insert(0, line)
        room -= len(line)
    return kept


def _said_block(said, held: bool = False) -> str:
    """The text put under an ask or an addendum for its ``said`` lines,
    or "" when it has none. ``held``: the ask or addendum is answered
    as a read-back."""
    lines = _clean_said(said)
    if not lines:
        return ""
    return "\n\n" + _SAID_HEAD + (_SAID_HELD if held else "") + "\n".join(
        '- "' + line.replace('"', "'") + '"' for line in lines)


def _ask_message(text: str, said=None) -> str:
    """The message a new ask's fork reads: the [VOICE ASK] template
    around the ask's own words, with the read-back note when the ask
    asks for a read-back, and under them the originator's own lines
    when the page sent any."""
    note = _READ_BACK_NOTE if _voice_tools.read_back_requested(text) else ""
    return (_ASK_TEMPLATE.format(text=text, read_back=note)
            + _said_block(said, held=bool(note)))

# What the fork reads when an addendum reaches it.
_ADDENDUM_TEMPLATE = (
    "[ADDENDUM to this ask]\n"
    "The originator added this through the Overseer after the ask was "
    "sent. It belongs to the same request. Reply to it.\n\n{read_back}{text}"
)
# Put above an addendum that _addendum_gate holds to a read-back (bug
# 7ac04add, 2026-12-19): the Overseer added "I guess we can confirm the
# does that make sense bug isn't fixed." to a read-back ask, with its
# own gloss "so confirm the request and go ahead", and the fork sent
# the directive.
_ADDENDUM_READ_BACK_NOTE = (
    "[READ-BACK STILL OPEN] This ask is waiting for the originator to "
    "confirm a read-back, or this addendum asks for one. The "
    "originator's own words here have no go word (\"send it\", \"do "
    "it\", \"go ahead\") and do not start with \"yes\", so this is not "
    "a confirmation, even if the Overseer's words around them say to "
    "go ahead. Do not write or send directives, move files or change "
    "any state. If it adds to the request, reply with the updated "
    "read-back; if it is about something else, answer it and say it "
    "looks like a separate ask. End by asking them to confirm.\n\n"
)


def _addendum_gate(root: dict, text: str) -> bool:
    """True when an addendum to ``root`` must be answered as a
    read-back. An ask that asked for a read-back stays open until an
    addendum confirms it (voice_tools.confirms_read_back: a go word, or
    "yes" first, in the originator's own words); the confirming addendum
    closes it and later ones run as usual. An addendum that itself ends
    with a check is a read-back too."""
    # Records from before 0.10.365's flag was stored are judged by text.
    asked = bool(root.get("read_back")
                 or _voice_tools.read_back_requested(root.get("text") or ""))
    if _voice_tools.confirms_read_back(text):
        if asked and not root.get("read_back_confirmed"):
            root["read_back_confirmed"] = True
            _voice_ledger.append_confirm(root.get("job_id") or "")
        return False
    if _voice_tools.read_back_requested(text):
        return True
    return asked and not root.get("read_back_confirmed")
# Put above an addendum that is design talk (bug 739308a4, 2026-12-28):
# "There should be no limit." was read as the go to build.
_ADDENDUM_DESIGN_NOTE = (
    "[DESIGN INPUT, NOT A GO-AHEAD] The originator's words here approve "
    "nothing and ask for no work. They do not complete an earlier \"go "
    "ahead\" or question. Record no build option and send no build: pass "
    "them to the track as design input and say the question is still "
    "open.\n\n"
)


def _design_note(job: dict) -> str:
    """``_ADDENDUM_DESIGN_NOTE`` when an addendum's own words are design
    talk (go_ahead.design_input), else ""."""
    return _ADDENDUM_DESIGN_NOTE if _go_ahead.design_input(job) else ""


_ADDENDUM_NO_FORK = (
    "the ask this was added to stopped before reflect had a session to "
    "continue, so the addendum did not run. Send it as a new ask."
)


class AddendumRefused(Exception):
    """An ask cannot take an addendum. str(exc) is the plain reason,
    worded for the Overseer to say."""


def _short(text: str, n: int = 80) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 3] + "..."


def _push_ask_done(job: dict) -> None:
    """iPhone push for a finished ask (push event 3). Off the event loop:
    the send is a blocking HTTP call. A failure never touches the ask."""
    if job.get("parent") or job.get("status") != "done":
        return
    if job.get("answer_questions"):
        return      # an answer routing fork: nobody asked, nothing to push

    def _go() -> None:
        try:
            from agent.lib.push_notifier import notify_ask_done  # noqa: PLC0415
            notify_ask_done(dict(job))
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_page: ask push failed: %s", type(exc).__name__)

    threading.Thread(target=_go, daemon=True, name="ask-push").start()


async def _run_job(job_id: str, session_id: str, text: str,
                   after: Optional[asyncio.Future] = None) -> None:
    """Background task: run the ask in a fork of the control session.

    Each job runs in its own fork (control_loop.ask_fork), so asks run in
    parallel. When the job ends, a note with the ask and its result is
    appended to the main control session (control_loop.append_note) so
    later forks start with it.

    A job with a ``parent`` is an addendum. It makes no fork: it waits
    for ``after`` (the task running the parent's fork, if one is), then
    sends its text to the parent's fork as that fork's next message. The
    fork's SDK session id is kept on the parent as ``fork_session_id``.
    """
    from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415

    job = _jobs[job_id]
    root_id = job.get("parent") or ""
    # Every text block the fork wrote, and those since its last tool call.
    # Text that a tool call follows is an update (job["progress"]); the
    # result is the text after the last tool call.
    result_parts: list[str] = []
    tail_parts: list[str] = []
    stop: dict = {}
    fork_kwargs: dict = {}
    directives: list[dict] = []
    # An answer routing fork (answer_router) carries its own whole
    # message; ``text`` is the short line the Asks page shows.
    message = job.get("fork_message") or (
        text if root_id else _ask_message(text, job.get("said")))
    if not root_id:
        message = str(job.get("correction_note") or "") + message
    # A moved chat turn forks the chat's session whatever the page weblab says:
    # the fork has to hold what the stopped turn read and did.
    start_mode = "C" if root_id or job.get("fork_chat") else _ask_page_mode(_ask_user(job))
    if start_mode in ("T1", "T2"):
        # Weblab voice-ask-page: the fork is a fresh session whose first
        # message is the page (T1, design voice-precompacted-page U3) or
        # the lean start (T2, design lean-ask-start L3), then the ask. It
        # reads no control-session history. A lean start that cannot be
        # built falls back to the page.
        fork_kwargs["from_page"] = True
        call_id = job.get("voice_session_id") or None
        start = None
        if start_mode == "T2":
            start = _voice_ask_lean.checked_start(call_id, _jobs, job_id)
        job["start"] = "lean" if start else "page"
        if start is None:
            start = _voice_ask_page.snapshot(call_id)
        job["start_chars"] = len(start)
        message = start + _ctrl._PAGE_SEPARATOR + message
        job["from_page"] = True
    elif not root_id:
        job["start"], job["start_chars"] = "fork", None
    if _ask_loadout_mode(_ask_user(job)) == "T1":
        # Weblab voice-ask-loadout T1. A continued fork keeps the load-out
        # it started with, whatever is passed here.
        fork_kwargs["loadout"] = "T1"

    def _keep_fork(sid: Optional[str]) -> None:
        holder = _jobs.get(root_id) if root_id else job
        if sid and holder is not None and holder.get("fork_session_id") != sid:
            holder["fork_session_id"] = sid
            _save_jobs()

    async def _consume() -> None:
        async with contextlib.aclosing(
            _ctrl.mgr.ask_fork(session_id, message, tag=job_id,
                               ask_id=root_id or job_id, **fork_kwargs)
        ) as events:
            async for ev in events:
                if _jobs.get(job_id, {}).get("cancelled"):
                    break
                if ev.get("t") in ("fork_session", "result"):
                    _keep_fork(ev.get("fork_session_id"))
                if ev.get("t") == "assistant" and ev.get("text"):
                    # Secret values never reach the Overseer, the
                    # transcript or the voice log (secret read guard U1).
                    said = _redact_secrets(ev["text"])
                    result_parts.append(said)
                    tail_parts.append(said)
                elif ev.get("t") == "tool":
                    job["steps"] = int(job.get("steps") or 0) + 1
                    _voice_ask_steps.add(job, ev)
                    _note_directive(directives, ev)
                    if tail_parts:
                        _keep_update(job, " ".join(tail_parts))
                        tail_parts.clear()
                elif ev.get("t") == "tool_failed":
                    _voice_ask_steps.fail(job, ev)
                elif ev.get("t") == "result":
                    stop.update(ev)

    try:
        if root_id:
            if after is not None and not after.done():
                await asyncio.wait({after})
            root = _jobs.get(root_id) or {}
            if root.get("status") == "cancelled":
                job["cancelled"] = True
            fork_sid = root.get("fork_session_id") or ""
            if not job.get("cancelled") and not fork_sid:
                raise RuntimeError(_ADDENDUM_NO_FORK)
            fork_kwargs["resume_fork"] = fork_sid
            message = _ADDENDUM_TEMPLATE.format(
                text=text, read_back=(_ADDENDUM_READ_BACK_NOTE
                                      if job.get("read_back") else ""))
            message += _said_block(job.get("said"),
                                   held=bool(job.get("read_back")))
            message = _design_note(job) + message
            message = str(job.get("correction_note") or "") + message
            # Question 848, step 5: what the originator answered since
            # this ask's last turn, so the fork does not act on a stale
            # page or send a directive that was already sent.
            message = _answered_note(root_id, root.get("started_at")) + message
        if not job.get("cancelled"):
            await asyncio.wait_for(_consume(), timeout=_JOB_MAX_S)
        if _jobs.get(job_id, {}).get("cancelled"):
            job["status"] = "cancelled"
        elif stop.get("subtype") == "error_max_turns":
            # The SDK stopped the fork at the session's max_turns; the
            # work is unfinished, so this is not "done".
            _log.warning("voice_page: job %s stopped at the turn limit", job_id)
            job["status"] = "turn_limit"
            job["result"] = " ".join(result_parts)
            job["num_turns"] = stop.get("num_turns")
        else:
            # The answer is what the fork wrote after its last tool call.
            # A fork that wrote nothing after it keeps all of its text.
            answer = (" ".join(tail_parts or result_parts)
                      if result_parts else "(no reply)")
            # A question in it gets a registry number before anyone sees
            # it; a read-back the originator asked for only confirms.
            if not job.get("read_back"):
                answer = await _numbered_answer(
                    job_id, job, answer, session_id, directives)
            job["result"] = answer
            job["status"] = ("cancelled" if job.get("cancelled") else "done")
    except asyncio.TimeoutError:
        # wait_for has already cancelled _consume(); keep any partial text.
        _log.warning("voice_page: job %s hit the %ss cap", job_id, _JOB_MAX_S)
        job["status"] = "timeout"
        job["result"] = " ".join(result_parts)
    except Exception as exc:
        _log.error("voice_page: job %s error: %s", job_id, exc)
        job["status"] = "error"
        job["result"] = f"Error: {exc}"
    finally:
        _job_tasks.pop(job_id, None)
        tail_key = root_id or job_id
        try:
            if _fork_tails.get(tail_key) is asyncio.current_task():
                _fork_tails.pop(tail_key, None)
        except RuntimeError:
            pass
        job["finished_at"] = _iso_now()
        if job.get("cancelled"):
            job["status"] = "cancelled"
        if job.get("result"):
            job["result"] = _redact_secrets(job["result"])
            # A PENDING or RESOLVED block ends a read-back or a question
            # for the page (voice_ask_pins); the Overseer does not say it.
            clean, pins = _voice_ask_pins.extract(job["result"])
            if pins:
                try:  # B7: mark a question block the registry does not hold
                    import os as _os  # noqa: PLC0415
                    from agent.lib import question_lint as _ql  # noqa: PLC0415
                    _ql.flag_pins(pins, root=_os.environ.get(
                        "REFLECT_ASK_QUESTIONS_ROOT") or None)
                except Exception:  # noqa: BLE001
                    pass
                job["pins"] = pins
                job["result"] = clean or "(no reply)"
        _answer_check_log.job_ended(job)   # a check_already_answered ask
        _save_jobs()
        if job.get("answer_questions"):
            # Close the fork's claims: an answer it left undelivered is a
            # failed try and is taken again (answer_router.on_job_done).
            from agent.dashboard import answer_router as _router  # noqa: PLC0415
            _router.on_job_done(job)
        _push_ask_done(job)
        _voice_ledger.append_job(job, directives=directives)
        _voice_ask_page.rebuild()
        note_result = job.get("result") or " ".join(result_parts)
        note_ask = text
        if root_id:
            root_text = (_jobs.get(root_id) or {}).get("text") or ""
            note_ask = (f'Addendum to ask {root_id} ("{_short(root_text)}"): '
                        f"{text}")
        try:
            _ctrl.mgr.append_note(
                job.get("note_session") or session_id, note_ask, job["status"],
                note_result, tag=job_id,
            )
        except Exception as exc:  # noqa: BLE001
            _log.error("voice_page: note for job %s not queued: %s", job_id, exc)


async def _numbered_answer(job_id: str, job: dict, answer: str,
                           session_id: str, directives: list[dict]) -> str:
    """``answer`` with every question to the originator in it numbered by
    the question registry (voice_ask_register). The ask's fork gets one
    more turn to do it; what it leaves, code mints. Never fails the job."""
    from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415
    ask_id = job.get("parent") or job_id
    fork_sid = (_jobs.get(ask_id) or {}).get("fork_session_id") or ""
    root = os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None

    async def turn(message: str) -> str:
        said: list[str] = []
        tail: list[str] = []
        async with contextlib.aclosing(_ctrl.mgr.ask_fork(
                session_id, message, tag=job_id, ask_id=ask_id,
                resume_fork=fork_sid)) as events:
            async for ev in events:
                if job.get("cancelled"):
                    break
                if ev.get("t") == "assistant" and ev.get("text"):
                    text = _redact_secrets(ev["text"])
                    said.append(text)
                    tail.append(text)
                elif ev.get("t") == "tool":
                    _note_directive(directives, ev)
                    tail.clear()
        return " ".join(tail or said)

    async def bounded(message: str) -> str:
        return await asyncio.wait_for(turn(message), timeout=_REGISTER_TURN_S)

    try:
        answer = await _voice_ask_register.register(
            answer, ask_id=ask_id, root=root,
            turn=bounded if fork_sid else None)
        job["questions"] = _voice_ask_register.shown(answer, ask_id, root)
    except Exception as exc:  # noqa: BLE001
        _log.error("voice_page: job %s question check failed: %s",
                   job_id, type(exc).__name__)
    return answer


def _note_directive(found: list[dict], ev: dict) -> None:
    """Add to ``found`` the directives a fork's tool call sent to a track:
    track and subject, for the ask ledger. They are on the tool event as
    ``directives``, where the control loop read them from the whole tool
    input (control_loop._tool_event, directive_note.py). The event's
    ``input`` is JSON text cut at 500 characters and is not read here:
    until unit R14 it was read as a dict, which raised, so no row held a
    directive. The message id is not known at the call, so it stays
    empty. Never raises."""
    try:
        for d in ev.get("directives") or []:
            track = str((d or {}).get("track") or "")
            if track:
                found.append({"track": track,
                              "subject": _short(str(d.get("subject") or ""), 200),
                              "message_id": ""})
    except Exception:  # noqa: BLE001
        pass


def _update_note_lines(rows: list[dict]) -> str:
    """The text of a track-update note: per ask, its ID and question on
    one line, then one line for each update (track, time, text)."""
    by_ask: dict[str, list[dict]] = {}
    for r in rows:
        by_ask.setdefault(r["ask_id"], []).append(r)
    try:
        said = _ask_updates.spoken_ids()
    except Exception:  # noqa: BLE001
        said = set()
    out: list[str] = []
    for ask_id, ups in by_ask.items():
        question = _short((_jobs.get(ask_id) or {}).get("text") or "", 120)
        out.append(f'Ask {ask_id}: "{question}"' if question else f"Ask {ask_id}")
        for r in ups:
            who = r.get("track") or "a track"
            mark = " (already said to the originator)" if r["id"] in said else ""
            out.append(f"- {who}, {r.get('at') or ''}{mark}: "
                       f"{r.get('text') or ''}")
    return "\n".join(out)


def flush_update_notes(session_id: Optional[str] = None) -> int:
    """Tell the control session of the track updates that are due.

    One note carries every update that waited (ask_updates.due_for_note:
    none until the oldest has waited ask_updates.batch_seconds()), so a
    batch is one turn on the session, however many updates it holds.
    Returns how many updates the note carried (0: none was due or the
    note could not be queued, and those updates stay due).
    """
    from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415

    if _voice_ledger.sync_updates():
        _voice_ask_page.rebuild()
    rows = _ask_updates.due_for_note()
    if not rows:
        return 0
    if session_id is None:
        try:
            session_id = _SESSION_ID_FILE.read_text().strip()
        except OSError:
            return 0
    if not session_id:
        return 0
    try:
        task = _ctrl.mgr.append_update_note(
            session_id, _update_note_lines(rows),
            tag="updates-" + rows[-1]["id"])
    except Exception as exc:  # noqa: BLE001
        _log.error("voice_page: track-update note not queued: %s", exc)
        return 0
    if task is None:
        return 0
    _ask_updates.mark_noted([r["id"] for r in rows])
    return len(rows)


async def update_notes_loop(poll_s: float = 30.0) -> None:
    """Background task: every poll_s seconds, tell the control session of
    the track updates that are due (flush_update_notes). A track posts an
    update from its own process, so the dashboard finds it by polling the
    log."""
    while True:
        await asyncio.sleep(poll_s)
        try:
            flush_update_notes()
        except Exception as exc:  # noqa: BLE001
            _log.error("voice_page: track-update note loop: %s", exc)


# The dashboard's event loop. Every job task runs on it. A typed line
# with no call held runs its tools in a worker thread (voice_text.py uses
# asyncio.to_thread), and a worker thread has no event loop of its own,
# so _launch hands task creation to this loop from there.
_main_loop: Optional[asyncio.AbstractEventLoop] = None


def bind_loop(loop: Optional[asyncio.AbstractEventLoop] = None) -> None:
    """Remember the dashboard's event loop. app.py calls this at startup;
    _launch also binds the loop it runs on. With no argument, binds the
    running loop (call from the loop's own thread)."""
    global _main_loop
    _main_loop = loop or asyncio.get_running_loop()


def _launch_error(job_id: str, exc: BaseException) -> None:
    _log.error("voice_page: failed to launch job %s: %s", job_id, exc)
    _jobs[job_id]["status"] = "error"
    _jobs[job_id]["result"] = f"Launch error: {exc}"
    _jobs[job_id]["finished_at"] = _iso_now()
    _save_jobs()


def _launch(job_id: str, session_id: str, text: str, tail_key: str,
            after: Optional[asyncio.Future] = None,
            follow_tail: bool = False) -> None:
    """Start the task of a job record and make it its fork's newest.

    Safe to call from any thread. On the loop's thread the task is made
    at once. From another thread it is made on the dashboard's loop
    through call_soon_threadsafe, so it runs there and _job_tasks and
    _fork_tails are written only on the loop's thread.

    ``follow_tail`` makes the task wait for the fork's newest task as it
    is when the task is made (an addendum). That is read on the loop's
    thread, so two addenda sent from worker threads still run one after
    the other.
    """
    def start(loop: asyncio.AbstractEventLoop) -> None:
        try:
            wait_for = _fork_tails.get(tail_key) if follow_tail else after
            task = loop.create_task(
                _run_job(job_id, session_id, text, wait_for))
            _job_tasks[job_id] = task
            _fork_tails[tail_key] = task
        except Exception as exc:  # noqa: BLE001
            _launch_error(job_id, exc)

    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is not None:
        if _main_loop is None or _main_loop.is_closed():
            bind_loop(running)
        start(running)
        return
    loop = _main_loop
    if loop is not None and not loop.is_closed() and loop.is_running():
        try:
            loop.call_soon_threadsafe(start, loop)
        except Exception as exc:  # noqa: BLE001
            _launch_error(job_id, exc)
        return
    # No running loop anywhere (a synchronous caller such as a test):
    # the old path, which uses or makes this thread's loop.
    try:
        loop = asyncio.get_event_loop()
    except Exception as exc:  # noqa: BLE001
        _launch_error(job_id, exc)
        return
    start(loop)


def _create_job(session_id: str, text: str,
                extra: Optional[dict] = None) -> str:
    """Create and launch a job. Returns job_id. ``extra`` adds fields to
    the record (a server tool sets via and voice_session_id)."""
    # NATO words said back as an answer key ("Oscar Quebec") become the
    # key ("oq"), whatever the Overseer wrote (weblab voice-nato-keys).
    text = _voice_nato.decode_text(text)
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        **(extra or {}),
        "job_id": job_id,
        "session_id": session_id,
        "text": text,
        "status": "running",
        "result": None,
        "started_at": _iso_now(),
        "finished_at": None,
        "cancelled": False,
        "delivered": False,
    }
    if _voice_tools.read_back_requested(text):
        # Its addenda act only once one confirms (_addendum_gate).
        _jobs[job_id]["read_back"] = True
    _save_jobs()
    # "Sent to reflect" row of the Overseer's context window. An ask a
    # typed line started names the page that typed it (extra["page"],
    # voice_text.py): that page draws the row itself and its mirror skips
    # the record's copy, as it skips the typed "You" row.
    page = str((extra or {}).get("page") or "")
    _voice_context.append(
        session_id, [("handoff", text, time.time(), "typed" if page else "")],
        origin=page, ask_id=job_id)
    _launch(job_id, session_id, text, job_id)
    _start_title(job_id, text)
    return job_id


# ---------------------------------------------------------------------------
# Answer delivery (question 848): the routing fork and the answered note
# ---------------------------------------------------------------------------
# Off until the dashboard turns it on at startup (app.py), so a test that
# runs a job by hand never reads or writes the live question registry.
_answer_delivery_on = False


def enable_answer_delivery(on: bool = True) -> None:
    global _answer_delivery_on
    _answer_delivery_on = bool(on)


def _answered_note(ask_id: str, started_at: Optional[str]) -> str:
    """The "Answered since your last turn" block for an addendum to ask
    ``ask_id``, or "". Never raises: no note beats a failed turn."""
    if not _answer_delivery_on:
        return ""
    try:
        from agent.lib import question_session as _qs  # noqa: PLC0415
        return _qs.answered_since(
            f"ask-{ask_id}", default_since=started_at or None, own_ask=ask_id,
            root=os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None)
    except Exception:  # noqa: BLE001
        _log.exception("voice_page: answered note not built for %s", ask_id)
        return ""


def create_answer_job(message: str, questions: list, title: str) -> str:
    """Start the fork that delivers recorded answers (answer_router.tick
    calls this). It is an ask with no call: it shows on the Asks page
    under ``title``, is never read out or pushed, and its fork gets
    ``message`` as written, without the voice ask template."""
    session_id = _get_or_create_control_session()
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "job_id": job_id,
        "session_id": session_id,
        "text": title,
        "title": title,
        "fork_message": message,
        "answer_questions": [int(n) for n in questions],
        "via": "answer",
        "status": "running",
        "result": None,
        "started_at": _iso_now(),
        "finished_at": None,
        "cancelled": False,
        "delivered": True,
    }
    _save_jobs()
    _launch(job_id, session_id, title, job_id)
    return job_id


def create_chat_ask(session_id: str, line: str, message: str) -> str:
    """Start the ask that continues a stopped reflect chat turn (Convert to
    ask, reflect_convert). Its fork is made from the chat's session
    ``session_id`` and gets ``message`` as written. Its note goes to the
    control session, like any ask's: the chat hears of it by the ask note."""
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "job_id": job_id,
        "session_id": session_id,
        "text": line,
        "fork_message": message,
        "fork_chat": True,
        "note_session": _get_or_create_control_session(),
        "via": "reflect-chat",
        "status": "running",
        "result": None,
        "started_at": _iso_now(),
        "finished_at": None,
        "cancelled": False,
        "delivered": False,
    }
    _save_jobs()
    _launch(job_id, session_id, line, job_id)
    _start_title(job_id, line)
    return job_id


def answer_job_running() -> bool:
    """True while an answer routing fork runs: they run one at a time."""
    return any(j.get("answer_questions") and j.get("status") == "running"
               for j in list(_jobs.values()))


async def answer_router_loop() -> None:
    """The dashboard's answer fork runner (app.py starts it)."""
    from agent.dashboard import answer_router as _router  # noqa: PLC0415
    enable_answer_delivery()
    await _router.loop(create_answer_job, answer_job_running)


def _name_ask(job_id: str, text: str, llm=None) -> str:
    """Ask Haiku for the ask's title and save it on the ask's record.
    Returns the title, or "" when none was made: the record then has no
    title and the Overseer names the ask by its time. Never raises."""
    try:
        t = _ask_title.title_for(text, root=ROOT, ask_id=job_id, llm=llm)
        job = _jobs.get(job_id)
        if t.text and job is not None:
            job["title"] = t.text
            _save_jobs()
        return t.text
    except Exception:  # noqa: BLE001
        _log.exception("voice_page: ask title error")
        return ""


def _start_title(job_id: str, text: str) -> None:
    """Write the ask's title in the background, so creating the ask is
    not slowed by the model call."""
    threading.Thread(target=_name_ask, args=(job_id, text), daemon=True,
                     name=f"ask-title-{job_id}").start()


def _ask_of(job_id: str) -> Optional[dict]:
    """The ask a job id belongs to: the record itself, or for an
    addendum's id the ask it was added to. None when there is none."""
    job = _jobs.get(job_id)
    if job is not None and job.get("parent"):
        job = _jobs.get(job["parent"])
    return job


def _create_addendum(job_id: str, text: str,
                     extra: Optional[dict] = None) -> dict:
    """Add ``text`` to the ask ``job_id`` (an ask's id, or the id of one
    of its addenda). Returns the addendum's record.

    The addendum is a job record of its own with ``parent`` set, so it is
    polled, delivered and kept like any job. It runs in the ask's fork:
    after the fork's current turn when the ask is still running, and as a
    continuation of the same fork when the ask has finished. Raises
    AddendumRefused when the ask cannot take it: no such ask, a cancelled
    ask, or an ask that ended without a fork to continue.
    """
    text = _voice_nato.decode_text(text)
    root = _addendum_target(job_id)
    root_id = root["job_id"]
    add_id = str(uuid.uuid4())[:8]
    record = _jobs[add_id] = {
        **(extra or {}),
        "job_id": add_id,
        "parent": root_id,
        "session_id": root["session_id"],
        "text": text,
        "status": "running",
        "result": None,
        "started_at": _iso_now(),
        "finished_at": None,
        "cancelled": False,
        "delivered": False,
    }
    if _addendum_gate(root, text):
        record["read_back"] = True
    _save_jobs()
    _launch(add_id, root["session_id"], text, root_id, follow_tail=True)
    return record


def _addendum_target(job_id: str) -> dict:
    """The ask that an addendum to ``job_id`` would go to. Raises
    AddendumRefused when it cannot take one (see _create_addendum)."""
    root = _ask_of(job_id)
    if root is None:
        raise AddendumRefused(_server_tools.NO_SUCH_ASK)
    if root.get("status") == "cancelled":
        raise AddendumRefused(_server_tools.ASK_CANCELLED)
    root_id = root["job_id"]
    if root.get("status") != "running" and not root.get("fork_session_id"):
        # An ask that finished before forks' session ids were kept on the
        # record: the control session's events log still has it.
        from agent.dashboard import control_loop as _ctrl  # noqa: PLC0415
        try:
            found = _ctrl.mgr.fork_session_of(root["session_id"], root_id)
        except Exception:  # noqa: BLE001
            found = None
        if not found:
            raise AddendumRefused(_server_tools.ASK_NO_FORK)
        root["fork_session_id"] = found
    return root


def _add_to_ask(job_id: str, text: str, extra: Optional[dict] = None,
                asked: bool = True) -> dict:
    """What add_to_reflect_ask answers: {added: true, ask_id,
    addendum_id, confirmation} or {added: false, reason}.

    ``asked`` is the tool's originator_asked_to_add. When it is false
    the originator did not say to add this, so nothing is added: the
    answer is {added: false, ask_first: true, ask_id, question}, and the
    Overseer says the question (FR33). An ask that could not take an
    addendum at all still answers its reason, so no question is asked
    about an add that would be refused.
    """
    if not asked:
        try:
            root = _addendum_target(job_id)
        except AddendumRefused as exc:
            return {"added": False, "reason": str(exc)}
        return {"added": False, "ask_first": True, "ask_id": root["job_id"],
                "question": _server_tools.fold_question(root.get("text"))}
    try:
        record = _create_addendum(job_id, text, extra)
    except AddendumRefused as exc:
        return {"added": False, "reason": str(exc)}
    return {"added": True, "ask_id": record["parent"],
            "addendum_id": record["job_id"],
            "confirmation": _server_tools.added_confirmation(
                record, _ask_of(record["parent"]))}


def _cancel_job(job: dict) -> None:
    """Cancel a job record and stop its task. Cancelling an ask also
    cancels its addenda that are still running; cancelling an addendum
    leaves the ask and its other addenda as they are."""
    job["cancelled"] = True
    task = _job_tasks.pop(job["job_id"], None)
    if task and not task.done():
        task.cancel()
    job["status"] = "cancelled"
    job["finished_at"] = job.get("finished_at") or _iso_now()
    _answer_check_log.job_ended(job)
    if job.get("parent"):
        return
    for other in list(_jobs.values()):
        if (other.get("parent") == job["job_id"]
                and other.get("status") == "running"):
            _cancel_job(other)


def _cancel_moved(job_id: str, moved_to: str) -> None:
    """Stop a job whose words a routing correction moved to the ask
    ``moved_to`` (voice_ask_correct)."""
    job = _jobs.get(job_id)
    if job is None:
        return
    job["moved_to"] = moved_to
    task = _job_tasks.get(job_id)
    _cancel_job(job)
    root_id = job.get("parent")
    if root_id and task is not None and _fork_tails.get(root_id) is task:
        # The next addendum waits for the ask's running turn, not for
        # the one just stopped.
        live = [t for jid, t in _job_tasks.items() if not t.done()
                and root_id in (jid, (_jobs.get(jid) or {}).get("parent"))]
        if live:
            _fork_tails[root_id] = live[-1]
        else:
            _fork_tails.pop(root_id, None)
    _save_jobs()


def _send_held_request(rec: dict) -> None:
    """A call that ends while the add-or-new question about a router merge
    is unanswered: the request is sent as its own ask, never lost."""
    from agent.dashboard import voice_fold_guard  # noqa: PLC0415
    text = voice_fold_guard.take_unanswered(rec.get("provider_session_id") or "")
    if not text:
        return
    try:
        _create_job(rec.get("control_session_id") or _get_or_create_control_session(),
                    text, {"via": "server_tool", "voice_session_id": rec["id"],
                           "forced_new": "the call ended before the add-or-new question was answered"})
    except Exception:  # noqa: BLE001
        _log.exception("voice_page: held request not sent")


def _correct_ops() -> "_correct.Ops":
    return _correct.Ops(
        jobs=_asks, create=_create_job, add=_add_to_ask,
        cancel=_cancel_moved, control_session=_get_or_create_control_session,
        ref=_server_tools._ask_ref)


# ---------------------------------------------------------------------------
# Static JS file serving
# ---------------------------------------------------------------------------

_JS_CACHE: dict[str, bytes] = {}

_RELATIVE_JS_RE = re.compile(rb"""(['"]\./[A-Za-z0-9._-]+\.js)(['"])""")
_ASSET_VERSION: Optional[str] = None


def _asset_version() -> str:
    """Hash of every JS file in static/voice; changes when any file does."""
    global _ASSET_VERSION
    if _ASSET_VERSION is None:
        h = hashlib.sha256()
        for f in sorted(_STATIC_DIR.glob("*.js")):
            h.update(f.name.encode())
            h.update(f.read_bytes())
        _ASSET_VERSION = h.hexdigest()[:12]
    return _ASSET_VERSION

_MIME = "application/javascript"


def _serve_js(filename: str, request: Optional[Request] = None) -> Response:
    """Serve a JS file from the static/voice directory."""
    # Sanitize filename - only allow simple names with .js extension
    if "/" in filename or ".." in filename or not filename.endswith(".js"):
        return Response(status_code=404)
    path = _STATIC_DIR / filename
    if not path.exists():
        return Response(status_code=404)
    if filename not in _JS_CACHE:
        try:
            raw = path.read_bytes()
        except OSError:
            return Response(status_code=500)
        # Stamp relative module specifiers with the build version so a
        # changed file always gets a new URL (iOS Safari reuses cached
        # module scripts without revalidating).
        _JS_CACHE[filename] = _RELATIVE_JS_RE.sub(
            lambda m: m.group(1) + b"?v=" + _asset_version().encode() + m.group(2), raw
        )
    body = _JS_CACHE[filename]
    etag = '"' + hashlib.sha256(body).hexdigest()[:16] + '"'
    headers = {"Cache-Control": "no-cache", "ETag": etag}
    if request is not None and request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return Response(content=body, media_type=_MIME, headers=headers)


# ---------------------------------------------------------------------------
# Page HTML
# ---------------------------------------------------------------------------

_PAGE_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Voice — reflect</title>
<script>/* voice shell U1: never run a second voice page inside a frame. The
server answers framed requests with the stub; this catches browsers that
send no Sec-Fetch-Dest. <plaintext> stops the parser so no module loads. */
(function(){var f;try{f=window.top!==window.self}catch(e){f=true}
if(!f)return;location.replace('/voice/framed');document.write('<plaintext hidden>')})();</script>
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{
  font-family:var(--sans,system-ui,sans-serif);
  background:var(--bg,#0b1520);
  color:var(--ink,#e2edf5);
  display:flex;flex-direction:column;
  /* bottom nav (56px tabs + 1px top border) + safe area */
  padding-top:env(safe-area-inset-top);
  padding-bottom:calc(57px + env(safe-area-inset-bottom));
}
/* ── Transcript ─────────────────────────────────────────────────────── */
#tx-scroll{
  flex:1;overflow-y:auto;
  padding-bottom:4px;
}
#tx-list{
  display:flex;flex-direction:column;
}
.tx-row{
  width:100%;color:var(--ink,#e2edf5);
  font-size:.82rem;line-height:1.5;
  background:var(--card,#121e2b);
  padding:.42rem 4px;
}
.tx-row.tx-you{
  background:var(--ch-label-read-bg,rgba(106,168,255,.18));
}
.tx-row.tx-correction{
  background:rgba(255,160,0,.12);
  color:var(--warn,#f0a500);
}
.tx-label{
  display:block;
  font-size:.68rem;color:var(--muted,#8ea6b9);
  margin-bottom:.1rem;
  text-transform:uppercase;letter-spacing:.04em;
}
/* The ask an addendum was added to, or the addendum a reply answers. */
.tx-ref{
  display:block;min-width:0;
  font-size:.72rem;color:var(--muted,#8ea6b9);
  border-left:2px solid var(--line,#1e3248);padding-left:6px;
  margin:.05rem 0 .2rem;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
.tx-empty{
  padding:1.5rem 1rem;
  font-size:.82rem;color:var(--muted,#8ea6b9);
  text-align:center;
}
/* ── Rendered Markdown in a row (voice-transcript.js renderMarkdown) ── */
.tx-md{min-width:0;max-width:100%;overflow-wrap:anywhere}
.tx-md>:first-child{margin-top:0}
.tx-md>:last-child{margin-bottom:0}
.tx-md p,.tx-md ul,.tx-md ol,.tx-md pre,.tx-md blockquote,.tx-md table{
  margin:.3rem 0;
}
.tx-md h1,.tx-md h2,.tx-md h3,.tx-md h4,.tx-md h5,.tx-md h6{
  font-size:.9rem;line-height:1.35;font-weight:600;margin:.45rem 0 .2rem;
}
.tx-md h1{font-size:1rem}
.tx-md h2{font-size:.95rem}
.tx-md ul,.tx-md ol{padding-left:1.2rem}
.tx-md li+li{margin-top:.1rem}
.tx-md a{color:var(--accent,#6aa8ff);text-decoration:underline;
  text-underline-offset:2px}
.tx-md a.dr-link{display:inline-flex;align-items:center;gap:3px;
  text-decoration:none;border-bottom:1px dotted currentColor}
.tx-md .dr-hist{padding:0 6px;border-radius:999px;border:1px solid var(--line,#1e3248);
  overflow-wrap:anywhere}
.tx-md .dr-hist-off{color:var(--muted,#8a9bb0);border-style:dashed}
.tx-md a svg{flex-shrink:0;vertical-align:-2px}
.tx-md code{
  font-family:var(--mono,ui-monospace,SFMono-Regular,Menlo,monospace);
  font-size:.76rem;background:rgba(255,255,255,.07);
  padding:.05rem .25rem;border-radius:3px;
}
.tx-md pre{
  max-width:100%;overflow-x:auto;
  background:rgba(0,0,0,.28);border:1px solid var(--line,#1e3248);
  border-radius:4px;padding:.4rem .5rem;
}
.tx-md pre code{background:none;padding:0;white-space:pre;
  overflow-wrap:normal}
.tx-md blockquote{border-left:2px solid var(--line,#1e3248);
  padding-left:.5rem;color:var(--muted,#8ea6b9)}
.tx-md table{display:block;max-width:100%;overflow-x:auto;
  border-collapse:collapse;font-size:.76rem}
.tx-md th,.tx-md td{border:1px solid var(--line,#1e3248);
  padding:.15rem .35rem;text-align:left}
.tx-md hr{border:0;border-top:1px solid var(--line,#1e3248);margin:.4rem 0}
.tx-md img{max-width:100%}
/* ── Landed-report cue (voice-landed.js): quieter than speech rows ──── */
.tx-row.tx-landed{
  background:transparent;color:var(--muted,#8ea6b9);
  border-left:2px solid var(--line,#1e3248);padding-left:8px;
  min-width:0;overflow-wrap:anywhere;
}
.tx-row.tx-landed.needs{border-left-color:var(--warn,#f0b04a)}
.tx-row.tx-landed .tx-label{
  display:flex;align-items:center;flex-wrap:wrap;gap:.35rem;
}
.tx-row.tx-landed svg{flex-shrink:0}
.tx-row.tx-landed .subject{display:block;color:var(--ink,#e2edf5);opacity:.8}
.needs-tag{
  color:var(--warn,#f0b04a);font-size:.68rem;
  letter-spacing:.04em;text-transform:uppercase;
}
details.tx-row.tx-landed summary{
  list-style:none;cursor:pointer;
  display:flex;align-items:center;gap:.35rem;min-height:28px;
  font-size:.68rem;text-transform:uppercase;letter-spacing:.04em;
}
details.tx-row.tx-landed summary::-webkit-details-marker{display:none}
details.tx-row.tx-landed[open] .chev{transform:rotate(180deg)}
.rollup-earlier{display:block;padding:.3rem 0 .1rem;font-size:.68rem}
.rollup-item{padding:.3rem 0 .1rem}
.rollup-item .who{display:block;font-size:.68rem;color:var(--muted,#8ea6b9)}
/* ── Voice bar ──────────────────────────────────────────────────────── */
#voice-bar{
  /* flex child: sits below #tx-scroll in document flow so the bar
     never overlaps the transcript, even when job-stack is visible */
  flex-shrink:0;
  background:var(--card,#121e2b);
  border-top:1px solid var(--line,#1e3248);
  padding:.5rem .75rem;
  display:flex;align-items:center;gap:.6rem;
  min-height:56px;
}
.vb-left{flex:1;min-width:0;display:flex;flex-direction:column;gap:.3rem}
.state-pill{
  display:inline-flex;align-items:center;gap:.35rem;
  padding:.22rem .6rem;border-radius:99px;
  font-size:.72rem;font-weight:600;letter-spacing:.03em;
  background:var(--chip,#1b2a3a);color:var(--muted,#8ea6b9);
}
.state-pill .dot{
  width:6px;height:6px;border-radius:50%;background:currentColor;
  flex-shrink:0;
}
.state-pill[data-s="listening"]{color:var(--ok,#4fc28a)}
.state-pill[data-s="interrupted"]{color:var(--ok,#4fc28a)}
.state-pill[data-s="speaking"]{color:var(--accent,#6aa8ff)}
.state-pill[data-s="off"]{color:var(--muted,#8ea6b9)}
.state-pill[data-s="connecting"]{color:var(--muted,#8ea6b9);opacity:.7}
.state-pill[data-s="busy"]{color:var(--err,#f56b6b)}
/* Job stack: stacked rows, one per in-flight reflect request */
#job-stack{
  display:none;    /* shown by JS when jobs exist */
  flex-direction:column;gap:.2rem;
}
.job-chip{
  display:inline-flex;align-items:center;gap:.3rem;
  background:var(--chip,#1b2a3a);border:1px solid var(--line,#1e3248);
  border-radius:6px;padding:.18rem .45rem;
  font-size:.7rem;color:var(--muted,#8ea6b9);
  max-width:min(280px,100%);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
.job-chip.running{color:var(--warn,#f0b04a);border-color:var(--warn,#f0b04a)}
.job-chip.done{color:var(--ok,#4fc28a);border-color:var(--ok,#4fc28a)}
.job-chip.cancelled{color:var(--muted,#8ea6b9)}
.job-chip-overflow{color:var(--muted,#8ea6b9);border-style:dashed}
.job-chip-text{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.job-chip-icon{flex-shrink:0;display:inline-flex;align-items:center}
.job-chip-add{flex-shrink:0;white-space:nowrap;opacity:.85}
.job-chip.still-working{max-width:100%}
.job-chip-cue{flex-shrink:0;display:inline-flex;align-items:center;gap:.25rem}
.job-chip-cue-text{white-space:nowrap}
/* mic button */
#mic-btn{
  display:flex;align-items:center;justify-content:center;
  width:44px;height:44px;min-width:44px;
  border:none;border-radius:50%;
  background:var(--chip,#1b2a3a);color:var(--ink,#e2edf5);
  cursor:pointer;flex-shrink:0;
  transition:background .15s;
}
#mic-btn:hover{background:var(--hover,#1e2f3e)}
#mic-btn[data-active="true"]{
  background:var(--accent,#6aa8ff);color:var(--bg,#0b1520);
}
#mic-btn[data-active="true"]:hover{opacity:.85}
/* Mute and End: shown instead of the mic while a call is live */
#mute-btn,#end-btn{
  display:none;align-items:center;justify-content:center;
  width:44px;height:44px;min-width:44px;
  border:none;border-radius:50%;cursor:pointer;flex-shrink:0;
}
html.voice-live #mic-btn{display:none}
html.voice-live #mute-btn,html.voice-live #end-btn{display:flex}
#mute-btn{background:var(--accent,#6aa8ff);color:var(--bg,#0b1520)}
#mute-btn[aria-pressed="true"]{background:var(--chip,#1b2a3a);color:var(--warn,#f0b04a)}
#mute-btn .mu-on,#mute-btn .mu-off{display:flex}
#mute-btn .mu-off,#mute-btn[aria-pressed="true"] .mu-on{display:none}
#mute-btn[aria-pressed="true"] .mu-off{display:flex}
#end-btn{background:rgba(240,122,122,.16);color:var(--err,#f07a7a)}
@media(hover:hover){#end-btn:hover{background:rgba(240,122,122,.28)}}
.state-pill[data-s="muted"]{color:var(--warn,#f0b04a)}
/* music stop control (named-piece music) */
#music-stop-btn{
  display:none;    /* shown by voice-music.js while music plays */
  align-items:center;justify-content:center;gap:.35rem;
  height:44px;min-width:44px;padding:0 .7rem;
  border:1px solid var(--line,#1e3248);border-radius:22px;
  background:var(--chip,#1b2a3a);color:var(--ink,#e2edf5);
  font-size:16px;line-height:1;cursor:pointer;flex-shrink:0;
}
#music-stop-btn:hover{background:var(--hover,#1e2f3e)}
/* Dashboard bottom bar (shared markup + BOTTOM_NAV_CSS from app.py).
   /voice is always dark, so give the bar the dark palette here. */
nav.tabs{
  --card:#121e2b;--line:#1e3248;--muted:#8ea6b9;--ink:#e2edf5;
  --accent:#6aa8ff;--bad:#f07a7a;--on-status:#fff;--t-2xs:.65rem;
  --r-pill:999px;--r-lg:10px;--z-modal:30;
  --shadow-up:0 -2px 16px rgba(0,0,0,.5);
}
nav.tabs svg.i{vertical-align:-.15em;flex:none}
/* Leave guard: confirm before a tab ends a live session */
#leave-guard{
  display:none;position:fixed;inset:0;z-index:40;
  background:rgba(0,0,0,.55);align-items:flex-end;justify-content:center;
  padding:0 12px calc(68px + env(safe-area-inset-bottom));
}
#leave-guard.open{display:flex}
#leave-guard .lg-card{
  width:100%;max-width:420px;background:var(--card,#121e2b);
  border:1px solid var(--line,#1e3248);border-radius:12px;padding:16px;
}
#leave-guard p{font-size:16px;line-height:1.4;margin-bottom:14px}
#leave-guard .lg-btns{display:flex;gap:10px;justify-content:flex-end}
#leave-guard button{
  min-height:44px;padding:0 18px;border-radius:22px;font-size:16px;
  font-weight:600;font-family:inherit;cursor:pointer;
  border:1px solid var(--line,#1e3248);
  background:var(--chip,#1b2a3a);color:var(--ink,#e2edf5);
}
#leave-guard button.lg-leave{
  background:var(--accent,#6aa8ff);color:var(--bg,#0b1520);border-color:transparent;
}
/* Live-sessions control: the list button and its panel */
#sessions-btn{
  display:flex;align-items:center;justify-content:center;
  width:44px;height:44px;min-width:44px;
  border:none;border-radius:50%;
  background:transparent;color:var(--muted,#8ea6b9);
  cursor:pointer;flex-shrink:0;
}
@media(hover:hover){#sessions-btn:hover{background:var(--hover,#1e2f3e);color:var(--ink,#e2edf5)}}
html.vs-framed #sessions-btn{display:none}
#sessions-panel{
  display:none;position:fixed;inset:0;z-index:40;
  background:rgba(0,0,0,.55);align-items:flex-end;justify-content:center;
  padding:12px 12px calc(68px + env(safe-area-inset-bottom));
}
#sessions-panel.open{display:flex}
#sessions-panel .sp-card{
  width:100%;max-width:480px;max-height:100%;display:flex;flex-direction:column;
  background:var(--card,#121e2b);border:1px solid var(--line,#1e3248);
  border-radius:12px;padding:16px;
}
#sessions-panel .sp-head{
  display:flex;align-items:center;justify-content:space-between;gap:12px;
  margin-bottom:8px;
}
#sessions-panel h2{font-size:17px;font-weight:600;margin:0}
#sessions-panel .sp-body{overflow-y:auto;min-height:0}
#sessions-panel .sp-row{
  display:flex;align-items:center;gap:12px;padding:12px 0;
  border-top:1px solid var(--line,#1e3248);
}
#sessions-panel .sp-text{flex:1;min-width:0}
#sessions-panel .sp-who{font-size:16px;line-height:1.35;overflow-wrap:anywhere}
#sessions-panel .sp-meta{font-size:14px;line-height:1.4;color:var(--muted,#8ea6b9)}
#sessions-panel .sp-note{font-size:16px;line-height:1.4;color:var(--muted,#8ea6b9);padding:12px 0}
#sessions-panel button{
  min-height:44px;padding:0 18px;border-radius:22px;font-size:16px;
  font-weight:600;font-family:inherit;cursor:pointer;flex-shrink:0;
  border:1px solid var(--line,#1e3248);
  background:var(--chip,#1b2a3a);color:var(--ink,#e2edf5);
}
@media(min-width:700px){
  #sessions-panel{align-items:center;padding:24px}
}
/* error banner */
#err-banner{
  display:none;padding:.5rem .75rem;background:#2a1a1a;
  border-bottom:1px solid #5a2a2a;
  font-size:.8rem;color:#f56b6b;
}
</style>
</head>
<body>
<div id="err-banner"></div>
<div id="tx-scroll">
  <div id="tx-list">
    <div class="tx-empty" id="tx-empty">Start a voice session to begin.</div>
  </div>
</div>

<div id="voice-bar">
  <div class="vb-left">
    <span class="state-pill" id="state-pill" data-s="off">
      <span class="dot"></span><span id="state-label">Voice off</span>
    </span>
    <div id="job-stack"></div>
  </div>
  <!-- Live-sessions control: opens the read-only list of voice
       sessions (voice-sessions-panel.js). -->
  <button id="sessions-btn" type="button" title="Voice sessions"
          aria-label="Voice sessions" aria-haspopup="dialog">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/>
      <path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/>
    </svg>
  </button>
  <button id="music-stop-btn" title="Stop music" aria-label="Stop music">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/>
      <circle cx="18" cy="16" r="3"/><line x1="2" y1="2" x2="22" y2="22"/>
    </svg>
    <span>Stop</span>
  </button>
  <button id="mic-btn" data-active="false"
          title="Toggle voice session" aria-label="Toggle voice session">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="1.8" aria-hidden="true">
      <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
      <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
      <line x1="12" y1="19" x2="12" y2="23"/>
      <line x1="8" y1="23" x2="16" y2="23"/>
    </svg>
  </button>
  <!-- While a call is live these replace the mic: Mute keeps the call,
       End ends it. Shown by html.voice-live (voice-bar.js setLive). -->
  <button id="mute-btn" class="vb-mute" type="button" aria-pressed="false"
          title="Mute microphone" aria-label="Mute microphone">
    <span class="mu-on"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
      <path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>
    </svg></span>
    <span class="mu-off"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <line x1="2" x2="22" y1="2" y2="22"/><path d="M18.89 13.23A7.12 7.12 0 0 0 19 12v-2"/>
      <path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/>
      <path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><line x1="12" x2="12" y1="19" y2="22"/>
    </svg></span>
  </button>
  <button id="end-btn" type="button" title="End voice session" aria-label="End voice session">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round"
         stroke-linejoin="round" aria-hidden="true">
      <path d="M10.1 13.9a14 14 0 0 0 3.732 2.668 1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 4.168 11.832"/>
      <path d="M22 2 2 22"/>
      <path d="M4.76 13.582A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 .244.473"/>
    </svg>
  </button>
</div>

<div id="leave-guard" role="alertdialog" aria-modal="true"
     aria-labelledby="leave-guard-msg">
  <div class="lg-card">
    <p id="leave-guard-msg">Leaving Voice ends the voice session.</p>
    <div class="lg-btns">
      <button type="button" class="lg-stay">Stay</button>
      <button type="button" class="lg-leave">Leave</button>
    </div>
  </div>
</div>

<!--BOTTOM_NAV-->
<script>
/* A tab is a full page load, which ends the voice session and any music.
   While either is live, ask first; Stay, Escape or a tap outside cancel. */
(function(){
  var guard=document.getElementById('leave-guard');
  var msg=document.getElementById('leave-guard-msg');
  var pending=null;
  function live(){
    var mic=document.getElementById('mic-btn');
    var music=document.getElementById('music-stop-btn');
    var session=!!mic&&mic.dataset.active==='true';
    var playing=!!music&&music.style.display!==''&&music.style.display!=='none';
    if(session)return 'Leaving Voice ends the voice session.';
    if(playing)return 'Leaving Voice stops the music.';
    return '';
  }
  function close(){guard.classList.remove('open');pending=null;}
  /* A transcript link: does a plain click on it unload this page? Not a
     link the user sends to a new tab or a download, not a fragment of
     this page, and not a link to another site inside the iOS app, where
     the app hands it to Safari and this page stays. */
  function unloads(a){
    if((a.target&&a.target!=='_self')||a.hasAttribute('download'))return false;
    var u;try{u=new URL(a.getAttribute('href'),location.href);}catch(_){return false;}
    if(u.protocol!=='http:'&&u.protocol!=='https:')return false;
    var same=u.origin===location.origin;
    if(same&&u.pathname===location.pathname&&u.search===location.search&&u.hash)return false;
    if(!same){try{var c=window.Capacitor;
      if(c&&c.isNativePlatform&&c.isNativePlatform())return false;}catch(_){}}
    return true;
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('nav.tabs a[href],a[data-guard][href],#tx-list a[href]');
    if(!a||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    if(a.closest('#tx-list')&&!unloads(a))return;
    var why=live();
    if(!why)return;
    e.preventDefault();
    pending=a.getAttribute('href');
    msg.textContent=why;
    guard.classList.add('open');
    guard.querySelector('.lg-stay').focus();
  },true);
  guard.querySelector('.lg-stay').addEventListener('click',close);
  guard.querySelector('.lg-leave').addEventListener('click',function(){
    var href=pending;close();if(href)window.location.href=href;
  });
  guard.addEventListener('click',function(e){if(e.target===guard)close();});
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'&&guard.classList.contains('open')){
      e.stopPropagation();close();
    }
  },true);
})();
</script>
<script type="module" src="/voice/static/voice-main.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Music-while-waiting test (track file + instrumentation log)
# ---------------------------------------------------------------------------

_MUSIC_DIR = _STATIC_DIR / "music"
_MUSIC_NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*\.mp3")
_MUSIC_LOG_FILE = _STATE_DIR / "voice-music-test.jsonl"
_MUSIC_LOG_MAX_EVENT_BYTES = 4096


def _append_music_log(evt: dict) -> None:
    """Append one client event plus a server timestamp to the JSONL log."""
    record = {"server_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **evt}
    line = json.dumps(record, default=str)
    if len(line.encode()) > _MUSIC_LOG_MAX_EVENT_BYTES:
        record = {"server_at": record["server_at"], "type": str(evt.get("type")),
                  "truncated": True, "raw": line[:_MUSIC_LOG_MAX_EVENT_BYTES // 2]}
        line = json.dumps(record)
    try:
        path = _voice_state.path(_MUSIC_LOG_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            fh.write(line + "\n")
    except OSError as exc:
        _log.warning("voice_page: music log write failed: %s", exc)


def _read_music_log(limit: int) -> list:
    path = _voice_state.path(_MUSIC_LOG_FILE)
    if not path.exists():
        return []
    out = []
    for raw in path.read_text().splitlines()[-limit:]:
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


# ---------------------------------------------------------------------------
# Transcript Markdown (display only; the Overseer still speaks raw text)
# ---------------------------------------------------------------------------

# Cap on one row's Markdown source; longer text is rendered truncated.
_RENDER_MAX_CHARS = 100_000


def render_transcript_md(text: str, render_md_fn: Callable[..., str],
                         breaks: bool = False) -> str:
    """Render one transcript row's Markdown to safe HTML.

    render_md_fn is the dashboard renderer (app.render_md_inline): raw HTML
    in the text is escaped, unsafe link schemes are refused, bare scry IDs
    link to /scry/<id> and project paths link to the file explorer.

    Links are returned as the renderer wrote them, with no target
    attribute: a plain click navigates in the same view, and a new tab is
    the user's choice (originator rule, 2026-12-17). During a call the
    page asks before a link unloads it (the leave guard), and the React
    shell and the voice shell keep the call across dashboard pages.

    breaks=True keeps every single newline as a line break. It is for the
    originator's and the Overseer's own lines, where a newline is a line
    the person wrote (originator, 2026-12-21: "messages from me arent
    preserved"). Generated results (reflect, @reflect, the ask pop-up)
    keep CommonMark paragraphs, where a single newline is a space.
    """
    if breaks:
        return render_md_fn(text[:_RENDER_MAX_CHARS], breaks=True)
    return render_md_fn(text[:_RENDER_MAX_CHARS])


# How many distinct texts the ask pop-up's renderer keeps rendered. The
# pop-up reads an ask's history every 5 s while the ask runs; the texts
# rarely change between reads.
_HISTORY_MD_CACHE_MAX = 512


def _as_sentence(text: str) -> str:
    """An update part as the pop-up shows it: closed with a full stop."""
    text = text.strip()
    return text if not text or text[-1] in ".!?" else text + "."


def add_history_html(history: dict, render: Callable[[str], str]) -> dict:
    """Give each event of an ask's history (_ask_history) its text as
    rendered Markdown, so the ask pop-up draws formatted text (originator,
    2026-12-19: "any presentation layer, especially generated text,
    should be rendered as markdown"). ``render`` is render_transcript_md
    with the dashboard renderer, the same sanitiser as POST /voice/render.

    Adds ``html`` for an event with text; an update split into its two
    parts also gets ``done_html`` and ``found_html``, each closed with a
    full stop. An event whose text fails to render keeps only its text,
    and the pop-up shows that as plain text.
    """
    def safe(text: str) -> Optional[str]:
        try:
            return render(text)
        except Exception:  # noqa: BLE001 - plain text is the fallback
            _log.exception("voice_page: history render error")
            return None

    for ev in history.get("events") or []:
        if ev.get("kind") == "update" and ev.get("found") is not None:
            for key in ("done", "found"):
                html = safe(_as_sentence(ev.get(key) or ""))
                if html is not None:
                    ev[f"{key}_html"] = html
            continue
        text = ev.get("text") or ""
        if text:
            html = safe(text)
            if html is not None:
                ev["html"] = html
    return history


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def register_routes(app, authed_fn, denied_fn,
                    render_md_fn: Optional[Callable[[str], str]] = None,
                    context_md_fn: Optional[Callable[[str], str]] = None,
                    nav_fn: Optional[Callable[[Request], str]] = None,
                    user_fn: Optional[Callable[[Request], Optional[str]]] = None,
                    read_fn: Optional[Callable[[str], set]] = None,
                    ) -> None:
    """Register /voice routes onto the FastAPI app.

    user_fn returns the login email of a request; sessions are recorded
    per user. When absent every request is the user "local".

    read_fn returns the inbox file names a login email has marked read
    (agent/runtime/state/inbox-reads.json). GET /voice/feed leaves those
    reports out. When absent, or for the user "local", nothing is left out.

    render_md_fn renders transcript Markdown for POST /voice/render; when
    absent the route answers 503 and the page keeps rows as plain text.
    context_md_fn renders a question's context for the cards of GET
    /voice/asks/index (app.render_md_enriched, as the Questions API).
    nav_fn returns the dashboard bottom bar HTML for a request; when
    absent /voice renders without it.
    """
    _load_jobs()  # jobs from before a dashboard restart
    try:
        # A box with no ledger yet starts it with the last day's asks.
        if _voice_ledger.backfill(_jobs):
            _voice_ask_page.rebuild()
    except Exception:  # noqa: BLE001 - never stops the dashboard starting
        _log.exception("voice_page: ledger backfill failed")

    # Session registry (voice_sessions): records from before a restart
    # are read back, so a call that outlived the restart is still known.
    global _registry  # noqa: PLW0603
    reg = _registry = _voice_sessions.Registry()

    def _user(request: Request) -> str:
        """Who is asking: the login email, or "local" without a login."""
        if user_fn is None:
            return "local"
        try:
            return user_fn(request) or "local"
        except Exception:  # noqa: BLE001
            return "local"

    async def _upkeep() -> None:
        """Apply the registry's clock rules, then ask the provider about
        each session whose page has gone quiet (voice_sessions.sweep)."""
        for rec in reg.sweep():
            live = await asyncio.to_thread(
                _provider_of(rec.get("provider")).is_live,
                rec["provider_session_id"])
            reg.apply_check(rec["id"], live)

    # Named-piece music: /voice/music/search and /voice/music/stream/<id>
    # (design.voice-named-music unit M1).
    from agent.dashboard import voice_music_search as _music_search  # noqa: PLC0415
    _music_search.register_routes(app, authed_fn, denied_fn)

    # Quick-fact web search for the web_search client tool: POST
    # /voice/search (Brave key stays server-side).
    from agent.dashboard import voice_web_search as _web_search  # noqa: PLC0415
    _web_search.register_routes(app, authed_fn, denied_fn)

    # look_at_page: POST /voice/look describes the images the page painted
    # of itself (voice_look.py, weblab voice-look-at-page).
    _voice_look.register_routes(app, authed_fn, denied_fn,
                                user_of=lambda r: _user(r),
                                root_fn=resolve_project_root)
    # Attached images: describe on attach and look_at_image (same weblab).
    from agent.dashboard import voice_images as _voice_images  # noqa: PLC0415
    _voice_images.register_routes(app, authed_fn, denied_fn,
                                  user_of=lambda r: _user(r),
                                  root_fn=resolve_project_root,
                                  window_id_fn=lambda: _window_id())
    # ... and of the tab used last, when that is not the calling one.
    _voice_look_tabs.register_routes(app, authed_fn, denied_fn,
                                     user_of=lambda r: _user(r),
                                     root_fn=resolve_project_root,
                                     live_fn=reg.in_call)

    # Hypermock: the chat's mock cards and the page-run tool (question 944).
    from agent.dashboard import voice_hypermock as _hypermock  # noqa: PLC0415
    _hypermock.register_routes(app, authed_fn, denied_fn)

    # Turn-signal log: POST /voice/turns/log (design.voice-turn-queue U0).
    from agent.dashboard import voice_turn_log as _turn_log  # noqa: PLC0415
    _turn_log.register_routes(app, authed_fn, denied_fn)

    # The Overseer's memory across calls (design.voice-context-window):
    # each turn log batch fills the window of the control session its
    # call belongs to; a window of a replaced control session is removed.
    def _current_control_id() -> str:
        try:
            return _SESSION_ID_FILE.read_text().strip()
        except OSError:
            return ""

    def _window_owner(conv: str) -> str:
        # Never creates a control session: a log write is not a reason to.
        return reg.control_session_for(conv) or _current_control_id()

    def _fill_window(events: list) -> None:
        _voice_context.ingest(events, _window_owner)

    # One hook per process, the newest app's (tests build several apps).
    _turn_log.HOOKS[:] = [h for h in _turn_log.HOOKS
                          if getattr(h, "__name__", "") != "_fill_window"]
    _turn_log.HOOKS.append(_fill_window)
    # The add-or-new guard reads the originator's answer from the same log.
    from agent.dashboard import voice_fold_guard as _fold_guard  # noqa: PLC0415
    _turn_log.HOOKS[:] = [h for h in _turn_log.HOOKS
                          if h is not _fold_guard.note_events]
    _turn_log.HOOKS.append(_fold_guard.note_events)
    # The send guard reads the originator's latest line from the same log.
    from agent.dashboard import voice_send_guard as _send_guard  # noqa: PLC0415
    _turn_log.HOOKS[:] = [h for h in _turn_log.HOOKS
                          if h is not _send_guard.note_events]
    _turn_log.HOOKS.append(_send_guard.note_events)

    # "Separate ask", "combine those asks" and "override" spoken on a call
    # split and combine asks (voice_ask_correct), after the two guards
    # above have seen the line.
    def _correct_routing(events: list) -> None:
        _correct.on_events(
            events, reg.for_provider_session,
            lambda email: _voice_ask_router.enabled(
                resolve_project_root(), email),
            lambda conv: (_fold_guard.holding(conv)
                          or _send_guard.holding(conv)),
            _correct_ops())

    _turn_log.HOOKS[:] = [h for h in _turn_log.HOOKS
                          if getattr(h, "__name__", "") != "_correct_routing"]
    _turn_log.HOOKS.append(_correct_routing)
    if _voice_state.is_owner() and _current_control_id():
        _voice_context.sweep(_current_control_id())
        # A window that does not exist yet is filled from the turn log,
        # newest file first, off the start path.
        log = _turn_log.LOG_FILE
        files = [log] + sorted(log.parent.glob(log.stem + "-*.jsonl"), reverse=True)[:3]
        threading.Thread(target=_voice_context.seed_from_log,
                         args=(_current_control_id(), files),
                         daemon=True, name="voice-context-seed").start()

    def _zone(request: Request) -> str:
        from agent.dashboard import user_zone as _uz  # noqa: PLC0415
        try:
            return _uz.resolve(request.cookies.get(_uz.COOKIE),
                               _uz.state_path(resolve_project_root()),
                               _user(request))[0]
        except Exception:  # noqa: BLE001
            return "UTC"

    def _window_id() -> str:
        """The current control session id, or "" when there is none (a
        stubbed control loop in tests returns no string)."""
        try:
            ctrl = _get_or_create_control_session()
        except Exception:  # noqa: BLE001
            return ""
        return ctrl if isinstance(ctrl, str) else ""

    @app.get("/voice/context")
    async def voice_context_get(request: Request):
        """The context window of the current control session:
        {control_session_id, rows: [{at, role, text}]}. Starts working out
        the reconnect recap so the next connect has it ready."""
        if not authed_fn(request):
            return denied_fn(request)
        ctrl = _window_id()
        rows = _voice_context.load(ctrl) if ctrl else []
        if ctrl:
            _voice_context.precompute(ctrl)
        # The chat is drawn from the display record, word for word; the
        # context window only fills in rows older than that record.
        if ctrl and _multi_pane_mode(_user(request)) == "T1":
            # Weblab voice-multi-pane: the cursor comes from the same read
            # as the rows, so the pane's first GET /voice/live after a
            # refresh takes exactly the rows written since.
            shown, cursor = _voice_display.snapshot(ctrl)
            return JSONResponse({
                "control_session_id": ctrl, "cursor": cursor,
                "rows": _voice_display.restore_rows(ctrl, rows, shown=shown),
            })
        return JSONResponse({
            "control_session_id": ctrl,
            "rows": _voice_display.restore_rows(ctrl, rows) if ctrl else [],
        })

    _voice_live_ws.register(app, authed_fn, user_fn=_user,
                            mode_fn=_multi_pane_mode,
                            window_id_fn=_window_id, reg_fn=lambda: reg)

    @app.get("/voice/live")
    async def voice_live(request: Request):
        """Weblab voice-multi-pane. The rows written to the display record
        after ``?cursor=`` (the cursor GET /voice/context or an earlier
        poll returned; none reads from the start):
        {control_session_id, rows: [{id, at, role, text, ...}], cursor,
        reset}. ``reset`` means the record was archived (New conversation)
        and the pane redraws from GET /voice/context. Answers 304 with no
        body when nothing is new: the ETag is the cursor and the live-words
        counter, and a client that sends no If-None-Match but passes its
        cursor gets the same answer, and when it also passes ``live`` (the
        last ``live_seq``) a change of the live words makes it 200; a
        client that leaves ``live`` out is not following the words.
        ``live`` is {text, page} while the calling pane reports the
        originator's words so far (question 472), else null;
        ``live_agent`` is the same for the Overseer's reply while it is
        spoken.
        ``call`` is the call state (voice_call_state.call_object) for the
        user's open call, or for 10 s after one ended, else null; pass
        ``?page=<this pane's id>`` so ``mine`` says whether this pane
        holds the call, and ``call=<call_fp>`` (the last answer's) to
        follow its changes without If-None-Match.
        Under C the route does not exist (404)."""
        if not authed_fn(request):
            return denied_fn(request)
        if _multi_pane_mode(_user(request)) != "T1":
            return JSONResponse({"error": "not found"}, status_code=404)
        ctrl = _window_id()
        want = request.query_params.get("cursor") or ""
        out, words, call, fp = _voice_live_ws.snapshot(
            reg, _user(request), ctrl, want,
            request.query_params.get("page") or "")
        qp = request.query_params
        # The calling pane (it passes ``cmd=<last seq it applied>``) is
        # handed the mute and hold commands it has not applied; asking is
        # what acknowledges the ones up to its number.
        cmds = []
        if call and call.get("mine") and qp.get("cmd") is not None:
            try:
                applied = int(qp.get("cmd") or 0)
            except ValueError:
                applied = 0
            cmds = _voice_call_state.take_commands(
                call["session_id"], applied, reg._now())
        etag = '"' + out["cursor"] + ('r' if out["reset"] else '') \
            + f'.{words["seq"]}.{fp}"'
        headers = {"ETag": etag, "Cache-Control": "no-store"}
        sent = request.headers.get("if-none-match")
        unchanged = not out["rows"] and not out["reset"] and not cmds and (
            sent == etag or (sent is None and want == out["cursor"]
                             and qp.get("live", str(words["seq"]))
                             == str(words["seq"])
                             and qp.get("call", fp) == fp))
        if unchanged:
            return Response(status_code=304, headers=headers)
        _voice_live_ws.fill(out, ctrl, words, call, fp)
        if call and call.get("mine") and qp.get("cmd") is not None:
            out["cmds"] = cmds
        return JSONResponse(out, headers=headers)

    @app.post("/voice/session/state")
    async def voice_session_state(request: Request):
        """Weblab voice-multi-pane. The calling pane reports what its pill
        shows: {session_id, shown, phase, speaking, muted, held,
        held_reason, sound_muted, can: {mute, hold, sound, hangup}, label}.
        Answers {ok, rev, changed}; ``rev`` rises only when a field
        changed. A session that is not the user's, or not known, answers
        404; one that has ended answers {ok: false, state}. Under C the
        route does not exist (404)."""
        if not authed_fn(request):
            return denied_fn(request)
        user = _user(request)
        if _multi_pane_mode(user) != "T1":
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse({"error": "json object required"}, status_code=400)
        sid = str(body.get("session_id") or "")
        rec = reg.get(sid)
        if rec is None or rec.get("user") != user:
            return JSONResponse({"error": "not found"}, status_code=404)
        if rec.get("state") not in _voice_sessions.OPEN:
            return JSONResponse({"ok": False, "state": rec.get("state")})
        out = _voice_call_state.report(sid, body, reg._now())
        if out is None:
            return JSONResponse({"error": "shown must be a pill state"},
                                status_code=400)
        _voice_interim_words.notify()   # the push sockets send the new state
        return JSONResponse({"ok": True, **out})

    @app.post("/voice/session/command")
    async def voice_session_command(request: Request):
        """Weblab voice-multi-pane. A mirror pane's control of the call:
        {session_id, cmd: "mute"|"hold"|"sound"|"hangup", value: bool,
        page}. Mute (the mic), hold and sound (the Overseer's audio) set
        a value (idempotent); the calling pane takes them from GET /voice/live within about 1.5 s and reports the new
        state. Hang up ends the call at once through the same path as
        POST /voice/sessions/{id}/end, with ``force`` when the calling
        pane is lost. Answers {ok, seq?, rev, pending} or 409 with
        ``reason``: no_call (the session is over), ending (hang up came
        first), not_supported (the calling pane cannot do it), lost (the
        calling pane is not responding). Another user's or an unknown
        session answers 404. Under C the route does not exist (404)."""
        if not authed_fn(request):
            return denied_fn(request)
        user = _user(request)
        if _multi_pane_mode(user) != "T1":
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse({"error": "json object required"}, status_code=400)
        sid = str(body.get("session_id") or "")
        rec = reg.get(sid)
        if rec is None or rec.get("user") != user:
            return JSONResponse({"error": "not found"}, status_code=404)
        cmd = str(body.get("cmd") or "")
        if cmd not in _voice_call_state.COMMANDS:
            return JSONResponse({"error": "cmd must be mute, hold, sound or hangup"},
                                status_code=400)
        value = body.get("value")
        if cmd != "hangup" and not isinstance(value, bool):
            return JSONResponse({"error": "value must be true or false"},
                                status_code=400)
        state = rec.get("state")
        if state == _voice_sessions.ENDED:
            return JSONResponse({"ok": False, "reason": "no_call"}, status_code=409)
        now = reg._now()
        call = _voice_call_state.call_object(rec, "", now) or {}
        if cmd == "hangup":
            _voice_call_state.drop_commands(sid)
            got = await _end_session(sid, user, bool(call.get("lost")))
            if got is None:
                return JSONResponse({"error": "not found"}, status_code=404)
            return JSONResponse({"ok": True, "rev": call.get("rev", 0),
                                 "state": got[0].get("state")})
        if state == _voice_sessions.ENDING:
            return JSONResponse({"ok": False, "reason": "ending"}, status_code=409)
        if not (call.get("can") or {}).get(cmd):
            return JSONResponse({"ok": False, "reason": "not_supported"},
                                status_code=409)
        if call.get("lost"):
            return JSONResponse({"ok": False, "reason": "lost"}, status_code=409)
        out = _voice_call_state.post_command(
            sid, cmd, value, str(body.get("page") or "")[:120], now)
        _voice_interim_words.notify()   # the calling pane's socket takes it now
        return JSONResponse({"ok": True, **out})

    @app.post("/voice/live/words")
    async def voice_live_words(request: Request):
        """Weblab voice-multi-pane. The calling pane's words so far while
        the originator speaks: {page, text}; empty text clears them. They
        reach the other panes in GET /voice/live as ``live``. With
        ``role: "overseer"`` the words are the reply being spoken and
        reach them as ``live_agent``. Answers
        {ok, seq, throttled}: a post closer than 0.15 s to the last is
        refused as throttled and the pane sends its latest words again on
        its next tick. Under C the route does not exist (404)."""
        if not authed_fn(request):
            return denied_fn(request)
        if _multi_pane_mode(_user(request)) != "T1":
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        if not isinstance(body, dict) or not isinstance(body.get("text", ""), str):
            return JSONResponse({"error": "text required"}, status_code=400)
        ctrl = _window_id()
        if not ctrl:
            return JSONResponse({"ok": True, "seq": 0, "throttled": False})
        role = "overseer" if body.get("role") == "overseer" else "you"
        return JSONResponse(_voice_interim_words.post(
            ctrl, str(body.get("page") or "")[:120], body.get("text", ""),
            role=role, cut=body.get("cut") is True))

    @app.post("/voice/scribe/token")
    async def voice_scribe_token(request: Request):
        """Weblab voice-multi-pane, unit LW1. A single-use token for
        realtime Scribe, so the calling page can stream the microphone for
        live words on a phone: {token, block_seconds}. The account's key
        stays on the box. A new block of ten minutes is charged against the
        day's cap (voice_scribe); a refused one answers 429 {reason} and
        the page turns live words off for the call. Under C the route does
        not exist (404)."""
        if not authed_fn(request):
            return denied_fn(request)
        user = _user(request)
        if _multi_pane_mode(user) != "T1":
            return JSONResponse({"error": "not found"}, status_code=404)
        try:
            out = _voice_scribe.mint_token(resolve_project_root(), user)
        except _voice_scribe.ScribeRefused as e:
            status = 429 if e.reason == "over_cap" else 503
            return JSONResponse({"ok": False, "reason": e.reason,
                                 "message": e.message}, status_code=status)
        return JSONResponse({"ok": True, "token": out["token"],
                             "block_seconds": out["block_seconds"],
                             "keyterms": out["keyterms"]})

    @app.post("/voice/display")
    async def voice_display_post(request: Request):
        """The page records a row it drew that the server did not see
        itself: a reflect result or an addendum ({role, text, ref?, ask?}),
        or a line the originator typed during a call ({role: "you", text,
        typed: true, page, id}), which goes to the voice provider and
        nowhere else, so no other device would see it, or the tool steps
        behind an Overseer reply ({role: "steps", steps, page, id}), kept
        with secrets left out. Stored once however many tabs send it; a
        typed line and a steps row are keyed by the sending page and its
        own id, so the same words typed twice are two rows."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        role = body.get("role") if isinstance(body, dict) else None
        text = body.get("text") if isinstance(body, dict) else None
        typed = isinstance(body, dict) and body.get("typed") is True and role == "you"
        if role == "steps":
            from agent.dashboard import voice_steps as _steps  # noqa: PLC0415
            steps = _steps.clean_steps(body.get("steps"))
            ctrl = _window_id()
            if not steps or not ctrl:
                return JSONResponse({"ok": True, "stored": 0})
            page, sent_id = str(body.get("page") or ""), str(body.get("id") or "")
            said = json.dumps(steps, ensure_ascii=False)
            # When the page drew it, so a reload puts it back under its
            # reply and above the originator's next line.
            now, at = time.time(), body.get("at")
            ts = at / 1000 if isinstance(at, (int, float)) \
                and now - 3600 < at / 1000 <= now else now
            n = _voice_display.append(ctrl, [{
                "role": "steps", "text": said, "ts": ts,
                "origin": page[:200],
                "key": _voice_display.row_key("steps", said, page, sent_id)}])
            return JSONResponse({"ok": True, "stored": n})
        if not typed and role not in ("reflect", "addendum"):
            return JSONResponse({"error": "role reflect or addendum and text required"},
                                status_code=400)
        if not isinstance(text, str):
            return JSONResponse({"error": "role reflect or addendum and text required"},
                                status_code=400)
        ctrl = _window_id()
        if not ctrl:
            return JSONResponse({"ok": True, "stored": 0})
        if typed:
            page, sent_id = str(body.get("page") or ""), str(body.get("id") or "")
            row = {"role": "you", "text": text, "ts": time.time(), "typed": True,
                   "conv": "typed", "origin": page[:200]}
            if sent_id:
                row["key"] = _voice_display.row_key("you", text, page, sent_id)
            n = _voice_display.append(ctrl, [row])
            return JSONResponse({"ok": True, "stored": n})
        ref, ask = str(body.get("ref") or ""), str(body.get("ask") or "")
        ask_id = str(body.get("ask_id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ask_id):
            ask_id = ""
        n = _voice_display.append(ctrl, [{
            "role": role, "text": text, "ts": time.time(), "ref": ref, "ask": ask,
            "ask_id": ask_id,
            "key": _voice_display.row_key(role, text, ask, ref)}])
        return JSONResponse({"ok": True, "stored": n})

    @app.delete("/voice/context")
    async def voice_context_delete(request: Request):
        """Start fresh: delete the current control session's window. The
        next call opens with the usual first message and no history."""
        if not authed_fn(request):
            return denied_fn(request)
        ctrl = _window_id()
        return JSONResponse({"ok": True,
                             "deleted": bool(ctrl) and _voice_context.drop(ctrl)})

    @app.post("/voice/render")
    async def voice_render(request: Request):
        """Render transcript text as Markdown HTML: {text} -> {html}."""
        if not authed_fn(request):
            return denied_fn(request)
        if render_md_fn is None:
            return JSONResponse({"error": "renderer unavailable"}, status_code=503)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        text = body.get("text") if isinstance(body, dict) else None
        if not isinstance(text, str):
            return JSONResponse({"error": "text required"}, status_code=400)
        try:
            html = render_transcript_md(text, render_md_fn, breaks=body.get("breaks") is True)
        except Exception:
            _log.exception("voice_page: render error")
            return JSONResponse({"error": "render failed"}, status_code=500)
        return JSONResponse({"html": html})

    @app.get("/voice/framed")
    async def voice_framed_stub(request: Request):
        """What /voice is inside a frame (voice shell U1): posts open-voice."""
        if not authed_fn(request):
            return denied_fn(request)
        return HTMLResponse(_shell_frame.FRAMED_VOICE_STUB_HTML,
                            headers={"Cache-Control": "no-store"})

    @app.get("/voice")
    @serve_ui("voice")
    async def voice_page(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        if _shell_frame.request_is_framed(request.headers):
            return HTMLResponse(_shell_frame.FRAMED_VOICE_STUB_HTML,
                                headers={"Cache-Control": "no-store"})
        html = _PAGE_HTML.replace(
            "/voice/static/voice-main.js",
            "/voice/static/voice-main.js?v=" + _asset_version(),
        )
        html = _icons.add_to_head(html)
        # Voice shell (design.voice-shell~6c1a97d7): one document on every
        # load; a live session decides whether pages load in its frame.
        html = _voice_shell.render_shell(html, nav_fn(request) if nav_fn else "")
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    @app.get("/voice/static/{filename}")
    async def voice_static(request: Request, filename: str):
        if not authed_fn(request):
            return denied_fn(request)
        return _serve_js(filename, request)

    @app.get("/voice/music/file/{filename}")
    async def voice_music_file(request: Request, filename: str):
        """Serve the music-while-waiting test track (mp3 only)."""
        if not authed_fn(request):
            return denied_fn(request)
        if not _MUSIC_NAME_RE.fullmatch(filename):
            return Response(status_code=404)
        path = _MUSIC_DIR / filename
        if not path.is_file():
            return Response(status_code=404)
        return FileResponse(
            path, media_type="audio/mpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.post("/voice/music/log")
    async def voice_music_log_post(request: Request):
        """Append one music-test instrumentation event (JSONL)."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            evt = await request.json()
        except Exception:
            return JSONResponse({"error": "json body required"}, status_code=400)
        if not isinstance(evt, dict):
            return JSONResponse({"error": "object required"}, status_code=400)
        _append_music_log(evt)
        return JSONResponse({"ok": True})

    @app.get("/voice/music/log")
    async def voice_music_log_get(request: Request):
        """Return the last N music-test events (default 500)."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            limit = max(1, min(int(request.query_params.get("limit", "500")), 5000))
        except ValueError:
            limit = 500
        return JSONResponse({"events": _read_music_log(limit)})

    @app.get("/voice/session")
    async def voice_session(request: Request):
        """Session info, and a conversation token when a call may start.

        ?intent=info     what the page needs at load: the control session
                         id and the user's open session, if any. No token.
        ?intent=connect  the page is starting a call: the session is
                         recorded as connecting and its id is returned
                         with the token. &mine=<id> names the session
                         this page held before; it is ended first.
                         &page=<id> names the page; a session the same
                         page began and that is still connecting (a
                         start it cancelled or that timed out before
                         this route answered) is ended first.
        ?intent=warm     the page came back into view: answered as
                         info. Both let the server fetch a token ahead
                         of the tap (voice_prewarm).
        (no intent)      pages whose script predates the registry: a
                         token, and no record until the page registers.
        &tools=server    with intent=connect: the page can pick up an ask
                         a server tool started. When the provider can
                         reach this server, ask_reflect and
                         list_reflect_asks then run as server tools for
                         this call; the answer's "tools" says which
                         ("server" or "page").

        One voice session per user, as a take-over (originator,
        question 287, 2026-12-19). A connect while the user has another
        open session ends it (Registry.take_over): a quiet or connecting
        one at once, a live one is asked to end and the answer is
        {already_active: true, state: "ending", ...} with no token
        until its page hangs up (within one heartbeat) or
        TAKEOVER_WAIT_S passes; the page polls. info and warm answer
        already_active while the user has an open session, and change
        nothing. A connect whose record was taken over by a later start
        while it fetched its token answers {superseded: true} and no
        token.

        A connect answer carries "timing": where the server's time
        went (upkeep_ms, prepare_ms and prepare_call, token_ms,
        token_ahead, total_ms). The same line goes to the journal.

        On ElevenLabs 429, returns HTTP 429 with {error, busy: true}.
        """
        if not authed_fn(request):
            return denied_fn(request)
        user = _user(request)
        intent = request.query_params.get("intent", "")
        mine = request.query_params.get("mine", "")
        # The user's provider (Settings, voice.provider). ElevenLabs
        # unless they picked another; then no stored agent, no token
        # ahead of the tap and no server tools.
        prov = _provider_for(user)
        on_el = prov is _provider
        try:
            if intent == "connect" and mine:
                held = reg.get(mine)
                if (held and held.get("user") == user
                        and held.get("state") in _voice_sessions.OPEN):
                    reg.ended(mine, user, "page_reconnect")
            page_id = request.query_params.get("page", "")
            if intent == "connect":
                reg.end_abandoned(user, page_id)
            t0 = time.monotonic()
            # Server tools need a page that picks up an ask the server
            # started (it sends tools=server) and a route the provider
            # can call. Otherwise every tool is a client tool, as before.
            route = (await asyncio.to_thread(_tool_route)
                     if on_el and intent == "connect"
                     and request.query_params.get("tools") == "server"
                     else None)
            await _upkeep()
            t_upkeep = time.monotonic()
            # One voice session per user (originator, question 287,
            # 2026-12-19): a start takes the user's call over instead of
            # being refused. A live call elsewhere is asked to end and
            # this start waits for it (the page polls while the answer
            # says ending); a quiet or still-connecting one is ended at
            # once (Registry.take_over). info and warm only look.
            active = (reg.take_over(user) if intent == "connect"
                      else reg.open_for(user))
            if active:
                return JSONResponse({
                    "already_active": True,
                    "session_id": active["id"],
                    "state": active["state"],
                    "conversation_id": active.get("provider_session_id") or "",
                    "control_session_id": (active.get("control_session_id")
                                           or _get_or_create_control_session()),
                    "registered_at": reg.public(active)["connected_at"]
                    or reg.public(active)["started_at"],
                    "start_timeout_s": _voice_sessions.START_TIMEOUT_S,
                    # Weblab voice-multi-pane: a pane that opens while a
                    # call runs on another device is exactly the mirror.
                    **_multi_pane_field(user),
                    **_reply_display.field(user),
                })
            session_id = _get_or_create_control_session()
            if intent in ("info", "warm"):
                # The page loaded or came back into view: fetch a token
                # ahead of the tap (voice_prewarm), off this request.
                if on_el:
                    scry_sql = _scry_mode(user)
                    _stash.kick(user, lambda: _fetch_ahead(scry_sql))
                _voice_context.precompute(session_id)
                return JSONResponse({
                    "already_active": False,
                    "control_session_id": session_id,
                    "provider": prov.NAME,
                    "start_timeout_s": _voice_sessions.START_TIMEOUT_S,
                    # Weblab voice-music-react: read by the React page.
                    "voice_music_react": _music_react_mode(user),
                    # Weblab voice-keep-music: read by the React page's
                    # store before the app takes the phone's audio.
                    "voice_keep_music": _keep_music_mode(user),
                    "voice_music_duck": _music_duck_mode(user),
                    "voice_go_to": _go_to_mode(user),
                    "voice_page_actions": _page_actions_mode(user),
                    "voice_spoken_reflect": _reflect_voice_mod.mode(user),
                    "reflect_ack": _reflect_voice_mod.ack_on(user),
                    **_multi_pane_field(user),
                    **_reply_display.field(user),
                })
            tools_on = "server" if route else "page"
            # The record is made before the first wait below, so a
            # second request of the user that arrives during it is
            # answered already_active.
            rec = (reg.begin(user, prov.NAME, session_id, tools=tools_on,
                             page=page_id)
                   if intent == "connect" else None)
            try:
                # Bring the stored agent to the current prompt, tools
                # and settings: no provider call when nothing changed
                # since the last push, one PATCH when something did.
                # Off the event loop: the dashboard keeps answering.
                # On Gemini Live, prepare() creates this call's
                # interaction and returns its id.
                report: dict = {}
                # What the call remembers of the calls before it
                # (design.voice-context-window): rows, the background
                # note and the "Welcome back" recap.
                restore = (await asyncio.to_thread(
                    lambda: _voice_context.restore(
                        session_id, None, _zone(request),
                        pending=_ask_page_mode(user) != "C",
                        current_call=(rec or {}).get("id")))
                    if intent == "connect" else None)
                recap = (restore or {}).get("recap")
                # Weblab voice-scry-sql: T1 adds the scry_sql tool, T2
                # the query tool, each with its prompt section and on its
                # own stored ElevenLabs agent.
                scry_sql = _scry_mode(user)
                # Weblab voice-nato-keys: Gemini Live builds this call's
                # own spec, so it carries the rule; a stored ElevenLabs
                # agent is shared, so the rule goes as a prompt override.
                nato = _nato_mode(user)
                # Weblab voice-go-to: the same, for the Go-to rule.
                goto = _go_to_mode(user)
                actions = _page_actions_mode(user)
                tracks = _tracks_view_mode(user)
                # Weblab voice-reflect-to-overseer: the same, for the Reflect chat rule.
                feed = _reflect_feed.mode(user)
                look = _voice_look.mode(resolve_project_root(),
                                        None if user == "local" else user)
                spec = _session_spec(scry_sql, nato if not on_el else "C",
                                     goto if not on_el else "C",
                                     actions if not on_el else "C",
                                     feed if not on_el else "C",
                                     look if not on_el else "C",
                                     tracks=tracks if not on_el else "C")
                if recap and not on_el:
                    # Gemini Live: the spec is this call's own, and its
                    # opening line is the first message.
                    spec = dataclasses.replace(spec, first_message=recap)
                if not on_el:
                    # Gemini Live: the voice chosen in Settings, or the
                    # catalogue's default (Fola), named on this call's
                    # interaction (originator Q246), so the call speaks
                    # in the voice the picker shows.
                    gv = _voice_catalogue.chosen(user, prov.NAME)
                    if gv:
                        spec = dataclasses.replace(
                            spec, provider_voice=gv["provider_voice_id"])
                agent_id = await asyncio.to_thread(
                    lambda: prov.prepare(spec, _agent_store(scry_sql),
                                         route, report=report))
                t_prepare = time.monotonic()
                info = (_stash.take(user, agent_id)
                        if rec and on_el else None)
                ahead = info is not None
                if info is None:
                    info = await asyncio.to_thread(prov.connect_info, agent_id)
                if recap and on_el:
                    # ElevenLabs: the stored agent is shared, so the
                    # recap goes as this call's first_message override.
                    info = {**info, "first_message": recap}
                if on_el and (nato == "T1" or goto == "T1" or look == "T1"
                              or _reflect_feed.gives_exchanges(feed)):
                    info = {**info, "prompt": _voice_look.with_rule(
                        _reflect_feed.with_rule(
                            _voice_goto.with_rule(
                                _voice_nato.with_rule(spec.system_prompt, nato),
                                goto, actions, tracks), feed), look)}
                voice = (_voice_catalogue.chosen(user, "elevenlabs")
                         if on_el else None)
                if voice and voice["provider_voice_id"] != spec.voice_id:
                    # The voice chosen in Settings (originator Q246),
                    # as this call's tts.voice_id override. The agent's
                    # own voice needs no override.
                    info = {**info, "voice_id": voice["provider_voice_id"]}
            except Exception:
                if rec:
                    reg.ended(rec["id"], user, "connect_failed")
                raise
            if rec and rec.get("state") not in _voice_sessions.OPEN:
                # Another start of this user took over while this one
                # fetched its token: hand out no token.
                return JSONResponse({
                    "superseded": True, "moved": True,
                    "session_id": rec["id"], "state": rec["state"],
                })
            t_end = time.monotonic()
            timing = {
                "upkeep_ms": int((t_upkeep - t0) * 1000),
                "prepare_ms": int((t_prepare - t_upkeep) * 1000),
                "prepare_call": report.get("call", "none"),
                "token_ms": int((t_end - t_prepare) * 1000),
                "token_ahead": int(ahead),
                "total_ms": int((t_end - t0) * 1000),
            }
            _prewarm.log_connect(timing, rec["id"] if rec else "")
            out = {
                "conversation_token": info.get("token", ""),
                "agent_id": agent_id,
                "control_session_id": session_id,
                "provider": prov.NAME,
                "connect": info,
                "tools": tools_on,
                "timing": timing,
                "progress": progress_settings(),
                # The clean-track recorder (voice_audio): record the
                # user's own turns when their setting is on.
                "record_audio": _voice_audio.recording_on(user),
                # Weblab voice-hold: C or T1 (automatic hold).
                "voice_hold": _hold_mode(user),
                # Weblab voice-unread-reminder: C, T1, T2, T3 or T4.
                "voice_unread_reminder": _unread_reminder_mode(user),
                # Weblab voice-multi-pane: T1 makes this page report its
                # call state (POST /voice/session/state).
                "voice_multi_pane": _multi_pane_mode(user),
                **_reply_display.field(user),
                "voice_music_react": _music_react_mode(user),
                "voice_music_duck": _music_duck_mode(user),
                "voice_go_to": _go_to_mode(user),
                "voice_page_actions": _page_actions_mode(user),
                # Weblab voice-spoken-reflect: C or T1, and the clip switch.
                "voice_spoken_reflect": _reflect_voice_mod.mode(user),
                "reflect_ack": _reflect_voice_mod.ack_on(user),
                # Weblab voice-reflect-to-overseer: T1, C or off.
                "voice_reflect_to_overseer": _reflect_feed.mode(user),
            }
            if restore is not None:
                out["restore"] = restore
            if rec:
                out["session_id"] = rec["id"]
                out["heartbeat_s"] = _voice_sessions.HEARTBEAT_S
            return JSONResponse(out)
        except VoiceBusyError as exc:
            _log.warning("voice_page: ElevenLabs 429 — %s", exc)
            return JSONResponse({"error": str(exc), "busy": True}, status_code=429)
        except Exception as exc:
            _log.exception("voice_page: session error")
            return JSONResponse({"error": str(exc)}, status_code=500)

    @app.post("/voice/session/register")
    async def voice_session_register(request: Request):
        """The page reports that its call is connected.

        Body: {conversation_id, control_session_id, session_id?}. The
        session becomes live. Answers {ok: true, session_id, state,
        heartbeat_s}; or {ok: false, state} when an end was asked for
        while the call connected, and the page must end the call.
        """
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
            conv_id = str(body.get("conversation_id") or "").strip()
            ctrl_id = str(body.get("control_session_id") or "").strip()
            sid = str(body.get("session_id") or "").strip()
            if not conv_id:
                return JSONResponse({"error": "conversation_id required"}, status_code=400)
            user = _user(request)
            rec = reg.register(user, _provider_for(user).NAME, conv_id,
                               ctrl_id, sid)
            if rec["state"] not in _voice_sessions.OPEN:
                return JSONResponse({"ok": False, "session_id": rec["id"],
                                     "state": rec["state"],
                                     "moved": reg.moved(rec)})
            return JSONResponse({"ok": True, "session_id": rec["id"],
                                 "state": rec["state"],
                                 "heartbeat_s": _voice_sessions.HEARTBEAT_S})
        except Exception as exc:
            _log.exception("voice_page: register error")
            return JSONResponse({"error": str(exc)}, status_code=500)

    @app.post("/voice/session/heartbeat")
    async def voice_session_heartbeat(request: Request):
        """The page that holds a call reports in: {session_id} ->
        {state, asks}. "ending" or "ended" tells the page to end the
        call; "unknown" tells it to register again. asks counts the asks
        a server tool started for this session; when it grows the page
        picks the new ask up from GET /voice/jobs."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        sid = str(body.get("session_id") or "") if isinstance(body, dict) else ""
        state = reg.heartbeat(sid, _user(request))
        return JSONResponse({
            "state": state,
            "asks": reg.asks(sid) if state != "unknown" else 0,
            # The user started a call elsewhere (take-over): the page
            # says "This call moved to another device or tab".
            "moved": reg.moved(reg.get(sid)) if state != "unknown" else False})

    @app.post("/voice/session/ended")
    async def voice_session_ended(request: Request):
        """The page that held a call says it is over: {session_id,
        detail?}. detail is why, when the page did not end the call
        (close code, close reason, error text); it goes on the session's
        line in voice-sessions.jsonl."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        sid = str(body.get("session_id") or "") if isinstance(body, dict) else ""
        detail = body.get("detail") if isinstance(body, dict) else None
        rec = reg.ended(sid, _user(request), "page_ended", detail=detail)
        if rec:
            _send_held_request(rec)
        return JSONResponse({"ok": True, "state": rec["state"] if rec else "unknown"})

    @app.post("/voice/session/token")
    async def voice_session_token(request: Request):
        """A fresh connect token for this user's live call: {session_id}
        -> {connect: {kind, interaction_id, token, ...}}. The Gemini Live
        adapter asks for one when it reconnects after its first token
        aged out (30 minutes by default). Only for a provider whose
        CAPABILITIES say resumable, and only the call's own user."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        sid = str(body.get("session_id") or "") if isinstance(body, dict) else ""
        rec = reg.get(sid)
        if (not rec or rec.get("user") != _user(request)
                or rec.get("state") not in _voice_sessions.OPEN
                or not rec.get("provider_session_id")):
            return JSONResponse({"error": "unknown session"}, status_code=404)
        prov = _provider_of(rec.get("provider"))
        if not getattr(prov, "CAPABILITIES", {}).get("resumable"):
            return JSONResponse({"error": "provider does not reconnect"}, status_code=409)
        try:
            info = await asyncio.to_thread(prov.connect_info,
                                           rec["provider_session_id"])
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_page: token refresh failed: %s", exc)
            return JSONResponse({"error": str(exc)}, status_code=502)
        return JSONResponse({"connect": info})

    @app.get("/voice/session/why")
    async def voice_session_why(request: Request):
        """Why a call ended before the agent spoke, in the provider's words.

        Query: session_id (this user's session, from the token answer)
        and conversation_id (the provider's id for the call). Answers
        {status, reason, code}; reason is "" when the provider's record
        names none or could not be read. The page shows the reason under
        "The voice call ended before it started."
        """
        if not authed_fn(request):
            return denied_fn(request)
        sid = str(request.query_params.get("session_id") or "")
        conv = str(request.query_params.get("conversation_id") or "").strip()
        rec = reg.get(sid)
        if (not conv or not rec or rec.get("user") != _user(request)
                or rec.get("provider_session_id") not in ("", None, conv)):
            return JSONResponse({"error": "unknown session"}, status_code=404)
        found = await asyncio.to_thread(
            _provider_of(rec.get("provider")).end_reason, conv)
        return JSONResponse(found or {"status": "", "reason": "", "code": None})

    @app.delete("/voice/session")
    async def voice_session_end(request: Request):
        """End every open session of this user.

        Sent by pages whose script predates the registry, when their call
        ends. Pages with the current script use POST /voice/session/ended
        for their own call; a call another page holds is taken over by a
        start (GET /voice/session?intent=connect).
        """
        if not authed_fn(request):
            return denied_fn(request)
        reg.clear_user(_user(request), "cleared")
        return JSONResponse({"ok": True})

    @app.get("/voice/sessions")
    async def voice_sessions_list(request: Request):
        """The live-sessions control's data.

        {sessions: open sessions, oldest first; recent: the last ended
        ones; unheld: calls the provider counts as live that no open
        session here holds; provider: {name, server_end, listed}; you}.
        """
        if not authed_fn(request):
            return denied_fn(request)
        await _upkeep()
        # provider_label names each session's own provider in the text
        # the page shows ("Gemini Live still counts this call as live").
        rows = [dict(reg.public(r),
                     provider_label=_providers.label(r.get("provider") or ""))
                for r in reg.rows()]
        open_rows = [r for r in rows if r["state"] in _voice_sessions.OPEN]
        recent = [r for r in rows if r["state"] == _voice_sessions.ENDED][:5]
        try:
            agent_id = _AGENT_ID_FILE.read_text().strip()
        except OSError:
            agent_id = ""
        listed = await asyncio.to_thread(_provider.live_conversations, agent_id)
        held = {r["provider_session_id"] for r in open_rows}
        unheld = [c for c in (listed or []) if c["conversation_id"] not in held]
        return JSONResponse({
            "sessions": open_rows,
            "recent": recent,
            "unheld": unheld,
            "provider": {
                "name": _provider_for(_user(request)).NAME,
                "server_end": bool(_provider_for(_user(request))
                                   .CAPABILITIES.get("server_end")),
                "listed": listed is not None,
                # unheld calls come from this provider's list, whatever
                # this user picked.
                "listed_label": _providers.label(_provider.NAME),
            },
            "you": _user(request),
        })

    async def _end_session(session_id: str, user: str, force: bool):
        """Ask a session to end (the body of POST /voice/sessions/{id}/end,
        also used by hang up from a mirror pane). None when the session is
        not known."""
        rec = reg.request_end(session_id, by=user, force=force)
        if rec is None:
            return None
        prov = _provider_of(rec.get("provider"))
        how = prov.end(rec.get("provider_session_id") or "")
        if (rec["state"] == _voice_sessions.ENDING
                and reg.public(rec)["quiet"] and rec.get("provider_session_id")):
            live = await asyncio.to_thread(
                prov.is_live, rec["provider_session_id"])
            reg.apply_check(session_id, live)
            rec = reg.get(session_id) or rec
        return rec, how

    @app.post("/voice/sessions/{session_id}/end")
    async def voice_sessions_end(request: Request, session_id: str):
        """Ask for a session to end, from any page.

        The session becomes "ending": no token is handed to its user,
        and the page that holds the call ends it at its next heartbeat.
        When that page is quiet the provider is asked whether the call
        is over. Body {force: true} ends the record at once.
        """
        if not authed_fn(request):
            return denied_fn(request)
        force = False
        try:
            body = await request.json()
            force = bool(isinstance(body, dict) and body.get("force"))
        except ValueError:
            pass
        got = await _end_session(session_id, _user(request), force)
        if got is None:
            return JSONResponse({"error": "session not found"}, status_code=404)
        rec, how = got
        return JSONResponse({"ok": True, "session": reg.public(rec),
                             "server_end": bool(how.get("ended")),
                             "how": how.get("how"), "detail": how.get("detail")})

    # The Overseer's server tools: POST /voice/tools/ask_reflect,
    # /voice/tools/list_reflect_asks, /voice/tools/list_activity,
    # /voice/tools/read and /voice/tools/mark_read,
    # called by the provider with the webhook secret (no dashboard login).
    _server_tools.register_routes(
        app, reg,
        jobs_fn=_asks,
        create_job_fn=_create_job,
        control_session_fn=_get_or_create_control_session,
        add_fn=_add_to_ask,
        told_fn=_told_by_tool,
        read_fn=_read_state_of,
        pulled_fn=_note_pulled,
        correct_ops=_correct_ops())

    # A line typed with no call held: answered here as text, for any
    # voice provider (voice_text.py, originator directive 030e5934).
    from agent.dashboard import voice_text as _voice_text  # noqa: PLC0415
    _voice_text.register_routes(
        app, authed_fn, denied_fn,
        user_of=_user, zone_of=_zone,
        control_session_fn=_get_or_create_control_session,
        spec_fn=_session_spec, scry_mode=_scry_mode, nato_mode=_nato_mode,
        jobs_fn=_asks,
        create_job_fn=_create_job, add_fn=_add_to_ask,
        multi_pane=lambda user: _multi_pane_mode(user) == "T1",
        page_go=lambda user: _go_to_mode(user) == "T1" and _page_actions_mode(user) == "T1")

    # @reflect in the Overseer chat: typed lines to a dedicated Claude
    # control session, streamed back (reflect_chat.py).
    from agent.dashboard import reflect_chat as _reflect_chat  # noqa: PLC0415
    from agent.dashboard import reflect_speech as _reflect_speech  # noqa: PLC0415
    _reflect_chat.register_routes(
        app, authed_fn, denied_fn, user_of=_user,
        # The weblab arm and the reply and chime switches of this user (reflect_speech.policy).
        policy_fn=lambda req: _reflect_speech.policy(resolve_project_root(), _user(req)),
        window_id_fn=_window_id)
    # Spoken "at reflect" (weblab voice-spoken-reflect): the cached
    # Acknowledged clip and the routing log (reflect_voice.py).
    from agent.dashboard import reflect_voice as _reflect_voice  # noqa: PLC0415
    _reflect_voice.register_routes(app, authed_fn, denied_fn, user_fn=_user)
    # The Overseer sees the Reflect chat (weblab voice-reflect-to-overseer):
    # the earlier exchanges it has not seen, and the record that it has.
    _reflect_feed.register_routes(app, authed_fn, denied_fn, chat_fn=_reflect_chat.get_chat, user_of=_user)

    @app.post("/voice/ask")
    async def voice_ask(request: Request):
        """Receive ask_reflect client tool call; create + launch a job."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
            text = body.get("text", "").strip()
            session_id = body.get("control_session_id", "")
            if not text:
                return JSONResponse({"error": "text required"}, status_code=400)
            refused = _voice_tools.control_token_problem(text)
            if refused:
                return JSONResponse({"error": refused}, status_code=400)
            if not session_id:
                # Fallback: use persistent session
                session_id = _get_or_create_control_session()
            # The voice session that asked: its result goes to that call
            # while it is open (voice_delivery, POST /voice/deliver/claim).
            voice_sid = str(body.get("voice_session_id") or "")[:64]
            same = (_find_duplicate_ask(_jobs.values(), voice_sid, text)
                    if voice_sid else None)
            if same is not None:
                _log.info("voice_page: ask repeats %s (extra %d chars)",
                          same.job["job_id"], len(same.extra))
                if same.extra:
                    try:
                        _add_to_ask(same.root_id, same.extra,
                                    {"voice_session_id": voice_sid})
                    except Exception:  # noqa: BLE001
                        _log.exception("voice_page: extra words of a "
                                       "repeated ask not added")
                answer = _server_tools.ask_answer(same.root_id, text)
                return JSONResponse({"job_id": same.root_id,
                                     "confirmation": answer["confirmation"],
                                     "read_back": answer["read_back"]})
            # The originator's own lines before this ask (voice-said.js).
            said = _clean_said(body.get("said"))
            extra = {}
            if voice_sid:
                extra["voice_session_id"] = voice_sid
            if said:
                extra["said"] = said
            job_id = (_create_job(session_id, text, extra) if extra
                      else _create_job(session_id, text))
            answer = _server_tools.ask_answer(job_id, text)
            return JSONResponse({"job_id": job_id,
                                 "confirmation": answer["confirmation"],
                                 "read_back": answer["read_back"]})
        except Exception as exc:
            _log.exception("voice_page: ask error")
            return JSONResponse({"error": str(exc)}, status_code=500)

    @app.post("/voice/job/{job_id}/addendum")
    async def voice_job_addendum(request: Request, job_id: str):
        """The add_to_reflect_ask client tool: add {text} to the ask
        job_id. Answers {added: true, ask_id, addendum_id, confirmation,
        job}, or {added: false, reason} when the ask cannot take it, or
        {added: false, ask_first: true, ask_id, question} when
        originator_asked_to_add is not true (nothing is added)."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        text = str((body or {}).get("text") or "").strip() \
            if isinstance(body, dict) else ""
        if not text:
            return JSONResponse({"error": "text required"}, status_code=400)
        refused = _voice_tools.control_token_problem(text)
        if refused:
            return JSONResponse({"error": refused}, status_code=400)
        said = _clean_said(body.get("said"))
        out = _add_to_ask(
            _server_tools.clean_ask_id(job_id), text,
            {"said": said} if said else None,
            asked=_server_tools.asked_to_add(
                body.get("originator_asked_to_add")))
        if out.get("added"):
            out["job"] = _job_public(_jobs[out["addendum_id"]])
        return JSONResponse(out)

    @app.get("/voice/jobs")
    async def voice_jobs_list(request: Request):
        """Jobs a (re)loaded page must pick up: every job still running,
        and every finished job whose result has not been delivered to an
        Overseer. Oldest first. Used on page load and on reconnect."""
        if not authed_fn(request):
            return denied_fn(request)
        _resync_jobs()
        rows = [j for j in _asks()
                if j.get("status") == "running"
                or (j.get("status") in _TERMINAL
                    and j.get("status") != "cancelled"
                    and not j.get("delivered"))]
        rows.sort(key=lambda j: j.get("started_at") or "")
        return JSONResponse({"jobs": [_job_public(j) for j in rows]})

    @app.get("/voice/asks")
    async def voice_asks_list(request: Request):
        """The Asks list on /voice (originator, question 288,
        2026-12-19): running and recent asks, newest first, each with
        its state and how long it ran. {asks: [job fields (_job_public)
        plus duration_s and addenda]}. Addenda are counted on their ask
        and not listed. ?limit=N (default 30, at most 100). Read-only;
        a tap on a row opens the ask's history (GET
        /voice/job/{id}/history)."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            limit = max(1, min(int(request.query_params.get("limit", "30")), 100))
        except ValueError:
            limit = 30
        _resync_jobs()
        return JSONResponse({"asks": _recent_asks(limit)})

    @app.get("/voice/asks/index")
    async def voice_asks_index(request: Request):
        """The Asks page's rows (voice_asks_index.enrich): each ask of
        GET /voice/asks plus its directives, tracks, registry questions,
        a `state` label and `needs_you`; {asks, tracks,
        answer_route_takes_text}. ?limit=N (default 100, at most 200).
        ?track=a,b (tracks-view U22) keeps only the asks routed to any of
        those tracks, filtering before the limit so an ask older than the
        newest ``limit`` is still found; no track returns today's payload.
        Read-only."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            limit = max(1, min(int(request.query_params.get("limit", "100")), 200))
        except ValueError:
            limit = 100
        picked = list(dict.fromkeys(
            t.strip() for t in request.query_params.get("track", "").split(",") if t.strip()))
        _resync_jobs()
        from agent.dashboard import voice_asks_index  # noqa: PLC0415
        # With a track selection, enrich all asks so the filter runs before
        # the limit; without one, keep today's newest-``limit`` path.
        fetch = None if picked else limit
        rows = _recent_asks(fetch)
        # Answer routing forks come back apart, for the page's "Answer
        # routing" filter alone (question 1124). They carry no read state:
        # they are never unread.
        forks = _recent_asks(fetch, routing=True)
        for row in rows + forks:
            # A finished ask shows how long it ran. Time since its start would
            # change every second, and the list's ETag with it.
            if row["status"] in _TERMINAL and row["job_id"] in _jobs:
                row["elapsed_s"] = _duration_s(_jobs[row["job_id"]])
        for row in forks:
            row["routing"] = True
            for key in ("read_state", "read_at", "read_via"):
                row.pop(key, None)
        # One enrich for both: it reads the registry and the tracks, and the
        # page asks every 2 seconds.
        out = await asyncio.to_thread(
            voice_asks_index.enrich, rows + forks, _jobs,
            _ask_updates.updates_by_ask(), render_md=context_md_fn)
        out["routing"] = [r for r in out["asks"] if r.get("routing")]
        out["asks"] = [r for r in out["asks"] if not r.get("routing")]
        if picked:
            sel = set(picked)

            def routed(r: dict) -> bool:
                return bool(sel & set(r.get("tracks") or []))

            out["asks"] = [r for r in out["asks"] if routed(r)][:limit]
            out["routing"] = [r for r in out["routing"] if routed(r)][:limit]
        from agent.dashboard import voice_asks_links  # noqa: PLC0415
        await asyncio.to_thread(voice_asks_links.attach,
                                out["asks"] + out["routing"])
        from agent.lib import drafts  # noqa: PLC0415
        try:
            # Unsent directive drafts, listed above the asks (question 945).
            out["drafts"] = await asyncio.to_thread(drafts.list_drafts)
        except Exception:  # noqa: BLE001 - the page lists asks without them
            _log.warning("asks index: drafts not read", exc_info=True)
        # This process's /voice/asks/question-answer passes a card's free
        # text on. The page shows the free-form box only when this is
        # true. It is set here, beside that route, and not in
        # voice_asks_index: that module is imported at first use, so a
        # process started before the route took text can load the new
        # module, and a flag set there would promise a route this
        # process does not have. An option tapped with words typed would
        # then be recorded without the words.
        out["answer_route_takes_text"] = True
        # The page asks every 2 seconds and the rows are large: an unchanged
        # list is a 304, which the browser answers from its own copy.
        response = JSONResponse(out)
        etag = f'"{hashlib.sha1(response.body).hexdigest()}"'
        if request.headers.get("if-none-match") == etag:
            return Response(status_code=304, headers={"ETag": etag})
        response.headers["ETag"] = etag
        return response

    @app.post("/voice/asks/question-answer")
    async def voice_asks_question_answer(request: Request):
        """An answer from a question card of an ask's open question: body
        {n, key} for a tap on an option button, {n, text} for words typed
        in the card's free-form box, or {n, key, text} for both on one
        answer. Records the answer in the question registry (via
        "dashboard"), releases what waited on it and tells the poser, as
        `reflect question answer` does. Empty text is refused. {ok, n,
        key, text, result}, or {error, message} with 400 or 409."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        from agent.dashboard import voice_asks_index  # noqa: PLC0415
        out, status = await asyncio.to_thread(
            voice_asks_index.answer_question, body.get("n"), body.get("key"),
            body.get("text"))
        return JSONResponse(out, status_code=status)

    @app.get("/voice/unread")
    async def voice_unread(request: Request):
        """How much is waiting unread, for the call's reminder (weblab
        voice-unread-reminder): {reports, asks}. reports are landed
        reports of the feed window that the caller has not marked read in
        the Inbox; asks are finished asks whose result is unread
        (voice_read_state). Read-only."""
        if not authed_fn(request):
            return denied_fn(request)
        return JSONResponse(_unread_counts(_user(request), read_fn))

    @app.get("/voice/job/{job_id}")
    async def voice_job_status(request: Request, job_id: str):
        """Poll job status. Returns {status, result?, elapsed_s, delivered}."""
        if not authed_fn(request):
            return denied_fn(request)
        job = _jobs.get(job_id)
        if job is None:
            return JSONResponse({"error": "job not found"}, status_code=404)
        return JSONResponse(_job_public(job))

    history_md: dict[str, str] = {}

    def _history_md(text: str) -> str:
        """render_transcript_md, remembered per text for the pop-up's polls."""
        html = history_md.get(text)
        if html is None:
            html = render_transcript_md(text, render_md_fn)
            if len(history_md) >= _HISTORY_MD_CACHE_MAX:
                history_md.pop(next(iter(history_md)))
            history_md[text] = html
        return html

    @app.get("/voice/job/{job_id}/history")
    async def voice_job_history(request: Request, job_id: str):
        """The history of the ask job_id belongs to, oldest first: the
        ask, its addenda, their updates and results (_ask_history).
        Read-only; what the ask pop-up shows."""
        if not authed_fn(request):
            return denied_fn(request)
        _resync_jobs()
        out = _ask_history(job_id)
        if out is None:
            return JSONResponse({"error": "job not found"}, status_code=404)
        if render_md_fn is not None:
            add_history_html(out, _history_md)
            # A question posted again in the text is drawn as its card.
            from agent.dashboard import voice_asks_index, voice_asks_reposed  # noqa: PLC0415
            voice_asks_reposed.add_history_parts(out, _history_md, voice_asks_index._registry_questions)
        return JSONResponse(out)

    @app.post("/voice/job/{job_id}/delivered")
    async def voice_job_delivered(request: Request, job_id: str):
        """The page handed this job's result to a live Overseer. It is
        not offered again (late delivery, /voice/jobs, /voice/feed)."""
        if not authed_fn(request):
            return denied_fn(request)
        job = _jobs.get(job_id)
        if job is None:
            return JSONResponse({"error": "job not found"}, status_code=404)
        if job.get("status") not in _TERMINAL:
            return JSONResponse({"error": "job still running"}, status_code=409)
        if not job.get("delivered"):
            job["delivered"] = True
            job["delivered_at"] = _iso_now()
            job.setdefault("delivered_via", "inject")
            _save_jobs()
        return JSONResponse({"ok": True, "job_id": job_id})

    @app.post("/voice/asks/read")
    async def voice_asks_read(request: Request):
        """Record that results of asks were read (voice_read_state).
        Body {via, ask_id?, jobs?, updates?}: via is "spoken" (the
        Overseer finished speaking them: jobs are the ids of the results
        and updates the ids of the track updates it said), "opened" (the
        originator opened ask_id on screen: everything on it up to now)
        or "shown" (a result drawn in full with no call up; jobs names
        it). Answers {asks: [{ask_id, state, read_at, read_via}]}. This
        records state only; it delivers nothing."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return JSONResponse({"error": "json body required"},
                                status_code=400)
        via = str(body.get("via") or "")
        if via not in _read_state.VIAS:
            return JSONResponse({"error": "via must be one of "
                                 + ", ".join(_read_state.VIAS)},
                                status_code=400)

        def ids(key: str) -> list[str]:
            raw = body.get(key) or []
            if not isinstance(raw, list):
                return []
            return [str(x) for x in raw if isinstance(x, (str, int))][:50]

        job_ids, update_ids = ids("jobs"), ids("updates")
        pulled = str(body.get("pulled_session") or "")
        if pulled and via == _read_state.VIA_SPOKEN:
            job_ids += _take_pulled(pulled, str(body.get("pulled_token") or ""))
        ask_id = str(body.get("ask_id") or "")
        out, seen = [], set()
        if ask_id:
            targets = [(ask_id, [], [])]
        else:
            targets = [(j, [j], []) for j in job_ids]
            for uid in update_ids:
                owner = next((a for a, rows in
                              _ask_updates.updates_by_ask().items()
                              if any(r.get("id") == uid for r in rows)), "")
                if owner:
                    targets.append((owner, [], [uid]))
        _resync_jobs()
        for target, jobs_read, updates_read in targets:
            root = _ask_of(target)
            if root is None:
                continue
            state = _mark_read(target, via, job_ids=jobs_read,
                               update_ids=updates_read)
            if state is not None and state["ask_id"] not in seen:
                seen.add(state["ask_id"])
                out.append({"ask_id": state["ask_id"],
                            "state": state["state"],
                            "read_at": state["read_at"],
                            "read_via": state["read_via"]})
        return JSONResponse({"asks": out})

    @app.post("/voice/asks/pulled-claim")
    async def voice_asks_pulled_claim(request: Request):
        """The page saw a list_reflect_asks answer arrive on a call with
        server tools. Body {session}: answers {token}, the newest answer
        of that voice session, which the page sends back with
        pulled_token when the reply that read it out has ended. The
        answer is made before its response event reaches the page, so
        the newest one is the one the event is about."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        session = str((body or {}).get("session") or "") if isinstance(body, dict) else ""
        return JSONResponse({"token": _newest_pulled(session) if session else ""})

    @app.post("/voice/track-update/{update_id}/spoken")
    async def voice_track_update_spoken(request: Request, update_id: str):
        """The page handed this track update to a live Overseer. It is
        not offered again (/voice/feed)."""
        if not authed_fn(request):
            return denied_fn(request)
        if not _ask_updates.mark_spoken(update_id):
            return JSONResponse({"error": "update not found"}, status_code=404)
        return JSONResponse({"ok": True, "update_id": update_id})

    @app.post("/voice/alarm/{alarm_id}/spoken")
    async def voice_alarm_spoken(request: Request, alarm_id: str):
        """The page handed this alarm to a live Overseer. It is not offered
        again (/voice/feed)."""
        if not authed_fn(request):
            return denied_fn(request)
        if not _alarms.mark_spoken(ROOT, alarm_id):
            return JSONResponse({"error": "alarm not found"}, status_code=404)
        return JSONResponse({"ok": True, "alarm_id": alarm_id})

    def _session_open(session_id: str) -> bool:
        rec = reg.get(session_id)
        return rec is not None and rec.get("state") in _voice_sessions.OPEN

    async def _claim_body(request: Request):
        """(job ids, report ids, voice session id, track update ids) of
        a claim, or None."""
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return None

        def ids(key: str) -> list[str]:
            raw = body.get(key) or []
            if not isinstance(raw, list):
                return []
            return [str(x) for x in raw if isinstance(x, (str, int))][:50]

        return (ids("jobs"), ids("reports"),
                str(body.get("session_id") or ""), ids("updates"))

    @app.post("/voice/deliver/claim")
    async def voice_deliver_claim(request: Request):
        """The page is about to tell the Overseer these ask results,
        report notices and track updates: {jobs, reports, updates,
        session_id} -> {jobs, reports, updates, refused}. Only what is won may be sent; a won job is marked
        delivered (voice_delivery.Delivery.claim)."""
        if not authed_fn(request):
            return denied_fn(request)
        parsed = await _claim_body(request)
        if parsed is None:
            return JSONResponse({"error": "json body required"},
                                status_code=400)
        job_ids, report_ids, sid, update_ids = parsed
        out = _delivery.claim(jobs=_jobs, job_ids=job_ids,
                              report_ids=report_ids, user=_user(request),
                              session_id=sid, session_open=_session_open,
                              update_ids=update_ids,
                              update_said=lambda u: u in _ask_updates.spoken_ids())
        if out["jobs"]:
            _save_jobs()
        if out["refused"]:
            _log.info("voice_deliver: refused %s for session %s",
                      out["refused"], sid or "(none)")
        return JSONResponse(out)

    @app.post("/voice/deliver/unclaim")
    async def voice_deliver_unclaim(request: Request):
        """The page's call ended before it sent what it claimed:
        {jobs, reports, session_id} -> {jobs, reports} given back, to be
        offered at the next live call."""
        if not authed_fn(request):
            return denied_fn(request)
        parsed = await _claim_body(request)
        if parsed is None:
            return JSONResponse({"error": "json body required"},
                                status_code=400)
        job_ids, report_ids, sid, update_ids = parsed
        out = _delivery.unclaim(jobs=_jobs, job_ids=job_ids,
                                report_ids=report_ids, user=_user(request),
                                session_id=sid, update_ids=update_ids)
        if out["jobs"]:
            _save_jobs()
        return JSONResponse(out)

    @app.delete("/voice/job/{job_id}")
    async def voice_job_cancel(request: Request, job_id: str):
        """Cancel a job. Cancelling an ask also cancels its addenda that
        are still running; cancelling an addendum leaves the ask."""
        if not authed_fn(request):
            return denied_fn(request)
        job = _jobs.get(job_id)
        if job is None:
            return JSONResponse({"error": "job not found"}, status_code=404)
        _cancel_job(job)
        _save_jobs()
        return JSONResponse({"ok": True, "job_id": job_id})

    @app.post("/voice/help")
    async def voice_dashboard_help(request: Request):
        """What dashboard_help answers, for a call whose tools run in the
        page (Gemini Live, or no server tools): the same {guide} as
        POST /voice/tools/dashboard_help. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import dashboard_help as _help  # noqa: PLC0415
        return JSONResponse(_help.answer())

    @app.post("/voice/now")
    async def voice_now_tool(request: Request):
        """What now answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): the same body as
        POST /voice/tools/now, in the zone of the rtz cookie. Requires
        dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_now as _now  # noqa: PLC0415
        return JSONResponse(_now.for_user(
            resolve_project_root(), _user(request),
            request.cookies.get("rtz")))

    @app.post("/voice/claude-limits")
    async def voice_claude_limits_tool(request: Request):
        """What claude_limits answers, for a call whose tools run in the
        page (Gemini Live, or no server tools): the same body as
        POST /voice/tools/claude_limits, in the zone of the rtz cookie.
        Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_claude_limits as _cl  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            _cl.for_user, resolve_project_root(), _user(request),
            request.cookies.get("rtz")))

    @app.post("/voice/box-status")
    async def voice_box_status_tool(request: Request):
        """What box_status answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {processes?} -> the same body
        as POST /voice/tools/box_status. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_box_status as _bs  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            _bs.for_user, resolve_project_root(), _user(request),
            body.get("processes")))

    @app.post("/voice/wake-brief")
    async def voice_wake_brief_tool(request: Request):
        """What wake_brief answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {wake or track} -> the same
        body as POST /voice/tools/wake_brief. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_wake_brief as _wb  # noqa: PLC0415
        out = await asyncio.to_thread(
            _wb.for_user, resolve_project_root(), _user(request),
            str(body.get("track") or ""), str(body.get("wake") or ""))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    def _question_tool(path: str, fn_name: str, arg_names: tuple):
        """One page-run question tool: POST /voice/<path> takes the
        arguments of the server tool and answers the same body. Requires
        dashboard login."""
        async def handler(request: Request):
            if not authed_fn(request):
                return denied_fn(request)
            try:
                body = await request.json()
            except ValueError:
                body = {}
            body = body if isinstance(body, dict) else {}
            from agent.dashboard import voice_questions as _vq  # noqa: PLC0415
            args = [body.get(a) for a in arg_names]
            if fn_name == "answer":
                # the read-back is kept per call; a page with no
                # conversation id keeps it per signed-in user
                args.append(body.get("conversation_id") or _user(request))
            out = await asyncio.to_thread(
                getattr(_vq, fn_name), resolve_project_root(), *args)
            return JSONResponse(out, status_code=400 if "error" in out else 200)
        handler.__name__ = "voice_" + fn_name + "_question_tool"
        app.post(path)(handler)

    _question_tool("/voice/list-open-questions", "list_open", ("limit", "text"))
    _question_tool("/voice/show-question", "show", ("question",))
    _question_tool("/voice/answer-question", "answer",
                   ("answer", "question", "text", "confirmed"))
    _question_tool("/voice/withdraw-question", "withdraw",
                   ("question", "reason", "why"))

    @app.post("/voice/check-already-answered")
    async def voice_check_already_answered_tool(request: Request):
        """What check_already_answered answers, for a call whose tools run
        in the page (Gemini Live, or no server tools): {claim, question?,
        conversation_id?} -> the same body as
        POST /voice/tools/check_already_answered. Requires dashboard
        login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_answer_check as _vac  # noqa: PLC0415
        conv = str(body.get("conversation_id") or "").strip()
        rec = reg.for_provider_session(conv) if conv else None
        ctrl = ((rec or {}).get("control_session_id")
                or _get_or_create_control_session())
        out = await asyncio.to_thread(
            _vac.check, resolve_project_root(), body.get("claim"),
            body.get("question"), jobs=_asks(), create_job=_create_job,
            control_session_id=ctrl,
            voice_session_id=(rec or {}).get("id") or "", call=conv)
        if out.get("state") == "checking" and rec is not None:
            reg.note_ask(rec["id"])
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/running-wakes")
    async def voice_running_wakes_tool(request: Request):
        """What running_wakes answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {track?} -> the same body as
        POST /voice/tools/running_wakes. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_running_wakes as _rw  # noqa: PLC0415
        out = await asyncio.to_thread(
            _rw.for_user, resolve_project_root(), _user(request),
            str(body.get("track") or ""))
        return JSONResponse(out)

    @app.post("/voice/scry")
    async def voice_scry_sql(request: Request):
        """What scry_sql answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {query} -> the same body as
        POST /voice/tools/scry_sql. Requires dashboard login and weblab
        voice-scry-sql T1 for the user logged in."""
        if not authed_fn(request):
            return denied_fn(request)
        if not _scry_sql_on(_user(request)):
            return JSONResponse({"error": "scry_sql is off for this user "
                                          "(weblab voice-scry-sql)."},
                                status_code=403)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        query = body.get("query") if isinstance(body, dict) else None
        return JSONResponse(await asyncio.to_thread(
            _scry_sql.run, query, _scry_sql.db_path(resolve_project_root())))

    @app.post("/voice/query")
    async def voice_query_tool(request: Request):
        """What query answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {question} -> the same body
        as POST /voice/tools/query. Requires dashboard login and weblab
        voice-scry-sql T2 for the user logged in."""
        if not authed_fn(request):
            return denied_fn(request)
        if not _query_on(_user(request)):
            return JSONResponse({"error": "query is off for this user "
                                          "(weblab voice-scry-sql)."},
                                status_code=403)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        question = body.get("question") if isinstance(body, dict) else None
        root = resolve_project_root()
        return JSONResponse(await asyncio.to_thread(
            lambda: _query.run(question, _scry_sql.db_path(root),
                               log=_query.log_path(root))))

    @app.post("/voice/channel-info")
    async def voice_channel_info_tool(request: Request):
        """What channel_info answers, for a call whose tools run in the
        page (Gemini Live, or no server tools): {channel} -> the same
        body as POST /voice/tools/channel_info. Requires dashboard
        login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_channel_info as _ci  # noqa: PLC0415
        out = await asyncio.to_thread(
            _ci.for_user, resolve_project_root(), _user(request),
            str(body.get("channel") or ""))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/track-config")
    async def voice_track_config_tool(request: Request):
        """What track_config answers, for a call whose tools run in the
        page (Gemini Live, or no server tools): {track, parts?, key?} ->
        the same body as POST /voice/tools/track_config. Requires
        dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        from agent.dashboard import voice_track_config as _tc  # noqa: PLC0415
        out = await asyncio.to_thread(
            _tc.for_user, resolve_project_root(), _user(request),
            body.get("track"), body.get("parts"), body.get("key"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/questions/current")
    async def voice_questions_current(request: Request):
        """The page asks this before it hands the Overseer text that
        holds a question block: {texts: [...]} -> {texts: [...]}, each
        closed question's block replaced by one line
        (voice_closed_questions.mark). Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        texts = body.get("texts") if isinstance(body, dict) else None
        if not isinstance(texts, list) or len(texts) > 200:
            return JSONResponse({"error": "texts required"}, status_code=400)
        from agent.dashboard import voice_closed_questions as _cq  # noqa: PLC0415
        root = resolve_project_root()
        return JSONResponse({"texts": await asyncio.to_thread(
            lambda: [_cq.mark(t, root) for t in texts])})

    @app.get("/voice/questions/settled")
    async def voice_questions_settled(request: Request,
                                      after: Optional[int] = None):
        """Held by the page while its call is live: one note per question
        answered or withdrawn past ``after``, a byte offset in the
        registry's log (voice_question_push). Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_question_push as _qp  # noqa: PLC0415
        return JSONResponse(await _qp.wait(
            after, resolve_project_root(), request.is_disconnected))

    @app.post("/voice/find")
    async def voice_find_document_tool(request: Request):
        """What find_document answers, for a call whose tools run in the
        page (Gemini Live, or no server tools): {words} -> the same body
        as POST /voice/tools/find_document. Requires dashboard login and
        weblab voice-page-actions T1 for the user logged in."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_find_doc as _find  # noqa: PLC0415
        root = resolve_project_root()
        user = _user(request)
        if not _find.enabled(root, None if user == "local" else user):
            return JSONResponse({"error": "find_document is off for this user "
                                          "(weblab voice-page-actions)."},
                                status_code=403)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        words = body.get("words") if isinstance(body, dict) else None
        return JSONResponse(await asyncio.to_thread(
            _find.run, words, _scry_sql.db_path(root), root))

    @app.post("/voice/post-link")
    async def voice_post_link_tool(request: Request):
        """What post_link answers, for a call whose tools run in the page
        (Gemini Live, or no server tools): {links, page?} -> the body of
        POST /voice/tools/post_link plus row_text, the row the page draws
        itself (and removes before the Overseer sees the answer). Requires
        dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_post_link as _pl  # noqa: PLC0415
        try:
            body = await request.json()
        except ValueError:
            body = {}
        body = body if isinstance(body, dict) else {}
        root = resolve_project_root()
        out = await asyncio.to_thread(
            _pl.run, body.get("links"), _scry_sql.db_path(root), root,
            _window_id(), origin=str(body.get("page") or "")[:80],
            labels=body.get("labels"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.get("/voice/post-link/pending")
    async def voice_post_link_pending(request: Request):
        """The link rows a server tool posted since the page last asked:
        {rows: [{text}]}. Handed over once. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_post_link as _pl  # noqa: PLC0415
        ctrl = _window_id()
        return JSONResponse({"rows": _pl.take_pending(ctrl) if ctrl else []})

    @app.get("/voice/steps/pending")
    async def voice_steps_pending(request: Request):
        """The server tool calls of a voice session that its page has not
        taken: {steps: [{name, args, ok, error?}]}, secrets left out.
        Handed over once. Requires dashboard login."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_steps as _steps  # noqa: PLC0415
        return JSONResponse(
            {"steps": _steps.take(request.query_params.get("session") or "")})

    @app.post("/voice/activity/{name}")
    async def voice_activity_tool(request: Request, name: str):
        """What list_activity, read or mark_read answers, for a call
        whose tools run in the page (no server tools): the same body as
        POST /voice/tools/<name>. The JSON body holds the tool's
        arguments. Requires dashboard login; the user is the one
        logged in."""
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard import voice_activity as _activity  # noqa: PLC0415
        if name not in _activity.TOOLS:
            return JSONResponse({"error": "no such tool"}, status_code=404)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        return await _server_tools.activity_tool(
            name, body if isinstance(body, dict) else {}, _user(request))

    @app.get("/voice/feed")
    async def voice_feed(request: Request, after: str = ""):
        """Serve the landed-reports feed with cursor support (D4).

        GET /voice/feed           — seed: newest 10 items from last 6 h, oldest first
        GET /voice/feed?after=X   — items newer than X, oldest first, max 50

        Response: {items, cursor, window_hours, earlier_count}
        window_hours and earlier_count are null for non-seed responses.
        Reports the caller has marked read in the Inbox are left out (the
        originator's answer u, 2026-12-18); the cursor still moves past
        them. Requires dashboard login.
        """
        if not authed_fn(request):
            return denied_fn(request)
        from agent.dashboard.voice_feed import get_feed as _get_feed  # noqa: PLC0415
        feed = _get_feed()
        feed.refresh()
        user = _user(request)
        read: set = set()
        if read_fn is not None and user != "local":
            try:
                read = set(read_fn(user) or ())
            except Exception:  # noqa: BLE001 — never fail the feed on it
                _log.warning("voice feed: read set for %s failed", user,
                             exc_info=True)
        # jobs: finished ask_reflect results no live page has delivered
        # yet (late delivery). The page speaks them and acks each one
        # with POST /voice/job/{id}/delivered.
        jobs = _undelivered_jobs()
        if after:
            items, cursor = feed.items_after(after, exclude=read)
            return JSONResponse({
                "items": items,
                "cursor": cursor,
                "window_hours": None,
                "earlier_count": None,
                "jobs": jobs,
                "track_updates": _speakable_track_updates(),
                "alarms": _alarms.unspoken(ROOT),
            })
        else:
            items, cursor, earlier_count = feed.seed(exclude=read)
            return JSONResponse({
                "items": items,
                "cursor": cursor,
                "window_hours": 6,
                "earlier_count": earlier_count,
                "jobs": jobs,
                "track_updates": _speakable_track_updates(),
                "alarms": _alarms.unspoken(ROOT),
            })
