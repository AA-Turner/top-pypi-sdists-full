# @scry.entry
# id: code.questions-registry-lib~ac049a52
# kind: code
# status: active
# weight: 0.9
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:questions", "questions", "questions-jsonl", "mint",
#        "allocator", "flock", "sqlite-index", "B1"]
# summary: >
#   The question registry core (unit B1): the append-only log
#   agent/questions.jsonl in the main checkout, one flock on
#   agent/questions.jsonl.lock, a derived sqlite index
#   (agent/runtime/state/questions.sqlite), and the functions mint, show,
#   answer, withdraw, reopen, list_questions, rebuild and check_log. mint
#   hands out one number (highest plus one, never reused) and option keys
#   (24 single letters, then letter pairs, then three-letter keys and
#   longer without a limit, least recently used first) that
#   no other open question holds; it de-duplicates by topic and
#   fingerprint, replays a repeated request_id, redacts secrets and works
#   from a git worktree. mint's `supersedes` withdraws the replaced
#   questions in the same append, and replaced_but_open names open ones a
#   newer question says it replaces. mint refuses a question whose context
#   cannot stand alone (no_context; no_context_needed lets it through) and
#   one that names a mock, page, preview, document, file, scry id or URL
#   with no link in its context (no_link; no_link_needed). answer parses Entry 0010 tokens, records the
#   answered events, then delivers them (releases blocked followups, sends
#   the poser a decision); with `reply` (the originator's inbox reply the
#   reply pass read) the decision to that track is an addendum to the
#   reply. An answer of free text with no option key may be a question
#   back: its decision message says no option was chosen and it is not a
#   go-ahead, to build nothing unless the text states an instruction
#   (frontmatter no_option_chosen). A record is a decision (kind decide) or a request to do
#   something (kind do, with waiters, defer and the outcomes verified,
#   failed, done: agent/lib/question_requests.py), and `item:<n>` resolves
#   to its record. Also:
#   agent/lib/questions.py, question registry, question_mint, mint
#   questions, allocate option letters, question number allocator, lookup
#   question by number or key, spoken number parse, parse_ref, event
#   handlers posed answered withdrawn reopened waiter waiter_left
#   deferred, questions-3.sqlite, torn
#   tail repair, request_id idempotence, QuestionError, empty context,
#   no_context, no_link, no option chosen, free-text answer, question
#   typed into the answer box, Act on this decision, chose_no_option.
# rationale: >
#   Sessions and voice asks picked the next question number and letters
#   from the questions they could see, so one number or letter meant
#   several questions. One allocator under one lock, with one record,
#   removes that and makes a question findable by number
#   (design.question-registry~9b310be9 sections 4, 5, 6 and 12).
# applies: >
#   minting or looking up a question, allocating question numbers or
#   option letters, recording an answer, building B2 to B9 of the
#   question registry, changing how questions.jsonl is written
# seeded_questions:
#   - "How do I mint a question from Python?"
#   - "Where is agent/questions.jsonl written from a worktree?"
#   - "How are option letters allocated across questions?"
#   - "question registry B1 API"
#   - "questions.py mint show answer withdraw"
#   - "why was my question refused with no_link?"
#   - "why was my question refused with no_context?"
# depends_on:
#   - "design.question-registry~9b310be9"
# implements:
#   - "design.question-registry~9b310be9#4,5,6,12"
# @scry.entry.end
"""Question registry core (design.question-registry~9b310be9, unit B1).

One append-only log, ``agent/questions.jsonl`` in the main checkout, holds
ten event types (posed, answered, withdrawn, reopened, delivered,
watched, waiter, waiter_left, deferred, linked). A question's
state is the fold of its events. Every write takes ``flock`` on
``agent/questions.jsonl.lock``, writes whole lines with one ``O_APPEND``
write and ``fsync``. A sqlite index at
``agent/runtime/state/questions-3.sqlite`` is derived from the log and may
be deleted at any time. (``questions.sqlite`` beside it belongs to processes
that still run older code.)

Public API (all take ``root=None``: the main checkout is found from the
git common directory or ``REFLECT_PROJECT``, never from the cwd):

    mint(questions, *, request_id=None, importing=False)  -> list[dict]
    replaced_but_open() -> list[dict]
    show(n=None, key=None, *, open=False, find=None, fmt="json") -> dict
    answer(tokens=None, *, n=None, keys=None, text=None, via=None,
           note=None, change=False, reopen=False) -> dict
    withdraw(n, *, reason="withdrawn", why=None, superseded_by=None) -> dict
    (requests: done, defer, undefer, file, add_waiter, waiter_left are in
    agent/lib/question_requests.py)
    reopen(n) -> dict
    list_questions(state="open", *, limit=None, poser=None) -> dict
    rebuild() -> dict            check_log() -> dict
    parse_ref(text), parse_spoken_number(text), parse_spoken_key(text)
    render_block(view), render_spoken(view)
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import fcntl
import hashlib
import itertools
import json
import logging
import marshal
import os
import re
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Iterable

from agent.lib import question_requests as REQ
from agent.lib.roots import is_instance

SCHEMA_V = 1          # "v" on every log line
# Bump to make every index rebuild itself. The python version is part of
# it: the index stores documents with marshal (several times faster than
# json for a 100,000 event rebuild), whose format changes between versions.
INDEX_SCHEMA = f"4-py{sys.version_info[0]}.{sys.version_info[1]}"
LOCK_WAIT_S = 10.0
CONTEXT_MAX = 2000
HEAD_BYTES = 256

# Answer keys (wake.md Entries 0010 and 0020, widened 2026-12-24): every
# letter except y and n, 24 in all. The first 15 are the keys the registry
# always gave out and keep their order; the other nine follow. After the 24
# singles come two-letter keys, then three-letter keys, with no upper
# bound. Keys are generated by length as needed, never listed.
SINGLES = tuple("asdfjklqweruiop" + "ghtzxcvbm")
LETTER_INDEX = {c: i for i, c in enumerate(SINGLES)}
# Keys that spell a common word are never given out, so a reply typed as
# text is not read as a key. No word here has a y or an n: those letters
# are not keys.
WORD_PAIRS = frozenset(
    "as do of if is so up we or ok ow "           # the original eleven
    "am at ax be eh ex go ha he hi ho me oh ah uh um to".split())
WORD_TRIPLES = frozenset((
    "the for are but all had her was our out get has him his how its let "
    "who she too use see two act add age aid aim air ago art ask ate "
    "bad bag bar bed big bit box bud bus cap car cat cow cup cut did dig "
    "dog dot due ear eat egg era far few fit fix fog gap gas got gut "
    "hat hit hot hug ice ill jar job kit lab lap law led leg lie log lot "
    "low mad map mix mob mud odd off oil old pad pet pie pop pot raw "
    "red rid rub sad sat saw set sir sit six sub sum tap tax tea tie tip "
    "top war wet wow zip zoo").split())
WORD_QUADS = frozenset((
    "sure stop wait help here both this that what with whom "
    "vote more most much some such them also back "
    "come each else ever good have just keep last "
    "like look make move must over same save show skip take "
    "tell test time used were will zero").split())
WORD_KEYS = WORD_PAIRS | WORD_TRIPLES | WORD_QUADS
_KEY_RE = re.compile(r"[a-mo-xz]+")


def is_key(k: str) -> bool:
    """True when ``k`` is a key the registry can give out: letters from
    the 24, no letter next to itself, not a common word."""
    return (bool(_KEY_RE.fullmatch(k))
            and all(a != b for a, b in zip(k, k[1:]))
            and k not in WORD_KEYS)


def key_order(k: str) -> tuple:
    """Pool order of a key: shorter first, then by letter position."""
    return (len(k), tuple(LETTER_INDEX.get(c, 99) for c in k))


def iter_keys(length: int) -> Iterable[str]:
    """Every key of this length in pool order, made one at a time."""
    if length == 1:
        yield from SINGLES
        return
    for combo in itertools.product(SINGLES, repeat=length):
        k = "".join(combo)
        if is_key(k):
            yield k


def first_keys(count: int) -> list[str]:
    """The first ``count`` keys in pool order, across lengths."""
    out: list[str] = []
    length = 1
    while len(out) < count:
        out.extend(itertools.islice(iter_keys(length), count - len(out)))
        length += 1
    return out
REASONS = ("withdrawn", "pruned", "superseded", "moot", "dropped")


class QuestionError(Exception):
    """A request the registry refuses. ``code`` is a short slug."""

    def __init__(self, code: str, message: str = "", **extra: Any) -> None:
        super().__init__(message or code)
        self.code = code
        self.extra = extra


class QuestionLockTimeout(QuestionError):
    """The log lock was not free within LOCK_WAIT_S seconds."""


# --------------------------------------------------------------------
# Paths: always the main checkout
# --------------------------------------------------------------------
def _common_root(start: Path) -> Path | None:
    """Parent of the git common directory of the checkout holding ``start``.

    Reads ``.git`` files directly (no subprocess, so the git shim and
    hooks are never involved): a worktree's ``.git`` file names its own
    git dir, whose ``commondir`` names the main ``.git``.
    """
    p = start.resolve()
    for d in (p, *p.parents):
        g = d / ".git"
        if g.is_dir():
            return d
        if g.is_file():
            try:
                txt = g.read_text().strip()
            except OSError:
                return None
            if not txt.startswith("gitdir:"):
                return None
            gd = Path(txt[len("gitdir:"):].strip())
            if not gd.is_absolute():
                gd = d / gd
            cd = gd / "commondir"
            try:
                c = Path(cd.read_text().strip()) if cd.is_file() else None
            except OSError:
                c = None
            common = (c if c is None or c.is_absolute() else gd / c)
            return (common or gd).resolve().parent
    return None


def main_root(root: str | Path | None = None) -> Path:
    """The main checkout. An explicit ``root`` is taken as given."""
    if root is not None:
        return Path(root).resolve()
    for var in ("REFLECT_PROJECT", "REFLECT_ROOT"):
        v = os.environ.get(var, "").strip()
        if v and Path(v).is_dir():
            p = Path(v).resolve()
            if (p / ".git").is_file():      # a worktree: use its main
                return _common_root(p) or p
            return p
    try:
        r = _common_root(Path.cwd())
    except OSError:
        r = None
    # The checkout of the cwd counts only when it is an instance: after
    # the split, the code repo and product repos hold no records.
    if r is not None and is_instance(r):
        return r
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    return resolve_project_root()


def log_path(root=None) -> Path:
    return main_root(root) / "agent" / "questions.jsonl"


def lock_path(root=None) -> Path:
    return main_root(root) / "agent" / "questions.jsonl.lock"


def index_path(root=None) -> Path:
    # A new file name per index shape: processes still running older code
    # keep theirs, and neither rebuilds the other's.
    return main_root(root) / "agent" / "runtime" / "state" / "questions-3.sqlite"


# --------------------------------------------------------------------
# Small helpers: time, actor, text
# --------------------------------------------------------------------
def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def current_actor(env: dict | None = None) -> dict:
    """The ``by`` field, filled from the environment. Callers never set it."""
    e = os.environ if env is None else env
    track = e.get("REFLECT_TRACK", "").strip()
    ask = e.get("REFLECT_ASK_ID", "").strip()
    # Claude Code exports CLAUDE_CODE_SESSION_ID to every tool call of a
    # session; its value is the transcript file name and the hooks'
    # `session_id`. No other variable is read.
    sess = e.get("CLAUDE_CODE_SESSION_ID", "").strip()
    kind = ("track" if track else "ask" if ask
            else "session" if sess else "cli")
    by: dict[str, Any] = {"kind": kind}
    if track:
        by["track"] = track
    wake = e.get("REFLECT_WAKE_ID", "").strip()
    if wake:
        by["wake"] = wake
    if ask:
        by["ask_id"] = ask
    if sess:
        by["session"] = sess
    return by


def poser_env(ask_id: Any) -> dict | None:
    """``actor_env`` for a mint that names the ask it is posed for (a track
    working on an ask's directive with no followup); None without one."""
    ask = str(ask_id or "").strip()
    if not ask:
        return None
    if not re.fullmatch(r"[0-9A-Za-z-]{6,40}", ask):
        raise QuestionError("argument", f"ask_id is not an ask id: {ask!r}")
    return {**os.environ, "REFLECT_ASK_ID": ask}


def _poser_key(by: dict) -> str:
    return (by.get("track") or by.get("ask_id") or by.get("session")
            or by.get("kind") or "")


def _squash(s: str) -> str:
    return " ".join(str(s).lower().split())


def _fingerprint(q: str, labels: Iterable[str]) -> str:
    body = _squash(q) + "\n" + "\n".join(_squash(x) for x in labels)
    return hashlib.sha256(body.encode()).hexdigest()


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def _overlap(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def _redact(text: str, root) -> str:
    """Secret values never go into the tracked log."""
    if not text:
        return text
    from agent.lib import secret_redact as sr  # noqa: PLC0415
    d = None if os.environ.get(sr.ENV_DIR) else main_root(root) / "agent" / "secrets"
    return sr.redact(text, d)[0]


# --------------------------------------------------------------------
# The lock
# --------------------------------------------------------------------
@contextlib.contextmanager
def _locked(root=None):
    """Exclusive flock on the log's lock file, polled up to LOCK_WAIT_S.

    On timeout this raises; it never proceeds unlocked.
    """
    lp = lock_path(root)
    lp.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lp, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + LOCK_WAIT_S
        delay = 0.001
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise QuestionLockTimeout(
                        "lock_timeout",
                        f"questions log lock not free in {LOCK_WAIT_S:.0f}s: "
                        f"{lp}") from None
                time.sleep(delay)
                delay = min(delay * 1.6, 0.02)
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _append(fd: int, data: bytes) -> None:
    """Write ``data`` with one O_APPEND write, then fsync. (Tests patch
    this to tear a write.)"""
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        view = view[n:]
    os.fsync(fd)


# --------------------------------------------------------------------
# The fold: one handler per event type. State lives in the index.
# --------------------------------------------------------------------
_DDL = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS question(
  n INTEGER PRIMARY KEY, state TEXT, poser TEXT, fp TEXT, topic TEXT,
  q TEXT, rid TEXT, ri INTEGER, posed_ts TEXT, doc BLOB, item INTEGER);
CREATE TABLE IF NOT EXISTS keyuse(
  k TEXT PRIMARY KEY, held_n INTEGER, last_n INTEGER, last_off INTEGER);
"""


_INDEXES = (
    "CREATE INDEX IF NOT EXISTS question_state ON question(state, n)",
    "CREATE INDEX IF NOT EXISTS question_fp ON question(fp)",
    "CREATE INDEX IF NOT EXISTS question_rid ON question(rid)",
    "CREATE INDEX IF NOT EXISTS question_item ON question(item)",
)
_BULK_BYTES = 1_000_000     # a fold this big drops and rebuilds the indexes


class _Fold:
    """Folds events into question documents and key holds, in memory,
    then flushes the changed rows in one sqlite transaction."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.docs: dict[int, dict] = {}
        self.dirty: set[int] = set()
        self.keys: dict[str, dict] = {}
        self.dirty_keys: set[str] = set()
        self.bad = int(self.meta("bad_lines") or 0)
        self.last_n = int(self.meta("last_n") or 0)
        self.fresh_keys_loaded = False
        # Folding from byte 0 into an empty index: no row can exist, so
        # a miss in the cache is a miss, with no SELECT.
        self.empty = (self.meta("offset") or "0") == "0"
        self._dispatch = {"posed": self.on_posed, "answered": self.on_answered,
                          "withdrawn": self.on_withdrawn,
                          "reopened": self.on_reopened,
                          "delivered": self.on_delivered,
                          "watched": self.on_watched,
                          "waiter": self.on_waiter,
                          "waiter_left": self.on_waiter_left,
                          "deferred": self.on_deferred,
                          "linked": self.on_linked}

    def meta(self, k: str) -> str | None:
        r = self.conn.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return r[0] if r else None

    def doc(self, n: int) -> dict | None:
        if n not in self.docs:
            if self.empty:
                return None
            r = self.conn.execute(
                "SELECT doc FROM question WHERE n=?", (n,)).fetchone()
            if r is None:
                return None
            self.docs[n] = marshal.loads(r[0])
        return self.docs[n]

    def all_keys(self) -> dict[str, dict]:
        if not self.fresh_keys_loaded:
            for k, held, last_n, last_off in self.conn.execute(
                    "SELECT k, held_n, last_n, last_off FROM keyuse"):
                if k not in self.keys:
                    self.keys[k] = {"held": held, "last_n": last_n,
                                    "last_off": last_off}
            self.fresh_keys_loaded = True
        return self.keys

    def hold(self, key: str, n: int, off: int) -> bool:
        ks = self.all_keys()
        cur = ks.get(key)
        if cur and cur["held"] not in (None, n):
            return False
        ks[key] = {"held": n, "last_n": n, "last_off": off}
        self.dirty_keys.add(key)
        return True

    def release(self, doc: dict, off: int) -> None:
        ks = self.all_keys()
        for k in doc["keys"]:
            cur = ks.get(k)
            if cur and cur["held"] == doc["n"]:
                cur["held"] = None
                cur["last_off"] = off
                self.dirty_keys.add(k)
        doc["keys"] = []

    # ---- the five event handlers ----
    def on_posed(self, ev: dict, off: int) -> bool:
        n = ev["n"]
        if self.doc(n) is not None:
            return False
        opts = [{"key": o["key"], "label": o.get("label", "")}
                for o in ev.get("options") or []]
        doc = {"n": n, "state": "open", "reason": None, "ts": ev["ts"],
               "by": ev.get("by") or {}, "q": ev.get("q", ""),
               "context": ev.get("context") or "", "options": opts,
               "rec": ev.get("rec"), "topic": ev.get("topic"),
               "fp": ev.get("fp"), "refs": ev.get("refs") or [],
               "legacy": ev.get("legacy"), "pin": bool(ev.get("pin")),
               "rid": ev.get("rid"), "ri": ev.get("ri"),
               "cares": list(ev.get("cares") or []), "watchers": [],
               "supersedes": list(ev.get("supersedes") or []),
               "no_link_needed": ev.get("no_link_needed"),
               "no_context_needed": ev.get("no_context_needed"),
               "keys": [], "key_conflicts": [], "answers": [],
               "closed": None, "reopened": 0, "updated_ts": ev["ts"],
               "hist": [{"ev": "posed", "ts": ev["ts"],
                         "by": ev.get("by") or {}}],
               "kind": ev.get("kind") or "decide",
               "need_type": ev.get("need_type"), "body": ev.get("body") or "",
               "done_by_evidence": bool(ev.get("done_by_evidence")),
               "act": ev.get("act"), "due": ev.get("due"),
               "waiters": [], "deferred_until": None}
        for o in opts:
            (doc["keys"] if self.hold(o["key"], n, off)
             else doc["key_conflicts"]).append(o["key"])
        self.docs[n] = doc
        self.dirty.add(n)
        self.last_n = max(self.last_n, n)
        return True

    def on_answered(self, ev: dict, off: int) -> bool:
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] == "withdrawn":
            return False
        doc["answers"].append({
            "ts": ev["ts"], "by": ev.get("by") or {},
            "keys": ev.get("keys") or [], "text": ev.get("text"),
            "via": ev.get("via"), "note": ev.get("note"),
            "change": bool(ev.get("change")),
            "delivered": ev.get("delivered") or [],
            # the inbox reply the pass recorded this answer from
            **({"reply": ev["reply"]} if ev.get("reply") else {}),
            **{k: ev[k] for k in ("outcome", "evidence") if ev.get(k)}})
        doc["hist"].append({"ev": "answered", "ts": ev["ts"],
                            "by": ev.get("by") or {},
                            "keys": ev.get("keys") or [],
                            "text": ev.get("text")})
        doc["deferred_until"] = None
        if doc["state"] == "open":
            doc["state"] = "answered"
            self.release(doc, off)
        doc["updated_ts"] = ev["ts"]
        self.dirty.add(doc["n"])
        return True

    def on_delivered(self, ev: dict, off: int) -> bool:
        """Merge delivery steps into the newest answer's ``delivered``
        list, by step id: a later record of a step replaces the earlier."""
        doc = self.doc(ev["n"])
        steps = ev.get("steps")
        if doc is None or not doc["answers"] or not isinstance(steps, list):
            return False
        have = doc["answers"][-1]["delivered"]
        for st in steps:
            if not isinstance(st, dict) or not st.get("id"):
                return False
            for i, old in enumerate(have):
                if old.get("id") == st["id"]:
                    have[i] = st
                    break
            else:
                have.append(st)
        doc["hist"].append({"ev": "delivered", "ts": ev["ts"],
                            "by": ev.get("by") or {},
                            "steps": [(s["id"], bool(s.get("ok")))
                                      for s in steps]})
        self.dirty.add(doc["n"])
        return True

    def on_watched(self, ev: dict, off: int) -> bool:
        """A track asked to be told the answer (`reflect question watch`).
        One entry per track; a second watch by the same track changes
        nothing but is still a valid line."""
        doc = self.doc(ev["n"])
        track = ev.get("track")
        if doc is None or not isinstance(track, str) or not track:
            return False
        have = doc.setdefault("watchers", [])
        if not any(w.get("track") == track for w in have):
            have.append({"track": track, "ts": ev["ts"],
                         "by": ev.get("by") or {}})
            doc["hist"].append({"ev": "watched", "ts": ev["ts"],
                                "by": ev.get("by") or {}, "track": track})
            self.dirty.add(doc["n"])
        return True

    def on_withdrawn(self, ev: dict, off: int) -> bool:
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] != "open":
            return False
        doc["state"] = "withdrawn"
        doc["reason"] = ev.get("reason") or "withdrawn"
        doc["closed"] = {"ts": ev["ts"], "by": ev.get("by") or {},
                         "reason": doc["reason"], "why": ev.get("why"),
                         "superseded_by": ev.get("superseded_by")}
        doc["hist"].append({"ev": "withdrawn", "ts": ev["ts"],
                            "by": ev.get("by") or {},
                            "reason": doc["reason"], "why": ev.get("why")})
        doc["updated_ts"] = ev["ts"]
        doc["deferred_until"] = None
        self.release(doc, off)
        self.dirty.add(doc["n"])
        return True

    def on_waiter(self, ev: dict, off: int) -> bool:
        """A followup waits on the request. A second record for the same
        followup and instance replaces the one that has not left."""
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] != "open" or not ev.get("followup"):
            return False
        w = {k: ev.get(k) for k in ("followup", "instance", "work",
                                    "criteria", "ask_id", "ts", "by")}
        if ev.get("by_hand"):     # a block, not a create: see followup_closed
            w["by_hand"] = True
        have = doc.setdefault("waiters", [])
        same = [i for i, old in enumerate(have) if not old.get("left")
                and old["followup"] == w["followup"]
                and old.get("instance") == w["instance"]]
        if same:
            have[same[0]] = w
        else:
            have.append(w)
        return self._touched(doc, ev, "waiter", followup=w["followup"])

    def on_waiter_left(self, ev: dict, off: int) -> bool:
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] != "open":
            return False
        hits = [w for w in doc.get("waiters") or [] if not w.get("left")
                and w["followup"] == ev.get("followup")
                and ev.get("instance") in (None, w.get("instance"))]
        if not hits:
            return False
        for w in hits:
            w["left"] = {"ts": ev["ts"], "why": ev.get("why"),
                         "by": ev.get("by") or {}}
        return self._touched(doc, ev, "waiter_left",
                             followup=ev.get("followup"))

    def on_deferred(self, ev: dict, off: int) -> bool:
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] != "open":
            return False
        doc["deferred_until"] = ev.get("until")
        return self._touched(doc, ev, "deferred", until=ev.get("until"))

    def on_linked(self, ev: dict, off: int) -> bool:
        """An action item's fields on a record that was posed without them
        (`action-item migrate`, or a create that joined it)."""
        doc = self.doc(ev["n"])
        if doc is None:
            return False
        for k in ("need_type", "body"):
            if ev.get(k):
                doc[k] = ev[k]
        have = {(r.get("kind"), r.get("id")) for r in doc.get("refs") or []}
        doc["refs"] = list(doc.get("refs") or []) + [
            r for r in ev.get("refs") or [] if (r.get("kind"), r.get("id")) not in have]
        if ev.get("legacy"):
            doc["legacy"] = {**(doc.get("legacy") or {}), **ev["legacy"]}
        return self._touched(doc, ev, "linked")

    def _touched(self, doc: dict, ev: dict, name: str, **more: Any) -> bool:
        doc["hist"].append({"ev": name, "ts": ev["ts"],
                            "by": ev.get("by") or {}, **more})
        doc["updated_ts"] = ev["ts"]
        self.dirty.add(doc["n"])
        return True

    def on_reopened(self, ev: dict, off: int) -> bool:
        doc = self.doc(ev["n"])
        if doc is None or doc["state"] != "withdrawn":
            return False
        if ev.get("options"):
            doc["options"] = [{"key": o["key"], "label": o.get("label", "")}
                              for o in ev["options"]]
        doc["state"] = "open"
        doc["reason"] = None
        doc["closed"] = None
        doc["reopened"] += 1
        doc["hist"].append({"ev": "reopened", "ts": ev["ts"],
                            "by": ev.get("by") or {},
                            "keys": [o["key"] for o in doc["options"]]})
        doc["updated_ts"] = ev["ts"]
        doc["key_conflicts"] = []
        for o in doc["options"]:
            (doc["keys"] if self.hold(o["key"], doc["n"], off)
             else doc["key_conflicts"]).append(o["key"])
        self.dirty.add(doc["n"])
        return True

    def apply(self, ev: dict, off: int) -> bool:
        """Fold one event. False (and counted bad) when it cannot apply."""
        h = self._dispatch.get(ev.get("ev"))
        ok = (h is not None and isinstance(ev.get("n"), int)
              and bool(ev.get("ts")) and h(ev, off))
        if not ok:
            self.bad += 1
        return ok

    def flush(self, offset: int, head: str, head_len: int) -> None:
        c = self.conn
        dumps = marshal.dumps
        c.executemany(
            "INSERT OR REPLACE INTO question(n,state,poser,fp,topic,q,"
            "rid,ri,posed_ts,doc,item) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            ((n, d["state"], _poser_key(d["by"]), d["fp"], d["topic"],
              d["q"], d["rid"], d["ri"], d["ts"],
              dumps(d), REQ.item_of(d))
             for n, d in ((n, self.docs[n]) for n in self.dirty)))
        c.executemany(
            "INSERT OR REPLACE INTO keyuse(k,held_n,last_n,last_off) "
            "VALUES(?,?,?,?)",
            ((k, v["held"], v["last_n"], v["last_off"])
             for k, v in ((k, self.keys[k]) for k in self.dirty_keys)))
        for k, v in (("offset", offset), ("last_n", self.last_n),
                     ("bad_lines", self.bad), ("head", head),
                     ("head_len", head_len), ("schema", INDEX_SCHEMA)):
            c.execute("INSERT OR REPLACE INTO meta(k,v) VALUES(?,?)",
                      (k, str(v)))
        self.dirty.clear()
        self.dirty_keys.clear()
        self.empty = False


