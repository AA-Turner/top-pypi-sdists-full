"""Pure inbox operations — no CLI formatting, no sys.exit, no stdout.

All functions return structured dicts. Callers (CLI, MCP) format as needed.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agent.cli.ops.root import resolve_project_root
from agent.lib import message_index
from agent.lib.inbox_followup import (
    consumed_dirs,
    parse_frontmatter,
    settle_reused_names,
    unread_sources,
    write_followup,
)
from agent.runtime.inbox_ready import unfinished_reason
PROJECT_ROOT = resolve_project_root()
TRACKS_DIR = PROJECT_ROOT / "agent" / "runtime" / "tracks"


class ConsumeArgError(ValueError):
    """Raised on invalid consume_inbox argument combinations."""


def _effective_tracks_dir(tracks_dir: Optional[Path] = None) -> Path:
    return tracks_dir if tracks_dir is not None else TRACKS_DIR


def _track_names(tracks_dir: Optional[Path] = None) -> list[str]:
    td = _effective_tracks_dir(tracks_dir)
    if not td.exists():
        return []
    return sorted(d.name for d in td.iterdir() if d.is_dir() and not d.name.startswith("."))


def _inbox_files_for_track(name: str, tracks_dir: Optional[Path] = None) -> list[dict]:
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name
    inbox_dir = track_dir / "inbox"
    consumed_dir = inbox_dir / ".consumed"

    if not inbox_dir.exists():
        return []

    consumed_names: set[str] = set()
    if consumed_dir.exists():
        consumed_names = set(p.name for p in consumed_dir.glob("*.md"))

    files = []
    # P9: only .md files directly in inbox/ (not subdirs like from-originator/)
    for p in sorted(inbox_dir.glob("*.md"), reverse=True):
        if p.name in consumed_names:
            continue
        try:
            mtime = p.stat().st_mtime
            mtime_str = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        except OSError:
            mtime_str = "-"
        files.append({
            "track": name,
            "filename": p.name,
            "mtime": mtime_str,
        })
    # Also include inbox/.routing-n0/ messages (n=0 staging for multi-instance tracks; v0.9.58+)
    routing_n0_dir = inbox_dir / ".routing-n0"
    if routing_n0_dir.exists():
        routing_n0_consumed: set[str] = set()
        routing_n0_consumed_dir = routing_n0_dir / ".consumed"
        if routing_n0_consumed_dir.exists():
            routing_n0_consumed = {p.name for p in routing_n0_consumed_dir.glob("*.md")}
        for p in sorted(routing_n0_dir.glob("*.md"), reverse=True):
            if p.name in routing_n0_consumed:
                continue
            try:
                mtime = p.stat().st_mtime
                mtime_str = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime(
                    "%Y-%m-%dT%H:%MZ"
                )
            except OSError:
                mtime_str = "-"
            files.append({
                "track": name,
                "filename": p.name,
                "mtime": mtime_str,
            })
    return files


def list_inbox(track: Optional[str] = None, tracks_dir: Optional[Path] = None) -> list[dict]:
    """Return list of unread inbox messages across all tracks, or for a specific track.

    Each dict: {track, filename, mtime}
    Returns {"error": reason} as first item if track not found.
    """
    td = _effective_tracks_dir(tracks_dir)
    if track:
        if not (td / track).exists():
            return [{"error": f"Track '{track}' not found"}]
        return _inbox_files_for_track(track, tracks_dir)

    all_files: list[dict] = []
    for name in _track_names(tracks_dir):
        all_files.extend(_inbox_files_for_track(name, tracks_dir))
    return all_files


def peek_inbox(track: str, filename: str, tracks_dir: Optional[Path] = None) -> dict:
    """Read the contents of a specific inbox file.

    Returns {"track": str, "filename": str, "content": str} or {"error": reason}
    """
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / track
    if not track_dir.exists():
        return {"error": f"Track '{track}' not found"}

    # P9: files live directly in inbox/ (not inbox/from-originator/)
    inbox_dir = track_dir / "inbox"
    file_path = inbox_dir / filename
    if not file_path.exists():
        return {"error": f"File '{filename}' not found in {track} inbox"}

    try:
        content = file_path.read_text()
    except OSError as e:
        return {"error": str(e)}

    return {"track": track, "filename": filename, "content": content}


# ── Timeline helpers ──────────────────────────────────────────────────────────

_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z)"
)


def _parse_ts_from_filename(name: str) -> Optional[str]:
    """Extract ISO timestamp from filename prefix like 2026-05-08T11-02-05Z-*.

    Returns a sortable string like '2026-05-08T11:02:05Z', or None.
    """
    m = _TS_RE.match(name)
    if not m:
        return None
    raw = m.group(1)  # e.g. 2026-05-08T11-02-05Z
    # Convert dashes in time portion back to colons: split at T
    date_part, rest = raw.split("T", 1)
    # rest looks like 11-02-05Z
    time_part = rest.replace("-", ":", 2)  # replace first two dashes only
    return f"{date_part}T{time_part}"


def _extract_title(path: Path) -> str:
    """Pull # Heading title or first non-empty line from a markdown file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return path.stem
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            return line.lstrip("#").strip()
        return line
    return path.stem


