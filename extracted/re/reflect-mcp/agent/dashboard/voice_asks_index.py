# @scry.entry
# id: code.voice-asks-index~3f6b1c8a
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:asks-page", "asks-page", "topic:voice", "voice", "topic:question-registry",
#        "question-registry", "scope:dashboard", "dashboard", "directives"]
# summary: >
#   The data behind the Asks page (GET /voice/asks/index): each ask of the
#   job store with what the page filters on. For every ask it adds the
#   directives sent from it (track inbox messages whose frontmatter has
#   `ask_id: <the ask>`, with the state of the receiving followup), the
#   tracks involved (directive tracks and tracks that posted updates), its
#   registry questions (by.ask_id, in posed order, in every state, with
#   options and what superseded them), the questions its answer or an
#   addendum posts again (`reposed`, not counted; voice_asks_reposed), a
#   `state` (working, superseded, stopped, needs, busy, done), `needs_you` (an open
#   request that carries the ask id and is not deferred) and `read_back_pending`. Also answers a tap on an
#   option button (answer_question: the registry's answer with via
#   "dashboard"). The directive scan runs ripgrep over agent/runtime/tracks
#   and is cached for 20 s. Also: asks page data, ask directives, ask
#   questions, needs you, track busy, ask state label, answer button.
# rationale: >
#   The job store knows an ask's words and result, not what it set in
#   motion. The page needs directives and questions per ask to filter on
#   "Needs you", "Open question" and "Sent a directive".
# applies: >
#   changing what the Asks page filters on, adding a field to an ask row,
#   changing how a directive is tied to an ask, debugging a wrong state label
# seeded_questions:
#   - "How does the Asks page know an ask sent a directive?"
#   - "What makes an ask Needs you?"
#   - "How does the answer button record an answer?"
#   - "GET /voice/asks/index fields"
# @scry.entry.end
"""Asks page rows: asks plus their directives, tracks and registry questions."""
from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

from agent.dashboard import voice_asks_reposed as reposed
from agent.dashboard.question_html import context_html
from agent.lib import message_index
from agent.lib.file_fingerprint import file_fingerprint

_log = logging.getLogger(__name__)

CACHE_S = 20.0
# A changed mail folder is scanned again no sooner than this: the page asks
# every 2 s, a scan takes under a second, and a busy box moves mail often.
RESCAN_MIN_S = 4.0
READ_BACK_MAX_AGE_S = 24 * 3600
RESULT_HEAD_CHARS = 400
# Kinds of message that are not a directive: reports and read-backs flow back.
_NOT_DIRECTIVE_KINDS = {"report", "readback"}
_KEY = re.compile(r"^([A-Za-z_]+):\s*(.*?)\s*$")

_lock = threading.Lock()
_cache: dict[str, Any] = {"at": 0.0, "root": "", "by_ask": {}, "stamp": None}


def tracks_dir(root: Optional[Path] = None) -> Path:
    base = root or Path(os.environ.get("REFLECT_ROOT") or os.environ.get("REFLECT_PROJECT") or ".")
    return Path(base) / "agent" / "runtime" / "tracks"


def _frontmatter(path: Path) -> dict[str, str]:
    """The first `---` block of a file as flat key: value text."""
    out: dict[str, str] = {}
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            first = fh.readline().strip()
            if first != "---":
                return out
            for line in fh:
                if line.strip() == "---":
                    break
                m = _KEY.match(line)
                if m:
                    out[m.group(1)] = m.group(2).strip().strip('"')
    except OSError:
        pass
    return out


def _files_with_ask_id(base: Path) -> list[Path]:
    """Every .md file under ``base`` (hidden folders included) that has an
    `ask_id:` line. Ripgrep, else grep; empty when neither can run."""
    if not base.is_dir():
        return []
    rg = shutil.which("rg")
    if rg:
        cmd = [rg, "-l", "--hidden", "--no-messages", "-g", "*.md", "^ask_id: ", str(base)]
    elif shutil.which("grep"):
        cmd = ["grep", "-rl", "--include=*.md", "^ask_id: ", str(base)]
    else:
        return []
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        _log.warning("asks index: directive scan failed", exc_info=True)
        return []
    return [Path(p) for p in res.stdout.splitlines() if p.strip()]