# --------------------------------------------------------------------
# The index: open, catch up under the lock, read, write
# --------------------------------------------------------------------
def _open_conn(root) -> sqlite3.Connection:
    p = index_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    for attempt in (0, 1):
        try:
            conn = sqlite3.connect(p, timeout=10, isolation_level=None)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.executescript(_DDL)
            for stmt in _INDEXES:
                conn.execute(stmt)
            return conn
        except sqlite3.DatabaseError as exc:
            if attempt or "locked" in str(exc):
                raise
            # A damaged index is only a cache: delete it and start over.
            for suffix in ("", "-wal", "-shm"):
                with contextlib.suppress(OSError):
                    Path(str(p) + suffix).unlink()
    raise AssertionError("unreachable")


def _head(lp: Path, upto: int) -> tuple[str, int]:
    n = min(upto, HEAD_BYTES)
    if n <= 0 or not lp.exists():
        return "", 0
    with open(lp, "rb") as fh:
        return hashlib.sha1(fh.read(n)).hexdigest(), n


def _log_size(lp: Path) -> int:
    try:
        return lp.stat().st_size
    except OSError:
        return 0


def _meta(conn: sqlite3.Connection, k: str) -> str | None:
    r = conn.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r[0] if r else None


def _index_current(conn: sqlite3.Connection, lp: Path) -> bool:
    """True when the index has folded the whole log and still matches it."""
    off = int(_meta(conn, "offset") or 0)
    if off != _log_size(lp):
        return False
    if off == 0:
        return _meta(conn, "schema") == str(INDEX_SCHEMA)
    hl = int(_meta(conn, "head_len") or 0)
    return (_meta(conn, "schema") == str(INDEX_SCHEMA)
            and _head(lp, hl)[0] == (_meta(conn, "head") or ""))


