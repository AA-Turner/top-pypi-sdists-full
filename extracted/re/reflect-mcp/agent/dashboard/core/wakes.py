# @scry.entry
# id: code.dashboard-core-wakes~196765be
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:wakes", "wakes",
#        "topic:react-migration", "react-migration", "scope:reflect-mcp",
#        "reflect-mcp", "dashboard-core"]
# summary: >
#   Wake rows for the dashboard's read models, started by React migration
#   unit P3 for the track detail's Wakes tab and the Tracks side panel;
#   the Wakes unit (P5) extends it. wake_reports lists the report files a
#   wake wrote, read from the Write calls in its transcript (last 1 MB
#   with tail_only), cached by transcript size and mtime. cost_of turns a
#   wakes.tsv row into {usd, turns, seconds}. wake_rows gives one dict per
#   recent wake of a track: id, start time, instance, running, whether
#   wakes.tsv has a record, cost, the break reason unless it is a normal
#   sleep, the focus of a running wake and the titles of its reports.
#   wakes_page (unit P5) is the Wakes list: the wakes running now and one
#   page of 40 recorded wakes across tracks, with a before-this-id cursor.
#   wake_detail is one wake with every report it wrote; window_of gives
#   its start and end for placing channel posts.
#   Also: wake row, wake list read model, wake cost, no record, break
#   reason, reports a wake wrote, transcript Write scan.
# rationale: >
#   The track page, the Tracks side panel and the Wakes page all list
#   wakes the same way; one function keeps them identical and lets
#   /api/v1 read them without importing app.py.
# applies: >
#   adding a field to a wake row, building the Wakes API (P5), debugging
#   a wake shown with no cost or the wrong reports
# seeded_questions:
#   - "Where does the dashboard build its wake rows?"
#   - "How does the dashboard know which reports a wake wrote?"
#   - "wake_rows cost_of core wakes"
# @scry.entry.end
# @scry.bind p3 spec.reflect-dashboard-tracks~c1d1138a#FR1,FR2
# @scry.bind p5 spec.reflect-dashboard-wakes~52d05229#FR1,FR2
"""Wake rows (tracks spec FR1 side panel, FR2 Wakes tab)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import track_instances as core_instances
from agent.dashboard.core import tracks as core_tracks
from agent.lib import wake_context as rec_lib
from agent.lib import wake_id as _wid

REPORT_PATH_RE = re.compile(r"/reports/[^/]*-wake-[^/]*\.md$")
# A report written from the shell: `cat > <report> <<EOF`, `>>`, `tee`.
SHELL_WRITE_RE = re.compile(
    r"""(?:>>?|\btee(?:[ \t]+-a)?)[ \t]*["']?"""
    r"""([^\s"'<>|;&]*reports/[^\s"'<>|;&]*-wake-[^\s"'<>|;&]*\.md)""")
_TS_HEAD = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z")
_report_cache: dict[tuple[Path, int, float, bool], list[Path]] = {}
TAIL_BYTES = 1 << 20


def _safe_report(root: Path, p: Path) -> bool:
    try:
        rp = p.resolve()
        return rp.is_file() and rp.suffix == ".md" and rp.is_relative_to(root.resolve())
    except OSError:
        return False


def _written(block: dict, root: Path, since: str) -> list[str]:
    """The report paths one tool call wrote. A shell write counts only for
    a report named at or after the wake's start (*since*), so text that
    quotes an older report's redirect attributes nothing."""
    inp = block.get("input") or {}
    if block.get("name") == "Write":
        fp = str(inp.get("file_path") or "")
        return [fp] if REPORT_PATH_RE.search(fp) else []
    if block.get("name") != "Bash" or not since:
        return []
    out = []
    for fp in SHELL_WRITE_RE.findall(str(inp.get("command") or "")):
        stamp = _TS_HEAD.match(Path(fp).name)
        if stamp and stamp.group(0) >= since:
            out.append(fp if fp.startswith("/") else str(root / fp))
    return out