def inbox_timeline(
    track: str,
    pending_only: bool = False,
    limit: int = 50,
    since: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
) -> list[dict] | dict:
    """Return a unified time-ordered list of inbox messages for a track.

    Includes (P9 unified inbox):
    - pending messages directly in inbox/ (direction=←user, status=pending)
    - consumed messages from inbox/.consumed/ (direction=←user, status=consumed) unless pending_only
    - if track=="main": orchestrator-level agent/inbox/ files too (direction=→agent, status=surfaced)

    Each entry: {timestamp, direction, status, title, filename, path}
    Sorted ascending by timestamp. Returns {"error": reason} dict on bad track.

    Args:
        track: track name (required)
        pending_only: if True, omit consumed messages
        limit: max entries to return (applied after sort + since filter)
        since: ISO timestamp string; only include entries at or after this time
        tracks_dir: override for testing
    """
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / track
    if not track_dir.exists():
        return {"error": f"Track '{track}' not found"}

    entries: list[dict] = []

    # ── P9 unified inbox: pending messages ───────────────────────────────────
    inbox_dir = track_dir / "inbox"
    consumed_dir = inbox_dir / ".consumed"

    consumed_names: set[str] = set()
    if consumed_dir.exists():
        consumed_names = {p.name for p in consumed_dir.glob("*.md")}

    if inbox_dir.exists():
        # Only .md files directly in inbox/ (not subdirs)
        for p in inbox_dir.glob("*.md"):
            if p.name in consumed_names:
                continue
            ts = _parse_ts_from_filename(p.name)
            entries.append({
                "timestamp": ts or "-",
                "direction": "←user",
                "status": "pending",
                "title": _extract_title(p),
                "filename": p.name,
                "path": str(p.relative_to(PROJECT_ROOT)),
            })

    # ── consumed messages ─────────────────────────────────────────────────────
    if not pending_only and consumed_dir.exists():
        for p in consumed_dir.glob("*.md"):
            ts = _parse_ts_from_filename(p.name)
            entries.append({
                "timestamp": ts or "-",
                "direction": "←user",
                "status": "consumed",
                "title": _extract_title(p),
                "filename": p.name,
                "path": str(p.relative_to(PROJECT_ROOT)),
            })

    # ── orchestrator-level project inbox (main track only) ───────────────────
    # P9: agent/inbox/ is the global inbox; also surface legacy from-agent/ dir
    # during the transition period.
    if track == "main":
        orch_inbox = PROJECT_ROOT / "agent" / "inbox"
        if orch_inbox.exists():
            orch_consumed = {p.name for p in (orch_inbox / ".consumed").glob("*.md")} if (orch_inbox / ".consumed").exists() else set()
            for p in orch_inbox.glob("*.md"):
                if p.name in orch_consumed:
                    continue
                ts = _parse_ts_from_filename(p.name)
                entries.append({
                    "timestamp": ts or "-",
                    "direction": "→agent",
                    "status": "surfaced",
                    "title": _extract_title(p),
                    "filename": p.name,
                    "path": str(p.relative_to(PROJECT_ROOT)),
                })

    # ── sort, filter, limit ──────────────────────────────────────────────────
    entries.sort(key=lambda e: e["timestamp"])

    if since:
        entries = [e for e in entries if e["timestamp"] >= since]

    return entries[:limit]