def _wipe(conn: sqlite3.Connection) -> None:
    for table in ("question", "keyuse", "meta"):
        conn.execute(f"DELETE FROM {table}")


def _catch_up(conn: sqlite3.Connection, root) -> tuple[_Fold, int]:
    """Fold the log's unread events. Call with the lock held.

    Repairs a torn tail first (a missing newline), so the fragment is
    one invalid line that is skipped and counted. Returns the fold and
    the log size, which is where the next append lands.
    """
    lp = log_path(root)
    size = _log_size(lp)
    off = int(_meta(conn, "offset") or 0)
    hl = int(_meta(conn, "head_len") or 0)
    stale = (_meta(conn, "schema") not in (None, str(INDEX_SCHEMA))
             or off > size
             or (off > 0 and _head(lp, hl)[0] != (_meta(conn, "head") or "")))
    conn.execute("BEGIN IMMEDIATE")
    bulk = (stale or off == 0) and size > _BULK_BYTES
    try:
        if stale:
            _wipe(conn)
            off = 0
        if bulk:
            for name in ("question_state", "question_fp", "question_rid",
                         "question_item"):
                conn.execute(f"DROP INDEX IF EXISTS {name}")
        f = _Fold(conn)
        if size > off:
            with open(lp, "rb") as fh:
                fh.seek(off)
                data = fh.read(size - off)
            if not data.endswith(b"\n"):
                fd = os.open(lp, os.O_WRONLY | os.O_APPEND)
                try:
                    _append(fd, b"\n")
                finally:
                    os.close(fd)
                data += b"\n"
                size += 1
            start = 0
            while True:
                nl = data.find(b"\n", start)
                if nl < 0:
                    break
                line = data[start:nl]
                if line.strip():
                    try:
                        ev = json.loads(line)
                    except ValueError:
                        ev = None
                    if isinstance(ev, dict):
                        f.apply(ev, off + start)
                    else:
                        f.bad += 1
                start = nl + 1
            off += len(data)
        head, hl = _head(lp, off)
        f.flush(off, head, hl)
        if bulk:
            for stmt in _INDEXES:
                conn.execute(stmt)
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return f, off


@contextlib.contextmanager
def _reader(root=None):
    """A read-only snapshot of an index that has folded the whole log.
    Readers take the lock only when the index is behind the log."""
    conn = _open_conn(root)
    try:
        lp = log_path(root)
        if not _index_current(conn, lp):
            with _locked(root):
                _catch_up(conn, root)
        conn.execute("BEGIN")
        try:
            yield conn
        finally:
            conn.execute("COMMIT")
    finally:
        conn.close()


class _Tx:
    """A locked, caught-up registry that collects events, then commits
    them as one append and one index transaction."""

    def __init__(self, conn, fold: _Fold, size: int, root) -> None:
        self.conn, self.f, self.root = conn, fold, root
        self.base = size
        self.buf = bytearray()
        self.actor = current_actor()

    def emit(self, ev: dict) -> dict:
        ev = {"v": SCHEMA_V, **ev}
        off = self.base + len(self.buf)
        if not self.f.apply(ev, off):
            raise QuestionError("internal",
                                f"event refused by the fold: {ev!r}")
        self.buf += (json.dumps(ev, ensure_ascii=False,
                                separators=(",", ":")) + "\n").encode()
        return ev

    def commit(self) -> None:
        if not self.buf:
            return
        lp = log_path(self.root)
        lp.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(lp, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            _append(fd, bytes(self.buf))
        finally:
            os.close(fd)
        new_off = self.base + len(self.buf)
        head, hl = _head(lp, new_off)
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self.f.flush(new_off, head, hl)
            self.conn.execute("COMMIT")
        except BaseException:
            self.conn.execute("ROLLBACK")
            raise
        self.buf.clear()
        self.base = new_off


@contextlib.contextmanager
def _writer(root=None):
    with _locked(root):
        conn = _open_conn(root)
        try:
            fold, size = _catch_up(conn, root)
            tx = _Tx(conn, fold, size, root)
            yield tx
            tx.commit()
        finally:
            conn.close()


# --------------------------------------------------------------------
# Views and rendering
# --------------------------------------------------------------------
_VIEW_FIELDS = ("n", "state", "reason", "ts", "by", "q", "context",
                "options", "rec", "topic", "refs", "legacy", "pin",
                "answers", "closed", "reopened", "updated_ts",
                "cares", "watchers", "supersedes", "no_link_needed",
                "no_context_needed")


def _view(doc: dict) -> dict:
    from agent.cli.ops.action_request_lines import strip_promise  # noqa: PLC0415
    v = {k: doc.get(k) for k in _VIEW_FIELDS}
    v["context"] = strip_promise(v.get("context") or "")
    v["keys"] = list(doc["keys"])
    v["cares"] = list(v.get("cares") or [])
    v["watchers"] = list(v.get("watchers") or [])
    v["supersedes"] = list(v.get("supersedes") or [])
    v.update(kind=REQ.kind_of(doc), need_type=doc.get("need_type"),
             body=strip_promise(doc.get("body") or ""), act=doc.get("act"),
             done_by_evidence=bool(doc.get("done_by_evidence")),
             due=doc.get("due"), waiters=list(doc.get("waiters") or []),
             deferred_until=doc.get("deferred_until"))
    return v


def _dview(doc: dict, root) -> dict:
    """The view with ``delivery``: whether the newest answer has reached
    the work it decides (agent/lib/question_delivery.py)."""
    from agent.lib import question_delivery as QD  # noqa: PLC0415
    v = _view(doc)
    v["delivery"] = QD.state(doc, since=QD.epoch(root))
    return v


def _label(doc: dict, key: str) -> str:
    for o in doc["options"]:
        if o["key"] == key:
            return o["label"]
    return ""


def render_block(view: dict, waiting: str = "") -> str:
    """The Entry 0024 shape: question, context, recommendation, options.
    ``waiting`` says what waits on a request, as part of its context."""
    out = [f"**{view['n']}. {view['q']}**", ""]
    if view.get("context"):
        out += [f"Context. {view['context']}", ""]
    if waiting:
        out += [waiting, ""]
    if view.get("rec"):
        out += [f"Recommended: `{view['rec']}`.", ""]
    out += [f"- `{o['key']}` {o['label']}" for o in view["options"]]
    return "\n".join(out).rstrip() + "\n"


def render_spoken(view: dict) -> str:
    """A plain sentence form (B5 adds the phonetic alphabet on top)."""
    n, q = view["n"], view["q"]
    if view["state"] == "answered" and view["answers"]:
        a = view["answers"][-1]
        picked = ", ".join(
            f"{k} ({next((o['label'] for o in view['options'] if o['key'] == k), '')})"
            for k in a["keys"])
        extra = f" {a['text']}" if a.get("text") else ""
        return f"Question {n}: {q} Answered {picked}{extra}, on {a['ts']}."
    if view["state"] == "withdrawn":
        return f"Question {n}: {q} It was closed as {view['reason']}."
    opts = " ".join(f"{o['key']}: {o['label']}." for o in view["options"])
    rec = f" Recommended: {view['rec']}." if view.get("rec") else ""
    return f"Question {n}: {q} {opts}{rec}".strip()


# --------------------------------------------------------------------
# Allocation, de-duplication, mint
# --------------------------------------------------------------------
def _free_keys(f: _Fold, count: int) -> list[str]:
    """Free keys: shorter keys before longer; within a length, never-used
    keys first (pool order), then used keys least recently used first.
    Keys are made one length at a time as needed, so there is no limit."""
    ks = f.all_keys()
    by_len: dict[int, list[str]] = {}
    for k, v in ks.items():
        if v["held"] is None:
            by_len.setdefault(len(k), []).append(k)
    out: list[str] = []
    length = 1
    while len(out) < count:
        need = count - len(out)
        never = list(itertools.islice(
            (k for k in iter_keys(length) if k not in ks), need))
        used = sorted(by_len.get(length, ()),
                      key=lambda k: (ks[k]["last_off"], key_order(k)))
        out.extend((never + used)[:need])
        length += 1
    return out


def _open_docs(f: _Fold) -> dict[int, dict]:
    docs = {n: marshal.loads(d) for n, d in f.conn.execute(
        "SELECT n, doc FROM question WHERE state='open'")}
    for n, d in f.docs.items():          # unflushed changes win
        if d["state"] == "open":
            docs[n] = d
        else:
            docs.pop(n, None)
    return docs


_TRACK_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def _clean_tracks(raw: Any, root) -> list[str]:
    """``cares``: the tracks an answer matters to. A string is one track
    or a comma-separated list. A name that is not a track is refused, so
    a typo is found at mint and not when the answer has nowhere to go."""
    if raw is None or raw == "" or raw == []:
        return []
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, (list, tuple)):
        raise QuestionError("bad_cares", "cares is a list of track names")
    out: list[str] = []
    td = _tracks_dir(root)
    for t in raw:
        t = str(t or "").strip()
        if not t:
            continue
        if not _TRACK_RE.fullmatch(t) or t == "originator":
            raise QuestionError("bad_cares", f"not a track name: {t!r}")
        if not (td / t).is_dir():
            raise QuestionError("unknown_track", f"no track named {t!r}",
                                track=t)
        if t not in out:
            out.append(t)
    return out


