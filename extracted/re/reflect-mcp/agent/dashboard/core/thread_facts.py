# @scry.entry
# id: code.dashboard-core-thread-facts~67a7ab09
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:threads"
#   - "threads"
#   - "topic:followup"
#   - "followup"
#   - "scope:dashboard"
#   - "dashboard"
#   - "cache"
# summary: >
#   What the Threads read model (React migration unit TR1, design
#   7.11.7) knows about a track's files, kept in memory so that a poll
#   which finds nothing changed opens no file. Followups: each file's
#   source message stem and, for a self-filed one, its text, read once
#   and kept by path, size and modification time; a completed folder is
#   trusted while its own modification time stands. followups_for()
#   finds the followups of a thread's message stems with the
#   reconciler's matcher (followup_names in agent/runtime/holders.py);
#   the index by stem only narrows what the matcher is asked. Messages:
#   an index from file stem to the file in the track's inboxes and
#   their .consumed folders, and the sender from the file's `from:`
#   line. Running: the instances whose wake.lock is not empty, read
#   with stat. Also: thread followup match, message sender cache,
#   running instances, stamp parts for the ETag, no file read on poll.
#   working_on and works_on: what a running wake recorded it is working
#   on (status.yaml working_on), so a thread shows it only then.
# rationale: >
#   The dev box holds about 7,000 completed followups. Reading each on
#   every 10-second poll is not acceptable, and a second matcher would
#   let the view and the reconciler disagree about which followup
#   belongs to which directive.
# applies: >
#   changing how a thread finds its followups, debugging a thread with
#   no followup found, changing what the Threads ETag is built from,
#   adding a fact the thread page needs from a followup or message file
# seeded_questions:
#   - "How does the Threads view find a thread's followups?"
#   - "Why does a Threads poll read no file?"
#   - "thread facts cache path size mtime"
#   - "How is a message's sender found for a thread?"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""File facts behind the Threads view: followups, messages, running wakes."""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

from agent.dashboard.core import followups as fups
from agent.dashboard.core import track_instances as inst
from agent.lib import acceptance as _acceptance
from agent.runtime import holders
from agent.runtime.holders import (
    first_frontmatter,
    followup_names,
    holder_bases,
    normalize_ts,
    source_stem_from_head,
)

HEAD_BYTES = 4096