def _followup_state(path: Path) -> str:
    parts = path.parts
    if ".completed" in parts:
        return "done"
    if "blocked-on-trigger" in parts:
        return "blocked"
    return "running"


def _instance(rel: tuple[str, ...]) -> int:
    """The instance whose folder holds the file; 0 for the track's own."""
    if len(rel) > 2 and rel[1] == ".instances" and rel[2].isdigit():
        return int(rel[2])
    return 0


def scan_directives(base: Path) -> dict[str, list[dict]]:
    """Directives by ask id, oldest first. A directive is a message in a
    track's inbox (consumed or not) that carries the ask's `ask_id` and is
    not a report or read-back, nor addressed to the originator. Its state
    comes from the followup the receiving track made for it: running,
    blocked or done; `queued` while it still sits unread in the inbox."""
    followups: dict[tuple[str, str], list[dict]] = {}
    messages: list[tuple[Path, dict]] = []
    for p in _files_with_ask_id(base):
        try:
            rel = p.relative_to(base).parts
        except ValueError:
            continue
        if "followup" in rel:
            fm = _frontmatter(p)
            stem = fm.get("msg_id") or ""
            if stem:
                followups.setdefault((rel[0], stem), []).append(
                    {"name": p.name, "state": _followup_state(p), "instance": _instance(rel)})
        elif "inbox" in rel:
            fm = _frontmatter(p)
            if fm.get("ask_id"):
                messages.append((p, fm))
    out: dict[str, list[dict]] = {}
    seen: set[tuple[str, str]] = set()
    for p, fm in messages:
        to = fm.get("to") or ""
        if not to or to == "originator" or fm.get("kind") in _NOT_DIRECTIVE_KINDS:
            continue
        rel = p.relative_to(base).parts
        key = (rel[0], p.stem)
        if key in seen:
            continue
        seen.add(key)
        made = sorted(followups.get(key, ()), key=lambda f: f["name"])
        if made:
            state = made[-1]["state"]
        elif ".consumed" in rel:
            state = "done"
        else:
            state = "queued"
        row = {
            "track": to, "subject": fm.get("subject") or p.stem,
            "at": fm.get("at") or p.stem[:20], "state": state,
            # For the card's links (voice_asks_links); not sent to the page.
            "stem": p.stem, "followups": made,
        }
        # For the card's /msg/<id> link; a message with no usable id has none.
        if message_index.ID_RE.match(fm.get("id") or ""):
            row["message_id"] = fm["id"]
        out.setdefault(fm["ask_id"], []).append(row)
    for rows in out.values():
        rows.sort(key=lambda d: d["at"])
    return out


def mail_stamp(base: Path) -> list[str]:
    """The mtime of every track's and instance's inbox and followup folders
    and their subfolders. A directive sent, read, blocked or closed moves a
    file between them, so the stamp changes. No file is read."""
    out: list[str] = []
    try:
        homes = [e.path for e in os.scandir(base) if e.is_dir()]
    except OSError:
        return out
    for home in list(homes):
        try:
            homes += [e.path for e in os.scandir(os.path.join(home, ".instances")) if e.is_dir()]
        except OSError:
            pass
    for home in sorted(homes):
        for box in ("inbox", "followup"):
            folder = os.path.join(home, box)
            try:
                out.append(f"{folder}:{os.stat(folder).st_mtime_ns}")
                out += sorted(f"{e.path}:{e.stat().st_mtime_ns}" for e in os.scandir(folder) if e.is_dir())
            except OSError:
                pass
    return out


def directives_by_ask(root: Optional[Path] = None) -> dict[str, list[dict]]:
    """scan_directives, kept until the mail folders change (and at most CACHE_S)."""
    base = tracks_dir(root)
    now = time.time()
    with _lock:
        same = _cache["root"] == str(base)
        age = now - _cache["at"]
        if same and age < RESCAN_MIN_S:
            return _cache["by_ask"]
    stamp = mail_stamp(base)
    with _lock:
        if same and age < CACHE_S and stamp == _cache["stamp"]:
            return _cache["by_ask"]
    found = scan_directives(base)
    with _lock:
        _cache.update(at=time.time(), root=str(base), by_ask=found, stamp=stamp)
    return found


