# @scry.entry
# id: code.voice-ask-track-updates~d65d5e4e
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-asks"
#   - "voice-asks"
#   - "topic:progress-updates"
#   - "progress-updates"
#   - "topic:track-updates"
#   - "track-updates"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The store for track updates on a voice ask: one line a track posts
#   with `reflect ask update <ask_id> "<text>"` when it finishes a unit
#   of work for a directive that carries the ask's ID. Lines are appended
#   to agent/runtime/state/voice-ask-updates.jsonl (append-only, one JSON
#   object per line: id, ask_id, at, track, instance, text), never
#   rewritten, so they attach to an ask that finished long ago and
#   survive a dashboard restart. post_update() refuses an unknown ask, an
#   empty or over-long text (300 characters), a second update on the same
#   ask within 60 seconds, and a thirteenth update on one ask. A
#   delivery marker (voice-ask-updates-spoken.jsonl) records which
#   updates the Overseer has said. The dashboard reads both files to show
#   a "track update" under the ask on /voice and to speak it on a live
#   call. Also: reflect ask update, ask_id, REFLECT_ASK_ID, track
#   progress on a voice ask, interstitial results, post_update,
#   read_updates, MIN_INTERVAL_S, MAX_PER_ASK, MAX_TEXT_CHARS,
#   voice-ask-updates.jsonl, update cap, append-only ask record.
# rationale: >
#   An ask's own fork can write progress, but a track wake runs outside
#   that fork, so its progress had nowhere to land. A sidecar log that
#   the track appends to and the dashboard reads keeps the job store
#   single-writer (the dashboard) and keeps ask records append-only.
# applies: >
#   posting a progress update from a track, changing the update cap,
#   debugging a track update that does not show on /voice, changing what
#   the Overseer says about track updates
# seeded_questions:
#   - "How does a track post progress onto a voice ask?"
#   - "What is the cap on track updates for one ask?"
#   - "Where are track updates for a voice ask stored?"
#   - "reflect ask update command"
#   - "REFLECT_ASK_ID environment variable"
#   - "Why was my ask update refused?"
# depends_on: ["design.voice-ask-progress-updates~9bdd41bd"]
# @scry.entry.end
"""Track updates on voice asks (append-only store, caps, ask lookup)."""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Optional

from agent.lib.root import resolve_project_root

# One update is a short line the Overseer can say in a breath.
MAX_TEXT_CHARS = 300
# The cap in code (originator, 2026-12-20: "one update per finished unit
# of work, never per tool call"): at most one update on an ask a minute,
# and at most this many on one ask.
MIN_INTERVAL_S = 60
MAX_PER_ASK = 12
# The Overseer speaks an update on a live call only when it is no older
# than this; an older one only shows on /voice.
SPEAK_MAX_AGE_S = 15 * 60

UPDATES_NAME = "voice-ask-updates.jsonl"
SPOKEN_NAME = "voice-ask-updates-spoken.jsonl"
NOTED_NAME = "voice-ask-updates-noted.jsonl"
# The voice control session is told of track updates in batches, one
# note after the oldest untold update is this old (an Opus call that
# re-reads the whole session costs the same for one update or five).
# REFLECT_ASK_NOTE_BATCH_S overrides it.
NOTE_BATCH_S = 300
# An update older than this is not told to the session (a dashboard that
# was down, or the first run over an old log, does not flood it).
NOTE_MAX_AGE_S = 60 * 60
JOBS_NAME = "voice-jobs.json"


class Refused(Exception):
    """The update was not posted; the message says why in plain words."""


def _state_dir() -> Path:
    return resolve_project_root() / "agent" / "runtime" / "state"


def updates_file() -> Path:
    """The updates log. REFLECT_ASK_UPDATES_FILE overrides it (tests)."""
    override = os.environ.get("REFLECT_ASK_UPDATES_FILE")
    return Path(override) if override else _state_dir() / UPDATES_NAME


def spoken_file() -> Path:
    """The log of updates the Overseer has said, next to the updates."""
    override = os.environ.get("REFLECT_ASK_UPDATES_FILE")
    if override:
        p = Path(override)
        return p.with_name(p.stem + "-spoken" + p.suffix)
    return _state_dir() / SPOKEN_NAME


def noted_file() -> Path:
    """The log of updates the control session has been told of."""
    override = os.environ.get("REFLECT_ASK_UPDATES_FILE")
    if override:
        p = Path(override)
        return p.with_name(p.stem + "-noted" + p.suffix)
    return _state_dir() / NOTED_NAME


