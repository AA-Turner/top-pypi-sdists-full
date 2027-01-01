# @scry.entry
# id: code.message-id-index~be9ebcba
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:message-links", "message-links", "topic:message-id", "message-id",
#        "topic:inbox", "inbox", "scope:lib", "lib", "sqlite"]
# summary: >
#   The id-to-file index behind the /msg/<id> link to an inbox message.
#   agent/runtime/state/message-ids.sqlite (derived, gitignored) holds
#   one row per message file: (track, file name, id). Send records the
#   row as it writes the message; scan() adds every file not yet seen,
#   which is the one-time backfill (python -m agent.lib.message_index)
#   and also picks up writers that do not record. href(tracks_dir, id)
#   answers the message's page from the index, and scans only when the
#   id is not there or its file is gone, at most once in 30 s. A routing
#   move keeps the track and the file name, so it needs no update.
#   find_in_track(tracks_dir, track, id) answers the file only if that
#   track was given the message (the --addendum check). Also:
#   id-to-file index, message id lookup, msg link, backfill, resolve a
#   message by id, unknown message id.
#   mark_served/is_served: the dashboard notes at startup that it
#   serves /msg, and send hands out the /t/ link until it has.
# rationale: >
#   A link by track and file name breaks if either changes; the UUID in
#   every message header does not. About 18,000 message files make a
#   search per click too slow, so the id is looked up in an index.
# applies: >
#   resolving a message id to a page, adding a folder that messages are
#   moved to, adding a writer of inbox messages, building the typed-id
#   resolver of question 813
# seeded_questions:
#   - "How is a message id resolved to its file?"
#   - "Where is the message id index and how do I rebuild it?"
#   - "backfill message ids"
# @scry.entry.end
"""Index of inbox messages by the id in their frontmatter.

Every function takes ``tracks_dir`` (agent/runtime/tracks). The database
is derived state: delete it and the next scan builds it again.

The folders scanned are the ones the message pages read: a track's
inbox, its consumed, routing and hold folders, each instance's inbox and
consumed folder, and the originator's inbox.
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

from agent.lib import message_links

log = logging.getLogger(__name__)

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_ID_LINE = re.compile(r"^id:[ \t]*['\"]?([^\s'\"]+)", re.M)
_HEAD_BYTES = 4096
#: A file without an id is not remembered until it is this old: its
#: writer may not have finished it.
SETTLE_S = 60.0
#: An id that is not in the index starts at most one scan in this long.
RESCAN_AFTER_S = 30.0

_TRACK_FOLDERS = ("inbox", "inbox/.consumed", "inbox/.routing-n0",
                  "inbox/.routing-n0/.consumed", "inbox/.routing-hold")
_INSTANCE_FOLDERS = ("inbox", "inbox/.consumed")
_ORIGINATOR_FOLDERS = ("inbox", "inbox/.consumed")

_last_scan: dict[str, float] = {}


def db_path(tracks_dir: Path) -> Path:
    return Path(tracks_dir).parent / "state" / "message-ids.sqlite"


def _served_marker(tracks_dir: Path) -> Path:
    return Path(tracks_dir).parent / "state" / "message-ids.served"


def mark_served(tracks_dir: Path) -> None:
    """Note that a running dashboard serves /msg/<id>. Never raises.

    Called at dashboard startup. The command line runs new code as soon
    as it lands, the dashboard only after a restart; until then a /msg
    link would show "Not found".
    """
    try:
        marker = _served_marker(tracks_dir)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
    except OSError:
        log.warning("could not mark /msg links as served", exc_info=True)


def is_served(tracks_dir: Path) -> bool:
    """True once a dashboard that serves /msg/<id> has started."""
    return _served_marker(tracks_dir).is_file()


def _connect(tracks_dir: Path) -> sqlite3.Connection:
    path = db_path(tracks_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS message "
                "(track TEXT NOT NULL, name TEXT NOT NULL, id TEXT, PRIMARY KEY (track, name))")
    con.execute("CREATE INDEX IF NOT EXISTS message_id ON message (id)")
    return con


def record(tracks_dir: Path, msg_id: str, track: str, name: str) -> None:
    """Note that message ``msg_id`` was written as ``name`` for ``track``.

    Never raises: a send must not fail because the index could not be
    written. A row missed here is added by the next scan.
    """
    try:
        with closing(_connect(tracks_dir)) as con, con:
            con.execute("INSERT OR REPLACE INTO message (track, name, id) VALUES (?, ?, ?)",
                        (track, name, str(msg_id)))
    except Exception:  # noqa: BLE001
        log.warning("message id %s not recorded", msg_id, exc_info=True)


def _folders(track_dir: Path) -> list[Path]:
    if track_dir.name == "originator":
        return [track_dir / f for f in _ORIGINATOR_FOLDERS]
    out = [track_dir / f for f in _TRACK_FOLDERS]
    try:
        with os.scandir(track_dir / ".instances") as it:
            numbers = [e.name for e in it if e.name.isdigit()]
    except OSError:
        numbers = []
    out += [track_dir / ".instances" / n / f for n in numbers for f in _INSTANCE_FOLDERS]
    return out


def _track_dirs(tracks_dir: Path) -> list[Path]:
    try:
        return [p for p in Path(tracks_dir).iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")]
    except OSError:
        return []


def read_id(path: str) -> str | None:
    """The ``id:`` in the message's frontmatter, or None."""
    with open(path, "rb") as fh:
        head = fh.read(_HEAD_BYTES).decode("utf-8", errors="replace")
    if not head.startswith("---"):
        return None
    block = head.split("\n---", 1)[0]
    m = _ID_LINE.search(block)
    return m[1] if m and ID_RE.match(m[1]) else None