def list_inputs(root: Path, jobs_file: Path) -> list[str]:
    """What GET /voice/asks/index depends on: the "asks" change topic."""
    from agent.lib import ask_updates, drafts, questions as Q  # noqa: PLC0415
    folder = drafts.drafts_dir(root)
    return [
        file_fingerprint([jobs_file, ask_updates.updates_file(), Q.log_path(root), folder,
                          *sorted(folder.glob("*.md"))]),
        *mail_stamp(tracks_dir(root)),
    ]


def _registry_questions(root: Optional[str] = None) -> list[dict]:
    try:
        from agent.lib import questions as Q  # noqa: PLC0415
        return list(Q.list_questions("all", root=root or os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None)["questions"])
    except Exception:  # noqa: BLE001 - the page lists asks without them
        _log.warning("asks index: registry not read", exc_info=True)
        return []


def questions_by_ask(jobs: dict[str, dict], questions: Optional[list[dict]] = None) -> dict[str, list[dict]]:
    """Registry records that carry an ask's id: posed by it or for it
    (by.ask_id), or waited on by a followup its directive opened (the
    waiter's ask_id), keyed by the ask a job id belongs to. An addendum's
    question goes to its ask. Closed and withdrawn ones are kept: an ask's
    cards stay where they were posed (question 851). Lowest number (posed
    first) first."""
    qs = _registry_questions() if questions is None else questions
    out: dict[str, list[dict]] = {}
    for v in qs:
        ids = []
        by = v.get("by") or {}
        if by.get("ask_id"):
            ids.append(str(by["ask_id"]))
        ids += [str(w["ask_id"]) for w in v.get("waiters") or []
                if w.get("ask_id") and (v.get("state") != "open" or not w.get("left"))]
        for jid in ids:
            root = (jobs.get(jid) or {}).get("parent") or jid
            bucket = out.setdefault(root, [])
            if all(b["n"] != v["n"] for b in bucket):
                bucket.append(v)
    for rows in out.values():
        rows.sort(key=lambda v: v["n"])
    return out


def is_superseded(v: dict) -> bool:
    """A question closed because another one replaced it."""
    closed = v.get("closed") or {}
    return v.get("state") == "withdrawn" and (
        closed.get("superseded_by") is not None or closed.get("reason") == "superseded")


def all_superseded(questions: list[dict]) -> bool:
    """True when the ask posed questions and every one was superseded."""
    return bool(questions) and all(is_superseded(v) for v in questions)


def _ask_of(v: Optional[dict], jobs: dict[str, dict]) -> str:
    """The ask whose page shows question ``v``; "" when no ask posed it."""
    by = (v or {}).get("by") or {}
    jid = str(by.get("ask_id") or "")
    return ((jobs.get(jid) or {}).get("parent") or jid) if jid else ""


def _superseded_rows(questions: dict[str, list[dict]], jobs: dict[str, dict]) -> dict[int, dict]:
    """{n: {by, ask, q}} for each superseded question: the replacement's
    number (None when the registry names none), the ask whose page shows
    it, and its words."""
    by_n = {v["n"]: v for rows in questions.values() for v in rows}
    old = [v for v in by_n.values() if is_superseded(v)]
    # A replacement posed by a track or a session is in no ask's list.
    missing = {(v.get("closed") or {}).get("superseded_by") for v in old} - set(by_n) - {None}
    if missing:
        by_n.update({v["n"]: v for v in _registry_questions() if v["n"] in missing})
    out: dict[int, dict] = {}
    for v in old:
        new = (v.get("closed") or {}).get("superseded_by")
        repl = by_n.get(new)
        out[v["n"]] = {"by": new, "ask": _ask_of(repl, jobs), "q": (repl or {}).get("q") or ""}
    return out


def _delivery_row(v: dict) -> Optional[dict]:
    """{state, text} for an answered question's card, or None when there
    is nothing to say (an answer from before answers were tracked)."""
    from agent.lib import question_delivery as QD  # noqa: PLC0415
    d = v.get("delivery") or {}
    text = QD.person_text(d)
    if not text:
        return None
    return {"state": d.get("state"), "phase": d.get("phase"), "text": text}


