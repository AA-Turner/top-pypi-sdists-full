# @scry.entry
# id: code.inbox-answers-pass~1e516e79
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:inbox", "inbox", "topic:question-registry", "question-registry",
#        "topic:inbox-reply-answers", "inbox-reply-answers", "scope:runtime", "runtime"]
# summary: >
#   The reply pass of design.inbox-reply-answers: reads a reply the originator
#   typed to a track, links it to open questions by code and records the
#   answer letters of a stamped reply in the question registry, telling him
#   what it did not record (inbox_answers_record). In mode prose (the
#   default) a stamped reply that is not letters is read by a model
#   (inbox_answers_prose); mode letters reads letters only. Mode log records
#   and sends nothing; off does not run. The
#   dashboard and email reply routes start `--reply <file>` detached; the
#   dispatcher's tick starts `--sweep` for replies of the last 72 h with no
#   final row. Ledger: agent/runtime/state/inbox-answers.jsonl. Setting:
#   REFLECT_INBOX_ANSWERS (off, log, letters, prose). Also: inbox answers,
#   typed reply, would_record, candidate gate, shared link, same wake,
#   inbox-answers.since, record letters, prose reply, newer reply in thread.
# rationale: >
#   An answer typed into an inbox reply waited for a wake to record it, and on
#   2026-12-28 the wake that took one died on a rate limit.
# applies: >
#   changing how typed replies are read for answers, reading
#   inbox-answers.jsonl, building U5 of the plan, debugging the reply pass
# seeded_questions:
#   - "What reads the originator's inbox replies for answers?"
#   - "REFLECT_INBOX_ANSWERS letters prose mode inbox-answers.jsonl"
# implements:
#   - "design.inbox-reply-answers~8d930f4b#U2,U4,U5"
# @scry.entry.end
"""``python -m agent.runtime.inbox_answers --reply <file> | --sweep``.

The pass examines one reply the originator typed, links it to open
questions (design sections 4 and 5), records its answer letters, or in
mode ``prose`` (the default) what a model reads in its prose (section 6),
and appends one ledger row. A row with ``final`` false is tried again by
the sweep. In mode ``log`` it sends nothing and records nothing in the
registry.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

from agent.lib import message_index, question_lint, questions as Q, reflect_env
from agent.lib.inbox_protocol import parse_frontmatter_block
from agent.runtime import inbox_answers_prose as PROSE
from agent.runtime import inbox_answers_record as REC
from agent.runtime.inbox_ready import is_unfinished
from agent.lib.roots import code_root, shell_instance_env

SETTING = "REFLECT_INBOX_ANSWERS"
MODES = ("off", "log", "letters", "prose")
ACTING = ("letters", "prose")   # modes that record and send
DEFAULT_MODE = "prose"
WINDOW_S = 72 * 3600
PASS_BUDGET_S = 120
MAX_TRIES = 3
MAX_CANDIDATES = 5
LETTERS_MAX = 40
LOG_PATH = "/tmp/reflect-inbox-answers.log"
PYTHON = sys.executable
_LINK = re.compile(r"/(?:scry|fs)/[^\s)\]>\"'#?]+")
_REF = re.compile(r"\bquestions?\s+(\d{1,5})\b|\bq(\d{2,5})\b|^(\d{2,5}):", re.I)
_ACTOR_VARS = ("REFLECT_TRACK", "REFLECT_WAKE_ID", "REFLECT_ASK_ID",
               "REFLECT_INSTANCE", "CLAUDE_CODE_SESSION_ID")


# ── where things are ───────────────────────────────────────────────────

def _state(root: Path) -> Path:
    return root / "agent" / "runtime" / "state"


def ledger_path(root: Path) -> Path:
    return _state(root) / "inbox-answers.jsonl"


def _tracks(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks"


def mode(root: Path) -> str:
    """The setting; ``prose`` when unset, ``log`` when it is set to
    something that is not a mode (a typo must not record)."""
    value = (reflect_env.get(SETTING, root, reflect_env.global_file(root))
             or "").strip().lower()
    if not value:
        return DEFAULT_MODE
    return value if value in MODES else "log"


def _when(value: object) -> _dt.datetime | None:
    """A header's or the registry's UTC time ("...T07-12-03Z", "...:03Z")."""
    m = re.match(r"(\d{4}-\d\d-\d\d)T(\d\d)[-:](\d\d)[-:](\d\d)", str(value or ""))
    if not m:
        return None
    return _dt.datetime.fromisoformat(
        f"{m[1]}T{m[2]}:{m[3]}:{m[4]}+00:00")


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


# ── starting a pass (the reply routes and the dispatcher) ──────────────

def _spawn(root: Path, *args: str) -> bool:
    """Start the pass detached. Never waits and never raises."""
    try:
        if mode(root) == "off":
            return False
        env = {k: v for k, v in os.environ.items() if k not in _ACTOR_VARS}
        env.update(shell_instance_env(root, env))
        with open(LOG_PATH, "a") as log:
            subprocess.Popen(
                [PYTHON, "-m", "agent.runtime.inbox_answers",
                 "--root", str(root), *args],
                # the code's own checkout; the data root is --root
                cwd=str(code_root()), env=env,
                start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        return True
    except Exception as exc:  # noqa: BLE001 - the sweep picks the reply up
        print(f"[inbox-answers] could not start the pass: {exc}",
              file=sys.stderr)
        return False


def start_reply(root: Path, path: Path | str) -> bool:
    return _spawn(Path(root), "--reply", str(path))


def start_sweep(root: Path) -> bool:
    return _spawn(Path(root), "--sweep")


# ── messages ───────────────────────────────────────────────────────────

def _read(path: Path) -> tuple[dict, str]:
    fm, body = parse_frontmatter_block(path.read_text(errors="replace"))
    return fm or {}, body


def _folders(root: Path):
    """``(track, folder)`` for every message folder."""
    tracks = _tracks(root)
    for track_dir in message_index._track_dirs(tracks):
        for folder in message_index._folders(track_dir):
            yield track_dir.name, folder


def _find_named(root: Path, name: str, first: str | None = None) -> Path | None:
    """The message file ``name``: the originator's inbox and ``first``
    before the other tracks."""
    tracks = _tracks(root)
    for track in filter(None, ("originator", first)):
        for folder in message_index._folders(tracks / track):
            if (folder / name).is_file():
                return folder / name
    for _track, folder in _folders(root):
        if (folder / name).is_file():
            return folder / name
    return None


def _message(root: Path, ref: str, track: str) -> Path | None:
    """The message an ``in_reply_to`` names: an id, or a file name (the
    email route writes the name)."""
    if ref.endswith(".md"):
        return _find_named(root, Path(ref).name, track)
    hit = message_index.find(_tracks(root), ref)
    return (message_index.find_in_track(_tracks(root), hit[0], ref)
            if hit else None)


def _chain(root: Path, hdr: dict, track: str) -> list[tuple[dict, str, str]]:
    """Up to three messages up the reply chain: ``(header, body, name)``."""
    chain: list[tuple[dict, str, str]] = []
    while len(chain) < 3:
        ref = str(hdr.get("in_reply_to") or hdr.get("in_reply_to_file") or "")
        path = _message(root, ref, track) if ref else None
        if path is None:
            break
        hdr, body = _read(path)
        chain.append((hdr, body, path.name))
    return chain


def stamp_of(hdr: dict) -> str | None:
    """``dashboard`` / ``email`` for a reply the originator typed."""
    value = str(hdr.get("typed_reply") or "")
    return value if value in ("dashboard", "email") else None


def is_reply(hdr: dict) -> bool:
    """A reply the pass examines in mode ``log``: a stamped one, and also
    one that only looks typed (logged as unstamped, never recorded)."""
    if hdr.get("from") != "originator" or hdr.get("to") == "originator":
        return False
    if stamp_of(hdr):
        return True
    return bool(hdr.get("kind") == "report" and hdr.get("in_reply_to")
                and not hdr.get("ask_id"))


# ── the candidate gate (pure code) ─────────────────────────────────────

def _own_words(body: str) -> str:
    """The reply without quoted email lines and the attachment note."""
    body = body.split("**Attached files**")[0]
    return "\n".join(l for l in body.splitlines()
                     if not l.lstrip().startswith(">")).strip()


def _named(text: str) -> set[int]:
    return {int(a or b or c) for a, b, c in _REF.findall(text)}


def links(text: str, chain: list, open_qs: list[dict]) -> list[dict]:
    """The open questions linked to a reply, best link first, as
    ``[{n, why}]`` in the order number, thread, shared link, same wake."""
    parent = chain[0] if chain else None
    above = " ".join(f"{h.get('subject') or ''} {b}" for h, b, _n in chain)
    in_thread = _named(above)
    parent_links: set[str] = set()
    if parent:
        in_thread |= {b["n"] for b in question_lint.find_blocks(parent[1])
                      if b.get("n")}
        parent_links = set(_LINK.findall(parent[1]))
    number = _named(text)
    order = ("number", "thread", "shared link", "same wake")
    found: list[tuple[int, int, dict]] = []
    for q in open_qs:
        why = []
        if q["n"] in number:
            why.append("number")
        if q["n"] in in_thread:
            why.append("thread")
        if parent_links & set(_LINK.findall(q.get("context") or "")):
            why.append("shared link")
        if parent and _same_wake(q, parent[0]):
            why.append("same wake")
        if why:
            found.append((order.index(why[0]), q["n"], {"n": q["n"], "why": why}))
    return [item for _rank, _n, item in sorted(found, key=lambda f: f[:2])]


def _same_wake(q: dict, parent: dict) -> bool:
    """The wake that sent the parent also posed ``q``, within an hour."""
    by = q.get("by") or {}
    wake, sent, posed = (_when(by.get("wake")), _when(parent.get("at")),
                         _when(q.get("ts")))
    if not (wake and sent and posed) or parent.get("from") != by.get("track"):
        return False
    return wake <= sent and abs((posed - sent).total_seconds()) < 3600


def letter_tokens(text: str) -> str | None:
    """The registry token string when the reply could be read as letters
    only (NATO words included), else None."""
    from agent.dashboard import voice_nato  # noqa: PLC0415
    s = text.strip().rstrip(".;! ")
    if not s or len(s) > LETTERS_MAX or "\n" in s:
        return None
    parts, spoken = [], False
    for part in (p.strip() for p in s.split(";")):
        if not part:
            continue
        if voice_nato.is_spoken(part):
            part, spoken = voice_nato.nato_to_letter(part), True
        elif not re.fullmatch(r"[A-Za-z]+(?:[\s,]+[A-Za-z]+)*", part):
            return None
        parts.append(part)
    tokens = ";".join(parts)
    # NATO words in a row are one key, never split into letters
    if spoken and ";" not in tokens:
        tokens += ";"
    return tokens or None


def would_record(root: Path, tokens: str, at: _dt.datetime | None,
                 linked: set[int]
                 ) -> tuple[list[dict], list[str], list[dict]] | None:
    """What mode ``letters`` would record, as ``(records, unresolved,
    unlinked)``, or None when no token names an open question (not
    letters). ``unlinked`` are open questions a token names that the reply
    is not linked to.

    A token is recorded when a question posed before the reply holds it,
    and that question is linked or the reply holds two or more tokens
    that all resolve."""
    res = Q.answer(tokens, dry_run=True, root=root)
    if not res["answered"]:
        return None
    posed = {a["n"]: _when(Q.show(n=a["n"], root=root)["question"]["ts"])
             for a in res["answered"]}
    before = [a for a in res["answered"]
              if not at or (posed[a["n"]] and posed[a["n"]] <= at)]
    all_resolve = (len(before) == len(res["answered"]) >= 2
                   and not res["unresolved"] and not res["rejected"])
    records = [{"n": a["n"], "keys": a["keys"]} for a in before
               if all_resolve or a["n"] in linked]
    taken = {r["n"] for r in records}
    # a question posed after the reply cannot be what it answers
    missed = [", ".join(a["keys"]) for a in res["answered"] if a not in before]
    return (records,
            [u["token"] for u in res["unresolved"] if u["token"] != "?"]
            + [r["token"] for r in res["rejected"]] + missed,
            [{"n": a["n"], "keys": a["keys"]} for a in before
             if a["n"] not in taken])


# ── the reply's thread ─────────────────────────────────────────────────

def _thread(root: Path, hdr: dict, track: str) -> list[tuple[str, dict, str, str]]:
    """The other typed replies of this one's thread, oldest first, as
    ``(order, header, body, name)``: those that answer the same message,
    and those that answer this reply."""
    parent = str(hdr.get("in_reply_to") or "")
    own = str(hdr.get("id") or "")
    since = _now() - _dt.timedelta(seconds=WINDOW_S)
    out = []
    for folder in message_index._folders(_tracks(root) / track):
        for path in folder.glob("*.md"):
            try:
                if path.stat().st_mtime < since.timestamp() - 60:
                    continue
                other, body = _read(path)
            except OSError:
                continue
            ref = str(other.get("in_reply_to") or "")
            if (str(other.get("id") or "") == own or not stamp_of(other)
                    or other.get("from") != "originator"
                    or not ref or ref not in (parent, own)):
                continue
            out.append((str(other.get("at") or ""), other, body, path.name))
    return sorted(out, key=lambda o: (o[0], o[3]))


def _prose(root: Path, path: Path, track: str, row: dict,
           before: list[dict]) -> None:
    """Hand a stamped reply that is not letters to the model reader, with
    what its thread already holds."""
    hdr, body = _read(path)
    reply_id = str(hdr.get("id") or "")
    words = _own_words(body)
    if not reply_id or not words:
        return
    chain = _chain(root, hdr, track)
    at = (str(hdr.get("at") or ""), path.name)
    thread = _thread(root, hdr, track)
    older = [t for t in thread if (t[0], t[3]) < at]
    ids = ({str(t[1].get("id")) for t in older}
           | {str(h.get("id")) for h, _b, _n in chain} - {"None"})
    done: dict[str, dict] = {}   # reply id -> its newest ledger row
    held: dict[int, list[str]] = {}
    for r in rows(root):
        done[str(r.get("id"))] = r
        if str(r.get("id")) in ids:
            for rec in r.get("recorded") or []:
                held[rec["n"]] = rec["keys"]
    if not row.get("links") and not held:
        return
    # read together with this one: earlier replies nothing came of yet
    earlier = [_own_words(t[2]) for t in older
               if done.get(str(t[1].get("id")), {}).get("outcome")
               in (None, "superseded", "model_error")]

    def superseded() -> bool:
        return any((t[0], t[3]) > at for t in _thread(root, hdr, track))

    PROSE.act(root, track, row, reply_id=reply_id, words=words,
              earlier=earlier, parent=chain[0][1] if chain else "",
              held=held, before=before, superseded=superseded)


def examine(root: Path, path: Path, track: str) -> dict:
    """The ledger fields for one reply. Sends and records nothing."""
    hdr, body = _read(path)
    at = _when(hdr.get("at"))
    text = _own_words(body)
    chain = _chain(root, hdr, track)
    # a question posed after the reply cannot be what it answers
    open_qs = [q for q in Q.list_questions("open", root=root)["questions"]
               if not at or (_when(q.get("ts")) or at) <= at]
    linked = links(text, chain, open_qs)
    row = {"stamped": stamp_of(hdr), "unstamped": not stamp_of(hdr),
           "parent": chain[0][2] if chain else None,
           "links": linked[:MAX_CANDIDATES], "cost": 0}
    tokens = letter_tokens(text)
    got = (would_record(root, tokens, at, {l["n"] for l in linked})
           if tokens else None)
    if tokens:
        row["letters"] = tokens
    if got is not None:
        records, unresolved, unlinked = got
        row.update(would_record=records, unresolved=unresolved,
                   unlinked=unlinked,
                   outcome="would_record" if records else "not_linked")
    else:
        # a reply up the thread may hold the question already (a correction)
        row["outcome"] = "prose_candidate" if linked or chain else "no_link"
    return row


def act(root: Path, path: Path, track: str, row: dict,
        before: list[dict] = ()) -> None:
    """Modes ``letters`` and ``prose``, stamped replies only: record the
    gated letters at once and send the originator one message about what
    was not recorded. In mode ``prose`` a reply that is not letters goes
    to the model reader. Updates ``row``."""
    if not row.get("stamped"):
        return
    if row.get("letters") and _letters(root, path, track, row):
        return
    if row["mode"] == "prose" and row.get("outcome") in ("prose_candidate", "no_link"):
        _prose(root, path, track, row, list(before))


def _letters(root: Path, path: Path, track: str, row: dict) -> bool:
    """The letter tokens of a reply: True when something was recorded or
    said about them, so the reply is not prose."""
    tokens = row["letters"]
    hdr, body = _read(path)
    reply_id = str(hdr.get("id") or "")
    if not reply_id:
        return True
    recorded, refused = REC.record(root, row.get("would_record") or [],
                                   reply_id, track)
    since = _now() - _dt.timedelta(seconds=WINDOW_S)
    differs = REC.disagreements(root, tokens, reply_id, since, _when)
    if refused and not recorded:
        row["outcome"] = "already_recorded"
    if refused:
        row["refused"] = refused
    # a retried pass finds its own first records already answered
    mine = REC.recorded_by(root, tokens, reply_id)
    recorded += mine
    if recorded:
        row.update(recorded=recorded, outcome="recorded")
    missed = list(row.get("unresolved") or [])
    if mine and "unresolved" not in row:
        missed = REC.not_held(root, tokens)
    said = {d["token"] for d in differs} | {k for m in mine for k in m["keys"]}
    text = REC.message(_own_words(body), recorded,
                       [t for t in missed if t not in said],
                       row.get("unlinked") or [], differs, root)
    if text:
        row["sent"] = REC.tell(_tracks(root), track, reply_id, text)
    return bool(recorded or refused or text or row.get("would_record"))


# ── ledger, locks, one reply ───────────────────────────────────────────

def rows(root: Path) -> list[dict]:
    try:
        lines = ledger_path(root).read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        with contextlib.suppress(ValueError):
            out.append(json.loads(line))
    return out


@contextlib.contextmanager
def _lock(path: Path, *, wait: bool):
    """``flock`` on ``path``; yields False when it is taken and ``wait``
    is off."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
            return
        yield True


