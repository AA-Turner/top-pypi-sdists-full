# @scry.entry
# id: code.dashboard-core-wake-timeline~908ad6c4
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:wakes", "wakes",
#        "topic:wake-timeline", "wake-timeline", "topic:heat-strip",
#        "heat-strip", "scope:reflect-mcp", "reflect-mcp", "dashboard-core"]
# summary: >
#   The read model of the Wakes page's Timeline view (the heat strip the
#   originator picked on 2026-12-17). timeline(model, picked, range_key)
#   gives every wake that ran inside the window (1h, 3h, 24h or 7d,
#   ending now): the ended wakes from every wakes.tsv and the wakes
#   running now from the track folders. One wake is a row of nine
#   values: wake id, index of its track, instance, start, end (None
#   while it runs), slept cleanly, turns, cost in cents, and whether it
#   is a start that did no work (it cost nothing and ended without a
#   sleep call). Each track carries its max_instances from config.yaml.
#   The page counts the wakes running at once from these rows; the
#   server does no drawing. Also: wake timeline data, wakes over time,
#   wakes at once, concurrency, overlap, no-work start, failed start,
#   max_instances, GET /api/v1/wakes/timeline.
# rationale: >
#   The Wakes list shows 40 wakes a page and cannot show when wakes
#   overlapped. The timeline needs every wake of the window in one
#   answer, in a compact form, with the wakes still running.
# applies: >
#   changing what the wake timeline shows, adding a range to it,
#   changing the rule for a start that did no work, debugging a wake
#   missing from the timeline
# seeded_questions:
#   - "Where does the wake timeline get its data?"
#   - "What counts as a start that did no work?"
#   - "wake timeline read model rows"
#   - "How does the dashboard read a track's max_instances?"
# @scry.entry.end
"""The wakes of a time window, for the Wakes page's Timeline view."""
from __future__ import annotations

import re
import time
from pathlib import Path

import yaml

from agent.dashboard.core import tracks as core_tracks
from agent.lib import wake_id as _wid

# The windows the view offers, in seconds. Every window ends now.
RANGES: dict[str, int] = {"1h": 3600, "3h": 3 * 3600, "24h": 86400, "7d": 7 * 86400}
DEFAULT_RANGE = "24h"
_INSTANCE = re.compile(r"(?:_n|-n)(\d+)$")
_config_cache: dict[Path, tuple[float, int]] = {}


def instance_of(wake: str) -> int:
    """The instance a wake id names; 0 for an id that names none."""
    parsed = _wid.parse(wake)
    if parsed and parsed.instance is not None:
        return int(parsed.instance)
    m = _INSTANCE.search(wake)
    return int(m.group(1)) if m else 0


def max_instances(track_dir: Path | None) -> int:
    """max_instances of a track's config.yaml as it is now; 1 when the
    track has no folder, no config or no such key."""
    if track_dir is None:
        return 1
    cfg = track_dir / "config.yaml"
    try:
        mtime = cfg.stat().st_mtime
    except OSError:
        return 1
    hit = _config_cache.get(cfg)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        value = int((yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}).get("max_instances", 1))
    except Exception:  # noqa: BLE001  (a config that does not parse counts as 1)
        value = 1
    value = max(1, value)
    _config_cache[cfg] = (mtime, value)
    return value


def _int(raw: object) -> int:
    try:
        return int(raw or 0)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return 0


def is_no_work(cost_usd: float, slept: bool) -> bool:
    """A start that did no work: it cost nothing and ended without a
    sleep call. The duration is not part of the rule: on a loaded box
    such a start takes up to a minute."""
    return cost_usd == 0 and not slept


def timeline(model: "core_tracks.Tracks", picked: list[str], range_key: str,
             now: int | None = None) -> dict:
    """Every wake that ran inside the window, oldest start first.

    ``picked`` keeps the wakes of those tracks; an empty list keeps every
    track. The answer names the tracks by index, in the order ``picked``
    gives them and then by first wake.
    """
    t1 = int(time.time() if now is None else now)
    t0 = t1 - RANGES[range_key]
    keep = set(picked)
    names: list[str] = []
    index: dict[str, int] = {}

    def tid(track: str) -> int:
        if track not in index:
            index[track] = len(names)
            names.append(track)
        return index[track]

    for name in picked:  # a picked track is named even with no wake in the window
        tid(name)

    found: list[tuple] = []
    meta = core_tracks.wake_meta(model.wake_roots)
    for (wake, track), m in meta.items():
        if keep and track not in keep:
            continue
        start, end = _int(m.get("start")), _int(m.get("end"))
        if not start or not end or end < t0 or start > t1:
            continue
        try:
            cost = float(m.get("cost") or 0)
        except (TypeError, ValueError):
            cost = 0.0
        slept = m.get("slept") == "1"
        found.append((wake, track, instance_of(wake), start, end, int(slept), _int(m.get("turns")),
                      round(cost * 100), int(is_no_work(cost, slept))))
    for track, d in model.dirs.items():
        if keep and track not in keep:
            continue
        for wake in model.live_ids(d):
            if (wake, track) in meta:  # its row is written: it has ended
                continue
            parsed = _wid.parse(wake)
            start = int(parsed.started.timestamp()) if parsed else t1
            found.append((wake, track, instance_of(wake), min(start, t1), None, 0, 0, 0, 0))
    found.sort(key=lambda w: (w[3], w[0]))
    wakes = [(w[0], tid(w[1]), *w[2:]) for w in found]
    return {
        "range": range_key, "start": t0, "now": t1,
        "tracks": [{"name": n, "max_instances": max_instances(model.dirs.get(n))} for n in names],
        "wakes": wakes,
    }