def _clean_supersedes(raw: Any) -> list[int]:
    """``supersedes``: the numbers the new question replaces."""
    if raw is None or raw == "" or raw == []:
        return []
    out: list[int] = []
    for v in raw if isinstance(raw, (list, tuple)) else [raw]:
        if isinstance(v, str) and v.strip().isdigit():
            v = int(v)
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            raise QuestionError("bad_supersedes",
                                f"supersedes takes question numbers, not {v!r}")
        if v not in out:
            out.append(v)
    return out


def _clean_item(raw: Any, root, importing: bool) -> dict:
    if isinstance(raw, str):
        raw = {"q": raw}
    if not isinstance(raw, dict):
        raise QuestionError("bad_item", "each question is an object or text")
    q = _redact(str(raw.get("q") or raw.get("question") or "").strip(), root)
    if not q:
        raise QuestionError("q_required", "a question needs its text (q)")
    ctx = _redact(str(raw.get("context") or "").strip(), root)[:CONTEXT_MAX]
    options: list[dict] = []
    for o in raw.get("options") or []:
        key = None
        if isinstance(o, dict):
            label, key = o.get("label"), o.get("key")
        else:
            label = o
        label = _redact(str(label or "").strip(), root)
        if not label:
            raise QuestionError("bad_option", "an option needs a label")
        if key is not None:
            if not importing:
                raise QuestionError("keys_allocated",
                                    "option keys are allocated by mint")
            if not re.fullmatch(r"[a-z]+", str(key)):
                raise QuestionError("bad_key", f"not a key: {key!r}")
        options.append({"label": label, "key": key})
    refs = raw.get("refs") or []
    if isinstance(refs, list):
        # "plan:design.x~hash" is short for {kind, id}.
        refs = [dict(zip(("kind", "id"), r.split(":", 1)))
                if isinstance(r, str) and ":" in r else r for r in refs]
    if not isinstance(refs, list) or not all(isinstance(r, dict) for r in refs):
        raise QuestionError("bad_refs", "refs is a list of objects")
    topic = str(raw.get("topic") or "").strip() or None
    req = REQ.clean_fields(raw, options, root)   # may add the fixed verbs
    if req["act"]:
        topic = f"act:{req['act']}"
    ctx = ctx or req["body"][:CONTEXT_MAX]
    it = {**req, "q": q, "context": ctx, "options": options,
          "rec": raw.get("rec"),
          "topic": topic, "refs": refs, "pin": bool(raw.get("pin")),
          "cares": _clean_tracks(raw.get("cares"), root),
          "supersedes": _clean_supersedes(raw.get("supersedes")),
          "no_link_needed": _redact(
              str(raw.get("no_link_needed") or "").strip(), root),
          "no_context_needed": _redact(
              str(raw.get("no_context_needed") or "").strip(), root)}
    if importing:
        it.update(n=raw.get("n"), legacy=raw.get("legacy"), by=raw.get("by"),
                  avoid=set(raw.get("avoid") or ()))
    elif any(raw.get(k) for k in ("n", "by", "legacy")):
        raise QuestionError("import_only", "n, by and legacy are for import")
    return it


def _resolve_rec(rec: Any, options: list[dict]) -> str | None:
    if rec is None or rec == "":
        return None
    if isinstance(rec, bool):
        raise QuestionError("bad_rec", "rec is an index, a label or a key")
    if isinstance(rec, int):
        if not 0 <= rec < len(options):
            raise QuestionError("bad_rec", f"rec index {rec} out of range")
        return options[rec]["key"]
    r = str(rec).strip()
    for o in options:
        if o["key"] == r or _squash(o["label"]) == _squash(r):
            return o["key"]
    if r.isdigit() and int(r) < len(options):
        return options[int(r)]["key"]
    raise QuestionError("bad_rec", f"rec {rec!r} matches no option")


def _closed_by(doc: dict | None, n: int) -> bool:
    """True when ``doc`` was withdrawn as replaced by question ``n``."""
    return bool(doc) and doc["state"] == "withdrawn" \
        and (doc.get("closed") or {}).get("superseded_by") == n


def _supersede(tx: _Tx, targets: list[int], new: int) -> list[int]:
    """Withdraw each still-open target as replaced by question ``new``,
    in the transaction that holds ``new``. Returns the targets that
    ``new`` has closed, now or before."""
    for t in targets:
        if tx.f.doc(t)["state"] == "open":
            tx.emit({"ev": "withdrawn", "n": t, "ts": _now(), "by": tx.actor,
                     "reason": "superseded", "why": None,
                     "superseded_by": new})
    return [t for t in targets if _closed_by(tx.f.doc(t), new)]


def _result(doc: dict, *, existing: bool, similar: list[int],
            replayed: bool = False) -> dict:
    r = {"n": doc["n"], "keys": [o["key"] for o in doc["options"]],
         "options": [dict(o) for o in doc["options"]],
         "existing": existing, "similar": similar}
    if replayed:
        r["replayed"] = True
    return r


def mint(questions: Any, *, request_id: str | None = None, root=None,
         importing: bool = False,
         actor_env: dict | None = None,
         generated: bool = False) -> list[dict]:
    """Allocate and record questions; one lock hold for the whole batch.

    Each question is ``{q, context, options: [labels], rec, topic, refs,
    pin, cares, supersedes}``. ``supersedes`` lists the open questions this
    one replaces: each is withdrawn as ``superseded`` in the same append
    that records the new one, and the result lists them in
    ``superseded``. A number that is not open refuses the whole batch.
    ``cares`` names the tracks the answer matters to: on an
    answer, a reflect fork writes each of them a directive from the answer
    as given (agent/lib/question_delivery.py). ``rec`` is an option index (0-based), a label or null. Returns
    one ``{n, keys, options, existing, similar}`` per question, in order.
    A question with the topic or fingerprint of an open one returns that
    one with ``existing: true`` and writes nothing. The same
    ``request_id`` twice returns the first result.
    ``importing=True`` (B4 only) lets items carry n, option keys, legacy
    and by, and skips de-duplication.
    ``actor_env`` names the poser when code mints for another process (a
    voice ask's fork); ``by`` is read from it instead of os.environ.

    A question whose context cannot stand alone (empty, only links, only
    the question again, or a few words) is refused (``no_context``);
    ``no_context_needed``, a reason kept on the question, lets it through
    (question_lint.bare_context). A question that names a mock, page,
    preview, document, file, scry id, URL or the like with no link in its
    context is refused (``no_link``); ``no_link_needed``, a reason kept on
    the question, lets it through (question_lint.missing_link).

    A question about a plan with written dependencies that offers an order
    of sending is refused (``plan_sequencing``). ``generated`` skips that
    check for the accept question code writes (agent/lib/plan_question.py),
    whose context quotes unit titles.
    """
    items = _clean_batch(questions, root, importing, generated)
    with _writer(root) as tx:
        if actor_env is not None:
            tx.actor = current_actor(actor_env)
        results = _mint_in(tx, items, request_id, importing, generated, root)
    if not (importing or generated):
        _add_anchor_hints(results, items, root)
    return results


def _add_anchor_hints(results: list[dict], items: list[dict], root) -> None:
    """``warnings`` on each result whose context links a whole document and
    names a section of it (agent/lib/heading_link.py). Read outside the lock;
    a warning only, so a failure here never loses a minted number."""
    for r, it in zip(results, items):
        try:
            from agent.lib import heading_link  # noqa: PLC0415
            from agent.lib.root import resolve_project_root  # noqa: PLC0415
            hints = heading_link.anchor_hints(
                it["context"], Path(root) if root else resolve_project_root())
        except Exception:  # noqa: BLE001
            logging.getLogger(__name__).warning("section link hint failed",
                                                exc_info=True)
            continue
        if hints:
            r["warnings"] = [*r.get("warnings", []), *hints]


def _clean_batch(questions: Any, root, importing: bool,
                 generated: bool) -> list[dict]:
    """The items of one mint call, checked before the lock is taken."""
    if isinstance(questions, (dict, str)):
        questions = [questions]
    if not questions:
        raise QuestionError("empty", "mint needs at least one question")
    items = [_clean_item(q, root, importing) for q in questions]
    if not (importing or generated):
        from agent.lib import question_lint  # noqa: PLC0415
        for it in items:
            said = question_lint.sequencing(
                it["q"], it["context"], [o["label"] for o in it["options"]],
                it["refs"], root=root)
            if said and said["declared"]:
                raise QuestionError("plan_sequencing",
                                    question_lint.SEQUENCING_MESSAGE + " "
                                    + said["why"], plan=said["plan"])
    return items


