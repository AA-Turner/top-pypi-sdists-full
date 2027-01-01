# @scry.entry
# id: code.voice-server-tools~53322812
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-tools"
#   - "voice-tools"
#   - "server-tools"
#   - "webhook"
#   - "topic:voice-sessions"
#   - "voice-sessions"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The server's side of the /voice Overseer's server tools. POST
#   /voice/tools/ask_reflect, POST /voice/tools/list_reflect_asks,
#   POST /voice/tools/dashboard_help (the how-to guide),
#   POST /voice/tools/scry_sql (weblab voice-scry-sql T1 only),
#   POST /voice/tools/find_document (weblab voice-page-actions T1 only),
#   POST /voice/tools/query (T2 only) and
#   POST /voice/tools/list_activity, /read and /mark_read are
#   called by the voice provider (ElevenLabs webhook tools), not by a
#   browser, so they skip the dashboard login and check a secret of
#   their own in the X-Reflect-Voice-Secret header. Each call carries
#   the provider's conversation id; the session registry maps it to the
#   voice session, its user and its control session. ask_reflect starts
#   an ask exactly as the page's POST /voice/ask does and answers
#   {ask_id, confirmation}; list_reflect_asks answers {asks, summary}
#   with the wording the page's ledger used; list_activity, read and
#   mark_read answer what voice_activity.run_tool answers for the user
#   of the call. check_already_answered reads the question registry and
#   returns a recorded answer at once, or starts one checking ask
#   (voice_answer_check.check); it records nothing. Server
#   tools are on only
#   when agent/secrets/voice-webhook.base_url holds the dashboard's
#   public https address; the secret in agent/secrets/
#   voice-webhook.secret is made on first use. Also: voice webhook,
#   server tools route, voice-webhook.secret, voice-webhook.base_url,
#   wrong secret 401, no session for conversation 409, ask ledger,
#   describe_result, duplicate ask within 120 s, turn server tools off,
#   list_activity, read, mark_read, activity_tool, since_minutes 400,
#   check_already_answered, already answered check route.
#   For users on weblab voice-ask-router T1, ask_reflect and
#   add_to_reflect_ask also read "separate ask", "combine those asks"
#   and "override" and split or combine asks (voice_ask_correct).
#   Every /voice/tools route added by register_routes is recorded
#   (voice_steps): arguments logged with secrets left out and shown as a
#   step in the chat.
# rationale: >
#   The originator decided on 2026-12-15 that Python owns the voice
#   sessions and the Overseer's actions. With the actions on the server
#   an ask no longer depends on the page's JavaScript to be made, and a
#   second provider can call the same routes.
# applies: >
#   debugging an ask the Overseer made that never started, rotating the
#   voice webhook secret, turning server tools on or off for a box,
#   adding a server tool to the Overseer, checking what
#   list_reflect_asks tells the Overseer
# seeded_questions:
#   - "How does ElevenLabs call the dashboard for ask_reflect?"
#   - "Where is the voice webhook secret kept?"
#   - "How do I turn the Overseer's server tools off?"
#   - "Why did /voice/tools/ask_reflect answer 401 or 409?"
#   - "voice webhook secret base_url"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# @scry.entry.end
"""Server tools for the /voice Overseer: config, ledger wording, routes."""
from __future__ import annotations

import asyncio
import calendar
import datetime as _dt
import hmac
import logging
import os
import secrets as _secrets
import time
from pathlib import Path
from typing import Callable, Optional

from fastapi import Request
from fastapi.responses import JSONResponse

from agent.dashboard import voice_closed_questions
from agent.dashboard import reflect_voice as _reflect_voice
from agent.dashboard import voice_ask_correct as _correct
from agent.dashboard import voice_ask_router as _router
from agent.dashboard import voice_ask_subject as _subject
from agent.dashboard import voice_fold_guard as _fold_guard
from agent.dashboard import voice_send_guard as _send_guard
from agent.dashboard import voice_steps as _voice_steps
from agent.dashboard import voice_tools as _voice_tools
from agent.dashboard.voice_ask_dedupe import exact_forced_repeat, find_duplicate
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

SECRET_HEADER = "X-Reflect-Voice-Secret"
SECRET_FILE = "voice-webhook.secret"
BASE_URL_FILE = "voice-webhook.base_url"
# A shorter secret is treated as absent.
_SECRET_MIN_CHARS = 32
# The Overseer's request text is cut at this length.
_TEXT_MAX_CHARS = 8000
# A request the Overseer repeats within voice_ask_dedupe.DUPLICATE_WINDOW_S
# is the same ask: the provider may send a webhook twice, and the
# Overseer may call the tool again when it is told its first call did not
# happen, or call add_to_reflect_ask with words it already sent.

CONFIRMATION = "Handed to reflect."
# ask_reflect's answer when the router (weblab voice-ask-router T1) finds
# the ask repeats one already sent in this call: nothing new started.
ALREADY_ASKED = "That is already with reflect. Nothing new was started."
# The same answer when the earlier ask can be named ({ref} is "the ask
# about X", "your earlier ask from 3:05 PM" or "your earlier ask").
ALREADY_ASKED_NAMED = (
    "That is already with reflect, in {ref}. Nothing new was started.")
# What ask_reflect's `routed` field says about where the request went.
ROUTED_NEW, ROUTED_REPEAT, ROUTED_ADDED = "new", "repeat", "added"
ROUTED_BY_EXACT_TEXT = "exact_text"
# ask_reflect's answer when the request asks for a read-back
# (voice_tools.read_back_requested; originator bug 7c2e9a41). The
# Overseer says tool answers as given, so this tells the originator
# nothing was sent.
READ_BACK_CONFIRMATION = (
    "Handed to reflect for a read-back. Nothing is sent or changed "
    "until the originator confirms."
)


def ask_answer(ask_id: str, text: str) -> dict:
    """ask_reflect's answer for a new ask: {ask_id, confirmation,
    read_back, routed: "new"}."""
    read_back = _voice_tools.read_back_requested(text)
    return {"ask_id": ask_id, "read_back": read_back,
            "routed": ROUTED_NEW,
            "confirmation": (READ_BACK_CONFIRMATION if read_back
                             else CONFIRMATION)}
# add_to_reflect_ask: what the Overseer says when the addendum was taken,
# and the reasons it reads out when an ask cannot take one.
CONFIRMATION_ADDED = "Added to the ask about {topic}."
# An addendum held to a read-back (voice_page._addendum_gate; bug
# 7ac04add): the ask waits for a confirming "send it" or "yes".
CONFIRMATION_ADDED_READ_BACK = (
    "Added to the ask about {topic} for a read-back. Nothing is sent or "
    "changed until the originator says to go ahead."
)
# The ask has no saved title: name it by its time.
CONFIRMATION_ADDED_BY_TIME = "Added to your earlier ask from {when}."
CONFIRMATION_ADDED_READ_BACK_BY_TIME = (
    "Added to your earlier ask from {when} for a read-back. Nothing is "
    "sent or changed until the originator says to go ahead."
)
CONFIRMATION_ADDED_UNNAMED = "Added to your earlier ask."
CONFIRMATION_ADDED_READ_BACK_UNNAMED = (
    "Added to your earlier ask for a read-back. Nothing is sent or "
    "changed until the originator says to go ahead."
)