def wake_reports(root: Path, transcript: Path, tail_only: bool = False) -> list[Path]:
    """Report files this wake wrote, in write order, de-duplicated. With
    tail_only, only the last 1 MB is scanned (reports land near the end)."""
    try:
        st = transcript.stat()
    except OSError:
        return []
    key = (transcript, st.st_size, st.st_mtime, tail_only)
    if key in _report_cache:
        return _report_cache[key]
    out: list[Path] = []
    # The transcript sits in a folder named for the wake, which begins with
    # the wake's start time.
    head = _TS_HEAD.match(transcript.parent.name)
    since = head.group(0) if head else ""
    with open(transcript, "rb") as f:
        if tail_only and st.st_size > TAIL_BYTES:
            f.seek(st.st_size - TAIL_BYTES)
            f.readline()  # drop the partial first line
        for line in f:
            if b'"Write"' not in line and not (b'"Bash"' in line
                                              and b"reports/" in line):
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") != "AssistantMessage":
                continue
            for b in (ev.get("data") or {}).get("content") or []:
                if isinstance(b, dict):
                    for fp in _written(b, root, since):
                        rp = Path(fp)
                        if rp not in out and _safe_report(root, rp):
                            out.append(rp)
    _report_cache[key] = out
    return out


def cost_of(m: dict | None) -> dict | None:
    """A wakes.tsv row as {usd, turns, seconds}; None when there is no row."""
    if not m:
        return None
    out: dict = {"usd": None, "turns": None, "seconds": None}
    try:
        out["usd"] = float(m["cost"])
    except (ValueError, TypeError, KeyError):
        pass
    try:
        out["turns"] = int(m["turns"]) if m.get("turns") else None
    except (ValueError, TypeError):
        pass
    try:
        out["seconds"] = int(m["end"]) - int(m["start"])
    except (ValueError, TypeError, KeyError):
        pass
    return out


def live_focus(model: "core_tracks.Tracks", track: str, wake: str) -> str:
    """The focus a running wake has set ("" when none), from its status.yaml."""
    d = model.dirs.get(track)
    if d is None:
        return ""
    parsed = _wid.parse(wake)
    inst = parsed.instance if parsed and parsed.instance else None
    sd = d / ".instances" / str(inst) if inst is not None and inst >= 1 else d
    return str(core_tracks.read_status(sd).get("focus") or "")


#: A planning that gave up writes state/planning-backoff.json in the
#: instance's folder; the wake the dispatcher then starts has no plan.
#: The file stays until a planning works, so only a failure this close
#: before the wake started, or after it, belongs to the wake.
_PLAN_LEAD_S = 120.0


def _instance_dir(d: Path, inst: int | None) -> Path:
    return d / ".instances" / str(inst) if inst is not None and inst >= 1 else d