def _mint_in(tx: "_Tx", items: list[dict], request_id: str | None,
             importing: bool, generated: bool, root) -> list[dict]:
    """Mint ``items`` (from ``_clean_batch``) in an open transaction."""
    f = tx.f
    prior = ({ri: n for n, ri in f.conn.execute(
        "SELECT n, ri FROM question WHERE rid=?", (request_id,))}
        if request_id else {})
    results: list[dict] = []
    for i, it in enumerate(items):
        if i in prior and f.doc(prior[i]):
            doc = f.doc(prior[i])
            r = _result(doc, existing=False, similar=[], replayed=True)
            olds = [t for t in doc.get("supersedes") or [] if f.doc(t)]
            if olds:      # finishes a write torn after the posed line
                r["superseded"] = _supersede(tx, olds, doc["n"])
            results.append(r)
            continue
        labels = [o["label"] for o in it["options"]]
        fp = _fingerprint(it["q"], labels)
        similar: list[int] = []
        olds = [] if importing else it["supersedes"]
        if not importing:
            opened = _open_docs(f)
            for t in olds:          # never "the same question"
                opened.pop(t, None)
            # A decision and a request never join each other, and two
            # requests join only by topic (their act), never by words.
            opened = {n: d for n, d in opened.items()
                      if REQ.kind_of(d) == it["kind"]}
            words = it["kind"] == "decide"
            hit = next((d for n, d in sorted(opened.items())
                        if (words and d.get("fp") == fp) or (
                            it["topic"] and d.get("topic") == it["topic"])),
                       None)
            toks = _tokens(it["q"])
            scored = sorted(
                ((_overlap(toks, _tokens(d["q"])), n)
                 for n, d in opened.items()
                 if hit is None or n != hit["n"]), reverse=True)
            similar = [n for sc, n in scored if sc >= 0.6][:3]
            for t in olds:
                old = f.doc(t)
                if old is None:
                    raise QuestionError("unknown_question",
                                        f"no question {t}", n=t)
                if old["state"] != "open" and not (
                        hit and _closed_by(old, hit["n"])):
                    raise QuestionError(
                        "not_open", f"question {t} is {old['state']}; "
                        "nothing was minted. Mint again without it.", n=t)
            if hit is not None:
                r = _result(hit, existing=True, similar=similar)
                if olds:
                    r["superseded"] = _supersede(tx, olds, hit["n"])
                results.append(r)
                continue
        n = it.get("n") if importing and it.get("n") else f.last_n + 1
        if not isinstance(n, int) or n < 1 or f.doc(n) is not None:
            raise QuestionError("number_taken", f"number {n} is in use")
        given = [o["key"] for o in it["options"]]
        if importing and any(given):
            if not all(given):
                raise QuestionError("bad_key", "give every key or none")
            ks = f.all_keys()
            for k in given:
                if (ks.get(k) or {}).get("held") not in (None, n):
                    raise QuestionError("key_held", f"{k} is held")
            keys = given
        else:
            # `avoid`: letters this record's options were typed with
            avoid = it.get("avoid") or set()
            keys = [k for k in _free_keys(f, len(labels) + len(avoid))
                    if k not in avoid][:len(labels)] if labels else []
        options = [{"key": k, "label": lab}
                   for k, lab in zip(keys, labels)]
        checked = not (importing or generated) and it["kind"] == "decide"
        if checked and not it["no_link_needed"]:
            from agent.lib import question_lint  # noqa: PLC0415
            word = question_lint.missing_link(it["q"], it["context"],
                                              labels)
            if word:        # nothing of the batch is written
                raise QuestionError(
                    "no_link", question_lint.missing_link_message(
                        word, it["q"], root=root), word=word)
        if checked and not it["no_context_needed"]:
            from agent.lib import question_lint  # noqa: PLC0415
            why = question_lint.bare_context(it["q"], it["context"])
            if why:         # nothing of the batch is written
                raise QuestionError(
                    "no_context", question_lint.bare_context_message(
                        why, it["q"]), why=why)
        by = (it.get("by") if importing and it.get("by") else tx.actor)
        ev = {"ev": "posed", "n": n, "ts": _now(), "by": by,
              "q": it["q"], "context": it["context"],
              "options": options,
              "rec": _resolve_rec(it["rec"], options),
              "topic": it["topic"], "fp": fp, "refs": it["refs"],
              "legacy": it.get("legacy")}
        if it["pin"]:
            ev["pin"] = True
        if it["cares"]:
            ev["cares"] = it["cares"]
        if olds:
            ev["supersedes"] = olds
        if it["no_link_needed"]:
            ev["no_link_needed"] = it["no_link_needed"]
        if it["no_context_needed"]:
            ev["no_context_needed"] = it["no_context_needed"]
        if it["kind"] != "decide":
            ev["kind"] = it["kind"]
        for field in ("need_type", "body", "done_by_evidence", "act", "due"):
            if it[field]:
                ev[field] = it[field]
        if request_id:
            ev["rid"], ev["ri"] = request_id, i
        tx.emit(ev)
        r = _result(f.doc(n), existing=False, similar=similar)
        if olds:
            r["superseded"] = _supersede(tx, olds, n)
        results.append(r)
    return results


# --------------------------------------------------------------------
# Reading: show, list
# --------------------------------------------------------------------
def _row_doc(conn, n: int) -> dict | None:
    r = conn.execute("SELECT doc FROM question WHERE n=?", (n,)).fetchone()
    return marshal.loads(r[0]) if r else None


def _number(conn, n: Any) -> int | None:
    """``n`` as a question number; ``item:<k>`` resolves to the record of
    that action item (an open one first), None when there is none."""
    item = REQ.item_number(n)
    if item is None:
        return int(n)
    r = conn.execute(
        "SELECT n FROM question WHERE item=? "
        "ORDER BY state='open' DESC, n DESC LIMIT 1", (item,)).fetchone()
    return r[0] if r else None


def waits_said(view: dict, root=None) -> str:
    """"Waiting on this: ..." for a request, from the followups waiting on it
    now; "" for a plain question."""
    from agent.cli.ops import action_request_lines  # noqa: PLC0415
    return action_request_lines.spoken(main_root(root) / "agent" / "runtime" / "tracks", view)


def _with_text(out: dict, view: dict | None, fmt: str, root=None) -> dict:
    if view is not None and fmt == "block":
        out["text"] = render_block(view, waits_said(view, root))
    elif view is not None and fmt == "spoken":
        out["text"] = " ".join(filter(None, [render_spoken(view), waits_said(view, root)]))
    return out


def show(n: int | None = None, key: str | None = None, *,
         open: bool = False, find: str | None = None, fmt: str = "json",
         limit: int | None = None, root=None) -> dict:
    """Look a question up by number, by option key, in the open list, or
    by text. Never scans the log: it reads the index."""
    if fmt not in ("json", "block", "spoken"):
        raise QuestionError("bad_format", "fmt is json, block or spoken")
    with _reader(root) as c:
        if n is not None:
            num = _number(c, n)
            doc = _row_doc(c, num) if num else None
            if doc is None:
                return {"found": False, "n": num or n}
            view = _dview(doc, root)
            return _with_text({"found": True, "question": view,
                               "history": doc["hist"]}, view, fmt, root)
        if key is not None:
            k = str(key).strip().lower()
            r = c.execute("SELECT held_n, last_n FROM keyuse WHERE k=?",
                          (k,)).fetchone()
            out: dict = {"key": k, "open": None, "last_holder": None}
            if r:
                held, last = r
                doc = _row_doc(c, held if held is not None else last)
                if doc is not None:
                    v = _dview(doc, root)
                    out["open" if held is not None else "last_holder"] = v
                    _with_text(out, v, fmt, root)
            return out
        if find is not None:
            like = "%" + find.replace("\\", "\\\\").replace("%", "\\%") \
                .replace("_", "\\_") + "%"
            rows = c.execute(
                "SELECT doc FROM question WHERE q LIKE ? ESCAPE '\\' "
                "ORDER BY n DESC LIMIT ?", (like, limit or 20)).fetchall()
            return {"matches": [_view(marshal.loads(r[0])) for r in rows]}
    return list_questions("open", limit=limit, root=root) if open else {}


def list_questions(state: str = "open", *, limit: int | None = None,
                   poser: str | None = None, kind: str | None = None,
                   need_type: str | None = None, waiting: bool | None = None,
                   deferred: bool | None = None, root=None) -> dict:
    """Questions newest first. ``state``: open, answered, withdrawn, all.
    ``kind`` and ``need_type`` keep those records; ``waiting`` keeps the
    ones with (or without) a waiter that has not left; ``deferred`` the
    ones hidden until later (or not)."""
    if state not in ("open", "answered", "withdrawn", "all"):
        raise QuestionError("bad_state", "state is open, answered, "
                            "withdrawn or all")
    where, args = [], []
    if state != "all":
        where.append("state=?")
        args.append(state)
    if poser:
        where.append("poser=?")
        args.append(poser)
    w = (" WHERE " + " AND ".join(where)) if where else ""
    tests = []
    if kind:
        tests.append(lambda d: REQ.kind_of(d) == kind)
    if need_type:
        tests.append(lambda d: d.get("need_type") == need_type)
    if waiting is not None:
        tests.append(lambda d: bool(REQ.active_waiters(d)) == waiting)
    if deferred is not None:
        tests.append(lambda d: REQ.is_deferred(d) == deferred)
    with _reader(root) as c:
        sql = "SELECT doc FROM question" + w + " ORDER BY n DESC"
        if tests:       # these fields live in the document
            docs = [marshal.loads(r[0]) for r in c.execute(sql, args)]
            docs = [d for d in docs if all(t(d) for t in tests)]
            total = len(docs)
            docs = docs[:int(limit)] if limit else docs
        else:
            total = c.execute("SELECT COUNT(*) FROM question" + w,
                              args).fetchone()[0]
            if limit:
                sql += " LIMIT ?"
                args = args + [int(limit)]
            docs = [marshal.loads(r[0]) for r in c.execute(sql, args)]
    return {"count": total, "state": state,
            "questions": [_dview(d, root) for d in docs]}


# --------------------------------------------------------------------
# Answer, withdraw, reopen
# --------------------------------------------------------------------
def _is_known_key(t: str, ks: dict) -> bool:
    """A token the registry can read as a key: one it could give out, or
    one it already gave out (a key given out under an older word list
    keeps its meaning)."""
    return is_key(t) or t in ks


def _split_tokens(s: str, f: _Fold) -> tuple[str, list[str]]:
    """Entry 0010 answer tokens: ``(form, tokens)``.

    With ``;`` the parts are the answers ("l;v;" is l and v, "lv;" the
    one key lv). Without it, a run of letters is read greedily, left to
    right, longest open key first: "lv" is the key lv while an open
    question holds it, and l then v only when none does (originator,
    2026-12-28). Words separated by spaces or commas are separate
    answers, each an open key as it stands, so a typed sentence is not
    taken apart into letters. When the letters cannot all be read as
    open keys the form is ``unread`` and the one token is the part that
    is not an open key: nothing is to be recorded. A full stop, comma or
    exclamation mark after typed letters ("lv.") is not part of them."""
    s = s.strip().lower().rstrip(".,! ")
    if not s:
        return "empty", []
    open_keys = {k for k, v in f.all_keys().items() if v["held"] is not None}

    def words_of(text: str) -> list[str]:
        return [w for w in (p.rstrip(".!") for p in re.split(r"[\s,]+", text))
                if w]

    if ";" in s:
        out: list[str] = []
        for part in (p.strip().rstrip(".,! ") for p in s.split(";")):
            words = words_of(part)
            if len(words) > 1 and all(w in open_keys for w in words):
                out.extend(words)
            elif part:
                out.append(part)
        return "delimited", out
    words = words_of(s)
    if not words or not all(w.isalpha() for w in words):
        return "single", [s]        # "?", or text that is not letters
    if len(words) > 1:
        bad = next((w for w in words if w not in open_keys), None)
        return ("unread", [bad]) if bad else ("compact", words)
    run = words[0]
    if len(run) == 1 or run in open_keys:
        return "single", [run]
    longest = max(map(len, open_keys), default=0)
    out, i = [], 0
    while i < len(run):
        k = next((run[i:j] for j in range(min(len(run), i + longest), i, -1)
                  if run[i:j] in open_keys), None)
        if k is None:
            # a key the log knows is named whole ("last held by ...")
            return "unread", [run if run in f.all_keys() else run[i:]]
        out.append(k)
        i += len(k)
    return "compact", out


def _unread(f: _Fold, part: str, typed: str) -> dict:
    """The ``unresolved`` entry for typed letters that could not all be
    read as open keys: it names the part that is not one."""
    ks = f.all_keys()
    last = (ks.get(part) or {}).get("last_n")
    ld = f.doc(last) if last else None
    letters = _is_known_key(part, ks) or all(c in SINGLES for c in part)
    where = f" in '{typed}'" if typed != part else ""
    was = f" (last held by question {ld['n']}, {ld['state']})" if ld else ""
    return {
        "token": part,
        "reason": "no_open_holder" if letters else "free_text",
        "message": f"'{part}'{where} is not an open key{was}; nothing was "
                   "recorded. Free text needs a question number (n)",
        "last_holder": ({"n": ld["n"], "state": ld["state"],
                         "reason": ld["reason"], "q": ld["q"]}
                        if ld else None)}


