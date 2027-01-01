# @scry.entry
# id: code.voice-running-wakes~2bbaa17f
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:running-wakes", "running-wakes", "scope:dashboard",
#        "dashboard", "overseer"]
# summary: >
#   The Overseer's running_wakes tool: a read-only answer to "what's
#   running", "what's the status of running instances" and "what is
#   <track> working on", with no ask to reflect. It calls
#   agent.cli.ops.wake.list_running_wakes, the same walk the MCP wake
#   status action uses, so there is one copy of the instance walk. One
#   short line per live wake: track, instance, how long it has run, its
#   focus and its latest progress line. An optional track argument
#   narrows it; when nothing runs it says so. Also: running_wakes tool,
#   what's running, what instances are running, status of running
#   instances, what is the track doing, voice_running_wakes,
#   list_running_wakes, Overseer quick status, no ask_reflect.
# rationale: >
#   The originator asked a voice call "what's running?" often and every
#   such question became an ask to reflect that took about a minute; the
#   status is already on disk, so the Overseer reads it directly.
# applies: >
#   changing what the Overseer says about running wakes, adding a field
#   to the running_wakes tool, debugging an empty or wrong "what's
#   running" answer
# seeded_questions:
#   - "How does the Overseer say what is running?"
#   - "What does the running_wakes voice tool return?"
#   - "running_wakes tool track argument"
# @scry.entry.end
"""The Overseer's ``running_wakes`` tool: which wakes are live, and on what.

Read only. The rows come from ``agent.cli.ops.wake.list_running_wakes``,
the function behind the MCP ``wake status`` action. Nothing is written.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

MAX_LISTED = 40
MAX_FIELD = 160


def _clean(value) -> str:
    return " ".join(str(value or "").split())


def _cut(text: str, limit: int = MAX_FIELD) -> str:
    text = _clean(text)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def spoken_duration(secs: Optional[int]) -> str:
    """"45 seconds", "12 minutes", "2 hours 5 minutes"; "an unknown time"."""
    if secs is None:
        return "an unknown time"
    secs = max(0, int(secs))
    if secs < 90:
        return f"{secs} seconds"
    mins = secs // 60
    if mins < 120:
        return f"{mins} minutes"
    hours, rest = divmod(mins, 60)
    return f"{hours} hours" + (f" {rest} minutes" if rest else "")


def _name(row: dict) -> str:
    inst = row.get("instance")
    return row["track"] if inst is None else f"{row['track']} instance {inst}"


def _line(row: dict) -> str:
    parts = [f"{_name(row)}, running {spoken_duration(row.get('runtime_secs'))}"]
    if row.get("state") in ("paused", "blocked"):
        parts[0] += f" ({row['state']})"
    focus = _cut(row.get("focus") or "")
    parts.append(f"focus: {focus}" if focus else "no focus set")
    progress = _cut(row.get("progress_summary") or "", 120)
    if progress:
        parts.append(f"latest: {progress}")
    return "; ".join(parts) + "."


def answer(rows: list[dict], track: str = "") -> dict:
    """{text, count, track, wakes} for the live-wake ``rows``, narrowed to
    ``track`` when it is given. ``text`` is a head line and then one line per wake."""
    track = _clean(track)
    if track:
        rows = [r for r in rows if r["track"] == track]
    shown = rows[:MAX_LISTED]
    wakes = [{
        "track": r["track"], "instance": r.get("instance"),
        "wake_id": r.get("wake_id"), "state": r.get("state"),
        "running_for": spoken_duration(r.get("runtime_secs")),
        "runtime_secs": r.get("runtime_secs"),
        "focus": r.get("focus"), "latest_progress": r.get("progress_summary"),
    } for r in shown]
    if not rows:
        text = (f"No wake of {track} is running." if track
                else "Nothing is running right now.")
        return {"text": text, "count": 0, "track": track or None, "wakes": []}
    n = len(rows)
    head = (f"{n} wake{'' if n == 1 else 's'} of {track} "
            f"{'is' if n == 1 else 'are'} running." if track
            else f"{n} wake{'' if n == 1 else 's'} "
                 f"{'is' if n == 1 else 'are'} running.")
    lines = [_line(r) for r in shown]
    if n > len(shown):
        lines.append(f"{n - len(shown)} more not listed.")
    return {"text": "\n".join([head] + lines), "count": n,
            "track": track or None, "wakes": wakes}


def for_user(root: Path, user: str = "", track: str = "",
             tracks_dir: Optional[Path] = None) -> dict:
    """``answer`` for the live wakes under ``root``. ``tracks_dir`` is for
    tests."""
    from agent.cli.ops.wake import list_running_wakes  # noqa: PLC0415
    td = tracks_dir or Path(root) / "agent" / "runtime" / "tracks"
    return answer(list_running_wakes(td), track)