_AZ = _dt.timezone(_dt.timedelta(hours=-7))


def _ask_time(root: Optional[dict]) -> str:
    """The ask's start as a spoken local time (GMT-7), or ""."""
    iso = str((root or {}).get("started_at") or "")
    try:
        when = _dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=_dt.timezone.utc).astimezone(_AZ)
    except ValueError:
        return ""
    hour = when.hour % 12 or 12
    return f"{hour}:{when.minute:02d} {'AM' if when.hour < 12 else 'PM'}"


def added_confirmation(record: dict, root: Optional[dict] = None) -> str:
    """add_to_reflect_ask's confirmation for an addendum's record, naming
    the ask it went to (``root``: the ask's record) by the title Haiku
    saved on it (voice_ask_title). This reads the saved title and never
    calls a model. An ask with no title (the call failed, timed out or
    has not finished, or the ask is older than titles) is named by its
    local time, and with no start time either it says "your earlier
    ask". A title is never built from the ask's own words."""
    held = bool(record.get("read_back"))
    topic = str((root or {}).get("title") or "").strip()
    if topic:
        return (CONFIRMATION_ADDED_READ_BACK if held
                else CONFIRMATION_ADDED).format(topic=topic)
    when = _ask_time(root)
    if when:
        return (CONFIRMATION_ADDED_READ_BACK_BY_TIME if held
                else CONFIRMATION_ADDED_BY_TIME).format(when=when)
    return (CONFIRMATION_ADDED_READ_BACK_UNNAMED if held
            else CONFIRMATION_ADDED_UNNAMED)


def ask_topic_phrase(root: Optional[dict]) -> str:
    """The phrase add_to_reflect_ask names an ask by: the title Haiku
    saved on it, else "your earlier ask from {time}", else "your earlier
    ask". Reads the saved title only; never calls a model."""
    topic = str((root or {}).get("title") or "").strip()
    if topic:
        return topic
    when = _ask_time(root)
    return f"your earlier ask from {when}" if when else "your earlier ask"


def _ask_ref(root: Optional[dict]) -> str:
    """The ask as a spoken noun phrase: "the ask about X" when it has a
    title, else ask_topic_phrase's by-time or unnamed phrase."""
    topic = ask_topic_phrase(root)
    if str((root or {}).get("title") or "").strip():
        return f"the ask about {topic}"
    return topic


def routed_answer(route: str, root_id: str, jobs: list, routed_by: str,
                  confirmation: Optional[str] = None,
                  addendum_id: Optional[str] = None) -> dict:
    """ask_reflect's answer when the request did not start a new ask:
    {ask_id, routed: "repeat"|"added", topic, routed_by, addendum_id?,
    read_back, confirmation}. ``confirmation`` is what the Overseer says;
    it names the earlier ask when none is given."""
    root = next((j for j in jobs if j.get("job_id") == root_id), None)
    if not confirmation:
        confirmation = (ALREADY_ASKED_NAMED.format(ref=_ask_ref(root))
                        if route == ROUTED_REPEAT
                        else f"Added to {_ask_ref(root)}.")
    out = {"ask_id": root_id, "routed": route, "topic": ask_topic_phrase(root),
           "routed_by": routed_by, "read_back": False,
           "confirmation": confirmation}
    if addendum_id:
        out["addendum_id"] = addendum_id
    return out


NO_SUCH_ASK = (
    "There is no ask with that id in this conversation. Call "
    "list_reflect_asks for the ids, or send this as a new ask."
)
ASK_CANCELLED = (
    "That ask was cancelled, so nothing can be added to it. Send this "
    "as a new ask instead."
)
ASK_NO_FORK = (
    "That ask stopped before reflect had a session to continue, so "
    "nothing can be added to it. Send this as a new ask instead."
)
_TERMINAL = ("done", "error", "cancelled", "timeout", "turn_limit")