def jobs_file() -> Path:
    """The dashboard's job store, read to check an ask exists."""
    override = os.environ.get("REFLECT_VOICE_JOBS_FILE")
    return Path(override) if override else _state_dir() / JOBS_NAME


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _age_s(iso: str) -> float:
    import calendar
    try:
        return time.time() - calendar.timegm(
            time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return 0.0


def resolve_ask(ask_id: str) -> str:
    """The id of the ask ``ask_id`` belongs to (an addendum's id gives
    its ask's). Raises Refused when the job store holds no such job."""
    ask_id = (ask_id or "").strip()
    if not ask_id:
        raise Refused("No ask id was given.")
    try:
        jobs = json.loads(jobs_file().read_text())
    except (OSError, ValueError):
        jobs = {}
    job = jobs.get(ask_id) if isinstance(jobs, dict) else None
    if not isinstance(job, dict):
        raise Refused(
            f"There is no voice ask {ask_id!r} in the dashboard's store "
            "(asks are kept for a day after they finish). Nothing was "
            "posted; send your normal inbox message as usual.")
    return job.get("parent") or ask_id


def _read(path: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        pass
    return rows


def read_updates(ask_id: Optional[str] = None) -> list[dict]:
    """Every update in the log, oldest first; those of ``ask_id`` only
    when it is given."""
    rows = [r for r in _read(updates_file()) if r.get("id") and r.get("ask_id")]
    if ask_id:
        rows = [r for r in rows if r["ask_id"] == ask_id]
    return rows


_cache: dict = {"key": None, "by_ask": {}}


def updates_by_ask() -> dict[str, list[dict]]:
    """Every ask's updates, oldest first, read again only when the log
    changed (the dashboard asks for this on every poll of every ask)."""
    path = updates_file()
    try:
        st = path.stat()
        key = (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if _cache["key"] != key:
        by_ask: dict[str, list[dict]] = {}
        for row in read_updates():
            by_ask.setdefault(row["ask_id"], []).append(row)
        _cache["key"], _cache["by_ask"] = key, by_ask
    return _cache["by_ask"]


def unspoken(max_age_s: float = SPEAK_MAX_AGE_S) -> list[dict]:
    """Updates the Overseer has not said and that are young enough to
    say on a live call, oldest first."""
    said = spoken_ids()
    rows = [r for rows in updates_by_ask().values() for r in rows
            if r["id"] not in said and _age_s(r.get("at") or "") <= max_age_s]
    rows.sort(key=lambda r: r.get("at") or "")
    return rows


def spoken_ids() -> set[str]:
    """Ids of the updates the Overseer has said."""
    return {r.get("id") for r in _read(spoken_file()) if r.get("id")}


def noted_ids() -> set[str]:
    """Ids of the updates the control session was told of."""
    return {r.get("id") for r in _read(noted_file()) if r.get("id")}


def batch_seconds() -> float:
    try:
        return float(os.environ.get("REFLECT_ASK_NOTE_BATCH_S", NOTE_BATCH_S))
    except ValueError:
        return float(NOTE_BATCH_S)


def unnoted(max_age_s: float = NOTE_MAX_AGE_S) -> list[dict]:
    """Updates the control session has not been told of and that are
    young enough to tell, oldest first."""
    told = noted_ids()
    rows = [r for rows in updates_by_ask().values() for r in rows
            if r["id"] not in told and _age_s(r.get("at") or "") <= max_age_s]
    rows.sort(key=lambda r: r.get("at") or "")
    return rows


def due_for_note() -> list[dict]:
    """The untold updates to put in a note now: all of them, once the
    oldest has waited batch_seconds(); none before."""
    rows = unnoted()
    if not rows:
        return []
    if _age_s(rows[0].get("at") or "") < batch_seconds():
        return []
    return rows


def mark_noted(update_ids: list[str]) -> None:
    """Record that the control session was told of these updates."""
    told = noted_ids()
    for uid in update_ids:
        if uid not in told:
            _append(noted_file(), {"id": uid, "at": _iso_now()})


def _append(path: Path, row: dict) -> None:
    """Append one line. A single write of under a page to a file opened
    for append is not interleaved with another writer's line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def mark_spoken(update_id: str) -> bool:
    """Record that the Overseer said an update. False for an unknown id."""
    if not any(r["id"] == update_id for r in read_updates()):
        return False
    if update_id not in spoken_ids():
        _append(spoken_file(), {"id": update_id, "at": _iso_now()})
    return True


def post_update(ask_id: str, text: str, track: str = "",
                instance: int | str | None = None) -> dict:
    """Append one update to the ask ``ask_id`` and return its record.

    Raises Refused, with the reason, when the ask is unknown, the text
    is empty or over MAX_TEXT_CHARS, the ask got an update less than
    MIN_INTERVAL_S ago, or it already has MAX_PER_ASK updates.
    """
    root = resolve_ask(ask_id)
    text = " ".join((text or "").split())
    if not text:
        raise Refused("The update text is empty.")
    if len(text) > MAX_TEXT_CHARS:
        raise Refused(
            f"The update is {len(text)} characters; the limit is "
            f"{MAX_TEXT_CHARS}. Say it in one short sentence.")
    from agent.lib import secret_redact  # noqa: PLC0415
    try:
        text, _names = secret_redact.redact(text)
    except Exception:  # noqa: BLE001 - redaction must not block a post
        pass
    existing = read_updates(root)
    if len(existing) >= MAX_PER_ASK:
        raise Refused(
            f"This ask already has {MAX_PER_ASK} track updates, the most "
            "one ask takes. Nothing was posted.")
    if existing:
        age = _age_s(existing[-1].get("at") or "")
        if age < MIN_INTERVAL_S:
            raise Refused(
                f"This ask got a track update {int(age)} seconds ago; one "
                f"update a minute at most. Post one update per finished "
                f"unit of work, never per step. Nothing was posted.")
    row = {"id": uuid.uuid4().hex[:8], "ask_id": root, "at": _iso_now(),
           "track": (track or "").strip(), "instance": instance,
           "text": text}
    _append(updates_file(), row)
    return row