def _answer_event(tx: _Tx, doc: dict, keys: list[str], text: str | None,
                  via: str | None, note: str | None, change: bool,
                  reply: dict | None = None, outcome: str | None = None,
                  evidence: str | None = None) -> dict:
    ev = {"ev": "answered", "n": doc["n"], "ts": _now(), "by": tx.actor,
          "keys": keys, "text": _redact(text, tx.root) if text else None,
          "via": via, "note": _redact(note, tx.root) if note else None,
          "delivered": []}
    if reply:
        ev["reply"] = {"id": str(reply["id"]), "track": str(reply["track"])}
    if change:
        ev["change"] = True
    if outcome:
        ev["outcome"] = outcome
    if evidence:
        ev["evidence"] = _redact(evidence, tx.root)
    return tx.emit(ev)


def _reopen_in(tx: _Tx, doc: dict) -> dict:
    """Write ``reopened``: old keys back if free, else fresh ones."""
    ks = tx.f.all_keys()
    old = [o["key"] for o in doc["options"]]
    free_old = {k for k in old if (ks.get(k) or {}).get("held") is None}
    need = len(old) - len(free_old)
    fresh = iter(_free_keys(tx.f, need) if need else [])
    options = [{"key": o["key"] if o["key"] in free_old else next(fresh),
                "label": o["label"]} for o in doc["options"]]
    ev = {"ev": "reopened", "n": doc["n"], "ts": _now(), "by": tx.actor}
    if need:
        ev["options"] = options
    return tx.emit(ev)


_ITEM_TOKENS = re.compile(r"\s*(item:\d+)[\s,;]+([a-z]+)[.!]?\s*", re.I)


def answer(tokens: str | None = None, *, n: int | str | None = None,
           keys: list[str] | str | None = None, text: str | None = None,
           via: str | None = None, note: str | None = None,
           change: bool = False, reopen: bool = False,
           followups: str = "release", deliver: bool = True,
           dry_run: bool = False, reply: dict | None = None,
           outcome: str | None = None, evidence: str | None = None,
           root=None) -> dict:
    """Record the originator's answer, then deliver it.

    The ``answered`` event is committed first, under the lock. Delivery
    follows and cannot undo it: each question's blocked followups are
    released (``followups="release"``) or closed (``"close"``), or left
    alone (``"none"``), through ``followup.answered_question``; a track
    that posed the question gets a ``decision`` message; one ``delivered``
    event records every step. A step that fails is recorded with its
    error and ``redeliver`` (``reflect question answer --redeliver N``)
    repeats it. ``deliver=False`` records only. ``dry_run`` checks every
    token and writes nothing (the voice read-back uses it).

    Either ``tokens`` (an Entry 0010 string such as ``ak;d;qw``) or ``n``
    with ``keys`` and/or ``text``. A token that no open question holds,
    free text without a number, and ``?`` are returned in ``unresolved``
    and nothing is recorded for them. A question that cannot take the
    answer (already answered without ``change``, closed without
    ``reopen``, a key that is not its option) goes to ``rejected``.

    ``reply`` (``{"id", "track"}``) names the originator's inbox reply the
    reply pass read the answer from. The ``decision`` message to that
    track is then sent as an addendum to the reply, so it reaches the
    instance that holds the reply.

    ``n`` may be ``item:<k>``, and ``tokens`` ``item:<k> <letter>``. On a
    request to do something, a key that names Done records outcome
    ``done``; Verified and Didn't work record ``verified`` and ``failed``
    on a test; Drop withdraws the request as ``dropped`` (``text`` is
    kept as the reason) and releases its followups; Defer hides it for 24
    hours, or until the time in ``text``. ``outcome`` closes without a
    letter (question_requests.done); ``evidence`` says what was seen.
    """
    if tokens is not None and n is None:
        m = _ITEM_TOKENS.fullmatch(tokens)
        if m:
            tokens, n, keys = None, m.group(1).lower(), [m.group(2).lower()]
    if (tokens is None) == (n is None):
        raise QuestionError("bad_call", "give tokens, or n with keys/text")
    if followups not in FOLLOWUP_MODES:
        raise QuestionError("bad_call", "followups is release, close or none")
    if isinstance(keys, str):
        keys = [keys]
    done: list[dict] = []
    unresolved: list[dict] = []
    rejected: list[dict] = []
    form = "number"
    from agent.lib import go_ahead  # noqa: PLC0415
    from agent.lib import question_delivery as QD  # noqa: PLC0415
    if not dry_run:
        # Answers from here on are tracked until a directive or a note is
        # recorded against them; the first call fixes the starting time.
        QD.ensure_epoch(root)
    with _writer(root) as tx:
        f = tx.f
        plan: list[tuple[str, int, list[str], str | None]] = []
        if tokens is not None:
            form, toks = _split_tokens(tokens, f)
            ks = f.all_keys()
            seen: dict[int, str] = {}
            if form == "unread":
                unresolved.append(_unread(f, toks[0], tokens.strip()))
                toks = []
            for t in toks:
                if t == "?":
                    unresolved.append({"token": t, "reason": "explain"})
                elif not _is_known_key(t, ks):
                    unresolved.append({"token": t, "reason": "free_text",
                                       "message": "free text needs a "
                                       "question number (n)"})
                elif (ks.get(t) or {}).get("held") is None:
                    last = (ks.get(t) or {}).get("last_n")
                    ld = f.doc(last) if last else None
                    unresolved.append({
                        "token": t, "reason": "no_open_holder",
                        "last_holder": ({"n": ld["n"], "state": ld["state"],
                                         "reason": ld["reason"],
                                         "q": ld["q"]} if ld else None)})
                else:
                    qn = ks[t]["held"]
                    if qn in seen:
                        rejected.append({"token": t, "n": qn,
                                         "reason": "same_question_twice",
                                         "message": f"{seen[qn]} already "
                                         f"answers question {qn}"})
                    else:
                        seen[qn] = t
                        plan.append((t, qn, [t], None))
        else:
            if not keys and not text and not outcome:
                raise QuestionError("bad_call", "give keys or text")
            num = _number(tx.conn, n)
            if num is None:
                raise QuestionError("unknown_question", f"no question {n}")
            wanted = [str(k).strip().lower() for k in keys or []]
            if REQ.item_number(n) is not None:
                wanted = _old_letters(f.doc(num), wanted)
            plan.append((",".join(wanted) or outcome or "text", num,
                         wanted, text))
        for tok, qn, ks_, txt in plan:
            doc = f.doc(qn)
            if doc is None:
                rejected.append({"token": tok, "n": qn,
                                 "reason": "unknown_question"})
                continue
            bad = [k for k in ks_
                   if k not in [o["key"] for o in doc["options"]]]
            if bad:
                rejected.append({"token": tok, "n": qn,
                                 "reason": "not_an_option", "keys": bad})
                continue
            if reply is None and via != "dashboard":
                why = go_ahead.answer_refusal(tx.actor, doc, ks_, txt,
                                              main_root(tx.root))
                if why:
                    rejected.append({"token": tok, "n": qn,
                                     "reason": "not_a_go_ahead",
                                     "message": why})
                    continue
            reopened = False
            if doc["state"] == "withdrawn":
                if not reopen:
                    rejected.append({
                        "token": tok, "n": qn, "reason": "closed",
                        "closed_as": doc["reason"],
                        "message": f"question {qn} was {doc['reason']}; "
                                   "pass reopen to answer it"})
                    continue
                if not dry_run:
                    _reopen_in(tx, doc)
                reopened = True
            elif doc["state"] == "answered" and not change:
                first = (doc["answers"] or [{}])[-1].get("reply") or {}
                why = "pass change to record a second answer"
                if first:
                    why = (f"the inbox reply pass recorded question {qn} "
                           f"from reply {first.get('id')} to "
                           f"{first.get('track')}; do not pass change unless "
                           "the originator says something different")
                rejected.append({"token": tok, "n": qn,
                                 "reason": "already_answered",
                                 "message": why})
                continue
            try:
                verb = REQ.verb_of(doc, ks_)
            except QuestionError as exc:
                rejected.append({"token": tok, "n": qn, "reason": exc.code,
                                 "message": str(exc)})
                continue
            if outcome is not None:
                why = REQ.outcome_refusal(doc, outcome, via, evidence)
                if why is None and verb not in (None, outcome):
                    why = f"the key says {verb} and the outcome says {outcome}"
                if why is not None:
                    rejected.append({"token": tok, "n": qn,
                                     "reason": "bad_outcome", "message": why})
                    continue
            if verb in ("drop", "defer"):
                if doc["state"] != "open":
                    rejected.append({"token": tok, "n": qn,
                                     "reason": "not_open", "message":
                                     f"question {qn} is {doc['state']}"})
                    continue
                entry = {"n": qn, "keys": ks_,
                         "labels": [_label(doc, k) for k in ks_],
                         "text": txt, "q": doc["q"], "change": False,
                         "reopened": reopened, "delivered": []}
                if verb == "drop":
                    entry["dropped"] = True
                    if not dry_run:
                        tx.emit({"ev": "withdrawn", "n": qn, "ts": _now(),
                                 "by": tx.actor, "reason": "dropped",
                                 "why": _redact(txt, root) if txt else None,
                                 "superseded_by": None})
                else:
                    entry["deferred_until"] = REQ.until_from_words(txt)
                    if not dry_run:
                        tx.emit({"ev": "deferred", "n": qn, "ts": _now(),
                                 "by": tx.actor,
                                 "until": entry["deferred_until"]})
                done.append(entry)
                continue
            said = outcome or verb
            if not dry_run:
                _answer_event(tx, doc, ks_, txt, via, note,
                              change=doc["state"] == "answered", reply=reply,
                              outcome=said, evidence=evidence)
            done.append({"n": qn, "keys": ks_, **({"outcome": said} if said else {}),
                         "labels": [_label(doc, k) for k in ks_],
                         "text": txt, "q": doc["q"],
                         "change": len(doc["answers"]) > 1,
                         "reopened": reopened, "delivered": [],
                         "_plan": _plan_steps(doc, followups, root)})
    # The answers are on disk. Delivery runs outside the lock and cannot
    # take them back: a failure becomes a failed step in a ``delivered``
    # event, for ``redeliver``.
    for d in done:
        if d.get("dropped"):
            if deliver and not dry_run and followups != "none":
                with _reader(root) as c:
                    dropped = _row_doc(c, d["n"])
                d["delivered"] = REQ.release_dropped(dropped, d["text"], root)
            continue
        if "deferred_until" in d:
            continue
        plan = d.pop("_plan")
        if deliver and not dry_run:
            try:
                d["delivered"] = _deliver(d["n"], plan, root)
            except Exception as exc:  # noqa: BLE001
                d["delivered"] = [{"id": "delivery", "ok": False,
                                   "error": f"{type(exc).__name__}: {exc}"}]
        if not dry_run:
            note_ = QD.delivery_note(d["delivered"], root)
            if note_:
                d["note"] = note_
            d["delivery"] = QD.after_answer(d["n"], via=via, root=root)
    return {"ok": bool(done) and not unresolved and not rejected,
            "form": form, "answered": done, "unresolved": unresolved,
            "rejected": rejected}


# --------------------------------------------------------------------
# Delivery (unit B3): an answer reaches the work that waited on it
# --------------------------------------------------------------------
FOLLOWUP_MODES = ("release", "close", "none")


def _old_letters(doc: dict | None, keys: list[str]) -> list[str]:
    """``item:<k> a`` keeps its meaning: a record moved from an action
    item holds the letters that item was typed with in ``legacy.keys``
    ({old letter: registry key})."""
    legacy = (doc or {}).get("legacy")
    old = legacy.get("keys") if isinstance(legacy, dict) else None
    if not isinstance(old, dict):
        return keys
    own = {o["key"] for o in doc["options"]}
    return [k if k in own else old.get(k, k) for k in keys]


