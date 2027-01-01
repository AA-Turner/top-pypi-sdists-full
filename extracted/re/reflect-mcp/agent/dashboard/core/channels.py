# @scry.entry
# id: code.dashboard-core-channels~c26fe435
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:channels", "channels",
#        "topic:react-migration", "react-migration", "topic:read-model",
#        "read-model", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard's channels read model, moved out of app.py and
#   channels_page.py for React migration unit P9
#   (spec.reflect-dashboard-channels~4d9475a4 FR1 to FR4). read_posts(path)
#   reads one posts.jsonl (public, for other read models). all_channels(dir)
#   lists every live board and topic with its posts oldest first, sorted
#   open with posts, open and empty, closed; each channel is cached until
#   its posts.jsonl or meta.yaml changes (mtime and size), so a poll costs
#   two stats a channel. Also here: the grouping window, page size and
#   stamp cap, show_headsup_tag (tag heads-up posts only when under half),
#   sender, avatar_class, initial_window (last 50, or 20 above a ?post=
#   target), stamps (epoch seconds of track posts for per-browser unread
#   counts), track_description (first sentence of a track's wake.md
#   summary), channel_desc, instances_posted and fingerprint for ETags.
#   Also: channels read model, _all_channels_data, read_posts_jsonl,
#   posts.jsonl cache, channel unread stamps, heads-up outlier rule.
# rationale: >
#   The legacy /channels page and /api/v1/channels read the same model, so
#   C and T1 show the same channels, posts and unread counts.
# applies: >
#   changing what the channels list or a channel's posts contain, reading
#   channel posts from another dashboard read model, debugging a stale
#   channel list, changing the heads-up tag rule or the unread stamps
# seeded_questions:
#   - "Where is the dashboard's channels read model?"
#   - "How do I read a channel's posts.jsonl from the dashboard?"
#   - "Why does the channels list not re-read every posts file on each poll?"
#   - "all_channels read_posts core channels"
# @scry.entry.end
# @scry.bind p9-core spec.reflect-dashboard-channels~4d9475a4#FR1,FR2,FR3,FR4
"""Channels read model (spec.reflect-dashboard-channels FR1 to FR4)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from agent.lib.channels import _iso_to_unix, is_originator_post

GROUP_WINDOW_S = 600   # same sender within 10 minutes shares one header
PAGE_SIZE = 50         # posts per first window and per load-older page
POST_CONTEXT = 20      # posts above a ?post= target in the first window
STAMP_CAP = 200        # newest post stamps per channel sent for unread counts

# channel dir -> (stat key, channel dict). Callers must not change a
# channel dict or its posts: both are shared between calls.
_cache: dict[str, tuple[tuple, dict]] = {}
# wake.md path -> (stat key, description)
_desc_cache: dict[str, tuple[tuple, str]] = {}


def post_ts(p: dict) -> float:
    """A post's time as Unix seconds; 0.0 when its stamp does not parse."""
    return _iso_to_unix(p.get("at", ""))