def asked_to_add(value) -> bool:
    """add_to_reflect_ask's originator_asked_to_add as the Overseer may
    pass it: true, or the string "true". Anything else is false, and so
    is a missing value: an add the originator did not ask for is held."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() == "true"


NEW_TOPIC = (
    "That is a new topic, not part of that ask, so nothing was added. "
    "Send it now with ask_reflect, in the originator's own words. Do "
    "not ask the originator whether to add it, and do not say you "
    "added it.")

SAID_NEW = (
    "This is a new ask, so nothing was added to the earlier one. Send it "
    "now with ask_reflect and new_ask true, in the originator's own "
    "words. Do not ask the originator whether to add it.")


def _said_new_refusal() -> dict:
    return {"added": False, "new_topic": True, "reason": SAID_NEW}


def forced_new_reason(body: dict, text: str) -> str:
    """Why ask_reflect must start a new ask with no routing, or "": the
    Overseer set new_ask, or the request says it is a new ask."""
    value = body.get("new_ask")
    if value is True or str(value or "").strip().lower() == "true":
        why = " ".join(str(body.get("new_ask_reason") or "").split())
        return "new_ask set by the Overseer" + (f": {why}" if why else "")
    if _subject.says_new_ask(text):
        return "the request says it is a new ask"
    return ""


def just_said(conv: str) -> str:
    """The line the Overseer last read out on the call ``conv``, or ""."""
    try:
        from agent.dashboard import call_summary  # noqa: PLC0415
        return _subject.last_said(call_summary.call_lines(), conv)
    except Exception:  # noqa: BLE001
        _log.exception("voice_server_tools: the last spoken line not read")
        return ""


def wrong_merge_match(same, jobs: list, text: str, conv: str) -> bool:
    """Whether ``same``, an exact-text match, is an addendum the router
    filed on an ask that ``text`` is not about: it was a wrong merge, so
    saying it again must not count as a repeat."""
    if not same.job.get("parent") or same.job.get("routed_by") != _router.FLAG:
        return False
    root = next((j for j in jobs if j.get("job_id") == same.root_id), None)
    return root is not None and bool(_subject.subject_mismatch(
        text, _router.subject_of(root, jobs), just_said(conv)))


def new_topic_refusal(root, email: str, jobs: list, ask_id: str,
                      text: str, check=None) -> Optional[dict]:
    """The answer for an add the Overseer marked originator_asked_to_add
    but whose text is a separate topic from the ask (weblab
    voice-ask-router T1; fails open), or None to go ahead. The
    Overseer's flag cannot be checked against the originator's words,
    and in a long call it copies its own earlier adds, so the ask's own
    text is compared with the new text (2026-12-21 transcript review).
    Text that says it is a new ask is refused with no model call."""
    if _subject.says_new_ask(text):
        return _said_new_refusal()
    try:
        if not _router.enabled(root, email):
            return None
        target = next((j for j in jobs if j.get("job_id") == ask_id), None)
        rid = (target or {}).get("parent") or ask_id
        ask = next((j for j in jobs if j.get("job_id") == rid), None)
        if ask is None:
            return None
        dec = (check or _router.check_add)(root, email, ask, text)
        if dec.route == "new":
            return {"added": False, "new_topic": True, "reason": NEW_TOPIC}
    except Exception:  # noqa: BLE001
        _log.exception("voice_server_tools: add check failed")
    return None


_QUESTION_WORDS = 8


def fold_question(ask_text) -> str:
    """The question the Overseer says when an add is held: add it to the
    ask, named by its first words, send it as a new ask, or leave it.
    The last words tell the originator which words answer it, so one
    word works and "no" has a plain meaning (originator bug 2026-12-22).
    The name is the ask's first eight words, cut back to the last comma
    or full stop among them when at least three words come before it."""
    words = " ".join(str(ask_text or "").split()).split(" ")
    name = " ".join(words[:_QUESTION_WORDS])
    if len(words) > _QUESTION_WORDS:
        cut = max(name.rfind(mark + " ") for mark in ",.;:!?")
        if cut > 0 and len(name[:cut].split(" ")) >= 3:
            name = name[:cut]
    name = name.rstrip(" ,.;:!?").replace('"', "'")
    if not name:
        return ("Should I add that as an addendum to the earlier ask, send "
                "it as a new ask, or leave it? Say addendum, new ask, or no.")
    return (f'Should I add that as an addendum to the ask "{name}", send it '
            "as a new ask, or leave it? Say addendum, new ask, or no.")


def hold_merge(conv: str, ask_id: str, text: str, question: str) -> dict:
    """ask_reflect's answer when the router would add the request to the
    ask ``ask_id``: nothing is sent, and the Overseer asks which."""
    _fold_guard.hold(conv, ask_id, question, text=text, router=True)
    return {"sent": False, "ask_first": True, "ask_id": ask_id,
            "question": question,
            "after": _fold_guard.ROUTER_AFTER.format(ask_id=ask_id)}


def held_choice(held: Optional[dict], text: str) -> str:
    """What the ask_reflect call ``text`` does with a held router merge:
    "" (no hold, or nothing to do with it), "add" (the originator chose
    the addendum, so this is not a new ask), "again" (the question is not
    spoken yet), "new" (this is the held request, to start as its own
    ask) or "other" (another request: the held one was never answered)."""
    if held is None or held["picked"] == "decline":
        return ""
    picked = held["picked"]
    if picked != "new" and not _send_guard.overlaps(held["text"], text):
        return "" if picked == "add" else "other"
    if picked == "add":
        return "add"
    if held["answer"] is None and not held["asked"]:
        return "again"
    return "new"


def clean_ask_id(value) -> str:
    """An ask id as the Overseer may pass it ("[1a2b3c4d]", " 1A2B3C4D ")
    in the form the job store uses."""
    return str(value or "").strip().strip("[]\"'").strip().lower()


def _secrets_dir() -> Path:
    return resolve_project_root() / "agent" / "secrets"


def base_url() -> str:
    """The dashboard's public address for provider webhooks, or "".

    Read from agent/secrets/voice-webhook.base_url (one line, https).
    A box without that file has no server tools: the provider cannot
    reach a dashboard that listens on localhost only.
    """
    try:
        url = (_secrets_dir() / BASE_URL_FILE).read_text().strip()
    except OSError:
        return ""
    return url.rstrip("/") if url.startswith("https://") else ""


def secret(create: bool = False) -> str:
    """The webhook secret, or "" when there is none.

    With ``create`` the secret is made (48 random bytes, file mode
    0600) when the file is absent. The value is never logged.
    """
    path = _secrets_dir() / SECRET_FILE
    try:
        value = path.read_text().strip()
    except OSError:
        value = ""
    if len(value) >= _SECRET_MIN_CHARS:
        return value
    if not create:
        return ""
    value = _secrets.token_urlsafe(48)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(value + "\n")
    except OSError as exc:
        _log.warning("voice_server_tools: could not write the secret: %s", exc)
        return ""
    return value


def _age_s(iso: Optional[str]) -> float:
    try:
        return time.time() - calendar.timegm(
            time.strptime(iso or "", "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return 1e12


def _ts(iso: Optional[str]) -> float:
    try:
        return float(calendar.timegm(
            time.strptime(iso or "", "%Y-%m-%dT%H:%M:%SZ")))
    except (TypeError, ValueError):
        return 0.0


def describe_result(status: str, result: Optional[str]) -> str:
    """The words for a finished ask. The same text as describeResult()
    in static/voice/voice-jobs.js; change both together."""
    text = (result or "").strip()
    if status == "timeout":
        return ("reflect ran for 90 minutes and was stopped."
                + (" Partial reply: " + text if text else ""))
    if status == "turn_limit":
        return ("reflect stopped at the turn limit before it finished."
                + (" Partial reply: " + text if text else ""))
    if status == "error":
        return text or "reflect returned an error."
    if status == "cancelled":
        return ""
    return text or "(no reply)"


_UPDATE_MAX = 300


def _running_for(seconds: float) -> str:
    """"40 seconds", "1 minute", "2 minutes": how long an ask has run."""
    s = max(0, int(seconds))
    if s < 60:
        return "1 second" if s == 1 else f"{s} seconds"
    return "1 minute" if s < 120 else f"{s // 60} minutes"


def _running(a: dict, now: Optional[float] = None) -> str:
    """The ledger words for a running ask. With an update:
    ``still running, 2 minutes in. Done so far: <...>. Found so far:
    <...>.`` (design.voice-ask-progress-updates, unit 1). An update
    without the two labels follows ``Latest: ``. The same text as
    runningWords() in static/voice/voice-session.js; change both
    together."""
    update = " ".join((a.get("update") or "").split())
    if not update:
        return "still running"
    # Read the label before the cut: a long update loses it to the cut.
    labelled = "found so far:" in update.lower()
    if len(update) > _UPDATE_MAX:
        update = update[:_UPDATE_MAX - 3] + "..."
    started = _ts(a.get("startedAt"))
    age = (time.time() if now is None else now) - started
    out = "still running"
    if started and age >= 0:
        out += f", {_running_for(age)} in"
    return f'{out}. {update if labelled else "Latest: " + update}'


def _outcome(a: dict, now: Optional[float] = None) -> str:
    """The words after "->" on a ledger line, for an ask or an addendum."""
    status, result = a["status"], a["result"]
    if status == "done":
        return f'done: {result or "(no reply)"}'
    if status == "pending":
        return _running(a, now)
    if status == "cancelled":
        return "cancelled"
    if status == "timeout":
        return "stopped after 90 minutes" + (": " + result if result else "")
    if status == "turn_limit":
        return ("stopped at the turn limit, not finished"
                + (": " + result if result else ""))
    if status == "error":
        return f'error: {result or "(unknown)"}'
    return str(status)


def _read_words(a: dict) -> str:
    """"(unread) " or "(read) " before the request of a finished ask, so
    the Overseer knows which results it has not given yet; "" for an ask
    that is running. The same text as _readWords() in
    static/voice/voice-session.js; change both together."""
    state = a.get("readState")
    return f"({state}) " if state in ("unread", "read") else ""


def _cut(req: str) -> str:
    return req[:77] + "..." if len(req) > 80 else req


def ledger_summary(asks: list[dict], now: Optional[float] = None) -> str:
    """One line per ask, and under it one indented line per addendum.
    The same text as _ledgerSummary() in static/voice/voice-session.js;
    change both together. ``now`` (epoch seconds) is the time a running
    ask's age is counted to; the clock when omitted."""
    if not asks:
        return "No asks in this session."
    lines = []
    for a in asks:
        lines.append(f'[{a["id"]}] {_read_words(a)}"{_cut(a["request"])}" '
                     f'-> {_outcome(a, now)}')
        for ad in a.get("addenda") or []:
            lines.append(f'  addendum [{ad["id"]}] "{_cut(ad["request"])}" '
                         f'-> {_outcome(ad, now)}')
    return "\n".join(lines)