def _tracks_dir(root) -> Path:
    return main_root(root) / "agent" / "runtime" / "tracks"


def _plan_steps(doc: dict, followups: str, root=None) -> list[dict]:
    """The steps that deliver the answer to ``doc``, in order. A step has
    an ``id`` that names it for good: ``redeliver`` matches on it."""
    plan: list[dict] = []
    # The accept option of a plan's accept question is the send itself
    # (plan design section 10); it runs before anyone is told.
    for r in doc.get("refs") or []:
        if not (isinstance(r, dict) and r.get("kind") == "plan"
                and r.get("accept") and doc.get("answers")):
            continue
        chosen = [_label(doc, k)
                  for k in doc["answers"][-1].get("keys") or []]
        if r["accept"] in chosen:
            plan.append({"id": f"plan-accept:{r['id']}", "to": "plan",
                         "kind": "plan_accept", "plan": r["id"]})
    if followups != "none":
        plan.append({"id": "followups", "to": "followup", "mode": followups})
    # An act has nothing to route: releasing its followups delivers it.
    if REQ.kind_of(doc) == "do":
        return plan
    # A track with a waiter is told by its released followup, so it gets
    # no decision message for the same answer.
    waiting = (REQ.told_by_followup(doc, _tracks_dir(root))
               if followups != "none" else set())
    by = doc.get("by") or {}
    told: list[str] = []
    if (by.get("kind") == "track" and by.get("track")
            and by["track"] not in waiting):
        told.append(by["track"])
        plan.append({"id": f"decision:{by['track']}", "to": by["track"],
                     "kind": "inbox"})
    # Tracks that ran `reflect question watch N` are told the same way.
    for w in doc.get("watchers") or []:
        t = w.get("track")
        if t and t not in told and t not in waiting:
            told.append(t)
            plan.append({"id": f"decision:{t}", "to": t, "kind": "inbox",
                         "role": "watcher"})
    return plan


def _answer_text(doc: dict, ans: dict) -> str:
    picked = ", ".join(
        f"{k} ({_label(doc, k) or 'no label'})" for k in ans.get("keys") or [])
    if ans.get("text"):
        picked = (picked + "; " if picked else "") + f"text: {ans['text']}"
    if ans.get("outcome") and not ans.get("keys"):
        picked = ans["outcome"] + (f"; {picked}" if picked else "")
    if ans.get("evidence"):
        picked = (picked or "") + f"; seen: {ans['evidence']}"
    return picked or "no option"


def chose_no_option(ans: dict) -> bool:
    """Whether the answer is free text that picks no option. It may be a
    question back, so it is never delivered as a go-ahead."""
    return bool(ans.get("text")) and not ans.get("keys")


def _next_step_lines(doc: dict, ans: dict, role: str) -> list[str]:
    """What the decision message tells its reader to do."""
    if not chose_no_option(ans):
        return ["", "Any followup of yours that waited on this question "
                "has been released or closed. Act on this decision."]
    n = doc["n"]
    lines = ["", "No option was chosen. The originator typed free text, which "
             "may be a question or a comment and not a choice. It is not a "
             "go-ahead: neither the recommendation nor any option was chosen.",
             ""]
    if role == "watcher":
        lines.append(
            "- If the text asks a question or is unclear, the track that "
            "posed the question answers it. Build nothing on it.")
    else:
        lines.append(
            "- If the text asks a question or is unclear: answer it, mint a "
            f"clarifying question, run `reflect question delivered {n} "
            '--clarification "<what you asked, and its number>"`, and build '
            "nothing.")
    lines += [
        "- Act only on an instruction the text actually states, and on no "
        "more than it states.",
        "",
        "Any followup of yours that waited on this question has been "
        "released or closed all the same. If one still needs the decision, "
        "block it again on the clarifying question: `reflect followup block "
        "<name> --waiting-on originator --needs \"<what you need>\" "
        "--question <new number>`."]
    return lines


def _decision_message(doc: dict, ans: dict, role: str = "poser",
                      sent: list[dict] | None = None
                      ) -> tuple[str, str, str]:
    """(subject, summary, body) of the ``decision`` message. It is read
    cold by a track that has none of the conversation, so it carries the
    question, its context, the chosen option's label, the recommendation,
    and where and when the answer came from."""
    n = doc["n"]
    picked = _answer_text(doc, ans)
    first = next(iter(ans.get("keys") or []), None)
    rec = doc.get("rec")
    rec_line = "none given"
    if rec:
        rec_line = f"{rec} ({_label(doc, rec) or 'no label'})"
        if first and rec == first:
            rec_line += ", which is the option the originator chose"
    via = ans.get("via") or "unstated"
    lines = [
        f"The originator answered question {n}, which you "
        + ("asked to be told about (`reflect question watch`)."
           if role == "watcher" else "posed."), "",
        f"Question {n}: {doc['q']}", ""]
    if doc.get("context"):
        lines += [f"Context: {doc['context']}", ""]
    lines += [f"Chosen: {picked}", "", "Options:"]
    lines += [f"- {o['key']}: {o['label']}" for o in doc["options"]]
    lines += ["", f"The agent's recommendation was: {rec_line}.", "",
              f"Source: answered via {via} at {ans['ts']}."]
    if ans.get("note"):
        lines.append(f"Note: {ans['note']}")
    if ans.get("reply"):
        r = ans["reply"]
        lines += ["", f"Code recorded this from the originator's reply "
                  f"{r['id']} to {r['track']}. A build already started on "
                  "that reply is this go-ahead. Do not record it again: if "
                  "`reflect question answer` refuses it as already answered, "
                  "do not pass `change`."]
    if doc.get("refs"):
        lines.append("Refs: " + ", ".join(
            f"{r.get('kind')}:{r.get('id')}" for r in doc["refs"]
            if isinstance(r, dict)))
    for st in sent or []:
        if st.get("ok"):
            lines += ["", f"The answer sent the plan {st['plan']}: "
                      f"{st.get('result')}. Do not send its units again."]
        else:
            lines += ["", f"The answer accepted the plan {st['plan']} and "
                      f"the send failed: {st.get('error')}. Fix that, then "
                      f"run `reflect plan accept {st['plan']}`."]
    lines += _next_step_lines(doc, ans, role)
    if chose_no_option(ans):
        subject = (f"Decision: question {n} answered: no option chosen; "
                   f"{picked}")[:120]
        summary = (f"The originator answered question {n} ({doc['q'][:140]}) "
                   f"with free text and chose no option, so this is not a "
                   f"go-ahead: {picked}.")
    else:
        subject = f"Decision: question {n} answered: {picked}"[:120]
        summary = (f"The originator answered question {n} "
                   f"({doc['q'][:140]}) with {picked}.")
    if sent:
        summary += (" The plan was sent." if all(s.get("ok") for s in sent)
                    else " Sending the plan failed.")
    summary = summary[:500]
    return subject, summary, "\n".join(lines) + "\n"


def _run_step(step: dict, doc: dict, ans: dict, tracks_dir: Path,
              sent: list[dict] | None = None) -> dict:
    """Do one delivery step. Returns the step record; never raises.
    ``sent`` holds the records of the answer's plan accept steps, which
    the decision message reports."""
    rec = dict(step)
    try:
        if step.get("kind") == "plan_accept":
            from agent.lib import plan_dispatch  # noqa: PLC0415
            by = doc.get("by") or {}
            res = plan_dispatch.accept(
                step["plan"], root=tracks_dir.parents[2],
                sender=(by.get("track") if by.get("kind") == "track"
                        else None) or "originator")
            rec["ok"] = bool(res.get("ok"))
            rec["result" if rec["ok"] else "error"] = str(
                res.get("message") or "")
        elif step["id"] == "followups":
            from agent.cli.ops import followup as fu  # noqa: PLC0415
            note = (f"question {doc['n']} answered: {_answer_text(doc, ans)}"
                    f" (via {ans.get('via') or 'unstated'}, {ans['ts']})")
            res = fu.answered_question(doc["n"], mode=step["mode"], note=note,
                                       tracks_dir=tracks_dir,
                                       outcome=ans.get("outcome") or (
                                           "failed" if ans.get("note") == "button:failed"
                                           else None),
                                       item=REQ.item_of(doc))
            touched = [{k: t.get(k) for k in ("track", "instance", "name",
                                              "action")}
                       for t in res.get("touched") or []]
            rec["touched"] = touched
            errs = [t for t in res.get("touched") or []
                    if t.get("action") == "error"]
            rec["ok"] = bool(res.get("ok")) and not errs
            if not rec["ok"]:
                rec["error"] = (res.get("message")
                                or "; ".join(str(t.get("message")) for t in errs)
                                or "answered_question failed")
        else:
            from agent.cli.ops.track import send_to_track  # noqa: PLC0415
            subject, summary, body = _decision_message(
                doc, ans, step.get("role") or "poser", sent)
            # question=False: this step is its own record of the delivery,
            # so the send does not add a directive step beside it.
            send = dict(tracks_dir=tracks_dir, sender="originator",
                        kind="decision", subject=subject, summary=summary,
                        question=False)
            if chose_no_option(ans):
                from agent.lib.inbox_protocol import NO_OPTION_FIELD  # noqa: PLC0415
                send["extra_frontmatter"] = {NO_OPTION_FIELD: True}
            reply = ans.get("reply") or {}
            res = {}
            if reply.get("track") == step["to"]:
                # an addendum goes to the instance that holds the reply
                res = send_to_track(step["to"], body, addendum=reply["id"],
                                    **send)
            if not res.get("ok"):
                res = send_to_track(step["to"], body, **send)
            rec["ok"] = bool(res.get("ok"))
            if rec["ok"]:
                rec["msg"] = Path(res.get("inbox_path") or "").name
            else:
                rec["error"] = str(res.get("message") or res.get("violations")
                                   or "send failed")
    except Exception as exc:  # noqa: BLE001 - recorded, never lost
        rec["ok"] = False
        rec["error"] = f"{type(exc).__name__}: {exc}"
    rec["error"] = rec["error"][:500] if rec.get("error") else None
    if rec["error"] is None:
        del rec["error"]
    return rec


def _deliver(n: int, plan: list[dict], root) -> list[dict]:
    """Run ``plan`` for the newest answer of question ``n``, then append
    one ``delivered`` event. The answer is already on disk; whatever
    happens here, it stays recorded."""
    if not plan:
        return []
    with _reader(root) as c:
        doc = _row_doc(c, n)
    if doc is None or not doc["answers"]:
        return []
    ans = doc["answers"][-1]
    td = _tracks_dir(root)
    # A plan accept recorded by an earlier delivery is still reported.
    sent = {st["id"]: st for st in ans.get("delivered") or []
            if st.get("kind") == "plan_accept"}
    steps = []
    for st in plan:
        rec = _run_step(st, doc, ans, td, list(sent.values()))
        steps.append(rec)
        if rec.get("kind") == "plan_accept":
            sent[rec["id"]] = rec
    with _writer(root) as tx:
        tx.emit({"ev": "delivered", "n": n, "ts": _now(), "by": tx.actor,
                 "steps": steps})
    return steps


def redeliver(n: int, *, followups: str = "release", root=None) -> dict:
    """Repeat the delivery steps of question ``n`` that did not succeed.

    A step already recorded ``ok`` is never repeated, so nothing reaches
    the same place twice. A step that never ran (the process stopped
    between the ``answered`` and ``delivered`` events) runs now.
    """
    if followups not in FOLLOWUP_MODES:
        raise QuestionError("bad_call", "followups is release, close or none")
    n = int(n)
    with _reader(root) as c:
        doc = _row_doc(c, n)
    if doc is None:
        raise QuestionError("unknown_question", f"no question {n}", n=n)
    if not doc["answers"]:
        raise QuestionError("not_answered", f"question {n} has no answer "
                            "to deliver", n=n)
    done = {st["id"]: st for st in doc["answers"][-1]["delivered"]}
    plan = []
    for st in _plan_steps(doc, followups, root):
        old = done.get(st["id"])
        if old is not None and old.get("ok"):
            continue
        if old is not None and old.get("mode"):
            st = {**st, "mode": old["mode"]}
        plan.append(st)
    steps = _deliver(n, plan, root)
    return {"ok": all(s["ok"] for s in steps), "n": n, "steps": steps}