def _iso_ns(ns: int) -> str:
    return dt.datetime.fromtimestamp(ns / 1e9, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── followups ─────────────────────────────────────────────────────────────

# path -> {"stamp": (mtime_ns, size), "fact": {...}, "acceptance": (checked, unchecked)}
_fact_cache: dict[str, dict] = {}
# folder path -> (folder mtime_ns, [entry + fact])   (completed folders only)
_done_cache: dict[str, tuple[int, list[dict]]] = {}
# track -> (parts, TrackIndex)
_index_cache: dict[str, tuple[tuple, "TrackIndex"]] = {}


def _slot(path: str, stamp: tuple[int, int]) -> dict:
    """What is kept about a file, emptied when its stamp changed."""
    slot = _fact_cache.get(path)
    if slot is None or slot["stamp"] != stamp:
        slot = _fact_cache[path] = {"stamp": stamp}
    return slot


def _fact(entry: dict) -> dict | None:
    """The entry with its source stem; None when the file is gone."""
    path = entry["path"]
    stamp = fups._stamp(path)
    if stamp is None:
        _fact_cache.pop(path, None)
        return None
    slot = _slot(path, stamp)
    if "fact" not in slot:
        head = fups._read(path, HEAD_BYTES)
        src = source_stem_from_head(Path(entry["name"]).stem, head)
        # A self-filed followup names a message by having its stem in its
        # text, so its whole text is kept. A BOOT followup needs none.
        text = "" if src is not None else (head if stamp[1] <= HEAD_BYTES else fups._read(path))
        fm = first_frontmatter(head)
        slot["fact"] = {
            "source_stem": src, "text": text,
            "closed_at": normalize_ts(fm.get("closed_at")),
            "mtime": _iso_ns(stamp[0]),
        }
    return {**entry, **slot["fact"]}


def acceptance_counts(path: str) -> tuple[int, int] | None:
    """(checked, unchecked) acceptance items of a followup file, or None
    when the file cannot be read. Kept by the file's stamp."""
    stamp = fups._stamp(path)
    if stamp is None:
        return None
    slot = _slot(path, stamp)
    if "acceptance" not in slot:
        items = _acceptance.acceptance_items(fups._read(path))
        unchecked = sum(1 for i in items if not i.checked)
        slot["acceptance"] = (len(items) - unchecked, unchecked)
    return slot["acceptance"]


class TrackIndex:
    """One track's followups: by source stem, and the self-filed ones."""

    def __init__(self, facts: list[dict]) -> None:
        self.by_stem: dict[str, list[dict]] = {}
        self.self_filed: list[dict] = []
        for f in facts:
            if f["source_stem"] is None:
                self.self_filed.append(f)
            else:
                self.by_stem.setdefault(f["source_stem"], []).append(f)
        self._memo: dict[tuple[str, ...], list[dict]] = {}

    def followups_for(self, stems: tuple[str, ...]) -> list[dict]:
        """The followups that name one of ``stems``, by the reconciler's
        matcher. The stem index only narrows what the matcher is asked:
        a BOOT followup names exactly its source stem."""
        hit = self._memo.get(stems)
        if hit is None:
            hit = []
            seen: set[str] = set()
            for stem in stems:
                for f in (*self.by_stem.get(stem, ()), *self.self_filed):
                    if f["path"] not in seen and followup_names(f["source_stem"], f["text"], stem, f["name"]):
                        seen.add(f["path"])
                        hit.append(f)
            self._memo[stems] = hit
        return hit


def track_index(track: str, entries: list[dict], parts: tuple) -> TrackIndex:
    """The index of one track, rebuilt only when ``parts`` (its folders'
    stamps and the stamps of its open and blocked files) changed."""
    cached = _index_cache.get(track)
    if cached is not None and cached[0] == parts:
        return cached[1]
    facts: list[dict] = []
    by_folder: dict[str, list[dict]] = {}
    for e in entries:
        by_folder.setdefault(os.path.dirname(e["path"]), []).append(e)
    for folder, es in by_folder.items():
        if es[0]["state"] != "done":
            # Open and blocked files are edited in place: stat each.
            facts += [f for f in map(_fact, es) if f is not None]
            continue
        # A completed folder changes only by a file moving in or out.
        mtime = fups._dir_cache.get(folder, (None,))[0]
        kept = _done_cache.get(folder)
        if kept is None or kept[0] != mtime:
            kept = _done_cache[folder] = (mtime, [f for f in map(_fact, es) if f is not None])
        facts += kept[1]
    index = TrackIndex(facts)
    _index_cache[track] = (parts, index)
    return index


# ── messages ──────────────────────────────────────────────────────────────

# track -> (parts, {stem: (path, where, readable)})
_msg_index_cache: dict[str, tuple[tuple, dict[str, tuple[str, str, bool]]]] = {}
# path -> (stamp, from, kind, id), each None when absent
_sender_cache: dict[str, tuple] = {}


def _message_dirs(track_dir: Path) -> list[tuple[Path, str, bool]]:
    """(folder, inbox|consumed, the consumed-message reader serves it)."""
    out: list[tuple[Path, str, bool]] = []
    for n, base in holder_bases(track_dir):
        inbox = base / "inbox"
        boxes = [inbox] + ([inbox / ".routing-n0", inbox / ".routing-hold", inbox / "from-originator"]
                           if n == 0 else [])
        for box in boxes:
            # The consumed-message reader also serves mail no wake has read, and moves nothing.
            out.append((box, "inbox", box.name != "from-originator"))
            out.append((box / ".consumed", "consumed", box.name != "from-originator"))
    return out


def message_index(track: str, track_dir: Path) -> tuple[dict[str, tuple[str, str, bool]], tuple]:
    """({stem: (path, where, readable)}, stamp parts). No file is opened."""
    found: list[tuple[Path, str, bool, list[str]]] = []
    parts: list[str] = []
    for folder, where, readable in _message_dirs(track_dir):
        names = fups._names(folder)
        if names is None:
            continue
        parts.append(f"{folder}:{fups._dir_cache[str(folder)][0]}")
        found.append((folder, where, readable, names))
    key = tuple(parts)
    cached = _msg_index_cache.get(track)
    if cached is not None and cached[0] == key:
        return cached[1], key
    index: dict[str, tuple[str, str, bool]] = {}
    for folder, where, readable, names in found:
        prefix = str(folder) + os.sep
        for name in names:
            stem = name[:-3]
            # A consumed copy wins over one still waiting under the same stem.
            if stem not in index or where == "consumed":
                index[stem] = (prefix + name, where, readable)
    _msg_index_cache[track] = (key, index)
    return index, key


def head_of(path: str) -> tuple[str | None, str | None]:
    """(the `from:`, the `kind:`) of a message file, from one read of
    its head, kept by its stamp (size and modification time). Each is
    None when the file is gone or has no such line."""
    stamp = fups._stamp(path)
    if stamp is None:
        _sender_cache.pop(path, None)
        return None, None
    hit = _sender_cache.get(path)
    if hit is None or hit[0] != stamp:
        front = first_frontmatter(fups._read(path, HEAD_BYTES))
        clean = lambda key: str(front.get(key, "")).strip().strip("'\"") or None
        hit = _sender_cache[path] = (stamp, clean("from"), clean("kind"), clean("id"))
    return hit[1], hit[2]


def id_of(path: str) -> str | None:
    """The `id:` (a UUID) of a message file; None when the file is gone
    or has no such line. Read with head_of, from the same cache."""
    head_of(path)
    hit = _sender_cache.get(path)
    return hit[3] if hit else None


def sender_of(path: str) -> str | None:
    """The `from:` of a message file; None when the file is gone or has
    no such line."""
    return head_of(path)[0]


# ── running wakes ─────────────────────────────────────────────────────────

def running_instances(track_dir: Path) -> dict[int, str]:
    """{instance: when its wake.lock was written} for each running instance."""
    return {n: _iso_ns(ns) for n, ns in holders.running_instances(track_dir).items()}


def working_on(track_dir: Path, n: int) -> tuple[str, ...] | None:
    """What instance n's running wake recorded it is working on: followup
    names or message ids (question 1037). None when its status records
    neither, as for a wake that started before the record existed."""
    st = inst.instance_status(track_dir, n)
    names = st.get("working_on")
    if names is None:
        names = st.get("initiating_messages")
    return tuple(str(x) for x in names) if isinstance(names, list) else None


def works_on(names: tuple[str, ...] | None, followup: str) -> bool:
    """Whether a followup file is among what a wake recorded. A followup's
    name is its read time and then the message's id."""
    if names is None:
        return True
    stem = followup.removesuffix(".md")
    return any(stem == x or stem.endswith("-" + x) for x in (n.removesuffix(".md") for n in names) if x)


def reset() -> None:
    """Forget everything kept (tests)."""
    for c in (_fact_cache, _done_cache, _index_cache, _msg_index_cache, _sender_cache):
        c.clear()