# ── consume ───────────────────────────────────────────────────────────────────

_AT_FRONTMATTER_RE = re.compile(r"^at:\s*([^\s#]+)\s*$", re.MULTILINE)
_FROM_FRONTMATTER_RE = re.compile(r"^from:\s*([^\s#]+)\s*$", re.MULTILINE)


def _read_frontmatter_field(path: Path, field_re: re.Pattern) -> Optional[str]:
    """Read just the YAML frontmatter block and return the captured field."""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(4096)
    except OSError:
        return None
    if not head.startswith("---"):
        return None
    end = head.find("\n---", 3)
    if end < 0:
        return None
    block = head[3:end]
    m = field_re.search(block)
    return m.group(1).strip() if m else None


def _file_at_timestamp(path: Path) -> str:
    """Return a sortable ISO timestamp for a pending inbox file.

    Prefers frontmatter `at:`; falls back to filename prefix; falls back to mtime.
    Empty string is returned only if all three sources fail.
    """
    at = _read_frontmatter_field(path, _AT_FRONTMATTER_RE)
    if at:
        return at
    fn_ts = _parse_ts_from_filename(path.name)
    if fn_ts:
        return fn_ts
    try:
        mt = path.stat().st_mtime
        return datetime.fromtimestamp(mt, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OSError:
        return ""


def _file_from_sender(path: Path) -> Optional[str]:
    """Return frontmatter `from:` field, or None if missing/unreadable."""
    return _read_frontmatter_field(path, _FROM_FRONTMATTER_RE)


def consume_inbox(
    track: str,
    *,
    file: Optional[str] = None,
    all: bool = False,
    before: Optional[str] = None,
    from_: Optional[str] = None,
    id: Optional[str] = None,
    dry_run: bool = False,
    tracks_dir: Optional[Path] = None,
    wake_id: Optional[str] = None,
    source: str = "manual",
) -> dict:
    """Consume inbox messages for a track.

    Exactly one selector (file/all/before/from_/id) must be provided. ``id``
    is the message's ``id:`` and behaves differently: see ``_consume_by_id``.

    Semantics (design.reflect-inbox-consume~594f2b32 §2.3):
      - mkdir -p TRACK/inbox/.consumed/
      - mv each selected file into .consumed/ (atomic on same fs)
      - emit one inbox.consumed event per move with source field
      - NO followup is created (manual consume must not inject phantom WIP),
        except by ``id``

    Returns the JSON payload shape from design §2.2:
      {
        "track": str,
        "consumed": [filename, ...],
        "skipped": [{"filename": str, "reason": str}, ...],
        "dry_run": bool,
      }
    Errors return {"error": reason} (no consumed/skipped keys).
    """
    selectors = [
        ("file", file is not None),
        ("all", bool(all)),
        ("before", before is not None),
        ("from_", from_ is not None),
        ("id", id is not None),
    ]
    chosen = [name for name, on in selectors if on]
    if len(chosen) == 0:
        raise ConsumeArgError(
            "consume_inbox requires exactly one of: file, all, before, from_, id"
        )
    if len(chosen) > 1:
        raise ConsumeArgError(
            f"consume_inbox: selectors are mutually exclusive; got {chosen}"
        )

    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / track
    if not track_dir.exists():
        return {"error": f"Track '{track}' not found"}

    if id is not None:
        return _consume_by_id(
            track_dir, id, dry_run=bool(dry_run), wake_id=wake_id, source=source
        )

    inbox_dir = track_dir / "inbox"
    if not inbox_dir.exists():
        return {
            "track": track,
            "consumed": [],
            "skipped": [],
            "dry_run": bool(dry_run),
        }
    consumed_dir = inbox_dir / ".consumed"

    consumed_names: set[str] = set()
    if consumed_dir.exists():
        consumed_names = {p.name for p in consumed_dir.glob("*.md")}

    # Build candidate set of pending files directly in inbox/.
    pending = [
        p for p in sorted(inbox_dir.glob("*.md"))
        if p.is_file() and p.name not in consumed_names
    ]

    # Apply selector.
    if file is not None:
        candidate = inbox_dir / file
        if not candidate.is_file():
            return {
                "track": track,
                "consumed": [],
                "skipped": [{"filename": file, "reason": "not-found"}],
                "dry_run": bool(dry_run),
            }
        if file in consumed_names:
            return {
                "track": track,
                "consumed": [],
                "skipped": [{"filename": file, "reason": "already-consumed"}],
                "dry_run": bool(dry_run),
            }
        selected = [candidate]
    elif all:
        selected = pending
    elif before is not None:
        selected = [p for p in pending if _file_at_timestamp(p) and _file_at_timestamp(p) < before]
    else:  # from_ is not None
        selected = [p for p in pending if _file_from_sender(p) == from_]

    # Dry-run: report and return without moving.
    if dry_run:
        return {
            "track": track,
            "consumed": [p.name for p in selected],
            "skipped": [],
            "dry_run": True,
        }

    # Live: mkdir consumed_dir, then atomic-move each. Race-tolerant: a
    # concurrent auto-sweep (or another consume call) may have already moved
    # a file; record skipped=not-found rather than crash.
    consumed_dir.mkdir(parents=True, exist_ok=True)
    consumed: list[str] = []
    skipped: list[dict] = []
    for p in selected:
        dest = consumed_dir / p.name
        try:
            p.rename(dest)
        except FileNotFoundError:
            skipped.append({"filename": p.name, "reason": "not-found"})
            continue
        except OSError as e:
            skipped.append({"filename": p.name, "reason": f"os-error: {e}"})
            continue
        consumed.append(p.name)
        # Emit inbox.consumed event (fire-and-forget; never raises).
        try:
            from agent.runtime.events import emit_inbox_consumed
            emit_inbox_consumed(
                track=track,
                consumed_path=dest,
                wake_id=wake_id,
                source=source,
            )
        except Exception:
            pass

    return {
        "track": track,
        "consumed": consumed,
        "skipped": skipped,
        "dry_run": False,
    }


# ── Consume by message id ────────────────────────────────────────────────────

def _find_message(track_dir: Path, msg_id: str, folders: list[Path]) -> Optional[Path]:
    """The first ``*.md`` in ``folders`` whose frontmatter ``id:`` is ``msg_id``.
    A file with no ``id:`` (an email reply) is named by its file stem."""
    for folder in folders:
        for p in sorted(folder.glob("*.md"), reverse=True):
            try:
                if (message_index.read_id(str(p)) or p.stem) == msg_id:
                    return p
            except OSError:
                continue  # moved while we looked
    return None


def _holder_dirs(track_dir: Path) -> dict[int, Path]:
    """Instance number to state directory, for the instances of a track."""
    holders = {0: track_dir}
    for d in sorted((track_dir / ".instances").glob("*")):
        if d.name.isdigit() and int(d.name) > 0:
            holders[int(d.name)] = d
    return holders


def _consume_by_id(
    track_dir: Path,
    msg_id: str,
    *,
    dry_run: bool,
    wake_id: Optional[str],
    source: str,
) -> dict:
    """Read one message by its ``id:``, mark it consumed and file its followup
    (design.addendum-one-send~6f605947, unit U2).

    Inside a wake only that instance's own inbox is read, and a message held
    elsewhere is refused. Outside a wake the message is consumed where it is,
    and the followup goes to the instance that holds it. A message waiting in
    ``.routing-hold/`` belongs to no instance yet and is refused.

    Returns the ``consume_inbox`` payload plus ``message`` (the file's text),
    ``followup`` (the path written, or None) and ``already_consumed``.
    """
    track = track_dir.name
    msg_id = (msg_id or "").strip()
    if not msg_id:
        return {"error": "id is empty"}

    wake_id = wake_id or os.environ.get("REFLECT_WAKE_ID") or None
    own: Optional[int] = None
    if os.environ.get("REFLECT_WAKE_ID"):
        caller = os.environ.get("REFLECT_TRACK", "")
        if caller != track:
            return {"error": (
                f"refused: inside a wake, consume --id reads only your own inbox "
                f"(track '{caller}'), not '{track}'"
            )}
        own = int(os.environ.get("REFLECT_INSTANCE") or 0)

    holders = _holder_dirs(track_dir)
    if own is not None:
        holders.setdefault(own, track_dir / ".instances" / str(own))
    mine = [own] if own is not None else list(holders)

    found: Optional[Path] = None
    holder = 0
    consumed_dir: Optional[Path] = None
    already = False
    # Unread mail first, then what was read before.
    for n in mine:
        for folder, done in unread_sources(holders[n], track_dir, n):
            if not dry_run:
                settle_reused_names(folder, done)
            found = _find_message(track_dir, msg_id, [folder])
            if found:
                holder, consumed_dir = n, done
                break
        if found:
            break
    if found is None:
        for n in mine:
            found = _find_message(track_dir, msg_id, consumed_dirs(holders[n], n))
            if found:
                holder, already = n, True
                break

    if found is None:
        where = _find_message(track_dir, msg_id, [
            d / "inbox" / sub
            for d in holders.values()
            for sub in ("", ".consumed", ".routing-n0", ".routing-n0/.consumed", ".routing-hold")
        ])
        if where is None:
            return {"error": f"no message with id {msg_id} in the inbox of track '{track}'"}
        return {"error": (
            f"refused: message {msg_id} is held elsewhere, not in "
            f"{'your instance' if own is not None else 'an instance'}'s inbox: "
            f"{where.relative_to(track_dir)}"
        )}

    result = {
        "track": track,
        "consumed": [],
        "skipped": [],
        "dry_run": dry_run,
        "message": found.read_text(errors="replace"),
        "followup": None,
        "already_consumed": already,
    }
    if already:
        result["skipped"] = [{"filename": found.name, "reason": "already-consumed"}]
        return result
    unfinished = unfinished_reason(found)
    if unfinished is not None:
        result.pop("message")
        result["skipped"] = [{"filename": found.name, "reason": f"unfinished: {unfinished}"}]
        return result
    if dry_run:
        result["consumed"] = [found.name]
        return result

    consumed_dir.mkdir(parents=True, exist_ok=True)
    if not (track_dir / "human.flag").exists():  # a person has no followups
        try:
            written = write_followup(
                found,
                followup_dir=holders[holder] / "followup",
                consumed_dir=consumed_dir,
                track=track,
                fm=parse_frontmatter(found),
                now_ts=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
                at_boot=False,
            )
        except OSError as e:
            return {"error": f"followup not written, message left unread: {e}"}
        result["followup"] = str(written) if written else None

    dest = consumed_dir / found.name
    try:
        found.rename(dest)
    except OSError as e:
        result["skipped"] = [{"filename": found.name, "reason": f"os-error: {e}"}]
        return result
    result["consumed"] = [found.name]
    try:
        from agent.runtime.events import emit_inbox_consumed
        emit_inbox_consumed(track=track, consumed_path=dest, wake_id=wake_id, source=source)
    except Exception:
        pass
    # q1034 fh: a titled thread at take time when the planning pass
    # opened none (the boot sweep's rule, shared). A person's inbox
    # holds no work; fail-open elsewhere.
    if not (track_dir / "human.flag").exists():
        try:
            from agent.runtime.benchmark.bmk9_planning_pass import (
                stub_at_consume,
            )
            stub_at_consume(
                dest, track, track_dir.parents[3],
                holders[holder] / "state",
            )
        except Exception:
            pass
    return result


# ── Originator needs-reply view ───────────────────────────────────────────────

_KIND_FRONTMATTER_RE = re.compile(r"^\s*kind\s*:\s*(.+)$", re.MULTILINE)
_SUBJ_FRONTMATTER_RE = re.compile(r"^\s*subject\s*:\s*(.+)$", re.MULTILINE)


def list_inbox_needs_reply(
    *,
    tracks_dir: Optional[Path] = None,
    limit: int = 50,
) -> dict:
    """Return originator inbox messages that need a reply.

    Reads ``tracks/originator/inbox/*.md`` (pending only), filters to
    kind=request or kind=decision, de-duplicates by subject (keeps newest
    per subject), and returns newest-first.

    Returns {ok, rows, total} where each row:
      {filename, at, from, kind, subject}
    """
    td = _effective_tracks_dir(tracks_dir)
    originator_inbox = td / "originator" / "inbox"
    if not originator_inbox.exists():
        return {"ok": False, "error": "not_found",
                "message": "tracks/originator/inbox/ not found"}

    consumed_dir = originator_inbox / ".consumed"
    consumed_names: set[str] = set()
    if consumed_dir.exists():
        consumed_names = {p.name for p in consumed_dir.glob("*.md")}

    rows: list[dict] = []
    for p in sorted(originator_inbox.glob("*.md"), reverse=True):
        if p.name in consumed_names:
            continue
        kind = _read_frontmatter_field(p, _KIND_FRONTMATTER_RE) or ""
        if kind not in ("request", "decision"):
            continue
        subject = (_read_frontmatter_field(p, _SUBJ_FRONTMATTER_RE) or "").strip('" ')
        sender = _read_frontmatter_field(p, _FROM_FRONTMATTER_RE) or ""
        at = _file_at_timestamp(p)
        rows.append({
            "filename": p.name,
            "at": at,
            "from": sender,
            "kind": kind,
            "subject": subject or p.stem,
        })

    # De-duplicate by subject (keep first / newest due to reverse-sort above)
    seen: set[str] = set()
    deduped: list[dict] = []
    for r in rows:
        key = r["subject"].lower()
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    deduped = deduped[:limit]
    return {"ok": True, "rows": deduped, "total": len(deduped)}


def blocked_on_survey(*, build_ties: bool = False, samples: int = 0, root=None) -> dict:
    """The originator inbox's Blocked messages by who they wait on.

    Uses the verdicts the dashboard's "Blocked on you" filter uses
    (agent/dashboard/core/inbox_filter.py). ``build_ties`` first rebuilds
    the side file that ties old messages to the followups their wake
    blocked (agent/lib/blocked_notice.py); no inbox file is written.
    ``samples`` adds that many messages from each bucket, spread evenly
    from newest to oldest.
    """
    import datetime as _dt
    from pathlib import Path as _Path

    from agent.dashboard.core import inbox as _core
    from agent.dashboard.core import inbox_filter as _flt
    from agent.lib import blocked_notice as _bn
    from agent.lib.root import resolve_project_root

    root = _Path(root) if root else resolve_project_root()
    d = root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    out: dict = {"ok": True}
    if build_ties:
        ties = _bn.build_ties(root)
        path = _bn.write_ties(root, ties, _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        out["ties_written"] = {"path": str(path), "count": len(ties)}
    notices = _flt._notices(d)
    rows = []
    for p in sorted(d.glob("*.md"), reverse=True):
        row = _core.summarise(p)
        if not _bn.is_blocked(row["subject"]):
            continue
        v = _flt.notice_verdict(row, notices)
        rows.append({"name": row["name"], "from": row["sender"], "subject": row["subject"],
                     "on_you": v.on_you, "basis": v.basis, "waiting_on": list(v.waiting_on)})
    by_basis: dict = {}
    for r in rows:
        key = ("on_you" if r["on_you"] else "not_on_you") + ":" + r["basis"]
        by_basis[key] = by_basis.get(key, 0) + 1
    out.update(blocked=len(rows), on_you=sum(1 for r in rows if r["on_you"]),
               not_on_you=sum(1 for r in rows if not r["on_you"]), by_basis=dict(sorted(by_basis.items())),
               ties=len(notices.ties))
    if samples > 0:
        for key, want in (("samples_on_you", True), ("samples_not_on_you", False)):
            bucket = [r for r in rows if r["on_you"] is want]
            step = max(1, len(bucket) // samples)
            out[key] = bucket[::step][:samples]
    return out