def watch(n: int, *, track: str | None = None, root=None) -> dict:
    """Register ``track`` (default: the calling wake's track) to be told
    the answer to open question ``n``. On the answer, code sends that
    track a ``decision`` message, as it does to a track that posed the
    question; no model is involved. Watching twice changes nothing."""
    n = int(n)
    with _writer(root) as tx:
        t = (track or tx.actor.get("track") or "").strip()
        if not t:
            raise QuestionError(
                "track_required", "name the track to tell: --track <name> "
                "(only a track wake can leave it out)")
        t = _clean_tracks([t], tx.root)[0]
        doc = tx.f.doc(n)
        if doc is None:
            raise QuestionError("unknown_question", f"no question {n}", n=n)
        if doc["state"] != "open":
            raise QuestionError(
                "not_open", f"question {n} is {doc['state']}; there is no "
                "answer to wait for (see `reflect question show`)", n=n)
        new = not any(w.get("track") == t for w in doc.get("watchers") or [])
        if new:
            tx.emit({"ev": "watched", "n": n, "ts": _now(), "by": tx.actor,
                     "track": t})
        return {"ok": True, "n": n, "track": t, "new": new,
                "watchers": [w.get("track")
                             for w in tx.f.doc(n).get("watchers") or []]}


def link(n: int, fields: dict, *, root=None) -> dict:
    """Put an action item's ``need_type``, ``body``, ``refs`` and
    ``legacy`` on a record that was posed without them."""
    with _writer(root) as tx:
        if tx.f.doc(int(n)) is None:
            raise QuestionError("unknown_question", f"no question {n}")
        ev = {"ev": "linked", "n": int(n), "ts": _now(), "by": tx.actor}
        for k in ("need_type", "body", "refs", "legacy"):
            if fields.get(k):
                ev[k] = (_redact(str(fields[k]), root) if k == "body" else fields[k])
        tx.emit(ev)
    return {"ok": True, "n": int(n)}


def withdraw(n: int, *, reason: str = "withdrawn", why: str | None = None,
             superseded_by: int | None = None, root=None) -> dict:
    """Close an open question without an answer. ``dropped`` (the person
    will not have it done) also releases the followups that waited."""
    if reason not in REASONS:
        raise QuestionError("bad_reason", f"reason is one of {REASONS}")
    with _writer(root) as tx:
        num = _number(tx.conn, n)
        doc = tx.f.doc(num) if num else None
        if doc is None:
            raise QuestionError("unknown_question", f"no question {n}")
        if doc["state"] != "open":
            raise QuestionError("not_open", f"question {n} is {doc['state']}")
        if superseded_by is not None and tx.f.doc(int(superseded_by)) is None:
            raise QuestionError("unknown_question",
                                f"no question {superseded_by}")
        freed = list(doc["keys"])
        n = doc["n"]
        tx.emit({"ev": "withdrawn", "n": n, "ts": _now(),
                 "by": tx.actor, "reason": reason,
                 "why": _redact(why, root) if why else None,
                 "superseded_by": superseded_by})
        closed = tx.f.doc(n)
    out = {"n": n, "state": "withdrawn", "reason": reason, "freed_keys": freed}
    if reason == "dropped":
        out["delivered"] = REQ.release_dropped(closed, why, root)
    return out


def reopen(n: int, *, root=None) -> dict:
    """Bring a withdrawn or pruned question back, with its old keys if
    they are still free, else new ones."""
    with _writer(root) as tx:
        doc = tx.f.doc(int(n))
        if doc is None:
            raise QuestionError("unknown_question", f"no question {n}")
        if doc["state"] != "withdrawn":
            raise QuestionError("not_withdrawn",
                                f"question {n} is {doc['state']}")
        _reopen_in(tx, doc)
        return _result(tx.f.doc(int(n)), existing=False, similar=[])


# --------------------------------------------------------------------
# Maintenance: rebuild, check
# --------------------------------------------------------------------
def rebuild(root=None) -> dict:
    """Throw the index away and fold the whole log again."""
    t0 = time.monotonic()
    with _locked(root):
        conn = _open_conn(root)
        try:
            # A schema the fold does not know makes _catch_up wipe and
            # fold from byte 0.
            conn.execute("INSERT OR REPLACE INTO meta(k,v) VALUES('schema','0')")
            f, off = _catch_up(conn, root)
            n = conn.execute("SELECT COUNT(*) FROM question").fetchone()[0]
        finally:
            conn.close()
    return {"questions": n, "bytes": off, "bad_lines": f.bad,
            "seconds": round(time.monotonic() - t0, 3)}


# "This replaces question 12", "supersedes questions 3 and 4", "replaces
# action item 64 and question 892". "legacy question 12" is another counter.
_CLAIM_RE = re.compile(
    r"(?<!not )\b(?:replaces|supersedes|replacing|superseding)\s+"
    r"(?:[\w ]{0,30}?\band\s+)?(?:the\s+)?(?:(?:open|earlier|older)\s+)?"
    r"questions?\s+(\d+(?:(?:\s*,\s*|\s+and\s+)\d+)*)", re.IGNORECASE)


def replaced_but_open(root=None) -> list[dict]:
    """Open questions that a newer question says it replaces, as
    ``[{n, by}]``. The claim is the newer question's ``supersedes`` list
    or the words "replaces question N" in its text. A claim by a question
    withdrawn for another reason does not count, nor does one made before
    the old question was reopened."""
    with _reader(root) as c:
        docs = {n: marshal.loads(d) for n, d in
                c.execute("SELECT n, doc FROM question ORDER BY n")}
    found: dict[int, int] = {}
    for n, new in docs.items():
        if new["state"] == "withdrawn" and new.get("reason") != "superseded":
            continue
        claimed = set(new.get("supersedes") or [])
        for m in _CLAIM_RE.finditer(f"{new['q']}\n{new.get('context') or ''}"):
            claimed.update(int(x) for x in re.findall(r"\d+", m.group(1)))
        for t in claimed:
            old = docs.get(t)
            if (t < n and old and old["state"] == "open"
                    and not any(h["ev"] == "reopened" and h["ts"] >= new["ts"]
                                for h in old.get("hist") or [])):
                found[t] = n
    return [{"n": t, "by": found[t]} for t in sorted(found)]


def check_log(root=None) -> dict:
    """Read the whole log and report what `reflect doctor` should show:
    invalid lines (a torn fragment is one), a missing final newline, and
    keys that two open questions hold at once."""
    lp = log_path(root)
    out: dict = {"path": str(lp), "events": 0, "invalid": [],
                 "torn_tail": False, "key_conflicts": []}
    if not lp.exists():
        return out
    data = lp.read_bytes()
    out["torn_tail"] = bool(data) and not data.endswith(b"\n")
    held: dict[str, int] = {}
    docs: dict[int, dict] = {}
    off = 0
    for lineno, raw in enumerate(data.split(b"\n"), 1):
        start, off = off, off + len(raw) + 1
        if not raw.strip():
            continue
        try:
            ev = json.loads(raw)
            ok = (isinstance(ev, dict) and isinstance(ev.get("n"), int)
                  and ev.get("ev") in ("posed", "answered", "withdrawn",
                                       "reopened", "delivered", "watched",
                                       "waiter", "waiter_left", "deferred",
                                       "linked"))
        except ValueError:
            ok = False
        if not ok:
            out["invalid"].append({"line": lineno, "offset": start,
                                   "snippet": raw[:80].decode("utf-8",
                                                              "replace")})
            continue
        out["events"] += 1
        n, kind = ev["n"], ev["ev"]
        if kind == "posed":
            docs[n] = {"keys": [o["key"] for o in ev.get("options") or []],
                       "open": True}
        elif kind == "reopened" and n in docs:
            if ev.get("options"):
                docs[n]["keys"] = [o["key"] for o in ev["options"]]
            docs[n]["open"] = True
        elif kind in ("answered", "withdrawn") and n in docs:
            docs[n]["open"] = False
            for k in docs[n]["keys"]:
                if held.get(k) == n:
                    del held[k]
            continue
        if kind in ("posed", "reopened") and n in docs and docs[n]["open"]:
            for k in docs[n]["keys"]:
                if held.get(k) not in (None, n):
                    out["key_conflicts"].append(
                        {"key": k, "n": n, "also_held_by": held[k]})
                else:
                    held[k] = n
    return out


# --------------------------------------------------------------------
# Spoken numbers and letters (B5 reuses these)
# --------------------------------------------------------------------
_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_UNITS["oh"] = 0
_TENS = {w: 10 * (i + 2) for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
_FILLER = {"question", "number", "no", "and", "hash", "pound", "the", "is",
           "numbers", "what", "whats", "s"}
PHONETIC = {"alpha": "a", "alfa": "a", "bravo": "b", "charlie": "c",
            "delta": "d", "echo": "e", "foxtrot": "f", "golf": "g",
            "hotel": "h", "india": "i", "juliet": "j", "juliett": "j",
            "kilo": "k", "lima": "l", "mike": "m", "oscar": "o",
            "papa": "p", "quebec": "q", "romeo": "r", "sierra": "s",
            "tango": "t", "uniform": "u", "victor": "v", "whiskey": "w",
            "whisky": "w", "xray": "x", "zulu": "z"}


def parse_spoken_number(text: str) -> int | None:
    """"611", "six eleven", "six hundred eleven", "five ninety nine" -> int."""
    s = re.sub(r"[^a-z0-9 ]", " ", text.lower().replace("-", " "))
    words = [w for w in s.split() if w not in _FILLER]
    if not words:
        return None
    if any(w in ("hundred", "thousand") for w in words):
        total = cur = 0
        for w in words:
            if w.isdigit():
                cur += int(w)
            elif w in _UNITS:
                cur += _UNITS[w]
            elif w in _TENS:
                cur += _TENS[w]
            elif w == "hundred":
                cur = (cur or 1) * 100
            elif w == "thousand":
                total, cur = total + (cur or 1) * 1000, 0
            else:
                return None
        return total + cur
    groups: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if w.isdigit():
            groups.append(w)
        elif w in _TENS:
            v = _TENS[w]
            if i + 1 < len(words) and words[i + 1] in _UNITS \
                    and 1 <= _UNITS[words[i + 1]] <= 9:
                v += _UNITS[words[i + 1]]
                i += 1
            groups.append(str(v))
        elif w in _UNITS:
            groups.append(str(_UNITS[w]))
        else:
            return None
        i += 1
    joined = "".join(groups)
    return int(joined) if joined and len(joined) <= 7 else None


def parse_spoken_key(text: str) -> str | None:
    """"ak", "a k", "alpha kilo" -> "ak" when it is a key the registry
    gives out."""
    words = re.sub(r"[^a-z ]", " ",
                   text.lower().replace("x-ray", "xray")).split()
    if not words:
        return None
    if all(w in PHONETIC for w in words):
        k = "".join(PHONETIC[w] for w in words)
    elif all(len(w) == 1 for w in words) or len(words) == 1:
        k = "".join(words)
    else:
        return None
    return k if is_key(k) else None


def parse_ref(text: str) -> tuple[str, Any] | None:
    """What a person typed or said to look something up:
    ("n", 611) for a number, ("key", "ak") for an option key."""
    t = text.strip().lower().lstrip("#").strip()
    t = re.sub(r"^(question|q)\s*#?\s*(?=\d)", "", t)
    if t.isdigit():
        return ("n", int(t))
    if is_key(t):
        return ("key", t)
    n = parse_spoken_number(t)
    if n is not None:
        return ("n", n)
    k = parse_spoken_key(t)
    return ("key", k) if k else None


def lint(text: str, *, root=None, skip_fences: bool = True) -> dict:
    """Check the question blocks of ``text`` against the registry (B7).
    The work is in agent/lib/question_lint.py."""
    from agent.lib import question_lint  # noqa: PLC0415
    return question_lint.lint(text, root=root, skip_fences=skip_fences)