def reply_lock(root: Path, key: str) -> Path:
    digest = hashlib.sha256(key.encode()).hexdigest()[:16]
    return _state(root) / "inbox-answers.locks" / f"{digest}.lock"


def _append(root: Path, row: dict) -> None:
    with _lock(_state(root) / "inbox-answers.ledger.lock", wait=True):
        with open(ledger_path(root), "a") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


def _alarm(_sig, _frame):
    raise TimeoutError(f"the pass ran over {PASS_BUDGET_S} s")


def run_reply(root: Path, path: Path, track: str) -> dict | None:
    """Examine one reply once. None when it has a final row already, its
    pass is running, or it is not a reply."""
    key = f"{track}/{path.name}"
    with _lock(reply_lock(root, key), wait=False) as got:
        if not got:
            return None
        before = [r for r in rows(root) if r.get("reply") == key]
        if any(r.get("final") for r in before):
            return None
        try:
            hdr, _body = _read(path)
        except OSError:
            return None
        if is_unfinished(path) or not is_reply(hdr):
            return None
        row = {"reply": key, "id": hdr.get("id"), "track": track,
               "at": hdr.get("at"), "mode": mode(root),
               "tries": len(before) + 1}
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(PASS_BUDGET_S)
        try:
            row.update(examine(root, path, track))
            signal.alarm(0)     # a record and its delivery are not cut short
            if row["mode"] in ACTING:
                act(root, path, track, row, before)
            row.setdefault("final", True)
        except Exception as exc:  # noqa: BLE001 - the row is the report
            row.update(outcome="error", final=row["tries"] >= MAX_TRIES,
                       error=f"{type(exc).__name__}: {exc}"[:300])
        finally:
            signal.alarm(0)
        at = _when(row["at"])
        now = _now()
        row["ts"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        row["seconds"] = round((now - at).total_seconds()) if at else None
        _append(root, row)
        return row


def _since(root: Path, first: _dt.datetime) -> _dt.datetime:
    """Replies older than the first run are ignored: the first run writes
    its time, and every later one reads it."""
    path = _state(root) / "inbox-answers.since"
    path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(FileExistsError), open(path, "x") as fh:
        fh.write(first.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return _when(path.read_text()) or first


def sweep(root: Path) -> list[dict]:
    """Examine every reply of the last 72 h with no final row, consumed
    ones included."""
    now = _now()
    since = max(_since(root, now), now - _dt.timedelta(seconds=WINDOW_S))
    done = {r.get("reply") for r in rows(root) if r.get("final")}
    out = []
    for track, folder in _folders(root):
        if track == "originator":
            continue
        for path in sorted(folder.glob("*.md")):
            key = f"{track}/{path.name}"
            if key in done:
                continue
            try:
                # the mtime survives routing moves; old files are not opened
                if path.stat().st_mtime < since.timestamp() - 60:
                    continue
                hdr, _body = _read(path)
            except OSError:
                continue
            at = _when(hdr.get("at"))
            if not is_reply(hdr) or not at or at < since:
                continue
            row = run_reply(root, path, track)
            if row:
                done.add(key)
                out.append(row)
    return out


def reply(root: Path, file: Path) -> dict | None:
    """``--reply``: the file may have been routed since the route named it."""
    tracks = _tracks(root).resolve()
    path = file.resolve()
    track = (path.relative_to(tracks).parts[0]
             if path.is_relative_to(tracks) else None)
    if not path.is_file():
        path = _find_named(root, file.name, track)
        if path is None:
            return None
        track = path.relative_to(_tracks(root)).parts[0]
    if track is None:
        return None
    at = _when(_read(path)[0].get("at"))
    _since(root, min(at, _now()) if at else _now())
    return run_reply(root, path, track)


def health(root: Path) -> dict:
    """The ``reflect doctor`` check: the last row's age and the errors of
    the last 24 h."""
    check = {"check": "inbox-answers", "status": "PASS"}
    all_rows, now = rows(Q.main_root(root)), _now()
    if not all_rows:
        check["message"] = "no reply examined yet"
        return check
    last = _when(all_rows[-1].get("ts"))
    age = int((now - last).total_seconds() // 60) if last else -1
    errors = [r for r in all_rows if r.get("error")
              and (now - (_when(r.get("ts")) or now)).total_seconds() < 86400]
    check["message"] = (f"mode {mode(Q.main_root(root))}; last reply examined "
                        f"{age} min ago; {len(errors)} errors in 24 h")
    if errors:
        check["status"] = "WARN"
        check["message"] += f"; newest: {errors[-1]['error']}"
    return check


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="inbox_answers")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--reply", type=Path)
    what.add_argument("--sweep", action="store_true")
    ap.add_argument("--root", type=Path)
    args = ap.parse_args(argv)
    root = Q.main_root(args.root)
    if mode(root) == "off":
        return 0
    if args.sweep:
        sweep(root)
    else:
        reply(root, args.reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
