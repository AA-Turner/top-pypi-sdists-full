# @scry.entry
# id: code.dashboard-core-directives~711faec7
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard-react", "dashboard-react", "topic:directives", "directives",
#        "topic:directive-draft", "directive-draft", "scope:dashboard", "dashboard", "read-model"]
# summary: >
#   The Directives read model (originator question 979, answer hp). One row
#   for each directive message (kind request, deploy-request or the old
#   directive) in every track's message folders, and one for each unsent
#   draft under agent/drafts/directives/. A row's state is draft, sent (no
#   wake has read it, a plan unit held by dispatch included), picked (read,
#   not done) or done; a picked row's sub-state is the thread state of its
#   commitments (working, you, blocked, queued, unknown). The message files
#   are the source, not the deliverable ledger, because thousands of
#   directives have no thread; a thread, when the ledger has one, adds its
#   link, wakes and reports. Kept by the folders' and files' stamps. Also:
#   directives page rows, sent directive not picked up, held delivery,
#   directive state.
# rationale: >
#   A list built only from the ledger would leave out most directives and
#   every one sent seconds ago.
# applies: >
#   changing what the Directives page lists or how it names a state,
#   debugging a directive missing from the list or in the wrong state
# seeded_questions:
#   - "Where does the Directives page get its rows?"
#   - "When is a directive picked up?"
#   - "directives read model state sent picked done"
# @scry.entry.end
"""The Directives read model: every directive message and unsent draft."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from agent.dashboard.core import followups as fups
from agent.dashboard.core import thread_facts as facts
from agent.dashboard.core import thread_items
from agent.dashboard.core import thread_state
from agent.dashboard.core import threads
from agent.lib import drafts, message_index
from agent.runtime.holders import first_frontmatter, normalize_ts

KINDS = frozenset({"request", "deploy-request", "directive"})
STATES = ("draft", "sent", "picked", "done")
DRAFT_PREFIX = "draft/"
_HELD_RE = re.compile(r"^(?:held_delivery:|provenance:\s*held-delivery)", re.M)


@dataclass
class Model:
    rows: list[dict] = field(default_factory=list)
    parts: list[str] = field(default_factory=list)
    # Where each message row's file is, and its track's followup facts.
    paths: dict[str, str] = field(default_factory=dict)
    snap: threads.Snapshot = field(default_factory=threads.Snapshot)
    # (track, message stem) -> thread id
    threads: dict[tuple[str, str], str] = field(default_factory=dict)


# path -> (stamp, head facts)
_heads: dict[str, tuple] = {}
# path -> (stamp, held)
_held: dict[str, tuple] = {}
_model: tuple[tuple, Model] | None = None


def reset() -> None:
    """Forget everything kept (tests)."""
    global _model
    _model = None
    _heads.clear()
    _held.clear()


def _unquote(value: str) -> str:
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1].replace("''", "'") if v[0] == "'" else v[1:-1].replace('\\"', '"')
    return v


def title_of_stem(stem: str) -> str:
    """A title from the file name, for a message with no subject."""
    words = re.sub(r"^\d{4}-\d\d-\d\dT[\d-]+Z-", "", stem).replace("-", " ").strip()
    return words[:1].upper() + words[1:] if words else stem


def head(path: str) -> dict | None:
    """{kind, sender, subject, at, msg_id, ask_id} of a message file, from
    its head, kept by the file's stamp. None when the file is gone."""
    stamp = fups._stamp(path)
    if stamp is None:
        _heads.pop(path, None)
        return None
    hit = _heads.get(path)
    if hit is None or hit[0] != stamp:
        front = first_frontmatter(fups._read(path, facts.HEAD_BYTES))
        get = lambda key: _unquote(str(front.get(key, ""))) or None
        hit = _heads[path] = (stamp, {"kind": get("kind"), "sender": get("from"), "subject": get("subject"),
                                      "at": get("at"), "msg_id": get("id"), "ask_id": get("ask_id")})
    return hit[1]


def _is_held(followup: dict) -> bool:
    """A commitment dispatch wrote for a unit that could not start: no
    wake has read the message."""
    if followup["state"] != "blocked":
        return False
    path = followup["entry"]["path"]
    stamp = fups._stamp(path)
    hit = _held.get(path)
    if hit is None or hit[0] != stamp:
        hit = _held[path] = (stamp, bool(_HELD_RE.search(fups._read(path, facts.HEAD_BYTES))))
    return hit[1]


def state_of(where: str, found: list[dict], thread_row: dict | None) -> tuple[str, str | None]:
    """(state, sub-state) of one directive message.

    ``where``: "inbox" (no wake has read it) or "consumed". ``found``: its
    commitments as threads.followups_of() gives them. ``thread_row``: its
    thread, when the ledger holds one.
    """
    if where == "inbox":
        return "sent", None
    if found:
        if any(_is_held(f) for f in found):
            return "sent", "held"
        sub = thread_state.thread_state(None, found)
    elif thread_row is not None:
        sub = thread_row["state"]
    else:
        # Read, and nothing tracks it: an addendum folded into other work,
        # or a message from before followups were written.
        sub = "done"
    return ("done", None) if sub == "done" else ("picked", sub)


