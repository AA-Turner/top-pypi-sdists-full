# @scry.entry
# id: code.dashboard-track-settings~96fb9c76
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:tracks", "tracks",
#        "topic:track-settings", "track-settings"]
# summary: >
#   What a track is set to do, for the merged Tracks view (design
#   design.tracks-unified-view~9c2567fa, units U4 and U16):
#   settings() reads a track's config.yaml, schedule folder, wake model
#   picks and wake.md, and purpose_line() is the one line that says what
#   a track is for. Also: track config endpoint, ladder floor, maximum
#   instances, memory cap, scheduled checks count, one-time wake, last
#   model pick, wake.md purpose line.
# rationale: >
#   The profile and the wake.md list show the same purpose line, so one
#   function reads it.
# applies: >
#   showing a track's settings, changing the wake.md purpose line,
#   adding a field to GET /api/v1/tracks/{track}/config
# seeded_questions:
#   - "Where does GET /api/v1/tracks/{track}/config read from?"
#   - "How is a track's purpose line taken from wake.md?"
#   - "purpose_line wake.md first sentence"
# @scry.entry.end
# @scry.bind u4-core design.tracks-unified-view~9c2567fa#U4 track settings read model
"""A track's settings and its purpose line."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml

PICKS = Path("state") / "wake-model-picks.jsonl"
PURPOSE_MAX = 200


def purpose_line(wake_md: Path) -> str | None:
    """The first sentence of the first prose paragraph of ``wake_md``,
    as plain text; None when there is no file or no prose."""
    try:
        text = Path(wake_md).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"<!--.*?(-->|\Z)", "\n", text, flags=re.S)
    text = re.sub(r"^(```|~~~).*?(^\1[^\n]*$|\Z)", "\n", text, flags=re.S | re.M)
    for block in re.split(r"\n\s*\n", text):
        lines = [ln.strip() for ln in block.strip().splitlines()]
        # A heading may sit directly above its paragraph.
        while lines and lines[0].startswith("#"):
            lines.pop(0)
        if not lines or re.match(r"([-*+>|]\s|\d+[.)]\s|\||---|===)", lines[0]):
            continue
        para = " ".join(lines)
        para = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", para)
        para = re.sub(r"(\*\*|__|`)(.+?)\1", r"\2", para)
        para = re.sub(r"(?<!\w)([*_])(?!\s)(.+?)(?<!\s)\1(?!\w)", r"\2", para)
        # A full stop ends the sentence when a capital or the end follows,
        # so "e.g. this" does not.
        end = re.search(r"[.!?](?=\s+[A-Z]|$)", para)
        sentence = para[:end.end()] if end else para
        if len(sentence) > PURPOSE_MAX:
            sentence = sentence[:PURPOSE_MAX].rsplit(" ", 1)[0] + "..."
        return sentence
    return None


def _config(track_dir: Path) -> dict:
    try:
        data = yaml.safe_load((track_dir / "config.yaml").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def schedule_files(track_dir: Path) -> list[Path]:
    return sorted((track_dir / "schedule").glob("*.yaml"))


def pick_files(track_dir: Path) -> list[Path]:
    """Each instance keeps its own picks."""
    files = [track_dir / PICKS, *sorted(track_dir.glob(f".instances/*/{PICKS}"))]
    return [f for f in files if f.is_file()]


def one_time_wake(track_dir: Path) -> dict | None:
    """The soonest enabled schedule that names one date: a cron whose
    minute, hour, day and month are all single numbers. Reflect has no
    one-shot schedule, so this is how a one-time wake is written."""
    from agent.cli.ops.schedule import _compute_next_fire, _scheduler_verdict

    soonest: tuple[datetime, str] | None = None
    for path in schedule_files(track_dir):
        data, _refused = _scheduler_verdict(path)
        if not data or not data.get("enabled", True):
            continue
        fields = str(data.get("cron", "")).split()
        if len(fields) != 5 or not all(f.isdigit() for f in fields[:4]):
            continue
        if "check" in data:  # due from its last check, not its last message
            from agent.lib.schedule_check_run import effective_last_run

            data = {**data, "last_fired_at": effective_last_run(path, data)}
        at = _compute_next_fire(data)
        if at and (soonest is None or at < soonest[0]):
            soonest = (at, path.stem)
    if soonest is None:
        return None
    return {"id": soonest[1], "at": soonest[0].strftime("%Y-%m-%dT%H:%M:%SZ")}


def last_pick(track_dir: Path) -> dict | None:
    """The newest wake model pick of any instance of the track."""
    newest: dict | None = None
    for path in pick_files(track_dir):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue
        for line in reversed(lines):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                if newest is None or str(rec.get("at", "")) > str(newest.get("at", "")):
                    newest = rec
                break
    if newest is None:
        return None
    instance = newest.get("instance")
    return {
        "chosen": _text(newest.get("chosen")),
        "ran_on": _text(newest.get("ran_on")),
        "configured": _text(newest.get("configured")),
        "at": _text(newest.get("at")),
        "instance": instance if type(instance) is int else None,
    }


def settings(track_dir: Path) -> dict:
    """The settings of one track. A value the track does not set is None."""
    cfg = _config(track_dir)
    ladder = cfg.get("model_ladder")
    instances = cfg.get("max_instances")
    return {
        "model": _text(cfg.get("model")),
        "ladder_floor": _text(ladder.get("floor")) if isinstance(ladder, dict) else None,
        "max_instances": instances if type(instances) is int else None,
        "memory_cap": _text(cfg.get("memory_max")),
        "scheduled_checks": len(schedule_files(track_dir)),
        "one_time_wake": one_time_wake(track_dir),
        "last_pick": last_pick(track_dir),
        "purpose": purpose_line(track_dir / "wake.md"),
    }


def wake_file(track_dir: Path) -> dict:
    """One row of the wake.md list: the purpose line, size and last change."""
    path = track_dir / "wake.md"
    try:
        st = path.stat()
    except OSError:
        return {"purpose": None, "size": None, "modified": None, "missing": True}
    return {
        "purpose": purpose_line(path),
        "size": st.st_size,
        "modified": datetime.fromtimestamp(st.st_mtime, timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "missing": False,
    }


def input_paths(track_dir: Path) -> list[Path]:
    """Every file settings() reads, for the route's ETag."""
    return [track_dir / "config.yaml", track_dir / "wake.md", track_dir / "schedule",
            *schedule_files(track_dir), *pick_files(track_dir)]
