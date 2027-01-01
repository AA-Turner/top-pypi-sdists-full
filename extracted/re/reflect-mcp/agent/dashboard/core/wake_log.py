# @scry.entry
# id: code.dashboard-core-wake-log~c7ce8440
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:wakes", "wakes",
#        "topic:wake-log", "wake-log", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp",
#        "dashboard-core"]
# summary: >
#   A wake's log for the dashboard's read models (React migration unit
#   P5; spec.reflect-dashboard-wakes FR2 to FR4). read_chunk reads
#   complete transcript lines from a byte offset, about 1 MB at a time,
#   and says whether more is waiting; read_from is the legacy form with
#   no limit. parse_line turns one transcript line into structured
#   events (think, say, tool, result, prompt, end) with the legacy cuts
#   (tool input 8000 chars, tool result 6000, prompt 4000). clip and
#   result_text moved here from app.py. wake_channel_posts lists the
#   channel posts that concern one wake (the track's live board and the
#   open topics it is a member of), tagged sent, read or unread from
#   agent/channels/.read_log.jsonl. merge places those posts among the
#   lines of a chunk by time, with the legacy rule: a post at time P
#   goes before the line whose end passes (P - start) / (end - start)
#   of the transcript's bytes. Also: wake log events, transcript.jsonl
#   to events, wake tail cursor, byte offset, channel posts in the wake
#   log, sent read unread, interleave by time.
# rationale: >
#   The React wake page draws events itself (design 5.1), so the log
#   has to leave the server as data, not as HTML. One module keeps the
#   legacy page and /api/v1 on the same reading of a transcript.
# applies: >
#   adding an event kind to the wake log, changing how channel posts
#   are placed in a wake log, changing the wake tail's chunk size,
#   debugging a wake log that stops short or repeats a post
# seeded_questions:
#   - "Where does the dashboard turn a transcript into wake log events?"
#   - "How are channel posts placed in the wake log?"
#   - "How big is one chunk of the wake log tail?"
#   - "wake_log parse_line read_chunk merge"
# @scry.entry.end
# @scry.bind p5 spec.reflect-dashboard-wakes~52d05229#FR2,FR3,FR4
"""A wake's transcript as structured events, and its channel posts."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from agent.dashboard.core import channels as core_channels

CHUNK_BYTES = 1 << 20
TOOL_INPUT_CHARS = 8000
TOOL_RESULT_CHARS = 6000
PROMPT_CHARS = 4000


def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n] + f"\n… ({len(s) - n:,} more chars)"


def result_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict):
                if c.get("type") == "text":
                    parts.append(c.get("text", ""))
                elif c.get("type") == "tool_reference":
                    parts.append(f"[tool {c.get('tool_name')}]")
                elif c.get("type") == "image":
                    parts.append("[image]")
                else:
                    parts.append(json.dumps(c)[:500])
            else:
                parts.append(str(c))
        return "\n".join(parts)
    return "" if content is None else str(content)


def read_from(path: Path, at: int) -> tuple[list[bytes], int]:
    """Complete JSONL lines from byte offset *at*; returns the new offset."""
    try:
        with open(path, "rb") as f:
            f.seek(at)
            data = f.read()
    except OSError:
        return [], at
    cut = data.rfind(b"\n")
    if cut < 0:
        return [], at
    return data[:cut].split(b"\n"), at + cut + 1


def read_chunk(path: Path, at: int, limit: int = CHUNK_BYTES) -> tuple[list[bytes], int, bool]:
    """About ``limit`` bytes of complete lines from offset ``at``:
    (lines, new offset, whether more may be waiting). A line longer
    than the limit is read whole."""
    try:
        with open(path, "rb") as f:
            f.seek(at)
            data = f.read(limit)
            full = len(data) == limit
            while full and b"\n" not in data:
                extra = f.read(limit)
                data += extra
                full = len(extra) == limit
    except OSError:
        return [], at, False
    cut = data.rfind(b"\n")
    if cut < 0:
        return [], at, False
    return data[:cut].split(b"\n"), at + cut + 1, full


def parse_line(raw: bytes) -> list[dict]:
    """The events one transcript line holds. Text of think and say
    events is Markdown, not yet rendered."""
    raw = raw.strip()
    if not raw:
        return []
    try:
        ev = json.loads(raw)
    except ValueError:
        return []
    if not isinstance(ev, dict):
        return []
    typ = ev.get("type")
    data = ev.get("data")
    content = data.get("content") if isinstance(data, dict) else None
    out: list[dict] = []
    if typ == "AssistantMessage" and isinstance(content, list):
        for b in content:
            if not isinstance(b, dict):
                continue
            if "thinking" in b and "text" not in b and "name" not in b:
                t = (b.get("thinking") or "").strip()
                if t:
                    out.append({"kind": "think", "text": t})
            elif "text" in b and "name" not in b:
                if (b.get("text") or "").strip():
                    out.append({"kind": "say", "text": b["text"]})
            elif "name" in b and "input" in b:
                inp = b["input"]
                full = json.dumps(inp, indent=1, ensure_ascii=False) if not isinstance(inp, str) else inp
                prev = str(inp)
                prev = prev[:80] + "…" if len(prev) > 80 else prev
                out.append({"kind": "tool", "name": str(b["name"]), "preview": prev,
                            "body": clip(full, TOOL_INPUT_CHARS)})
    elif typ == "UserMessage" and isinstance(content, list):
        for b in content:
            if isinstance(b, dict) and "tool_use_id" in b:
                txt = result_text(b.get("content"))
                first = (txt.strip().splitlines() or [""])[0][:70]
                out.append({"kind": "result", "first": first, "chars": len(txt),
                            "body": clip(txt, TOOL_RESULT_CHARS), "error": bool(b.get("is_error"))})
    elif typ == "UserMessage" and isinstance(content, str) and content.strip():
        out.append({"kind": "prompt", "body": clip(content, PROMPT_CHARS)})
    elif typ == "ResultMessage":
        d = data if isinstance(data, dict) else {}
        usd = d.get("total_cost_usd")
        out.append({"kind": "end", "usd": float(usd) if isinstance(usd, (int, float)) else None,
                    "turns": d.get("num_turns") or None})
    return out


# ── channel posts that concern one wake (spec FR4) ───────────────────────

def read_log(channels_dir: Path) -> list[dict]:
    """Every entry of agent/channels/.read_log.jsonl: {at, track, instance, channel}."""
    entries: list[dict] = []
    try:
        for line in (channels_dir / ".read_log.jsonl").read_text(errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    except OSError:
        pass
    return entries


def wake_channel_posts(channels_dir: Path, track: str, instance: int,
                       start_ts: float, end_ts: float) -> list[dict]:
    """Channel posts inside a wake's window, oldest first. Each post
    gains _channel_id, _channel_name, _ts and _tag: "sent" (this track
    and instance posted it), "read" (the track read that channel after
    the post arrived, inside the window) or "unread"."""
    all_posts: list[dict] = []
    live_dir = channels_dir / "live" / track
    if live_dir.is_dir():
        for p in core_channels.read_posts(live_dir / "posts.jsonl"):
            p = dict(p)
            p["_channel_id"] = f"live/{track}"
            p["_channel_name"] = track
            all_posts.append(p)
    topics_root = channels_dir / "topics"
    if topics_root.is_dir():
        for slug_dir in sorted(topics_root.iterdir()):
            if not slug_dir.is_dir():
                continue
            try:
                meta = yaml.safe_load((slug_dir / "meta.yaml").read_text()) or {}
            except (OSError, yaml.YAMLError):
                continue
            if not isinstance(meta, dict) or track not in (meta.get("members") or []):
                continue
            if meta.get("closed_at"):
                continue
            channel_name = meta.get("name") or slug_dir.name
            for p in core_channels.read_posts(slug_dir / "posts.jsonl"):
                p = dict(p)
                p["_channel_id"] = f"topics/{slug_dir.name}"
                p["_channel_name"] = channel_name
                all_posts.append(p)

    result: list[dict] = []
    for p in all_posts:
        ts = core_channels.post_ts(p)
        if ts == 0.0 or not (start_ts <= ts <= end_ts):
            continue
        p["_ts"] = ts
        result.append(p)
    if not result:
        return []

    reads_by_channel: dict[str, list[float]] = {}
    for entry in read_log(channels_dir):
        if not isinstance(entry, dict) or entry.get("track") != track:
            continue
        try:
            inst = int(entry.get("instance", 0))
        except (ValueError, TypeError):
            inst = 0
        if inst != instance:
            continue
        entry_ts = core_channels.post_ts(entry)
        if entry_ts == 0.0 or not (start_ts <= entry_ts <= end_ts):
            continue
        reads_by_channel.setdefault(entry.get("channel", ""), []).append(entry_ts)

    for p in result:
        from_track, from_inst = sender_of(p)
        if from_track == track and from_inst == instance:
            p["_tag"] = "sent"
        else:
            read_times = reads_by_channel.get(p["_channel_id"], [])
            p["_tag"] = "read" if any(rt >= p["_ts"] for rt in read_times) else "unread"
    result.sort(key=lambda p: p["_ts"])
    return result


def sender_of(p: dict) -> tuple[str, int]:
    """(track, instance) a post came from; instance 0 when it is not a number."""
    info = p.get("from") if isinstance(p.get("from"), dict) else {}
    try:
        inst = int(info.get("instance", 0))
    except (ValueError, TypeError):
        inst = 0
    return str(info.get("track", "")), inst


def merge(lines: list[bytes], at: int, posts: list[dict], start_ts: float, end_ts: float,
          total: int, final: bool) -> list[dict]:
    """The events of one chunk (lines read from offset ``at``) with the
    wake's channel posts placed among them.

    Transcript lines carry no time, so a post is placed by proportion:
    its threshold is (post time - start) / (end - start) of ``total``
    bytes, and it goes before the line whose end passes that offset.
    Posts whose threshold is at or below ``at`` belong to an earlier
    chunk. ``final`` (the chunk that reaches the end) takes every post
    left. ``total`` and ``end_ts`` must be the same for every chunk of
    one read, or a post could land twice or not at all.
    """
    span = max(end_ts - start_ts, 1.0)
    pending = [((p["_ts"] - start_ts) / span * max(total, 1), p) for p in posts]
    pending = [x for x in pending if at == 0 or x[0] > at]
    out: list[dict] = []
    pos, i = at, 0
    for raw in lines:
        size = len(raw) + 1
        while i < len(pending) and pending[i][0] <= pos + size:
            out.append({"kind": "post", "post": pending[i][1]})
            i += 1
        pos += size
        out.extend(parse_line(raw))
    if final:
        out.extend({"kind": "post", "post": p} for _th, p in pending[i:])
    return out