def plan_gave_up(model: "core_tracks.Tracks", track: str, wake: str) -> bool:
    """True when the planning round for this running wake gave up."""
    d = model.dirs.get(track)
    parsed = _wid.parse(wake)
    if d is None or parsed is None:
        return False
    sd = _instance_dir(d, parsed.instance if parsed.instance else None)
    try:
        data = json.loads((sd / "state" / "planning-backoff.json").read_text(encoding="utf-8"))
        failed_at = float(data["last_failure_at"])
        failures = int(data["failures"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return failures > 0 and failed_at >= parsed.started.timestamp() - _PLAN_LEAD_S


def idle_instances(model: "core_tracks.Tracks", track: str) -> list[str]:
    """Labels (n0, n1 ...) of the track's instances that have no wake running."""
    d = model.dirs.get(track)
    if d is None:
        return []
    busy = set()
    for w in model.live_ids(d):
        p = _wid.parse(w)
        busy.add(p.instance if p and p.instance else 0)
    return [f"n{n}" for n, _ in core_tracks.instance_state_dirs(d) if n not in busy]


def finished_focus(track_dir: Path, n: int, wake_dir: Path) -> tuple[str | None, str | None]:
    """(focus, starting title) of a finished wake, as its row shows them
    (question 769). The focus is the wake's record's, or the last
    set_focus in the transcript of a wake too old to have a record. A wake
    with no focus gets the title of the message that started it."""
    rec = rec_lib.read_record(wake_dir)
    if rec is None:
        return core_instances.transcript_last_focus(wake_dir / "transcript.jsonl") or None, None
    if rec.get("focus"):
        return str(rec["focus"]), None
    ids = rec.get("initiating_messages") or []
    title = core_instances.message_subject(track_dir, n, str(ids[0])) if ids else ""
    return None, title or None


def _row(model: "core_tracks.Tracks", w: str, t: str, wd: Path | None, m: dict | None,
         running: bool, tail_only: bool = True) -> dict:
    """One wake as a row dict. ``wd`` is the wake's folder, when known."""
    d = model.dirs.get(t)
    parsed = _wid.parse(w)
    inst = parsed.instance if parsed and parsed.instance else None
    focus = started_by = None
    if running and d is not None:
        focus = live_focus(model, t, w)
    elif d is not None and wd is not None:
        focus, started_by = finished_focus(d, inst or 0, wd)
    brk = m["break"] if m and m.get("break") and "sleep observed" not in m["break"] else None
    reps = wake_reports(model.root, wd / "transcript.jsonl", tail_only=tail_only) if wd else []
    return {
        "wake": w, "track": t, "at": parsed.started if parsed else None, "instance": inst,
        "running": running, "recorded": m is not None, "cost": cost_of(m),
        "break_reason": brk, "focus": focus, "started_by_title": started_by,
        "no_plan": bool(running and d is not None and plan_gave_up(model, t, w)),
        "reports": [{"name": r.name, "title": core_reports.report_title(r, t)} for r in reps],
        # The report files themselves, for a list's preview and search excerpt.
        "report_paths": reps,
    }


def wake_rows(model: "core_tracks.Tracks", track: str, limit: int) -> tuple[list[dict], int]:
    """(rows, total) for a track's wakes, newest first, at most ``limit``."""
    d = model.dirs.get(track)
    index = core_tracks.wake_index(model.wake_roots, track)
    meta = core_tracks.wake_meta(model.wake_roots)
    live = set(model.live_ids(d)) if d else set()
    rows = [_row(model, w, t, wd, meta.get((w, t)), w in live) for w, t, wd in index[:limit]]
    return rows, len(index)


PAGE_SIZE = 40


def wakes_page(model: "core_tracks.Tracks", track: str | list[str] | None, before: str | None,
               limit: int = PAGE_SIZE, keep: "Callable[[str, str], bool] | None" = None) -> dict:
    """The Wakes list (wakes spec FR1): the wakes running now and one
    page of recorded wakes, both newest first. ``track`` keeps one
    track's wakes, or the wakes of each track in a list; ``before`` keeps
    wakes with an id below it. A running wake is in both lists; the page
    decides where it shows it. ``keep(wake, track)``, when given, is the
    list's search and filter: a wake it rejects is in neither list."""
    names = [track] if isinstance(track, str) else list(track or [])
    if len(names) == 1:
        index = core_tracks.wake_index(model.wake_roots, names[0])
    else:
        index = core_tracks.wake_index(model.wake_roots, None)
        if names:
            index = [x for x in index if x[1] in names]
    if keep is not None:
        index = [x for x in index if keep(x[0], x[1])]
    if before:
        index = [x for x in index if x[0] < before]
    chunk = index[:limit]
    meta = core_tracks.wake_meta(model.wake_roots)
    live = {n: set(model.live_ids(d)) for n, d in model.dirs.items() if not names or n in names}
    now_live = sorted(((w, n) for n, ws in live.items() for w in ws
                       if keep is None or keep(w, n)), reverse=True)

    def folder(n: str, w: str) -> Path | None:
        p = model.wake_path(n, w)
        return p.parent if p else None
    return {
        "live": [_row(model, w, n, folder(n, w), meta.get((w, n)), True) for w, n in now_live],
        "items": [_row(model, w, n, wd, meta.get((w, n)), w in live.get(n, ())) for w, n, wd in chunk],
        "next_cursor": chunk[-1][0] if len(index) > limit else None,
    }


def wake_state(model: "core_tracks.Tracks", track: str, wake: str) -> dict | None:
    """One wake's transcript path, wakes.tsv record and whether it is
    running. None when the track is unknown, the id is not a wake id,
    or no transcript exists."""
    path = model.wake_path(track, wake)
    d = model.dirs.get(track)
    if path is None or d is None:
        return None
    m = core_tracks.wake_meta(model.wake_roots).get((wake, track))
    return {"path": path, "meta": m, "running": wake in model.live_ids(d)}


def wake_detail(model: "core_tracks.Tracks", track: str, wake: str) -> dict | None:
    """One wake (wakes spec FR2): wake_state plus its row and every
    report it wrote (the whole transcript is scanned for them)."""
    w = wake_state(model, track, wake)
    if w is None:
        return None
    path = w["path"]
    return {**w, "row": _row(model, wake, track, path.parent, w["meta"], w["running"], tail_only=False),
            "reports": wake_reports(model.root, path)}


def window_of(wake: str, m: dict | None, now: float) -> tuple[float, float]:
    """(start, end) of a wake in Unix seconds: from its id to its
    recorded end, or to ``now`` while it has none."""
    started = _wid.started_at(wake)
    start = started.timestamp() if started else now
    try:
        end = float(m["end"]) if m and m.get("end") else now
    except (ValueError, TypeError):
        end = now
    return start, end