def _entry(job: dict) -> dict:
    status = job.get("status")
    done = status in _TERMINAL
    entry = {
        "id": job["job_id"],
        "request": job.get("text") or "",
        "title": job.get("title") or "",
        "status": status if done else "pending",
        # A question answered since the result was written is not read
        # out as open (voice_closed_questions).
        "result": (voice_closed_questions.mark(
            describe_result(status, job.get("result"))) if done else None),
        "startedAt": job.get("started_at"),
        "finishedAt": job.get("finished_at") if done else None,
    }
    # A running ask that has written an update carries its latest one.
    progress = job.get("progress") or []
    if not done and progress:
        entry["update"] = voice_closed_questions.mark(
            progress[-1].get("text") or "")
        entry["steps"] = int(job.get("steps") or 0)
    return entry


def told_ids(asks: list[dict]) -> list[str]:
    """Ids of the asks and addenda in a ledger whose answer carries a
    finished result: the Overseer has that result once it reads it."""
    out = []
    for a in asks:
        for e in [a] + list(a.get("addenda") or []):
            # A result that was cut has not reached the Overseer whole.
            if (e.get("status") != "pending" and e.get("result")
                    and not e.get("resultTruncated")):
                out.append(e["id"])
    return out


def ledger(rec: dict, jobs: list[dict],
           read_fn: Optional[Callable[[str], Optional[dict]]] = None,
           params: Optional[dict] = None) -> dict:
    """What list_reflect_asks answers for the voice session ``rec``:
    {asks, summary} (and total, shown, next_offset when the list is cut),
    at most voice_ledger_cap.LEDGER_MAX_CHARS
    characters of JSON however many asks the call has. ``params`` is what
    the Overseer passed (ask_id, offset, result_offset); see
    voice_ledger_cap.

    The asks are those of the session's control session that the page's
    ledger held: every ask started during this call, and every ask from
    before it that was still running, finished, or had its result
    handed over while the call was up. An addendum is listed under the
    ask it was added to (``addenda``), and brings that ask into the
    list when the ask itself is from before the call.

    ``read_fn(ask_id)`` gives an ask's read state ({state, read_at,
    read_via}, voice_read_state). With it, a finished ask carries
    ``readState`` ("unread" or "read") and ``readAt``, and an ask whose
    latest result is unread is listed even when it is from before the
    call, so the Overseer can offer it.
    """
    since = float(rec.get("started_ts") or 0)
    ctrl = rec.get("control_session_id") or ""
    by_id = {job["job_id"]: job for job in jobs}
    rows = {}
    for job in jobs:
        if ctrl and job.get("session_id") and job["session_id"] != ctrl:
            continue
        status = job.get("status")
        unread = bool(read_fn and not job.get("parent")
                      and (read_fn(job["job_id"]) or {}).get("state")
                      == "unread")
        in_call = (unread
                   or _ts(job.get("started_at")) >= since
                   or status == "running"
                   or _ts(job.get("finished_at")) >= since
                   or _ts(job.get("delivered_at")) >= since
                   or (status in _TERMINAL and status != "cancelled"
                       and not job.get("delivered")))
        if in_call:
            rows[job["job_id"]] = job
            parent = by_id.get(job.get("parent") or "")
            if parent is not None:
                rows.setdefault(parent["job_id"], parent)
    ordered = sorted(rows.values(), key=lambda j: j.get("started_at") or "")
    asks = []
    for job in ordered:
        if job.get("parent") in rows:
            continue
        entry = _entry(job)
        state = (read_fn(job["job_id"]) or {}) if read_fn else {}
        if (state.get("state") in ("unread", "read")
                and job.get("status") in ("done", "error", "timeout",
                                          "turn_limit")):
            entry["readState"] = state["state"]
            entry["readAt"] = state.get("read_at")
        added = [_entry(a) for a in ordered if a.get("parent") == job["job_id"]]
        if added:
            entry["addenda"] = added
        asks.append(entry)
    from agent.dashboard import voice_ledger_cap  # noqa: PLC0415
    return voice_ledger_cap.cap_ledger(asks, params)


async def activity_tool(name: str, params: dict, user: str,
                        conversation_id: str = "",
                        via: str = "voice") -> JSONResponse:
    """The answer of list_activity, read or mark_read as a response.
    The page's POST /voice/activity/{name} gives the same answer to a
    call without server tools. The work reads folders and may ask git,
    so it runs off the event loop."""
    import asyncio  # noqa: PLC0415
    from agent.dashboard import voice_activity  # noqa: PLC0415
    from agent.dashboard.core.paths import ProjectPaths  # noqa: PLC0415
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    root = resolve_project_root()
    try:
        status, body = await asyncio.to_thread(
            voice_activity.run_tool, root, name, params, user=user,
            conversation_id=conversation_id, via=via,
            receipts_path=ProjectPaths(root).read_receipts)
    except Exception as exc:  # noqa: BLE001
        _log.exception("voice_server_tools: %s failed", name)
        return JSONResponse({"error": str(exc)}, status_code=500)
    return JSONResponse(body, status_code=status)