def _waiting_html(v: dict, render_md: Callable[[str], str]) -> str:
    from agent.dashboard.api import questions as qapi  # noqa: PLC0415
    return qapi.waiting_html(v, render_md)


def _question_row(v: dict, render_md: Optional[Callable[[str], str]] = None) -> dict:
    from agent.lib import question_requests as REQ  # noqa: PLC0415
    ans = (v.get("answers") or [])
    last = ans[-1] if ans else None
    return {
        "n": v["n"], "state": v["state"], "q": v.get("q") or "", "context": v.get("context") or "",
        # The card's Markdown; absent with no renderer, and the card then
        # links the URLs in the plain context itself.
        **({"context_html": context_html(v.get("context") or "", render_md),
            "waiting_html": _waiting_html(v, render_md)} if render_md else {}),
        "options": [{"key": o["key"], "label": o["label"], "recommended": o["key"] == v.get("rec")}
                    for o in v.get("options") or []],
        # Hidden until this time: it does not make the ask read Needs you.
        "deferred": v["state"] == "open" and REQ.is_deferred(v),
        "answered": {"keys": last.get("keys") or [], "text": last.get("text"), "at": last.get("ts"),
                     "via": last.get("via")} if last else None,
        # Whether the answer reached the work it decides (question 848).
        "delivery": _delivery_row(v) if last else None,
        # Set by enrich for a question another one replaced (question 851).
        "superseded": None,
    }