def _messages(track_dirs: dict[str, Path]) -> tuple[dict[tuple[str, str], tuple[str, str]], list[str]]:
    """{(track, stem): (path, "inbox"|"consumed")} over every message folder;
    a consumed copy wins over one still waiting under the same stem."""
    out: dict[tuple[str, str], tuple[str, str]] = {}
    parts: list[str] = []
    for track, d in track_dirs.items():
        for folder in message_index._folders(d):
            names = fups._names(folder)
            if names is None:
                continue
            parts.append(f"{folder}:{fups._dir_cache[str(folder)][0]}")
            where = "consumed" if folder.name == ".consumed" else "inbox"
            prefix = str(folder) + os.sep
            for name in names:
                key = (track, name[:-3])
                if key not in out or where == "consumed":
                    out[key] = (prefix + name, where)
    return out, parts


def _draft_rows(root: Path) -> tuple[list[dict], list[str]]:
    rows, parts = [], []
    folder = drafts.drafts_dir(root)
    for name in fups._names(folder) or []:
        stamp = fups._stamp(str(folder / name))
        parts.append(f"{name}:{stamp}")
    for d in drafts.list_drafts(root=root):
        at = normalize_ts(d["created"])
        rows.append({"key": DRAFT_PREFIX + d["id"], "kind": "draft", "track": d["to"], "title": d["subject"],
                     "sender": None, "at": at, "done_at": None, "state": "draft", "sub": None, "thread": None})
    return rows, parts


def _snapshot(track_dirs: dict[str, Path]) -> threads.Snapshot:
    """The thread model, or an empty one when the ledger cannot be read:
    directives are still listed, without their thread links."""
    try:
        return threads.snapshot(track_dirs)
    except threads.LedgerUnavailable:
        return threads.Snapshot(parts=["ledger:unavailable"])


def model(root: Path, track_dirs: dict[str, Path]) -> Model:
    """Every directive and unsent draft, newest first. When nothing a row
    depends on moved since the last call, the kept rows are returned."""
    global _model
    ledger_snap = _snapshot(track_dirs)
    messages, msg_parts = _messages(track_dirs)
    entries, folder_parts = fups.entries(track_dirs)
    live_parts = fups.file_parts(entries)
    snap = threads.Snapshot(dirs=dict(track_dirs), ledger=ledger_snap.ledger)
    run_parts: list[str] = []
    for t, d in track_dirs.items():
        snap.running[t] = facts.running_instances(d)
        snap.working[t] = {n: facts.working_on(d, n) for n in snap.running[t]}
        run_parts += [f"run:{t}:{n}:{'|'.join(snap.working[t][n] or ())}" for n in sorted(snap.running[t])]
    snap.items, item_parts = thread_items.read({d.parent for d in track_dirs.values()})
    draft_rows, draft_parts = _draft_rows(root)
    parts = [*ledger_snap.parts, *msg_parts, *folder_parts, *live_parts, *run_parts, *item_parts, *draft_parts]
    key = tuple(parts)
    if _model is not None and _model[0] == key:
        return _model[1]

    by_track: dict[str, list[dict]] = {t: [] for t in track_dirs}
    for e in entries:
        by_track[e["track"]].append(e)
    for t, d in track_dirs.items():
        own = tuple(p for p in (*folder_parts, *live_parts) if f"{d}/" in p)
        snap.indexes[t] = facts.track_index(t, by_track[t], own)
    thread_of: dict[tuple[str, str], str] = {}
    by_id = {r["id"]: r for r in ledger_snap.rows}
    for r in ledger_snap.rows:
        for m in threads.messages_of(ledger_snap.ledger[r["id"]]["extras"]):
            thread_of[(r["track"], m["stem"])] = r["id"]

    built = Model(parts=parts, snap=snap, threads=thread_of)
    rows = list(draft_rows)
    for (track, stem), (path, where) in messages.items():
        h = head(path)
        if h is None or h["kind"] not in KINDS:
            continue
        found = threads.followups_of(snap, track, (stem,))
        thread = thread_of.get((track, stem))
        state, sub = state_of(where, found, by_id.get(thread))
        closed = [f["closed_at"] for f in found if f.get("closed_at")]
        key_ = f"{track}/{stem}"
        built.paths[key_] = path
        rows.append({"key": key_, "kind": h["kind"], "track": track, "title": h["subject"] or title_of_stem(stem),
                     "sender": h["sender"], "at": normalize_ts(h["at"]) or normalize_ts(stem[:20]),
                     "done_at": max(closed, default=None) if state == "done" else None,
                     "state": state, "sub": sub, "thread": thread})
    rows.sort(key=lambda r: (r["at"] is not None, r["at"] or "", r["key"]), reverse=True)
    built.rows = rows
    _model = (key, built)
    return built


def select(rows: list[dict], *, tracks: list[str], state: str, q: str) -> tuple[list[dict], dict, dict]:
    """(rows kept, counts by state, counts by track). The search and the
    track pick narrow the state counts; the state filter and the search
    narrow the track counts."""
    words = q.lower().split()
    if words:
        rows = [r for r in rows if all(w in f"{r['title']} {r['track']}".lower() for w in words)]
    per_track: dict[str, int] = {}
    for r in rows:
        if state == "all" or r["state"] == state:
            per_track[r["track"]] = per_track.get(r["track"], 0) + 1
    if tracks:
        picked = set(tracks)
        rows = [r for r in rows if r["track"] in picked]
    counts = {"all": len(rows), **{s: 0 for s in STATES}}
    for r in rows:
        counts[r["state"]] += 1
    if state != "all":
        rows = [r for r in rows if r["state"] == state]
    return rows, counts, per_track


def body_of(path: str) -> str:
    """A message file's text after its frontmatter."""
    text = fups._read(path)
    return fups.split_frontmatter(text)[1].strip()
