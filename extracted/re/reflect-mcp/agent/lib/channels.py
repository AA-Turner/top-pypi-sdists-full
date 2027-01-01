"""Track channels v2 — core library.

Implements the filesystem-backed inter-track message board described in
design.track-channels-v2~a528b513.

Public API
----------
channel_post(channel_id, body, heads_up=False) -> str
    Append a post.  Returns the post's `at` timestamp.  A post to
    live/{track} makes the board when the track exists and has none.
channel_read(channel_id, since=None, limit=20) -> list[dict]
    Read posts from a channel.
channel_create(slug, name, members=None) -> str
    Create a topic channel.  Returns channel_id.
channel_close(channel_id, action="close") -> dict
    Close or reopen a topic channel.
channel_members(channel_id, action="list", *, track=None) -> dict
    Manage member list.
provision_live_board(track_name, channels_root=None) -> bool
    Create live/{track_name}/posts.jsonl for one track (idempotent).
    Returns True when newly created, False when already present.
    Called by create_track() so every new track has a live board.
    With no channels_root the board goes to this project's
    agent/channels.
channels_root_for_tracks_dir(tracks_dir) -> Path | None
    The agent/channels directory of the project that owns tracks_dir,
    or None when tracks_dir is not a project's agent/runtime/tracks.
collect_notices(track, instance) -> Collected
    The mid-wake notice for one running instance: the posts above its
    shown mark on the channels its track is a member of.  No SDK call
    and no write.  Called from wake.py's asyncio polling task.
collect_pending_notices(track, instance) -> str | None
    The text of collect_notices, or None.
collect_catchup(track, instance, start_marks=None) -> Collected
    The '## Channel updates' briefing section for one instance: the
    posts above its shown mark.  No write.  Called at briefing time (C3).
confirm_shown(collected, track, instance, wake_id, surface, delivered)
    Called by the wake after it handed a Collected text to the session:
    moves the instance's marks and writes .notice_log.jsonl.
auto_close_idle_channels() -> list[str]
    Auto-close topic channels where every member track has had >= 2
    wakes since the channel's last post (C2).  Returns list of
    channel_ids that were newly closed.  Called from dispatch.py.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agent.lib.root import resolve_project_root


# ── Constants ────────────────────────────────────────────────────────────────

BODY_MAX_BYTES = 2 * 1024          # 2 KB hard limit per post
PREVIEW_MAX_CHARS = 120            # preview chars in notices and catch-up


def _channels_root() -> Path:
    return resolve_project_root() / "agent" / "channels"


def _tracks_root() -> Path:
    return resolve_project_root() / "agent" / "runtime" / "tracks"


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def _preview(body: str) -> str:
    if len(body) <= PREVIEW_MAX_CHARS:
        return body
    return body[:PREVIEW_MAX_CHARS].rstrip() + "…"


# ── channel_id helpers ────────────────────────────────────────────────────────

_CHANNEL_ID_RE = re.compile(r"^(live|topics)/[A-Za-z0-9][A-Za-z0-9._-]*$")


def _is_channel_id(channel_id: str) -> bool:
    """True for ``live/<name>`` or ``topics/<name>`` where ``<name>`` is
    one plain path component: it starts with a letter or digit, holds
    only letters, digits, ``.``, ``_`` and ``-``, and has no ``..``."""
    # fullmatch, not match: with match the pattern's ``$`` also accepts
    # an id that ends in a newline ("topics/name\n").
    return bool(_CHANNEL_ID_RE.fullmatch(channel_id or "")) and ".." not in channel_id


def track_name_error(name: object) -> Optional[str]:
    """None when a track may be made under *name*, else the message
    that says why not.

    A track may be made under a name only when the id of its live
    board, ``live/<name>``, is one the channel id check accepts.  The
    functions that make a track call this, so the rule for a track
    name and the rule for a channel id are one rule and cannot drift
    apart (originator decision 2026-12-17, design.track-channels-v2).
    """
    if isinstance(name, str) and _is_channel_id("live/" + name):
        return None
    return (
        f"Invalid track name {name!r}. A track name starts with a "
        "letter or digit and holds only letters, digits, '.', '_' "
        "and '-', with no '..'."
    )


def _resolve_channel_path(channel_id: str) -> Path:
    """Return the directory for a channel_id.

    channel_id must be one of:
      live/{track}       → agent/channels/live/{track}/
      topics/{slug}      → agent/channels/topics/{slug}/

    Leading and trailing ``/`` are dropped first.  Any other id raises
    ValueError before a file is touched: an id with a path separator
    in the name, ``.`` or ``..`` would resolve to a directory that is
    not a channel (``live/..`` is agent/channels itself).  Every
    function that reads or writes a channel by id calls this first.
    """
    stripped = (channel_id or "").strip("/")
    if not _is_channel_id(stripped):
        raise ValueError(
            f"Invalid channel_id {channel_id!r}. "
            "Must be 'live/<track>' or 'topics/<slug>', where the name "
            "starts with a letter or digit and holds only letters, "
            "digits, '.', '_' and '-', with no '..'."
        )
    kind, name = stripped.split("/", 1)
    return _channels_root() / kind / name


def _posts_path(channel_dir: Path) -> Path:
    return channel_dir / "posts.jsonl"


def _meta_path(channel_dir: Path) -> Path:
    return channel_dir / "meta.yaml"


# ── Posting ───────────────────────────────────────────────────────────────────

def _read_wake_lock(track: str, instance: Optional[int] = None) -> dict:
    """Read the wake lock to get sender identity.

    Returns {"track": ..., "instance": ...} or {"track": track, "instance": 0}
    as a fallback.
    """
    tracks_dir = _tracks_root()
    lock_candidates: list[Path] = []
    if instance is not None:
        lock_candidates.append(
            tracks_dir / track / ".instances" / str(instance) / "wake.lock"
        )
    lock_candidates.append(tracks_dir / track / "wake.lock")
    for lp in lock_candidates:
        if lp.is_file():
            try:
                data = json.loads(lp.read_text())
                # wake.lock may hold a bare PID (integer) written by wake.py /
                # tick.py instead of a JSON object.  json.loads("296\n") returns
                # 296 (int), not a dict, so .get() would raise AttributeError.
                # Treat any non-dict parse result the same as a missing key —
                # fall through to the env fallback.
                if not isinstance(data, dict):
                    continue
                return {
                    "track": data.get("track", track),
                    "instance": data.get("instance", 0),
                }
            except (json.JSONDecodeError, OSError):
                pass
    # Fallback: infer from env
    env_track = os.environ.get("REFLECT_TRACK", track)
    env_instance_raw = os.environ.get("REFLECT_INSTANCE", "0")
    try:
        env_instance = int(env_instance_raw)
    except ValueError:
        env_instance = 0
    return {"track": env_track, "instance": env_instance}


def channel_post(
    channel_id: str,
    body: str,
    heads_up: bool = False,
) -> str:
    """Append a post to a channel.

    The sender identity is read from the wake lock (C7 — the posting
    track cannot set it).  Returns the ISO timestamp of the new post.

    A live board exists for every track: a post to ``live/<name>`` that
    finds no board makes it when ``<name>`` is a track of this project
    (see _ensure_live_board).

    Raises ValueError if body exceeds 2 KB, if a topic channel does not
    exist, or if ``live/<name>`` names no track.
    """
    body_bytes = body.encode("utf-8")
    if len(body_bytes) > BODY_MAX_BYTES:
        raise ValueError(
            f"Post body too large ({len(body_bytes)} bytes; max {BODY_MAX_BYTES})."
        )
    channel_dir = _resolve_channel_path(channel_id)
    posts = _posts_path(channel_dir)
    if not channel_dir.is_dir():
        _ensure_live_board(channel_id, _channels_root())

    # Read sender from wake lock (env-sourced fallback if lock absent)
    env_track = os.environ.get("REFLECT_TRACK", "")
    env_inst_raw = os.environ.get("REFLECT_INSTANCE", "0")
    try:
        env_inst = int(env_inst_raw)
    except ValueError:
        env_inst = 0
    sender = _read_wake_lock(env_track or "unknown", env_inst)

    at = _now_iso()
    record: dict = {
        "at": at,
        "from": sender,
        "body": body,
        "heads_up": bool(heads_up),
    }

    with open(posts, "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)

    return at


ORIGINATOR = "originator"


def originator_post(
    channel_id: str, body: str, channels_root: Optional[Path] = None
) -> dict:
    """Append a post from the originator (the dashboard composer).

    The record is append-only like any track post, with
    ``from = {"track": "originator"}``.  Running wakes get it through
    collect_pending_notices at their next turn boundary; sleeping tracks
    get it in their next briefing (collect_catchup).  Both format
    originator posts as carrying inbox weight.

    A post to ``live/<name>`` that finds no board makes it when
    ``<name>`` is a track of the project that owns the channels root,
    as channel_post does.

    Raises ValueError on an invalid channel id, an empty or oversized
    body, a topic channel that does not exist, or a ``live/<name>`` that
    names no track.  Returns the written record.
    """
    return system_post(channel_id, body, ORIGINATOR, channels_root,
                       heads_up=False)


def system_post(
    channel_id: str,
    body: str,
    sender: str,
    channels_root: Optional[Path] = None,
    heads_up: bool = True,
) -> dict:
    """Append a post that no wake wrote: the originator's composer or a
    runtime step (``sender`` is its name).  channel_post reads the sender
    from a wake lock; these writers have none.  Raises as originator_post
    does."""
    if not _is_channel_id(channel_id):
        raise ValueError(f"Invalid channel_id {channel_id!r}.")
    body = (body or "").strip()
    if not body:
        raise ValueError("Post body is empty.")
    if len(body.encode("utf-8")) > BODY_MAX_BYTES:
        raise ValueError(f"Post body too large (max {BODY_MAX_BYTES} bytes).")
    root = channels_root or _channels_root()
    channel_dir = root / channel_id
    if not channel_dir.is_dir():
        _ensure_live_board(channel_id, root)
    record = {
        "at": _now_iso(),
        "from": {"track": sender},
        "body": body,
        "heads_up": heads_up,
    }
    with open(_posts_path(channel_dir), "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
    return record


def is_originator_post(post: dict) -> bool:
    return (post.get("from") or {}).get("track") == ORIGINATOR


ORIGINATOR_WEIGHT_RULE = (
    "A post from the originator carries the same weight as an inbox "
    "message: do what it asks, or file a followup before this wake ends "
    "(wake.md Entry 0004: consumed is not done)."
)


# ── Reading ───────────────────────────────────────────────────────────────────

def channel_read(
    channel_id: str,
    since: Optional[str] = None,
    limit: int = 20,
) -> list[dict]:
    """Read posts from a channel.

    since   — ISO timestamp.  Only posts at or after this timestamp are
              returned.  None returns the most recent `limit` posts.
    limit   — max posts to return (capped at 100).

    Appends a line to .read_log.jsonl (best-effort; non-fatal on error).
    """
    limit = min(limit, 100)
    channel_dir = _resolve_channel_path(channel_id)
    posts_file = _posts_path(channel_dir)
    if not posts_file.is_file():
        return []

    # Read all posts; apply since filter; take last limit
    posts: list[dict] = []
    for line in posts_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            post = json.loads(line)
        except json.JSONDecodeError:
            continue
        if since is not None and post.get("at", "") < since:
            continue
        posts.append(post)

    result = posts[-limit:]

    # Append to read log (best-effort)
    _append_read_log(channel_id)

    return result


def _append_read_log(channel_id: str) -> None:
    try:
        log = _channels_root() / ".read_log.jsonl"
        entry = {
            "at": _now_iso(),
            "track": os.environ.get("REFLECT_TRACK", ""),
            "instance": int(os.environ.get("REFLECT_INSTANCE", "0")),
            "channel": channel_id,
        }
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


# ── Creating ──────────────────────────────────────────────────────────────────

def channel_create(
    slug: str,
    name: str,
    members: Optional[list[str]] = None,
    purpose: Optional[str] = None,
) -> str:
    """Create a topic channel.

    Returns the channel_id ("topics/{slug}").
    Raises ValueError, before any directory is made, unless
    ``topics/<slug>`` is an id the channel id check accepts
    (``_is_channel_id``): every other channel function refuses such an
    id, so a channel made under it could not be posted to, read, closed
    or listed.  Raises ValueError as well when the channel exists.

    purpose: one-line description of the coordination goal — what live
    information tracks share here (e.g. "coordinate worktree handoff for
    X" or "unblock each other during Y research sprint"). Not a
    deliverable description.
    """
    if not isinstance(slug, str) or not _is_channel_id("topics/" + slug):
        raise ValueError(
            f"Invalid slug {slug!r}. "
            "A slug starts with a letter or digit and holds only letters, "
            "digits, '.', '_' and '-', with no '..'."
        )
    channel_id = f"topics/{slug}"
    channel_dir = _channels_root() / "topics" / slug
    if channel_dir.is_dir():
        raise ValueError(f"Channel {channel_id!r} already exists.")

    creator = os.environ.get("REFLECT_TRACK", "unknown")
    all_members = list(members or [])
    if creator not in all_members:
        all_members.insert(0, creator)

    channel_dir.mkdir(parents=True, exist_ok=True)
    at = _now_iso()
    meta = {
        "slug": slug,
        "name": name,
        "purpose": purpose or "",
        "creator": creator,
        "created_at": at,
        "members": all_members,
        # The line count of posts.jsonl when each track became a member:
        # where an instance of that track with no shown mark starts.
        "member_from": {member: 0 for member in all_members},
        "closed_at": None,
    }
    _write_meta(channel_dir, meta)
    _posts_path(channel_dir).touch()
    return channel_id


# ── Closing / reopening ───────────────────────────────────────────────────────

def channel_close(channel_id: str, action: str = "close") -> dict:
    """Close or reopen a topic channel.

    action="close"  — set closed_at.  Idempotent.
    action="reopen" — clear closed_at.  Only if caller was in members
                      at close time (we check the current member list
                      as a reasonable proxy).

    Live boards cannot be closed (they have no meta.yaml).
    """
    if not channel_id.startswith("topics/"):
        return {"ok": False, "error": "Only topic channels can be closed."}
    channel_dir = _resolve_channel_path(channel_id)
    if not channel_dir.is_dir():
        return {"ok": False, "error": f"Channel {channel_id!r} not found."}
    meta = _read_meta(channel_dir)
    if meta is None:
        return {"ok": False, "error": "meta.yaml missing."}

    caller = os.environ.get("REFLECT_TRACK", "")

    if action == "close":
        if meta.get("closed_at"):
            return {"ok": True, "already_closed": True}
        meta["closed_at"] = _now_iso()
        _write_meta(channel_dir, meta)
        return {"ok": True, "closed_at": meta["closed_at"]}

    elif action == "reopen":
        if not meta.get("closed_at"):
            return {"ok": True, "already_open": True}
        if caller and caller not in meta.get("members", []):
            return {
                "ok": False,
                "error": "Only a member may reopen a closed channel.",
            }
        meta["closed_at"] = None
        _write_meta(channel_dir, meta)
        return {"ok": True, "reopened": True}

    return {"ok": False, "error": f"Unknown action {action!r}."}


# ── Members ───────────────────────────────────────────────────────────────────

def channel_members(
    channel_id: str,
    action: str = "list",
    *,
    track: Optional[str] = None,
) -> dict:
    """Manage or query topic channel membership.

    action="list"  — return current member list.
    action="join"  — add caller (or track if supplied) to members, and
                     record in ``member_from`` the line count posts.jsonl
                     has now: its instances are shown the posts made
                     after it joined.  A join by a member changes nothing.
    action="leave" — remove caller (or track if supplied) from members.

    Live boards always return ok; join/leave are no-ops (membership is
    implicit for live boards).

    Raises ValueError for an id that _resolve_channel_path refuses.
    """
    channel_dir = _resolve_channel_path(channel_id)
    if channel_id.strip("/").startswith("live/"):
        if action == "list":
            # Live board membership is implicit — the calling track is always
            # a member.  Return the track name from the channel_id.
            live_track = channel_dir.name
            return {"ok": True, "members": [live_track], "note": "implicit"}
        return {"ok": True, "note": "join/leave are no-ops on live boards"}

    if not channel_dir.is_dir():
        return {"ok": False, "error": f"Channel {channel_id!r} not found."}
    meta = _read_meta(channel_dir)
    if meta is None:
        return {"ok": False, "error": "meta.yaml missing."}

    actor = track or os.environ.get("REFLECT_TRACK", "")
    members: list[str] = meta.get("members", [])

    if action == "list":
        return {"ok": True, "members": members}

    elif action == "join":
        if actor and actor not in members:
            members.append(actor)
            meta["members"] = members
            member_from = meta.get("member_from")
            if not isinstance(member_from, dict):
                member_from = {}
            member_from[actor] = len(_read_post_lines(_posts_path(channel_dir)))
            meta["member_from"] = member_from
            _write_meta(channel_dir, meta)
        return {"ok": True, "members": members}

    elif action == "leave":
        if actor in members:
            members.remove(actor)
            meta["members"] = members
            _write_meta(channel_dir, meta)
        return {"ok": True, "members": members}

    return {"ok": False, "error": f"Unknown action {action!r}."}


# ── Live boards ───────────────────────────────────────────────────────────────

def channels_root_for_tracks_dir(tracks_dir: Path) -> Optional[Path]:
    """Return the channels root of the project that owns *tracks_dir*.

    A project keeps its tracks in ``<root>/agent/runtime/tracks`` and its
    channels in ``<root>/agent/channels``.  When *tracks_dir* has that shape
    the answer is ``<root>/agent/channels``.  When it does not (a bare
    directory, as tests pass), no project owns it and the answer is None:
    there is no channels directory a reader of that tracks directory
    would look in.
    """
    tracks_dir = Path(tracks_dir)
    if tracks_dir.parts[-3:] == ("agent", "runtime", "tracks"):
        return tracks_dir.parents[1] / "channels"
    return None


def provision_live_board(
    track_name: str, channels_root: Optional[Path] = None
) -> bool:
    """Create agent/channels/live/{track_name}/posts.jsonl for one track.

    *channels_root* is the ``agent/channels`` directory to create the board
    in; None means this project's (the default for a real track).

    Idempotent: safe to call when the board already exists.
    Returns True if the board was newly created, False if it already existed.
    """
    live_dir = (channels_root if channels_root is not None else _channels_root()) / "live"
    board_dir = live_dir / track_name
    posts = board_dir / "posts.jsonl"
    if board_dir.exists() and posts.exists():
        return False
    board_dir.mkdir(parents=True, exist_ok=True)
    posts.touch()
    return True


_TRACK_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _live_track_exists(name: str, channels_root: Path) -> bool:
    """True when *name* is a track of the project that owns *channels_root*.

    The project keeps its channels in ``<root>/agent/channels`` and its
    tracks in ``<root>/agent/runtime/tracks``, so the tracks directory is
    found from the channels root and never from another project.  A track
    is a directory there that holds a ``wake.md`` file.  A name that is
    not one plain path component (a separator, ``..``) names no track.
    """
    if not _TRACK_NAME_RE.match(name or "") or ".." in name:
        return False
    tracks_dir = Path(channels_root).parent / "runtime" / "tracks"
    return (tracks_dir / name / "wake.md").is_file()


def _ensure_live_board(channel_id: str, channels_root: Path) -> None:
    """Make the board of ``live/<name>`` for a post that found none.

    Called by the two posting functions when the channel directory does
    not exist.  For ``live/<name>`` where ``<name>`` is a track, the
    board is made as provision_live_board makes it.  In every other case
    the post is refused with ValueError and nothing is created: a topic
    channel is made only by channel_create, and a live board only for a
    track that exists.
    """
    kind, _, name = channel_id.strip("/").partition("/")
    if kind != "live":
        raise ValueError(
            f"Channel {channel_id!r} does not exist. "
            "Create it first with channel_create()."
        )
    if not _live_track_exists(name, channels_root):
        raise ValueError(
            f"Channel {channel_id!r} does not exist: there is no track "
            f"{name!r} (no agent/runtime/tracks/{name}/wake.md)."
        )
    provision_live_board(name, channels_root=channels_root)


# ── meta.yaml helpers ─────────────────────────────────────────────────────────

def _read_meta(channel_dir: Path) -> Optional[dict]:
    mp = _meta_path(channel_dir)
    if not mp.is_file():
        return None
    try:
        import yaml  # type: ignore
        return yaml.safe_load(mp.read_text(encoding="utf-8")) or {}
    except Exception:
        return None


def _write_meta(channel_dir: Path, meta: dict) -> None:
    import yaml  # type: ignore
    mp = _meta_path(channel_dir)
    mp.write_text(yaml.safe_dump(meta, default_flow_style=False, sort_keys=False), encoding="utf-8")


# ── The shown mark ────────────────────────────────────────────────────────────
#
# One mark per channel and reader (a reader is one instance of one member
# track): the number of lines of the channel's posts.jsonl that this
# instance has been shown or has passed over.  A line is owed to the
# instance when its number is above the mark.  The briefing catch-up and
# the mid-wake poll both read from the mark and from nothing else.
# A reader with no mark starts at the end of a live board, and on a topic
# channel at the line count the channel had when its track became a
# member (meta.yaml member_from).
# Collecting writes nothing; the wake moves the mark with confirm_shown
# when its model has answered a request that held the text (HandOvers,
# rules M14 to M17).
# Design: design.track-channels-v2~a528b513, "Amended 2026-12-17
# (architect n2): one mark per channel and instance", rules M1 to M13.

@dataclass
class ChannelRead:
    """What one collection read from one channel for one reader."""

    channel_id: str
    channel_dir: Path
    first_line: int            # the first line owed: the mark, plus one
    last_line: int             # the line count that was read
    stored: Optional[int]      # the mark file's value; None when there is none
    shown: int = 0             # posts put into the text


@dataclass
class Collected:
    """The text of one hand-over and what was read to build it.

    ``text`` is empty when there is nothing to show.  ``channels`` can
    still hold lines to pass over (the reader's own posts, lines that are
    not posts, a channel that has no mark yet).
    """

    text: str = ""
    channels: list[ChannelRead] = field(default_factory=list)

    def start_marks(self) -> dict[str, int]:
        """The mark each channel was read from, by channel id."""
        return {c.channel_id: c.first_line - 1 for c in self.channels}

    def moves_a_mark(self) -> bool:
        return any(c.stored != c.last_line for c in self.channels)


def _mark_path(channel_dir: Path, track: str, instance: int) -> Path:
    return channel_dir / f".shown_{track}_{int(instance)}"


def _read_mark(channel_dir: Path, track: str, instance: int) -> Optional[int]:
    """The reader's mark for a channel, or None when it has none."""
    try:
        value = int(
            _mark_path(channel_dir, track, instance)
            .read_text(encoding="utf-8")
            .strip()
        )
    except (OSError, ValueError):
        return None
    return max(value, 0)


def _write_mark(
    channel_dir: Path, track: str, instance: int, line_count: int
) -> None:
    """Write the mark (write-then-rename).  Only confirm_shown calls this."""
    path = _mark_path(channel_dir, track, instance)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(f"{int(line_count)}\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


def _read_post_lines(posts_file: Path) -> list[Optional[dict]]:
    """One entry per complete line of posts.jsonl, in file order.

    Only a line that ends in a newline is counted: a post still being
    written is not there yet.  A line that is not a post (blank, not
    JSON, not an object) is None; it has a number and is passed over.
    """
    try:
        raw = posts_file.read_bytes()
    except OSError:
        return []
    entries: list[Optional[dict]] = []
    for chunk in raw.split(b"\n")[:-1]:
        try:
            post = json.loads(chunk.decode("utf-8"))
        except ValueError:
            post = None
        entries.append(post if isinstance(post, dict) else None)
    return entries


def _is_own_post(post: dict, track: str, instance: int) -> bool:
    sender = post.get("from")
    if not isinstance(sender, dict) or sender.get("track") != track:
        return False
    try:
        return int(sender.get("instance", 0)) == int(instance)
    except (TypeError, ValueError):
        return False


def _read_owed(
    channel_id: str,
    channel_dir: Path,
    track: str,
    instance: int,
    start_mark: Optional[int] = None,
    member_from: Optional[int] = None,
    handed: Optional[int] = None,
) -> tuple[ChannelRead, list[dict]]:
    """The posts of one channel owed to one reader.  Writes nothing.

    A reader with no mark starts at the end of the file, and a mark above
    the line count counts as the line count: both show nothing.
    ``member_from`` is, for a topic channel, the line count the channel
    had when the reader's track became a member (None when the meta holds
    none, and for a live board): a reader with no mark starts there, and
    so does a reader whose mark is below it (its track left and joined
    again).  ``start_mark`` reads from that line count in place of the
    mark file (a second session of one wake, see collect_catchup).
    ``handed`` is the last line this session was already handed (rule
    M15): the read starts there when it is above the mark, so a session
    is handed a post once while the mark waits for the model's answer.
    The reader's own posts are left out.
    """
    lines = _read_post_lines(_posts_path(channel_dir))
    count = len(lines)
    stored = _read_mark(channel_dir, track, instance)
    mark = stored if start_mark is None else start_mark
    if member_from is not None and (mark is None or member_from > mark):
        mark = member_from
    if handed is not None and mark is not None and handed > mark:
        mark = handed
    if mark is None or mark > count:
        mark = count
    posts = [
        post
        for post in lines[mark:]
        if post is not None and not _is_own_post(post, track, instance)
    ]
    read = ChannelRead(
        channel_id=channel_id,
        channel_dir=channel_dir,
        first_line=mark + 1,
        last_line=count,
        stored=stored,
    )
    return read, posts


def confirm_shown(
    collected: Collected,
    track: str,
    instance: int,
    wake_id: str,
    surface: str,
    delivered: bool = True,
) -> None:
    """Record one hand-over.  Called by the reader's own wake, after it.

    ``delivered`` True: the model answered a request that held the text
    (rule M14; HandOvers decides when), or there was no text and the
    lines are only passed over.  Each channel's mark is set to the line
    count that was read.  False: the marks stay, and the posts are owed
    again at the next poll or the next briefing.

    Either way, each channel with at least one post in the text gets one
    line in agent/channels/.notice_log.jsonl.  ``surface`` is
    ``briefing`` or ``notice``.
    """
    if delivered:
        for read in collected.channels:
            if read.stored != read.last_line:
                _write_mark(read.channel_dir, track, instance, read.last_line)
    shown = [read for read in collected.channels if read.shown > 0]
    if not shown:
        return
    try:
        at = _now_iso()
        with open(
            _channels_root() / ".notice_log.jsonl", "a", encoding="utf-8"
        ) as fh:
            for read in shown:
                fh.write(
                    json.dumps(
                        {
                            "at": at,
                            "track": track,
                            "instance": int(instance),
                            "wake_id": wake_id,
                            "channel": read.channel_id,
                            "surface": surface,
                            "first_line": read.first_line,
                            "last_line": read.last_line,
                            "shown": read.shown,
                            "delivered": bool(delivered),
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
    except OSError:
        pass


# ── Hand-overs waiting for the model's answer ─────────────────────────────────
#
# Design: design.track-channels-v2~a528b513, "Amended 2026-12-17T19:20Z
# (architect n2): a mark moves when the model has answered", rules M14
# to M17.  A call that takes the text (client.connect, client.query)
# returns when the SDK has it, not when a model read it, so a mark moves
# when the session's messages show that the model answered a request
# that held the text.

@dataclass
class _Waiting:
    """One hand-over with text that the model has not answered yet."""

    collected: Collected           # the text and the channels it showed posts of
    surface: str                   # "briefing" or "notice"
    # A notice reaches the model with the next tool result or the next
    # turn: True once a message that ends a tool call or a turn came
    # after the hand-over.  A briefing is the session's first request.
    boundary: bool = False
    # Lines passed over on a channel of this hand-over while it waited
    # (channel id to line count); the mark moves over them with it.
    pass_to: dict[str, int] = field(default_factory=dict)


class HandOvers:
    """The channel hand-overs of one session of one wake (M14 to M17).

    The wake makes one per session.  It collects notices through it,
    tells it of each hand-over, of each message the session gives that
    ends a tool call or a turn (``boundary``) or is an answer of the
    model (``answered``), and of the session's end (``end``).  Nothing
    here is on disk: a second session starts with a new one.

    A mark moves only through confirm_shown, and only in these cases:
    the model answered the hand-over; or lines with nothing to show
    were passed over on a channel that has no hand-over waiting.
    """

    def __init__(self, track: str, instance: int, wake_id: str = "") -> None:
        self.track = track
        self.instance = int(instance)
        self.wake_id = wake_id
        self._waiting: list[_Waiting] = []
        # The last line handed to this session, by channel id (M15).
        self._handed: dict[str, int] = {}

    def waiting(self) -> int:
        """How many hand-overs wait for an answer."""
        return len(self._waiting)

    def collect_notices(self) -> Collected:
        """collect_notices from the larger of the mark and the handed line."""
        return collect_notices(self.track, self.instance, handed=self._handed)

    def handed_over(self, collected: Collected, surface: str) -> None:
        """The call that took ``collected`` returned without error.

        Channels with posts in the text wait for the answer.  Channels
        with nothing to show are passed over (M13) under rule M17.  A
        collection with no text only passes lines over.
        """
        shown = [r for r in collected.channels if r.shown > 0]
        rest = [r for r in collected.channels if r.shown <= 0]
        if collected.text and shown:
            self._waiting.append(
                _Waiting(Collected(text=collected.text, channels=shown), surface)
            )
        else:
            rest = list(collected.channels)
        for read in rest:
            self._pass_over(read)
        for read in collected.channels:
            if read.last_line > self._handed.get(read.channel_id, 0):
                self._handed[read.channel_id] = read.last_line

    def _pass_over(self, read: ChannelRead) -> None:
        if read.stored == read.last_line:
            return
        for waiting in reversed(self._waiting):
            if any(r.channel_id == read.channel_id
                   for r in waiting.collected.channels):
                # M17: the mark may not move past the waiting hand-over.
                if read.last_line > waiting.pass_to.get(read.channel_id, 0):
                    waiting.pass_to[read.channel_id] = read.last_line
                return
        confirm_shown(
            Collected(channels=[read]), self.track, self.instance,
            self.wake_id, "notice", delivered=True,
        )

    def failed(self, collected: Collected, surface: str) -> None:
        """The call that should take ``collected`` raised: the marks
        stay, the hand-over is logged with ``delivered: false`` and the
        same lines are collected again."""
        confirm_shown(
            collected, self.track, self.instance, self.wake_id, surface,
            delivered=False,
        )

    def boundary(self) -> None:
        """The session gave a message that ends a tool call or a turn."""
        for waiting in self._waiting:
            if waiting.surface == "notice":
                waiting.boundary = True

    def answered(self) -> None:
        """The session gave an assistant message of the model, no error.

        Settles the briefing, and each notice that had its boundary: the
        marks move and the log gets its ``delivered: true`` lines.
        """
        still: list[_Waiting] = []
        for waiting in self._waiting:
            if still or not (waiting.surface == "briefing" or waiting.boundary):
                still.append(waiting)       # in order: none settles past one that waits
                continue
            confirm_shown(
                waiting.collected, self.track, self.instance, self.wake_id,
                waiting.surface, delivered=True,
            )
            for read in waiting.collected.channels:
                to = waiting.pass_to.get(read.channel_id, 0)
                if to > read.last_line:
                    confirm_shown(
                        Collected(channels=[ChannelRead(
                            channel_id=read.channel_id,
                            channel_dir=read.channel_dir,
                            first_line=read.last_line + 1,
                            last_line=to,
                            stored=read.last_line,
                        )]),
                        self.track, self.instance, self.wake_id,
                        waiting.surface, delivered=True,
                    )
        self._waiting = still

    def end(self) -> None:
        """The session ended (M16): what still waits was not answered.

        Its marks stay, it is logged once with ``delivered: false`` and
        the posts are owed at the next briefing.
        """
        waiting, self._waiting = self._waiting, []
        self._handed = {}
        for item in waiting:
            confirm_shown(
                item.collected, self.track, self.instance, self.wake_id,
                item.surface, delivered=False,
            )


# ── Notice collection ─────────────────────────────────────────────────────────

def collect_notices(
    track: str, instance: int, handed: Optional[dict[str, int]] = None
) -> Collected:
    """Collect the mid-wake notice for one running instance.

    No SDK calls and no writes.  For each channel the track is a member
    of, reads the posts above this instance's mark and formats them:
    an originator post gets its own notice with the full body, ahead of
    every other; a heads-up post gets its own notice (C6, never merged);
    routine posts on one channel are merged into one notice.

    ``handed`` (channel id to line count) is what this session was
    already handed and has not answered yet; a channel is read from the
    larger of its mark and that line (rule M15).

    A wake collects through HandOvers.collect_notices, hands ``text`` to
    its session and tells the HandOvers, which moves the marks when the
    model has answered (rules M14 to M17).

    Design: design.track-channels-v2~a528b513 §Notice injection mechanism.
    """
    collected = Collected()
    channels_root = _channels_root()
    if not channels_root.is_dir():
        return collected

    originator_notices: list[str] = []
    heads_up_notices: list[str] = []
    routine_notices: list[str] = []

    for channel_id, channel_dir, member_from in _get_member_channels(
        track, channels_root
    ):
        read, posts = _read_owed(
            channel_id, channel_dir, track, instance, member_from=member_from,
            handed=(handed or {}).get(channel_id),
        )
        read.shown = len(posts)
        collected.channels.append(read)

        for post in posts:
            if is_originator_post(post):
                originator_notices.append(
                    _format_originator_notice(channel_id, post)
                )
        posts = [p for p in posts if not is_originator_post(p)]

        for post in posts:
            if post.get("heads_up"):
                heads_up_notices.append(
                    _format_headsup_notice(channel_id, post)
                )
        routine = [p for p in posts if not p.get("heads_up")]
        if routine:
            routine_notices.append(_format_routine_notice(channel_id, routine))

    collected.text = "\n\n".join(
        originator_notices + heads_up_notices + routine_notices
    )
    return collected


def collect_pending_notices(track: str, instance: int) -> Optional[str]:
    """The text of collect_notices, or None when there is nothing to show.

    Writes nothing: calling it twice returns the same text.
    """
    return collect_notices(track, instance).text or None


def _format_originator_notice(channel_id: str, post: dict) -> str:
    at = post.get("at", "?")
    time_part = at.split("T")[1].replace("-", ":").rstrip("Z") if "T" in at else at
    return (
        f"FROM THE ORIGINATOR on {channel_id}, {time_part} UTC.\n"
        f"{ORIGINATOR_WEIGHT_RULE}\n"
        f"Message:\n{post.get('body', '')}"
    )


def _get_member_channels(
    track: str, channels_root: Path
) -> list[tuple[str, Path, Optional[int]]]:
    """Return (channel_id, channel_dir, member_from) for each channel the
    given track is a member of.

    ``member_from`` is the line count a topic channel had when the track
    became a member (meta.yaml ``member_from``), or None: for a live
    board, and for a topic channel whose meta holds no number for it.
    """
    result: list[tuple[str, Path, Optional[int]]] = []

    # Live board — always a member
    live_dir = channels_root / "live" / track
    if live_dir.is_dir() and _posts_path(live_dir).is_file():
        result.append((f"live/{track}", live_dir, None))

    # Topic channels — explicit member list
    topics_dir = channels_root / "topics"
    if topics_dir.is_dir():
        for topic_dir in sorted(topics_dir.iterdir()):
            if not topic_dir.is_dir():
                continue
            meta = _read_meta(topic_dir)
            if meta is None:
                continue
            if meta.get("closed_at"):
                continue  # Skip closed channels
            if track in meta.get("members", []):
                slug = topic_dir.name
                member_from = (meta.get("member_from") or {}).get(track)
                if isinstance(member_from, bool) or not isinstance(
                    member_from, int
                ):
                    member_from = None
                result.append((f"topics/{slug}", topic_dir, member_from))

    return result


def _format_headsup_notice(channel_id: str, post: dict) -> str:
    sender = post.get("from", {})
    track_name = sender.get("track", "?")
    inst = sender.get("instance", 0)
    at = post.get("at", "?")
    # Time only for compactness in notice
    time_part = at.split("T")[1].replace("-", ":").rstrip("Z") if "T" in at else at
    preview = _preview(post.get("body", ""))
    return (
        f"HEADS-UP on {channel_id}: time-sensitive, may affect your work.\n"
        f"Still no action necessary. Read it if you want.\n"
        f"From: {track_name} #{inst}, {time_part}\n"
        f'Preview: "{preview}"\n'
        f'Read it: channel_read("{channel_id}", since="{at}")'
    )


# ── Briefing catch-up ─────────────────────────────────────────────────────────

CATCHUP_PER_CHANNEL_CAP = 20
CATCHUP_TOTAL_CAP = 50
CATCHUP_HEADING = "## Channel updates (posts you have not been shown yet)"


def _date_time(at: str) -> str:
    """'2026-12-17T16-52-31Z' as '2026-12-17 16:52:31'."""
    if "T" not in at:
        return at
    date, time_part = at.split("T", 1)
    return f"{date} {time_part.replace('-', ':').rstrip('Z')}"


def collect_catchup(
    track: str,
    instance: int,
    start_marks: Optional[dict[str, int]] = None,
) -> Collected:
    """Build the 'Channel updates' briefing section for one instance.

    Called at briefing time.  No writes.  Lists the posts above this
    instance's mark on each channel the track is a member of: up to 20
    per channel and 50 in all (the most recent kept, the skipped count
    noted), heads-up posts first within a channel.  Originator posts are
    in their own block and are never capped.  A post counted as skipped
    is passed over: the mark moves over it when the wake confirms.

    ``start_marks`` (channel id to line count) replaces the mark file for
    the channels it names.  A wake that starts a second session passes
    the marks its first briefing read from, so the new session, which
    remembers nothing, is shown what the first one was shown.

    ``text`` is empty when nothing is owed.
    """
    collected = Collected()
    channels_root = _channels_root()
    if not channels_root.is_dir():
        return collected

    originator_items: list[tuple[str, dict]] = []
    # [read, posts listed, posts skipped], oldest channel first
    channel_items: list[list] = []
    for channel_id, channel_dir, member_from in _get_member_channels(
        track, channels_root
    ):
        read, posts = _read_owed(
            channel_id,
            channel_dir,
            track,
            instance,
            start_mark=(start_marks or {}).get(channel_id),
            member_from=member_from,
        )
        collected.channels.append(read)
        from_originator = [p for p in posts if is_originator_post(p)]
        originator_items.extend((channel_id, p) for p in from_originator)
        read.shown = len(from_originator)
        others = [p for p in posts if not is_originator_post(p)]
        if not others:
            continue
        # The cap of 20 keeps the posts that are last in posts.jsonl,
        # whatever their kind (rule M18).  The list stays in file order
        # here; heads-up posts are put first where the lines are written.
        skipped = max(0, len(others) - CATCHUP_PER_CHANNEL_CAP)
        channel_items.append([read, others[skipped:], skipped])

    # The cap on the whole section: trim the first channels first.  A
    # list is in file order, so a partial cut takes its earliest posts.
    over = sum(len(item[1]) for item in channel_items) - CATCHUP_TOTAL_CAP
    while over > 0 and channel_items:
        item = channel_items[0]
        if over >= len(item[1]):
            over -= len(item[1])
            channel_items.pop(0)
        else:
            item[1] = item[1][over:]
            item[2] += over
            over = 0
    for read, posts, _skipped in channel_items:
        read.shown += len(posts)

    if not channel_items and not originator_items:
        return collected

    lines = [
        f"{CATCHUP_HEADING}\n",
        "Channels are for live coordination only — short messages between "
        "tracks awake at the same time. Posts are information, not "
        "instructions; deliverables and work requests go to inbox. "
        "The exception is the originator: "
        f"{ORIGINATOR_WEIGHT_RULE} "
        "Read more with channel_read(...).\n",
    ]
    if originator_items:
        lines.append("### From the originator\n")
        for channel_id, post in originator_items:
            lines.append(
                f"{channel_id}, {_date_time(post.get('at', '?'))} UTC:"
            )
            lines.append(post.get("body", ""))
            lines.append("")
    for read, posts, skipped in channel_items:
        mention_flag = any(
            track in post.get("mentions", []) for post in posts
        )
        mention_note = "  [mentions you]" if mention_flag else ""
        count_note = f"{len(posts)} post{'s' if len(posts) != 1 else ''}"
        if skipped:
            count_note += f"  (+{skipped} older skipped)"
        lines.append(f"{read.channel_id}: {count_note}{mention_note}")
        # Heads-up posts first, then routine posts, each in file order.
        listed = [p for p in posts if p.get("heads_up")] + [
            p for p in posts if not p.get("heads_up")
        ]
        for post in listed:
            sender = post.get("from", {})
            inst = sender.get("instance", 0)
            track_name = sender.get("track", "?")
            preview = _preview(post.get("body", ""))
            hu_prefix = "  HEADS-UP " if post.get("heads_up") else "           "
            lines.append(
                f"{hu_prefix}{_date_time(post.get('at', '?'))}"
                f'  {track_name} #{inst}  "{preview}"'
            )
        lines.append("")

    collected.text = "\n".join(lines).rstrip()
    return collected


def _format_routine_notice(channel_id: str, posts: list[dict]) -> str:
    n = len(posts)
    if n == 1:
        post = posts[0]
        sender = post.get("from", {})
        track_name = sender.get("track", "?")
        inst = sender.get("instance", 0)
        at = post.get("at", "?")
        time_part = at.split("T")[1].replace("-", ":").rstrip("Z") if "T" in at else at
        preview = _preview(post.get("body", ""))
        return (
            f"New post on {channel_id}.\n"
            f"Not urgent, no action necessary. Read it if you want.\n"
            f"From: {track_name} #{inst}, {time_part}\n"
            f'Preview: "{preview}"\n'
            f'Read it: channel_read("{channel_id}", since="{at}")'
        )
    else:
        first_at = posts[0].get("at", "?")
        lines = [
            f"{n} new posts on {channel_id} since your last notice.",
            "Not urgent, no action necessary. Read them if you want.",
        ]
        for post in posts[-3:]:  # Show last 3 in merged notice
            sender = post.get("from", {})
            inst = sender.get("instance", 0)
            at = post.get("at", "?")
            time_part = at.split("T")[1].replace("-", ":").rstrip("Z") if "T" in at else at
            preview = _preview(post.get("body", ""))
            lines.append(f'  {time_part}  #{inst}   "{preview}"')
        lines.append(f'Read them: channel_read("{channel_id}", since="{first_at}")')
        return "\n".join(lines)


# ── Auto-close idle channels (C2) ────────────────────────────────────────────

def _iso_to_unix(iso: str) -> float:
    """Convert ISO timestamp '2026-12-12T07-00-00Z' to Unix timestamp.

    Channel posts use dashes in the time part (HH-MM-SS).
    Returns 0.0 on parse failure.
    """
    try:
        s = iso.rstrip("Z")
        if "T" in s:
            date_part, time_part = s.split("T", 1)
            time_colon = time_part.replace("-", ":")
            s = f"{date_part}T{time_colon}"
        dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
        dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0


def _last_wake_unix(track_name: str) -> Optional[float]:
    """Return the most recent last-wake.timestamp (float) for a track.

    Checks the track-level file and all instance-level files; returns
    the maximum (most recent) value.  Returns None if no file exists.
    """
    tracks_dir = _tracks_root()
    track_dir = tracks_dir / track_name
    if not track_dir.is_dir():
        return None

    best: Optional[float] = None

    def _read_ts(path: Path) -> Optional[float]:
        if path.is_file():
            try:
                return float(path.read_text(encoding="utf-8").strip())
            except (ValueError, OSError):
                return None
        return None

    ts = _read_ts(track_dir / "last-wake.timestamp")
    if ts is not None:
        best = ts if (best is None or ts > best) else best

    instances_dir = track_dir / ".instances"
    if instances_dir.is_dir():
        for inst_dir in instances_dir.iterdir():
            if inst_dir.is_dir():
                ts = _read_ts(inst_dir / "last-wake.timestamp")
                if ts is not None:
                    best = ts if (best is None or ts > best) else best

    return best


def _load_auto_close_state(path: Path) -> dict:
    """Load the per-channel auto-close state file (best-effort)."""
    if not path.is_file():
        return {}
    try:
        import yaml  # type: ignore
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def _save_auto_close_state(path: Path, state: dict) -> None:
    """Write the per-channel auto-close state file (best-effort)."""
    try:
        import yaml  # type: ignore
        path.write_text(
            yaml.safe_dump(state, default_flow_style=False, sort_keys=False),
            encoding="utf-8",
        )
    except Exception:
        pass


def _auto_close_check_channel(channel_dir: Path) -> bool:
    """Check one topic channel for auto-close eligibility.

    Returns True if the channel was newly closed this call.

    C2 logic:
    - Skip if already closed or has no posts.
    - Maintain per-member wake counts in .auto_close_state.yaml.
    - On each call: if the member's last-wake.timestamp is newer than
      the last post and has changed since the previous check, increment
      that member's wake_count.
    - If every member's wake_count >= 2, set closed_at.
    - Reset counts when a new post arrives (last_post_at changes).
    """
    meta = _read_meta(channel_dir)
    if meta is None or meta.get("closed_at"):
        return False

    members: list[str] = meta.get("members", [])
    if not members:
        return False

    # Find last post's `at` timestamp
    posts_file = _posts_path(channel_dir)
    if not posts_file.is_file():
        return False

    last_post_at: Optional[str] = None
    for line in posts_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            post = json.loads(line)
            last_post_at = post.get("at")
        except json.JSONDecodeError:
            continue

    if not last_post_at:
        return False  # No posts yet — never auto-close an empty channel

    last_post_unix = _iso_to_unix(last_post_at)
    if last_post_unix <= 0:
        return False

    state_path = channel_dir / ".auto_close_state.yaml"
    state = _load_auto_close_state(state_path)

    # Reset counters whenever a new post has arrived since last check
    if state.get("last_post_at") != last_post_at:
        state = {"last_post_at": last_post_at, "members": {}}

    member_state: dict = state.setdefault("members", {})

    all_qualify = True
    for track_name in members:
        current_ts = _last_wake_unix(track_name)
        if current_ts is None:
            # Track has never woken — cannot qualify
            all_qualify = False
            continue

        entry = member_state.get(track_name, {})
        last_seen = float(entry.get("last_seen", 0.0))
        wake_count = int(entry.get("wake_count", 0))

        # A new wake happened if: current_ts changed AND is after last post
        if current_ts > last_post_unix and current_ts != last_seen:
            wake_count += 1
            last_seen = current_ts

        member_state[track_name] = {
            "last_seen": last_seen,
            "wake_count": wake_count,
        }

        if wake_count < 2:
            all_qualify = False

    # Persist updated state before deciding to close
    _save_auto_close_state(state_path, state)

    if all_qualify:
        meta["closed_at"] = _now_iso()
        _write_meta(channel_dir, meta)
        return True

    return False


def auto_close_idle_channels() -> list[str]:
    """Auto-close topic channels where every member had >= 2 wakes after
    the channel's last post (C2 — design.track-channels-v2~a528b513).

    Called from dispatch.py on each tick.  Returns a list of channel_ids
    that were newly auto-closed.  Errors on individual channels are
    swallowed so a bad channel never stalls the dispatcher.
    """
    topics_dir = _channels_root() / "topics"
    if not topics_dir.is_dir():
        return []

    closed: list[str] = []
    for topic_dir in sorted(topics_dir.iterdir()):
        if not topic_dir.is_dir():
            continue
        try:
            if _auto_close_check_channel(topic_dir):
                closed.append(f"topics/{topic_dir.name}")
        except Exception:
            pass  # Never block dispatcher on channel errors

    return closed