def _iso_age_s(iso: str) -> Optional[float]:
    try:
        return time.time() - time.mktime(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")) + time.timezone
    except (TypeError, ValueError):
        return None


def state_of(row: dict, directives: list[dict], needs_you: bool,
             superseded: bool = False) -> str:
    """working, superseded, failed, cancelled, needs, busy or done: the one
    label a row shows. A person's stop is cancelled, not failed (question
    982). ``superseded``: every question it posed was replaced."""
    status = row.get("status")
    if status == "running":
        return "working"
    if superseded and not needs_you:
        return "superseded"
    if status == "cancelled":
        return "cancelled"
    if status in ("error", "timeout", "turn_limit"):
        return "failed"
    if needs_you:
        return "needs"
    if any(d["state"] in ("running", "queued", "blocked") for d in directives):
        return "busy"
    return "done"


def reposed_by_ask(jobs: dict[str, dict], registry: Callable[[], list[dict]]) -> dict[str, list[dict]]:
    """Questions posted again in an ask's answer or addendum that the ask
    did not mint, keyed by ask. ``registry`` is read only when some text
    holds a bold numbered question."""
    texts: dict[str, list[tuple[str, str]]] = {}
    ids: dict[str, set[str]] = {}
    for jid, job in sorted(jobs.items(), key=lambda kv: (bool(kv[1].get("parent")), kv[1].get("started_at") or "")):
        root = job.get("parent") or jid
        ids.setdefault(root, set()).add(jid)
        found = [str(job.get(k) or "") for k in (("text", "result") if job.get("parent") else ("result",))]
        texts.setdefault(root, []).extend(t for t in found if reposed.has_header(t))
    if not any(texts.values()):
        return {}
    views = registry()
    by_n = {v["n"]: v for v in views}
    return {root: [by_n[n] for n in reposed.numbers(found, by_n, reposed.own_numbers(ids[root], views))]
            for root, found in texts.items() if found}


def enrich(rows: list[dict], jobs: dict[str, dict], updates: dict[str, list[dict]],
           directives: Optional[dict[str, list[dict]]] = None,
           questions: Optional[dict[str, list[dict]]] = None,
           registry: Optional[list[dict]] = None,
           render_md: Optional[Callable[[str], str]] = None) -> dict:
    """The page's payload: {asks, tracks}. ``rows`` are the job store's
    public ask rows (newest first). The route adds answer_route_takes_text
    (voice_page); this module must not say what the route can do, because
    it is imported at first use and the route when the process starts."""
    directives = directives_by_ask() if directives is None else directives
    loaded = [registry]

    def views() -> list[dict]:
        if loaded[0] is None:
            loaded[0] = _registry_questions()
        return loaded[0]

    questions = questions_by_ask(jobs, views()) if questions is None else questions
    # Shown as cards where the ask's text posts them; never counted.
    again = reposed_by_ask(jobs, views)
    out, tracks = [], set()
    replaced = _superseded_rows({**questions, "reposed": [v for rows_ in again.values() for v in rows_]}, jobs)
    for r in rows:
        jid = r["job_id"]
        job = jobs.get(jid) or {}
        ds = directives.get(jid, [])
        posed = questions.get(jid, [])
        qs = [{**_question_row(v, render_md), "superseded": replaced.get(v["n"])} for v in posed]
        open_q = sum(1 for q in qs if q["state"] == "open" and not q["deferred"])
        unconfirmed = bool(job.get("read_back")) and not job.get("read_back_confirmed")
        age = _iso_age_s(job.get("started_at") or "")
        unconfirmed = unconfirmed and age is not None and age < READ_BACK_MAX_AGE_S
        # Needs you means there is a card to answer; an unconfirmed
        # read-back has none and is its own label.
        needs = open_q > 0
        ts = sorted({d["track"] for d in ds} | {u["track"] for u in updates.get(jid, []) if u.get("track")})
        tracks.update(ts)
        res = str(job.get("result") or "")
        out.append({**r, "state": state_of(r, ds, needs, all_superseded(posed)), "needs_you": needs, "read_back_pending": unconfirmed,
                    "tracks": ts, "directives": ds, "questions": qs, "open_questions": open_q,
                    "reposed": [{**_question_row(v, render_md), "superseded": replaced.get(v["n"])} for v in again.get(jid, [])],
                    "result_head": res[:RESULT_HEAD_CHARS]})
    return {"asks": out, "tracks": sorted(tracks)}


# The most characters of free text one answer may hold. A typed answer is
# a sentence or a paragraph; this keeps a pasted file out of the registry.
ANSWER_TEXT_MAX = 4000


def _registry_root(root: Optional[str]) -> Optional[str]:
    return root or os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None


def answer_question(n: Any, key: Any = None, text: Any = None,
                    root: Optional[str] = None) -> tuple[dict, int]:
    """Record an answer from a question card: the registry's own answer
    for question ``n``, via "dashboard". ``key`` is a tapped option's
    letters, ``text`` is what the originator typed in the card's own
    words; either may come alone, and both together are recorded on the
    one answer (as ``reflect question answer --n N --keys K --text T``
    does). Text that is present but empty is refused. Returns (body,
    status)."""
    from agent.lib import questions as Q  # noqa: PLC0415
    try:
        num = int(n)
    except (TypeError, ValueError):
        return {"error": "bad_question", "message": "n must be a question number"}, 400
    words: Optional[str] = None
    if text is not None:
        if not isinstance(text, str):
            return {"error": "bad_text", "message": "text must be a string"}, 400
        words = text.strip()
        if not words:
            return {"error": "empty_text", "message": "The answer is empty: type some words first."}, 400
        if len(words) > ANSWER_TEXT_MAX:
            return {"error": "text_too_long",
                    "message": f"The answer is over {ANSWER_TEXT_MAX} characters."}, 400
    k = str(key or "").strip().lower()
    if k and not re.fullmatch(r"[a-z]{1,3}", k):
        return {"error": "bad_key", "message": "key must be an option letter"}, 400
    if not k and words is None:
        return {"error": "bad_key", "message": "key must be an option letter"}, 400
    try:
        res = Q.answer(n=num, keys=[k] if k else [], text=words, via="dashboard",
                       root=_registry_root(root))
    except Q.QuestionError as exc:
        return {"error": getattr(exc, "code", "refused"), "message": str(exc)}, 400
    done = res.get("answered") or res.get("done") or []
    if not done:
        why = (res.get("rejected") or res.get("unresolved") or [{}])[0]
        took = k or "that answer"
        return {"error": "not_recorded", "message": f"Question {num} did not take {took}.", "detail": why}, 409
    return {"ok": True, "n": num, "key": k or None, "text": words, "result": res}, 200