def register_routes(app, registry, jobs_fn: Callable[[], list[dict]],
                    create_job_fn: Callable[..., str],
                    control_session_fn: Callable[[], str],
                    add_fn: Optional[Callable[..., dict]] = None,
                    told_fn: Optional[Callable[[list[str], str], list[str]]]
                    = None,
                    read_fn: Optional[Callable[[str], Optional[dict]]]
                    = None,
                    pulled_fn: Optional[Callable[[str, list[str]], None]]
                    = None,
                    correct_ops=None) -> None:
    """Register POST /voice/tools/ask_reflect,
    POST /voice/tools/list_reflect_asks,
    POST /voice/tools/dashboard_help, POST /voice/tools/now,
    POST /voice/tools/claude_limits, POST /voice/tools/box_status,
    POST /voice/tools/wake_brief, POST /voice/tools/running_wakes,
    POST /voice/tools/list_open_questions, show_question, answer_question,
    withdraw_question and check_already_answered,
    POST /voice/tools/channel_info, POST /voice/tools/track_config,
    POST /voice/tools/add_to_reflect_ask, and
    POST /voice/tools/list_activity, /read and /mark_read.

    registry is the voice_sessions.Registry; jobs_fn returns every ask
    record; create_job_fn(control_session_id, text, extra) starts an ask
    and returns its id; control_session_fn returns the control session
    to use when the voice session names none; add_fn(ask_id, text,
    extra, asked=True) adds an addendum to an ask and returns what the
    tool answers ({added: true, ...} or {added: false, reason}); with
    asked false it adds nothing and returns the question to say
    ({added: false, ask_first: true, ask_id, question}).
    told_fn(job_ids, via) marks finished results that a tool's answer
    gave to the Overseer as delivered (voice_page._told_by_tool).
    read_fn(ask_id) gives an ask's read state (voice_page._read_state_of).
    pulled_fn(voice_session_id, job_ids) notes which finished results a
    list_reflect_asks answer gave the Overseer, so the page can mark them
    read when the reply that follows has been spoken
    (voice_page._note_pulled).
    correct_ops (voice_ask_correct.Ops) lets "separate ask", "combine"
    and "override" split and combine asks; None leaves that off.

    Every /voice/tools route registered here is recorded (voice_steps):
    its arguments go to the voice log, secrets left out, and the calling
    page draws the call as a step under the Overseer's reply.
    """
    app = _voice_steps.recording(app)

    async def _open(request: Request):
        """Check the secret and find the voice session of the call.
        Returns (record, body) or a JSONResponse to send back."""
        want = secret()
        if not want:
            return JSONResponse({"error": "server tools are off"},
                                status_code=404)
        got = request.headers.get(SECRET_HEADER, "")
        if not got or not hmac.compare_digest(got.encode(), want.encode()):
            _log.warning("voice_server_tools: %s refused: %s secret",
                         request.url.path, "wrong" if got else "no")
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return JSONResponse({"error": "json body required"},
                                status_code=400)
        conv_id = str(body.get("conversation_id") or "").strip()
        rec = registry.for_provider_session(conv_id)
        if rec is None:
            _log.warning("voice_server_tools: %s: no open session for "
                         "conversation %s", request.url.path, conv_id or "(none)")
            return JSONResponse(
                {"error": "No voice session is on record for this call, "
                          "so the request was not started. Ask the "
                          "originator to end the call and start it again."},
                status_code=409)
        request.state.voice_tool_call = (rec, body)
        return rec, body

    async def _route_ask(rec: dict, text: str,
                                conv: str) -> Optional[dict]:
        """For a user on weblab voice-ask-router T1: ask the router whether
        this ask repeats an earlier ask of the call (answer with that
        ask), belongs on one (file it as an addendum), or is new (None:
        start it). Any failure is None, so an ask is never lost."""
        try:
            root = resolve_project_root()
            email = str(rec.get("user") or "")
            if add_fn is None or not _router.enabled(root, email):
                return None
            said = await asyncio.to_thread(just_said, conv)
            dec = await asyncio.to_thread(
                _router.route, root, email, rec["id"], text, jobs_fn(),
                just_said=said)
            if dec.route == "same":
                _correct.note_repeat(rec["id"], text, dec.ask_id)
                registry.note_ask(rec["id"])
                return routed_answer(ROUTED_REPEAT, dec.ask_id, jobs_fn(),
                                     _router.FLAG)
            if dec.route == "coupled" and conv:
                # Every merge the router wants is the originator's to make
                # (question 1374): hold it and have the Overseer ask.
                out = add_fn(dec.ask_id, text, None, asked=False)
                if out.get("ask_first"):
                    return hold_merge(conv, out["ask_id"], text,
                                      out.get("question") or "")
        except Exception:  # noqa: BLE001
            _log.exception("voice_server_tools: ask router failed")
        return None

    def _send_unanswered(rec: dict, text: str) -> None:
        """A held request the originator never answered about is sent as
        its own ask: a request is never lost."""
        try:
            ctrl = rec.get("control_session_id") or control_session_fn()
            job_id = create_job_fn(ctrl, text, {
                "via": "server_tool", "voice_session_id": rec["id"],
                "forced_new": "held for the add-or-new question, never answered"})
            _log.info("voice_server_tools: unanswered held request sent as "
                      "ask %s", job_id)
        except Exception:  # noqa: BLE001
            _log.exception("voice_server_tools: held request not sent")

    def _correcting(rec: dict) -> bool:
        try:
            return correct_ops is not None and _router.enabled(
                resolve_project_root(), str(rec.get("user") or ""))
        except Exception:  # noqa: BLE001
            return False

    def _corrected_answer(done) -> dict:
        """ask_reflect's answer after a correction: nothing new to send."""
        return {"ask_id": done.ask_id, "read_back": False,
                "routed": (ROUTED_ADDED if done.kind == _correct.COMBINE
                           else ROUTED_NEW),
                "topic": "", "routed_by": _correct.BY,
                "confirmation": done.said}

    def _spoken_order(rec: dict, conv: str, text: str) -> Optional[dict]:
        """The answer for a call that only passes on "separate ask",
        "combine" or "override", or repeats words a correction has just
        moved; None for any other request."""
        if _fold_guard.holding(conv) or _send_guard.holding(conv):
            return None
        kind = _correct.order_in(text)
        if not kind:
            done = _correct.already_moved(rec["id"], text)
            return None if done is None else _corrected_answer(done)
        done = _correct.just_done(rec["id"]) or _correct.apply(
            kind, rec["id"], correct_ops)
        if done is None:
            return {"sent": False, "nothing_to_change": True,
                    "confirmation": _correct.NOTHING_SAID,
                    "reason": ("Nothing was split or combined. If the "
                               "originator meant a request you have not "
                               "sent, send it with ask_reflect and new_ask "
                               "true.")}
        return _corrected_answer(done)

    @app.post("/voice/tools/ask_reflect")
    async def voice_tool_ask_reflect(request: Request):
        """The Overseer hands a request to reflect: {text,
        conversation_id} -> {ask_id, confirmation}."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        # A line the page sent to Reflect ("at reflect") is not for the Overseer.
        routed = _reflect_voice.refuse_ask(rec["id"], "ask_reflect")
        if routed is not None:
            return JSONResponse(routed)
        text = str(body.get("text") or "").strip()[:_TEXT_MAX_CHARS]
        if not text:
            return JSONResponse({"error": "text required"}, status_code=400)
        refused = _voice_tools.control_token_problem(text)
        if refused:
            return JSONResponse({"error": refused}, status_code=400)
        conv = str(body.get("conversation_id") or "").strip()
        correcting = _correcting(rec)
        if correcting:
            moved = _spoken_order(rec, conv, text)
            if moved is not None:
                _log.info("voice_server_tools: ask_reflect answered by a "
                          "routing correction")
                return JSONResponse(moved)
        # An order to open a page or a document is run on screen, never asked.
        opening = _send_guard.open_refusal(conv, text)
        if opening is not None:
            _log.info("voice_server_tools: ask_reflect refused, the line asks to open")
            return JSONResponse(opening)
        not_for = await asyncio.to_thread(_send_guard.check, conv, text)
        if not_for is not None:
            # The line was an introduction, a remark to the Overseer or a
            # complaint about it: nothing is sent.
            _log.info("voice_server_tools: ask_reflect refused, the line "
                      "is not for reflect (%s)", not_for["not_for_reflect"])
            return JSONResponse(not_for)
        held = _fold_guard.router_held(conv)
        choice = held_choice(held, text)
        if choice == "add":
            # The hold stays: the add that follows is the originator's choice.
            return JSONResponse({
                "sent": False, "add_instead": True, "ask_id": held["ask_id"],
                "reason": _fold_guard.ADD_INSTEAD.format(ask_id=held["ask_id"])})
        declined = _fold_guard.check(conv, "new")
        if declined is not None:
            # The originator answered a held add-or-new question with no
            # (nothing is sent) or a bare yes (it is an addendum).
            _log.info("voice_server_tools: ask_reflect refused after the "
                      "add-or-new question (%s)",
                      "declined" if declined.get("declined") else "yes: add")
            return JSONResponse(declined)
        if choice == "again":
            return JSONResponse(hold_merge(conv, held["ask_id"], held["text"],
                                           held["question"]))
        if choice == "other":
            _fold_guard.release(conv)
            _send_unanswered(rec, held["text"])
        jobs = jobs_fn()
        forced = forced_new_reason(body, text)
        if choice == "new" and not forced:
            forced = "the originator was asked and did not choose the addendum"
        if correcting and _correct.take_pending(rec["id"]) and not forced:
            forced = "the originator just said it is a separate ask"
        if forced:
            # Only the very same forced request, sent twice, is a repeat.
            again = exact_forced_repeat(jobs, rec["id"], text)
            if again is not None:
                return JSONResponse(routed_answer(
                    ROUTED_REPEAT, again["job_id"], jobs,
                    ROUTED_BY_EXACT_TEXT))
            _router.log_forced(resolve_project_root(),
                               str(rec.get("user") or ""), rec["id"], text,
                               forced)
        same = None if forced else find_duplicate(jobs, rec["id"], text)
        if same is not None and await asyncio.to_thread(
                wrong_merge_match, same, jobs, text, conv):
            same = None
        if same is not None:
            if correcting and not same.job.get("parent"):
                _correct.note_repeat(rec["id"], text, same.root_id)
            _log.info("voice_server_tools: ask_reflect repeats %s (extra %d "
                      "chars)", same.job["job_id"], len(same.extra))
            added = None
            if same.extra and add_fn is not None:
                try:
                    added = add_fn(same.root_id, same.extra, {
                        "via": "server_tool", "voice_session_id": rec["id"]})
                except Exception:  # noqa: BLE001
                    _log.exception("voice_server_tools: extra words of a "
                                   "repeated ask not added")
            if added and added.get("added"):
                return JSONResponse(routed_answer(
                    ROUTED_ADDED, same.root_id, jobs_fn(),
                    ROUTED_BY_EXACT_TEXT, added.get("confirmation"),
                    added.get("addendum_id")))
            return JSONResponse(routed_answer(
                ROUTED_REPEAT, same.root_id, jobs, ROUTED_BY_EXACT_TEXT))
        routed = (None if forced
                  else await _route_ask(rec, text, conv))
        if routed is not None:
            return JSONResponse(routed)
        try:
            ctrl = rec.get("control_session_id") or control_session_fn()
            extra = {"via": "server_tool", "voice_session_id": rec["id"]}
            if forced:
                extra["forced_new"] = forced
            # A forced request that was already merged comes off the
            # earlier ask.
            merged = (_correct.merged_copy(correct_ops, rec["id"], text)
                      if forced and correcting else None)
            if merged is not None:
                extra["split_from"] = merged["parent"]
                extra["correction_note"] = _correct.SPLIT_NOTE.format(
                    other=merged["parent"])
            job_id = create_job_fn(ctrl, text, extra)
            _correct.note_sent(rec["id"])
            if merged is not None:
                correct_ops.cancel(merged["job_id"], job_id)
        except Exception as exc:  # noqa: BLE001
            _log.exception("voice_server_tools: ask_reflect failed")
            return JSONResponse({"error": str(exc)}, status_code=500)
        registry.note_ask(rec["id"])
        _fold_guard.release(conv)
        return JSONResponse(ask_answer(job_id, text))

    @app.post("/voice/tools/list_reflect_asks")
    async def voice_tool_list_reflect_asks(request: Request):
        """The ledger of this conversation's asks: {conversation_id} ->
        {asks, summary}."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, _body = opened
        out = ledger(rec, jobs_fn(), read_fn, _body)
        if told_fn is not None:
            # A finished result in this answer has reached the Overseer:
            # no page injects it afterwards (bug 8f0b6a1c, case 1).
            told_fn(told_ids(out["asks"]), "list_reflect_asks")
        if pulled_fn is not None:
            pulled_fn(rec["id"], told_ids(out["asks"]))
        return JSONResponse(out)

    @app.post("/voice/tools/dashboard_help")
    async def voice_tool_dashboard_help(request: Request):
        """The dashboard how-to guide: {conversation_id} -> {guide}.
        Every call returns the whole guide; other arguments are
        ignored (dashboard_help.answer)."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        from agent.dashboard import dashboard_help  # noqa: PLC0415
        return JSONResponse(dashboard_help.answer())

    @app.post("/voice/tools/now")
    async def voice_tool_now(request: Request):
        """The current date and time: {conversation_id} -> {text, local,
        utc, weekday, iso, zone}. The zone is the call's user's saved
        zone, America/Phoenix when none is saved (voice_now.answer)."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, _body = opened
        from agent.dashboard import voice_now  # noqa: PLC0415
        return JSONResponse(voice_now.for_user(
            resolve_project_root(), rec.get("user") or ""))

    @app.post("/voice/tools/claude_limits")
    async def voice_tool_claude_limits(request: Request):
        """The Claude subscription's limits: {conversation_id} -> {text,
        state, weekly_percent, ...}, in the call's user's zone
        (voice_claude_limits.for_user). Read only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, _body = opened
        from agent.dashboard import voice_claude_limits  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            voice_claude_limits.for_user,
            resolve_project_root(), rec.get("user") or ""))
    @app.post("/voice/tools/box_status")
    async def voice_tool_box_status(request: Request):
        """The box's health: {conversation_id, processes?} -> {text, load,
        cores, memory, disks, load_gate, ...}
        (voice_box_status.for_user). Read only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_box_status  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            voice_box_status.for_user, resolve_project_root(),
            rec.get("user") or "", body.get("processes")))

    @app.post("/voice/tools/hypermock")
    async def voice_tool_hypermock(request: Request):
        """A quick mock: {conversation_id, request, product?, size?} ->
        {status: making, mock_id, say} (voice_hypermock.tool). The model
        call runs in a process of its own."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        _rec, body = opened
        from agent.dashboard import voice_hypermock  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            voice_hypermock.tool, resolve_project_root(), body))

    @app.post("/voice/tools/wake_brief")
    async def voice_tool_wake_brief(request: Request):
        """What started a wake and what it sent: {conversation_id, wake or
        track} -> {text, started_by, sent, ...} or {error} with 400
        (voice_wake_brief.for_user). Read only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_wake_brief  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_wake_brief.for_user, resolve_project_root(),
            rec.get("user") or "", str(body.get("track") or ""),
            str(body.get("wake") or ""))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/list_open_questions")
    async def voice_tool_list_open_questions(request: Request):
        """The open numbered questions: {conversation_id, limit?, text?} ->
        {text, count, shown, questions} (voice_questions.list_open)."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        _rec, body = opened
        from agent.dashboard import voice_questions  # noqa: PLC0415
        return JSONResponse(await asyncio.to_thread(
            voice_questions.list_open, resolve_project_root(),
            body.get("limit"), body.get("text")))

    @app.post("/voice/tools/show_question")
    async def voice_tool_show_question(request: Request):
        """One question by number or letters: {conversation_id, question}
        -> {text, found, question, history}, or {error} with 400."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        _rec, body = opened
        from agent.dashboard import voice_questions  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_questions.show, resolve_project_root(),
            body.get("question"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/check_already_answered")
    async def voice_tool_check_already_answered(request: Request):
        """The already-answered check: {conversation_id, claim, question?}
        -> {state, say, ask_id, answer}, or {error} with 400
        (voice_answer_check.check). A recorded answer starts no ask;
        otherwise one ask starts through the same path ask_reflect uses.
        No path records an answer."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_answer_check  # noqa: PLC0415
        claim = str(body.get("claim") or "").strip()
        if not claim:
            return JSONResponse({"error": "claim required"}, status_code=400)
        ctrl = rec.get("control_session_id") or control_session_fn()
        out = await asyncio.to_thread(
            voice_answer_check.check, resolve_project_root(), claim,
            body.get("question"), jobs=jobs_fn(), create_job=create_job_fn,
            control_session_id=ctrl, voice_session_id=rec["id"])
        if out.get("state") == "checking":
            registry.note_ask(rec["id"])
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/answer_question")
    async def voice_tool_answer_question(request: Request):
        """Read an answer back, or record it when confirmed:
        {conversation_id, answer?, question?, text?, confirmed?} ->
        {ok, recorded, awaiting_confirmation, text, picked, answered,
        unresolved, rejected, waiting}, or {error} with 400
        (voice_questions.answer)."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        _rec, body = opened
        from agent.dashboard import voice_questions  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_questions.answer, resolve_project_root(),
            body.get("answer"), body.get("question"), body.get("text"),
            body.get("confirmed"), body.get("conversation_id"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/withdraw_question")
    async def voice_tool_withdraw_question(request: Request):
        """Close an open question: {conversation_id, question, reason?,
        why?} -> {ok, text, freed_keys}, or {error} with 400."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        _rec, body = opened
        from agent.dashboard import voice_questions  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_questions.withdraw, resolve_project_root(),
            body.get("question"), body.get("reason"), body.get("why"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/running_wakes")
    async def voice_tool_running_wakes(request: Request):
        """Every live wake with its focus and latest progress: {conversation_id,
        track?} -> {text, count, track, wakes} (voice_running_wakes.for_user).
        Read only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_running_wakes  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_running_wakes.for_user, resolve_project_root(),
            rec.get("user") or "", str(body.get("track") or ""))
        return JSONResponse(out)

    @app.post("/voice/tools/channel_info")
    async def voice_tool_channel_info(request: Request):
        """A channel's description and members: {conversation_id,
        channel} -> {text, id, name, type, closed, description,
        post_count, last_at, member_count, members, more_members}, or
        {error, channels} with 400 (voice_channel_info.for_user). Read
        only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_channel_info  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_channel_info.for_user, resolve_project_root(),
            rec.get("user") or "", str(body.get("channel") or ""))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/look_at_image")
    async def voice_tool_look_at_image(request: Request):
        """One image of a drop and a question: {conversation_id, drop,
        question, file?} -> voice_images.look. Weblab voice-look-at-page."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_images  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_images.look, resolve_project_root(), rec.get("user") or "",
            body.get("drop"), body.get("question") or "", body.get("file") or "")
        return JSONResponse(out)

    @app.post("/voice/tools/track_config")
    async def voice_tool_track_config(request: Request):
        """A track's configuration: {conversation_id, track, parts?,
        key?} -> {text}, or {error, tracks?} with 400
        (voice_track_config.for_user). Read only."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_track_config  # noqa: PLC0415
        out = await asyncio.to_thread(
            voice_track_config.for_user, resolve_project_root(),
            rec.get("user") or "", body.get("track"), body.get("parts"),
            body.get("key"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/scry_sql")
    async def voice_tool_scry_sql(request: Request):
        """One read-only scry query: {conversation_id, query} -> rows
        (voice_scry_sql.run). Only for a call whose user is on weblab
        voice-scry-sql T1; any other call is refused with 403."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_scry_sql  # noqa: PLC0415
        root = resolve_project_root()
        user = rec.get("user") or ""
        if not voice_scry_sql.enabled(root, None if user in ("", "local") else user):
            return JSONResponse({"error": "scry_sql is off for this user "
                                          "(weblab voice-scry-sql)."},
                                status_code=403)
        return JSONResponse(await asyncio.to_thread(
            voice_scry_sql.run, body.get("query"), voice_scry_sql.db_path(root)))

    @app.post("/voice/tools/query")
    async def voice_tool_query(request: Request):
        """The query tool: {conversation_id, question} -> {docs,
        read_ids, note} (voice_query.run: five Haiku-written scry
        queries at once, at most 8 seconds). Only for a call whose user
        is on weblab voice-scry-sql T2; any other call is refused with
        403."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_query, voice_scry_sql  # noqa: PLC0415
        root = resolve_project_root()
        user = rec.get("user") or ""
        if not voice_query.enabled(root, None if user in ("", "local") else user):
            return JSONResponse({"error": "query is off for this user "
                                          "(weblab voice-scry-sql)."},
                                status_code=403)
        return JSONResponse(await asyncio.to_thread(
            lambda: voice_query.run(body.get("question"),
                                    voice_scry_sql.db_path(root),
                                    log=voice_query.log_path(root))))

    @app.post("/voice/tools/find_document")
    async def voice_tool_find_document(request: Request):
        """Documents about some words: {conversation_id, words} ->
        {status, candidates: [{scry_id, kind, title, path}]}
        (voice_find_doc.run, plain full text, no model). Only for a call
        whose user is on weblab voice-page-actions T1; any other call is
        refused with 403."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_find_doc, voice_scry_sql  # noqa: PLC0415
        root = resolve_project_root()
        user = rec.get("user") or ""
        if not voice_find_doc.enabled(root, None if user in ("", "local") else user):
            return JSONResponse({"error": "find_document is off for this user "
                                          "(weblab voice-page-actions)."},
                                status_code=403)
        return JSONResponse(await asyncio.to_thread(
            voice_find_doc.run, body.get("words"),
            voice_scry_sql.db_path(root), root))

    @app.post("/voice/tools/post_link")
    async def voice_tool_post_link(request: Request):
        """Links under the Overseer's turn: {conversation_id, links: [scry
        id or path]} -> {status, posted, refused, say}. The row goes to the
        display record and is left for the calling page to pick up
        (voice_post_link.run)."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        from agent.dashboard import voice_post_link, voice_scry_sql  # noqa: PLC0415
        root = resolve_project_root()
        out = await asyncio.to_thread(
            voice_post_link.run, body.get("links"), voice_scry_sql.db_path(root),
            root, rec.get("control_session_id") or control_session_fn(),
            conv=str(body.get("conversation_id") or ""), pending=True,
            labels=body.get("labels"))
        return JSONResponse(out, status_code=400 if "error" in out else 200)

    @app.post("/voice/tools/add_to_reflect_ask")
    async def voice_tool_add_to_reflect_ask(request: Request):
        """The Overseer adds to an ask it already sent: {ask_id, text,
        originator_asked_to_add, conversation_id} -> {added: true,
        ask_id, addendum_id, confirmation}, or {added: false, ask_first:
        true, ask_id, question} when the originator did not ask for the
        add (nothing is added; the Overseer says the question), or
        {added: false, reason}. A refusal is a 200, so the provider
        hands the reason to the Overseer as the tool's answer."""
        opened = await _open(request)
        if isinstance(opened, JSONResponse):
            return opened
        rec, body = opened
        routed = _reflect_voice.refuse_ask(rec["id"], "add_to_reflect_ask")
        if routed is not None:
            return JSONResponse({"added": False, **routed})
        text = str(body.get("text") or "").strip()[:_TEXT_MAX_CHARS]
        if not text:
            return JSONResponse({"error": "text required"}, status_code=400)
        refused = _voice_tools.control_token_problem(text)
        if refused:
            return JSONResponse({"error": refused}, status_code=400)
        if add_fn is None:
            return JSONResponse({"error": "addenda are off"}, status_code=404)
        ask_id = clean_ask_id(body.get("ask_id"))
        jobs = jobs_fn()
        target = next((j for j in jobs if j["job_id"] == ask_id), None)
        ctrl = rec.get("control_session_id") or ""
        if target is None or (ctrl and target.get("session_id")
                              and target["session_id"] != ctrl):
            return JSONResponse({"added": False, "reason": NO_SUCH_ASK})
        root_id = target.get("parent") or target["job_id"]
        conv = str(body.get("conversation_id") or "").strip()
        if _correcting(rec):
            moved = _spoken_order(rec, conv, text)
            if moved is not None:
                return JSONResponse({"added": False, **moved})
            if _correct.take_pending(rec["id"]):
                return JSONResponse(_said_new_refusal())
        opening = _send_guard.open_refusal(conv, text)
        if opening is not None:
            _log.info("voice_server_tools: add_to_reflect_ask refused, the line asks to open")
            return JSONResponse({"added": False, **opening})
        not_for = await asyncio.to_thread(_send_guard.check, conv, text)
        if not_for is not None:
            _log.info("voice_server_tools: add_to_reflect_ask refused, the "
                      "line is not for reflect (%s)",
                      not_for["not_for_reflect"])
            return JSONResponse({"added": False, **not_for})
        # A yes to the held question is the originator choosing the add:
        # it stands for the flag, and the new-topic check does not
        # overrule it.
        said_yes = (_fold_guard.said_yes(conv, ask_id, root_id)
                    or _fold_guard.chose_add(conv, ask_id, root_id))
        if not said_yes and _subject.says_new_ask(text):
            return JSONResponse(_said_new_refusal())
        if not (said_yes or asked_to_add(body.get("originator_asked_to_add"))):
            # Held: the originator did not say where this goes.
            held = add_fn(ask_id, text, None, asked=False)
            if held.get("ask_first"):
                _fold_guard.hold(conv, held.get("ask_id") or ask_id,
                                 held.get("question") or "")
                held = {**held, "after": _fold_guard.AFTER_QUESTION}
            return JSONResponse(held)
        declined = _fold_guard.check(conv, "add")
        if declined is not None:
            return JSONResponse({"added": False, **declined})
        refusal = None if said_yes else await asyncio.to_thread(
            new_topic_refusal, resolve_project_root(),
            str(rec.get("user") or ""), jobs, ask_id, text)
        if refusal is not None:
            return JSONResponse(refusal)
        same = find_duplicate(jobs, rec["id"], text)
        if same is not None:
            _log.info("voice_server_tools: add_to_reflect_ask repeats %s "
                      "(extra %d chars)", same.job["job_id"], len(same.extra))
            if not same.extra:
                # Already in reflect, as the ask itself or as an addendum
                # of any ask: nothing new to add.
                return JSONResponse({
                    "added": True, "ask_id": same.root_id,
                    "addendum_id": same.job["job_id"],
                    "confirmation": added_confirmation(
                        same.job, next((j for j in jobs if j["job_id"]
                                        == same.root_id), None))})
            text = same.extra
        try:
            out = add_fn(ask_id, text, {
                "via": "server_tool", "voice_session_id": rec["id"]})
        except Exception as exc:  # noqa: BLE001
            _log.exception("voice_server_tools: add_to_reflect_ask failed")
            return JSONResponse({"error": str(exc)}, status_code=500)
        if out.get("added"):
            registry.note_ask(rec["id"])
            _fold_guard.release(conv)
        return JSONResponse(out)

    def _activity_route(name: str):
        async def route(request: Request):
            opened = await _open(request)
            if isinstance(opened, JSONResponse):
                return opened
            rec, body = opened
            return await activity_tool(
                name, body, str(rec.get("user") or ""),
                str(body.get("conversation_id") or "").strip())
        route.__name__ = f"voice_tool_{name}"
        route.__doc__ = (f"The Overseer's {name} tool: the tool's "
                         "arguments and conversation_id in, the tool's "
                         "answer out (voice_activity.run_tool).")
        return route

    for _name in ("list_activity", "read", "mark_read"):
        app.post(f"/voice/tools/{_name}")(_activity_route(_name))