def scan(tracks_dir: Path, *, settle_s: float = SETTLE_S) -> int:
    """Index every message file not in the index yet; return how many ids were added.

    Lists every message folder but opens only the files it has not seen.
    """
    added = 0
    now = time.time()
    with closing(_connect(tracks_dir)) as con:
        seen = {(t, n) for t, n in con.execute("SELECT track, name FROM message")}
        rows: list[tuple[str, str, str | None]] = []
        for track_dir in _track_dirs(tracks_dir):
            for folder in _folders(track_dir):
                try:
                    entries = list(os.scandir(folder))
                except OSError:
                    continue
                for e in entries:
                    key = (track_dir.name, e.name)
                    if not e.name.endswith(".md") or e.name.startswith(".") or key in seen:
                        continue
                    try:
                        msg_id = read_id(e.path)
                        if msg_id is None and now - e.stat().st_mtime < settle_s:
                            continue
                    except OSError:
                        continue  # moved while we looked; the next scan sees it
                    seen.add(key)
                    rows.append((*key, msg_id))
                    added += msg_id is not None
        if rows:
            with con:
                con.executemany("INSERT OR IGNORE INTO message (track, name, id) VALUES (?, ?, ?)", rows)
    return added


def find_in_track(tracks_dir: Path, track: str, msg_id: str) -> Path | None:
    """The file of message ``msg_id`` in ``track``'s own message folders.

    Asks the index first, then reads the ids in the track's inbox
    folders, so a message the index has not seen is found. None when the
    track was never given it.
    """
    folders = _folders(Path(tracks_dir) / track)
    try:
        names = [n for t, n in entries(tracks_dir, msg_id) if t == track]
    except Exception:  # noqa: BLE001 - the scan below does not need the index
        log.warning("message id index not read", exc_info=True)
        names = []
    for folder in folders:
        for name in names:
            if (folder / name).is_file():
                return folder / name
    for folder in folders:
        for path in sorted(folder.glob("*.md")):
            try:
                if read_id(str(path)) == msg_id:
                    return path
            except OSError:
                continue  # moved while we looked
    return None


def entries(tracks_dir: Path, msg_id: str) -> list[tuple[str, str]]:
    """The (track, file name) rows the index holds for ``msg_id``."""
    with closing(_connect(tracks_dir)) as con:
        return list(con.execute("SELECT track, name FROM message WHERE id = ? ORDER BY name DESC", (msg_id,)))


def _on_disk(tracks_dir: Path, track: str, name: str) -> bool:
    return any((folder / name).is_file() for folder in _folders(Path(tracks_dir) / track))


def find(tracks_dir: Path, msg_id: str, *, rescan_after_s: float = RESCAN_AFTER_S) -> tuple[str, str] | None:
    """(track, file name) of the message with this id, or None."""
    if not ID_RE.match(msg_id or ""):
        return None

    def indexed() -> tuple[str, str] | None:
        return next((row for row in entries(tracks_dir, msg_id) if _on_disk(tracks_dir, *row)), None)

    hit = indexed()
    if hit is None:
        key = str(tracks_dir)
        if time.monotonic() - _last_scan.get(key, float("-inf")) >= rescan_after_s:
            _last_scan[key] = time.monotonic()
            scan(tracks_dir)
            hit = indexed()
    return hit


def href(tracks_dir: Path, msg_id: str, *, rescan_after_s: float = RESCAN_AFTER_S) -> str | None:
    """The dashboard page (a path) of the message with this id, or None."""
    hit = find(tracks_dir, msg_id, rescan_after_s=rescan_after_s)
    return message_links.message_path(*hit) if hit else None


def main(argv: list[str] | None = None) -> int:
    """Backfill: ``python -m agent.lib.message_index [tracks_dir]``."""
    args = sys.argv[1:] if argv is None else argv
    if args:
        tracks_dir = Path(args[0])
    else:
        from agent.lib.root import resolve_project_root  # noqa: PLC0415

        tracks_dir = resolve_project_root() / "agent" / "runtime" / "tracks"
    started = time.monotonic()
    added = scan(tracks_dir)
    with closing(_connect(tracks_dir)) as con:
        total = con.execute("SELECT COUNT(*) FROM message WHERE id IS NOT NULL").fetchone()[0]
        files = con.execute("SELECT COUNT(*) FROM message").fetchone()[0]
    print(f"indexed {added} new ids in {time.monotonic() - started:.1f} s; "
          f"{total} ids over {files} message files in {db_path(tracks_dir)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