def read_posts(path: Path) -> list[dict]:
    """Read a posts.jsonl, skipping blank lines and bad JSON."""
    posts: list[dict] = []
    try:
        for line in path.read_text(errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                posts.append(row)
    except OSError:
        pass
    return posts


def _stat(p: Path) -> tuple:
    try:
        st = p.stat()
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return ()


def _build(d: Path, kind: str) -> dict:
    meta: dict = {}
    if kind == "topic":
        try:
            meta = yaml.safe_load((d / "meta.yaml").read_text()) or {}
        except (OSError, yaml.YAMLError):
            meta = {}
        if not isinstance(meta, dict):
            meta = {}
    cid = f"{'live' if kind == 'live' else 'topics'}/{d.name}"
    name = d.name if kind == "live" else (meta.get("name") or d.name)
    closed = bool(meta.get("closed_at"))
    posts = read_posts(d / "posts.jsonl")
    for p in posts:
        p["_channel_id"] = cid
        p["_channel_type"] = kind
        p["_channel_name"] = name
        if kind == "topic":
            p["_channel_closed"] = closed
    posts.sort(key=post_ts)
    return {
        "id": cid, "name": str(name), "type": kind, "closed": closed,
        "purpose": str(meta.get("purpose") or ""),
        "members": list(meta.get("members") or []),
        "posts": posts, "post_count": len(posts),
        "last_at": max((post_ts(p) for p in posts), default=0.0),
    }


def _channel(d: Path, kind: str) -> dict:
    key = (_stat(d / "posts.jsonl"), _stat(d / "meta.yaml") if kind == "topic" else ())
    hit = _cache.get(str(d))
    if hit and hit[0] == key:
        return hit[1]
    ch = _build(d, kind)
    _cache[str(d)] = (key, ch)
    return ch


def _dirs(channels_dir: Path) -> list[tuple[Path, str]]:
    out: list[tuple[Path, str]] = []
    for sub, kind in (("live", "live"), ("topics", "topic")):
        root = channels_dir / sub
        if root.is_dir():
            out.extend((d, kind) for d in sorted(root.iterdir()) if d.is_dir())
    return out


def all_channels(channels_dir: Path) -> list[dict]:
    """Every live board and topic channel.

    Each dict: id, name, type (live|topic), closed, purpose, members,
    posts (oldest first), post_count, last_at (Unix float, 0 if none).
    Sorted: open with posts (newest first), open and empty, closed.
    """
    channels = [_channel(d, kind) for d, kind in _dirs(channels_dir)]

    def order(ch: dict) -> tuple:
        if ch["closed"]:
            return (2, -ch["last_at"])
        if not ch["post_count"]:
            return (1, 0.0)
        return (0, -ch["last_at"])

    channels.sort(key=order)
    return channels


def fingerprint(channels_dir: Path) -> str:
    """Cheap: changes when a channel appears or any posts or meta file changes."""
    parts = []
    for d, kind in _dirs(channels_dir):
        parts.append(f"{kind}/{d.name}:{_stat(d / 'posts.jsonl')}:"
                     f"{_stat(d / 'meta.yaml') if kind == 'topic' else ''}")
    return "|".join(parts)


def track_names(tracks_dir: Path) -> list[str]:
    """The name of every track folder."""
    try:
        return sorted(d.name for d in tracks_dir.iterdir()
                      if d.is_dir() and not d.is_symlink())
    except OSError:
        return []


def of_tracks(ch: dict, tracks: list[str]) -> bool:
    """True when a channel belongs with one of ``tracks``: it is the live
    board of one, or a topic channel that one is a member of or has
    posted in."""
    if ch["type"] == "live":
        return ch["name"] in tracks
    if any(m in tracks for m in ch["members"]):
        return True
    return any(sender(p)[0] in tracks for p in ch["posts"])


def channel_by_id(channels: list[dict], cid: str) -> dict | None:
    return next((ch for ch in channels if ch["id"] == cid), None)


def default_channel(channels: list[dict]) -> dict | None:
    """The most recently active channel (what opens without ?c=)."""
    return next((ch for ch in channels if ch["post_count"]), None)


def sender(p: dict) -> tuple[str, int]:
    f = p.get("from") or {}
    try:
        inst = int(f.get("instance") or 0)
    except (TypeError, ValueError):
        inst = 0
    return str(f.get("track") or "?"), inst


def avatar_class(ch_type: str, track: str, inst: int) -> int:
    """One of six avatar colours: by instance on a live board, else by sender."""
    if ch_type == "live":
        return inst % 6
    return sum(ord(c) for c in f"{track}#{inst}") % 6


def show_headsup_tag(posts: list[dict]) -> bool:
    """Tag heads-up posts only when they are outliers (under half)."""
    track_posts = [p for p in posts if not is_originator_post(p)]
    hu = sum(1 for p in track_posts if p.get("heads_up"))
    return hu * 2 < len(track_posts)


def instances_posted(ch: dict) -> int:
    """Distinct instances that posted (originator posts are not counted)."""
    return len({sender(p)[1] for p in ch["posts"] if not is_originator_post(p)})


def member_names(ch: dict) -> list[str]:
    """Who is on a channel, for its Members tab: a topic's member tracks;
    a live board's instances that posted, as "track #n", busiest first."""
    if ch["type"] != "live":
        return [str(m) for m in ch["members"]]
    counts: dict[tuple[str, int], int] = {}
    for p in ch["posts"]:
        if not is_originator_post(p):
            k = sender(p)
            counts[k] = counts.get(k, 0) + 1
    return [f"{t} #{i}" for (t, i), _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def initial_window(ch: dict, post_at: str) -> tuple[int, int]:
    n = len(ch["posts"])
    if post_at:
        for i, p in enumerate(ch["posts"]):
            if p.get("at") == post_at:
                return max(0, i - POST_CONTEXT), n
    return max(0, n - PAGE_SIZE), n


def channel_stamps(ch: dict) -> list[int]:
    """Epoch seconds of a channel's newest track posts (for unread)."""
    ts = [int(post_ts(p)) for p in ch["posts"] if not is_originator_post(p)]
    return ts[-STAMP_CAP:]


def stamps(channels: list[dict]) -> dict[str, list[int]]:
    """Per channel, epoch seconds of recent track posts (for unread)."""
    out: dict[str, list[int]] = {}
    for c in channels:
        ts = channel_stamps(c)
        if ts:
            out[c["id"]] = ts
    return out


def track_description(tracks_dir: Path, track: str) -> str:
    """First sentence of the track's wake.md marker summary."""
    path = tracks_dir / track / "wake.md"
    key = _stat(path)
    hit = _desc_cache.get(str(path))
    if hit and hit[0] == key:
        return hit[1]
    desc = _read_description(path)
    _desc_cache[str(path)] = (key, desc)
    return desc


def _read_description(path: Path) -> str:
    try:
        head = path.read_text(encoding="utf-8")[:6000]
    except (OSError, UnicodeDecodeError):
        return ""
    m = re.search(r"^summary:\s*>?-?\s*\n((?:[ \t]+.*\n?)+)", head, re.M)
    if not m:
        return ""
    text = " ".join(line.strip() for line in m.group(1).splitlines()).strip()
    text = text.split(" Also:")[0].strip()
    first = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
    return first[:240]


def channel_desc(ch: dict, tracks_dir: Path) -> str:
    """The header's one-line description: a topic's purpose, a track's summary."""
    if ch["type"] == "topic":
        return ch.get("purpose") or ""
    return track_description(tracks_dir, ch["name"])
