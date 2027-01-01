# @scry.entry
# id: code.dashboard-core-tracks~791083ac
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:tracks", "tracks",
#        "topic:react-migration", "react-migration", "topic:wakes", "wakes",
#        "scope:reflect-mcp", "reflect-mcp", "dashboard-core", "stats-24h"]
# summary: >
#   The dashboard's track read model, moved out of app.py for React
#   migration unit P3 (spec.reflect-dashboard-tracks~c1d1138a). Every
#   function takes the project root. track_dirs finds the live folder of
#   each track (a linked project wins when it woke later; dot-named
#   folders such as .archived and .decommissioned are not tracks); track_info
#   builds one track's state dict (mode, state, live wake ids, inbox and
#   followup counts, last wake, focus, exit fields, heads-up count);
#   stats_24h counts wakes, empty wakes and gate decisions of the last 24
#   hours; wake_roots, wake_path, wake_index and wake_meta are the wake
#   index and the cost rows of wakes.tsv; dormant_reason, needs_attention
#   and exit_reason say why a track is or is not in trouble; group_tracks
#   splits tracks into Active, Paused and Never. The instance helpers
#   (consumed folders, routing log, followups a wake created, last focus
#   from a transcript) are in core/track_instances.py. app.py keeps
#   wrappers with the legacy names, so the legacy pages read the same
#   model. Also: all_tracks, track state, stale running, stopped on
#   purpose, why a track is unhealthy, wakes 24h, empty wakes, gate log,
#   wakes.tsv cost, running wake ids, track fingerprint, P4 Now, P5 wakes.
# rationale: >
#   The React Tracks pages, and later Now (P4) and Wakes (P5), read tracks
#   only through /api/v1, which may not import app.py. One model serves
#   both UIs so they cannot disagree about a track's state.
# applies: >
#   adding a field to a track's state, changing what counts as unhealthy
#   or dormant, reading the wake index from an /api/v1 module, building
#   the Now or Wakes API, debugging a track shown in the wrong group
# seeded_questions:
#   - "Where is the dashboard's track read model?"
#   - "How does the dashboard decide a track is unhealthy or dormant?"
#   - "Where do the 24 hour wake counts come from?"
#   - "track_info stats_24h core"
#   - "wake_index wake_meta core module"
# @scry.entry.end
# @scry.bind p3 spec.reflect-dashboard-tracks~c1d1138a#FR1,FR2
"""Track read model (spec.reflect-dashboard-tracks FR1, FR2)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Callable

import yaml

from agent.dashboard.core import channels as _channels
from agent.dashboard.core.reports import NAME_RE, parse_when
from agent.lib import wake_id as _wid
from agent.lib.status import is_deliberate_stop

# Bare timestamp: only used to skip the legacy flat wakes/<id>/ layout.
WAKE_ID_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ$")

TROUBLE = ("unhealthy", "wedged", "crashed", "stale running")
# States that stay trouble even on a paused or never-woken track.
REAL_TROUBLE = ("wedged", "crashed", "stale running")


def read_int(p: Path) -> int | None:
    try:
        return int(p.read_text().strip())
    except (OSError, ValueError):
        return None


def mds(d: Path) -> list[Path]:
    try:
        return sorted((p for p in d.iterdir() if p.is_file() and p.suffix == ".md"
                       and not p.name.startswith(".")), reverse=True)
    except OSError:
        return []


HELD_LABEL = "queued: no instance free"


def waiting_mail_dirs(d: Path) -> list[tuple[Path, str]]:
    """Every folder where a track's unread mail waits, with where it waits.

    inbox/ (not yet routed), inbox/.routing-n0/ (instance 0's queue),
    inbox/.routing-hold/ (no instance free, so no wake reads it yet) and
    each numbered instance's own inbox/."""
    out = [(d / "inbox", "inbox"), (d / "inbox" / ".routing-n0", "instance 0"),
           (d / "inbox" / ".routing-hold", HELD_LABEL)]
    inst_root = d / ".instances"
    try:
        nums = sorted(int(e.name) for e in inst_root.iterdir() if e.is_dir() and e.name.isdigit())
    except OSError:
        nums = []
    out += [(inst_root / str(n) / "inbox", f"instance {n}") for n in nums]
    return out


def waiting_mail(d: Path) -> list[tuple[Path, str]]:
    """The unread messages of a track, newest first, each with where it waits."""
    rows = [(p, label) for folder, label in waiting_mail_dirs(d) for p in mds(folder)]
    rows.sort(key=lambda r: r[0].name, reverse=True)
    return rows


_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_status_cache: dict[Path, tuple[tuple[int, int], dict]] = {}


def read_status(d: Path) -> dict:
    """A folder's status.yaml as a dict; {} when missing or unreadable.

    Parsed once per version of the file: the Tracks list reads several
    hundred of these on every refresh.
    """
    p = d / "status.yaml"
    try:
        fs = p.stat()
        key = (fs.st_mtime_ns, fs.st_size)
        hit = _status_cache.get(p)
        if hit is None or hit[0] != key:
            st = yaml.load(p.read_text(), Loader=_YAML_LOADER) or {}  # noqa: S506 — a safe loader
            hit = (key, st if isinstance(st, dict) else {})
            _status_cache[p] = hit
    except Exception:  # noqa: BLE001 — a bad status file must not break the page
        return {}
    return dict(hit[1])


# ── folders ──────────────────────────────────────────────────────────────

def _project_roots(root: Path, leaf: str) -> list[Path]:
    projects = root / "agent" / "projects"
    if not projects.is_dir():
        return []
    return [p / "agent" / "runtime" / leaf for p in sorted(projects.iterdir())]


#: Folders under tracks/ that hold mail but are no track: the originator is
#: the person. track_dirs leaves them out; the track filter still offers them.
MAILBOXES = ("originator",)


def mailbox_dirs(root: Path, runtime: Path | None = None) -> dict[str, Path]:
    """The folder of each MAILBOXES name that has an inbox."""
    tracks = (runtime or root / "agent" / "runtime") / "tracks"
    return {n: tracks / n for n in MAILBOXES if (tracks / n / "inbox").is_dir()}


def track_dirs(root: Path, runtime: Path | None = None) -> dict[str, Path]:
    """Live directory per track; linked-project runtimes win when newer.

    A dot-named folder (``.archived``, ``.decommissioned``) holds retired
    tracks and is not a track."""
    found: dict[str, Path] = {}
    roots = [(runtime or root / "agent" / "runtime") / "tracks", *_project_roots(root, "tracks")]
    for r in roots:
        if not r.is_dir():
            continue
        for d in r.iterdir():
            if (d.name.startswith(".") or d.name in MAILBOXES
                    or d.is_symlink() or not d.is_dir()):
                continue
            prev = found.get(d.name)
            if prev is None or (read_int(d / "last-wake.timestamp") or 0) > (
                    read_int(prev / "last-wake.timestamp") or 0):
                found[d.name] = d
    return found


def wake_roots(root: Path, runtime: Path | None = None) -> list[Path]:
    roots = [(runtime or root / "agent" / "runtime") / "wakes", *_project_roots(root, "wakes")]
    return [r for r in roots if r.is_dir()]


def wake_path(roots: list[Path], track: str, wake: str) -> Path | None:
    """The transcript of a wake, looked for under each wake root."""
    if not NAME_RE.match(track) or not _wid.is_wake_id(wake):
        return None
    for r in roots:
        p = r / track / wake / "transcript.jsonl"
        if p.is_file():
            return p
    return None


# Folder name -> whether it is a wake id. The answer never changes for a
# name. Parsing every name on each read took 0.6 to 0.95 s for 26,000
# wake folders (measured 2026-12-17); with this it takes 0.25 to 0.35 s.
_wake_names: dict[str, bool] = {}


def _is_wake_name(name: str) -> bool:
    ok = _wake_names.get(name)
    if ok is None:
        ok = _wake_names[name] = _wid.is_wake_id(name)
    return ok


def wake_index(roots: list[Path], track: str | None = None) -> list[tuple[str, str, Path]]:
    """(wake_id, track, dir) for every recorded wake, newest first."""
    out: dict[tuple[str, str], Path] = {}
    for root in roots:
        names = [track] if track else [e.name for e in os.scandir(root) if e.is_dir()]
        for name in names:
            if WAKE_ID_RE.match(name):  # legacy flat layout, no track
                continue
            try:
                for e in os.scandir(root / name):
                    if _is_wake_name(e.name):
                        out[(e.name, name)] = Path(e.path)
            except OSError:
                continue
    return sorted(((w, t, d) for (w, t), d in out.items()), key=lambda x: (x[0], x[1]), reverse=True)


_tsv_cache: dict[Path, tuple[float, dict]] = {}


def wake_meta(roots: list[Path]) -> dict[tuple[str, str], dict]:
    """(wake_id, track) -> turns/cost/break/start/end/slept from every wakes.tsv, cached by mtime."""
    merged: dict[tuple[str, str], dict] = {}
    for root in roots:
        tsv = root.parent / "wakes.tsv"
        try:
            mtime = tsv.stat().st_mtime
        except OSError:
            continue
        hit = _tsv_cache.get(tsv)
        if not hit or hit[0] != mtime:
            rows = {}
            with open(tsv, errors="replace") as f:
                next(f, None)
                for line in f:
                    c = line.rstrip("\n").split("\t")
                    if len(c) < 9:
                        continue
                    rows[(c[0], c[1])] = {"turns": c[5], "cost": c[6], "break": c[7],
                                          "start": c[2], "end": c[3], "slept": c[4]}
            hit = _tsv_cache[tsv] = (mtime, rows)
        merged.update(hit[1])
    return merged


def instance_state_dirs(d: Path) -> list[tuple[int, Path]]:
    """(n, state folder) for instance 0 (the track folder) and each
    .instances/<n>/, in number order."""
    out = [(0, d)]
    inst_root = d / ".instances"
    if inst_root.is_dir():
        for entry in inst_root.iterdir():
            if entry.is_dir() and entry.name.isdigit():
                out.append((int(entry.name), entry))
    return sorted(out)  # by number: 2 before 10


def all_running_wake_ids(d: Path, wake_path_fn: Callable[[str, str], Path | None]) -> list[str]:
    """Live wake ids for all running instances of track d.

    Checks the root (instance 0) status.yaml and every .instances/<n>/status.yaml.
    A status.yaml stuck at running with a transcript not updated in 6 h is
    excluded. No epoch rebuild: an id carries track and instance, so it cannot
    be guessed from a timestamp (design.report-back~4b66cf36).
    """
    out: list[str] = []
    for _n, state_dir in instance_state_dirs(d):
        st = read_status(state_dir)
        if st.get("state") != "running":
            continue
        wid = str(st.get("wake_id") or "").strip()
        if not wid:
            continue
        path = wake_path_fn(d.name, wid)
        try:
            if path and time.time() - path.stat().st_mtime < 6 * 3600:
                out.append(wid)
        except OSError:
            pass
    return out


# ── one track ────────────────────────────────────────────────────────────

def last_activity(d: Path, st: dict) -> int | None:
    """When the track last woke: last-wake.timestamp, else the best evidence it ran.

    Tracks stopped in May 2026 have no last-wake.timestamp (it is written at a
    clean wake end) but their status.yaml records the wake that was stopped.
    Showing "never" for those is false, so fall back to last-wake-start, then
    the status file's updated_at / started_at. None only when nothing says the
    track ever ran.
    """
    for f in ("last-wake.timestamp", "last-wake-start.timestamp"):
        v = read_int(d / f)
        if v:
            return v
    for key in ("updated_at", "started_at"):
        when = parse_when(st.get(key))
        if when:
            return int(when.timestamp())
    return None


def track_info(name: str, d: Path, *, live_ids: list[str],
               headsup_fn: Callable[[str, float | None], int]) -> dict:
    """One track's state. ``live_ids`` are its running wake ids
    (all_running_wake_ids); ``headsup_fn`` counts unread heads-up posts."""
    st = read_status(d)
    if (d / "human.flag").exists():
        mode = "never wakes"
    elif (d / "manual.flag").exists() or (d / "disabled.flag").exists():
        mode = "paused"
    else:
        mode = "auto"
    state = st.get("state") or "idle"
    if state == "unhealthy" and is_deliberate_stop(st.get("last_error")):
        state = "stopped"  # the originator asked it to stop; not a failure
    live = live_ids[0] if live_ids else None
    live_count = len(live_ids)
    if live_count > 0:
        state = "running"
    elif state == "running":
        state = "stale running"  # status.yaml says running but no wake is writing

    # For focus/blocked_on, prefer a running instance over root. Read from
    # the folder given, not agent.lib.status: that module's tracks root is
    # fixed when it is first imported and can name another project.
    display_st = st
    if live_count > 0:
        for _n, sd in instance_state_dirs(d):
            snap = read_status(sd)
            if snap.get("state") == "running" and (snap.get("focus") or snap.get("blocked_on")):
                display_st = snap
                break

    last_wake = last_activity(d, st)
    return {
        "live": live,
        "live_count": live_count,
        "name": name, "dir": d, "mode": mode, "state": state,
        "inbox": len(waiting_mail(d)),
        "open": len(mds(d / "followup")),
        "blocked": len(mds(d / "followup" / "blocked-on-trigger")),
        "last_wake": last_wake,
        "started": st.get("started_at"),
        "summary": st.get("last_summary") or "",
        "focus": display_st.get("focus") or "",
        "blocked_on": display_st.get("blocked_on") or "",
        "error": st.get("last_error") or "",
        "last_exit": st.get("last_exit") or "",
        "exit_wake": st.get("wake_id") or "",
        "exit_at": st.get("updated_at") or "",
        "headsup": headsup_fn(name, float(last_wake) if last_wake else None),
    }


def stats_24h(root: Path, tracks: dict[str, Path], runtime: Path | None = None) -> dict[str, Counter]:
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
    stamp = cutoff.strftime("%Y-%m-%dT%H")
    wakes, empty, gate = Counter(), Counter(), Counter()
    for name, d in tracks.items():
        for wd in {(runtime or root / "agent" / "runtime") / "wakes" / name, d.parents[1] / "wakes" / name}:
            if wd.is_dir():
                wakes[name] += sum(1 for w in wd.iterdir() if w.name[:13] >= stamp)
        try:
            with open(d / "gate-log.jsonl", errors="replace") as f:
                for line in f:
                    if line[8:21] < stamp:  # cheap prefilter on '{"at": "…'
                        continue
                    try:
                        j = json.loads(line)
                    except ValueError:
                        continue
                    if j.get("at", "") >= stamp:
                        gate[(name, j.get("gate_decision") or "?")] += 1
        except OSError:
            pass
    try:
        out = subprocess.run(["git", "-C", str(root), "log", "--since=24 hours ago", "--format=%s"],
                             capture_output=True, text=True, timeout=10).stdout
        for s in out.splitlines():
            m = re.match(r"no-signal\(([\w-]+)\)", s)
            if m:
                empty[m.group(1)] += 1
    except (OSError, subprocess.SubprocessError):
        pass
    return {"wakes": wakes, "empty": empty, "gate": gate}


def spend_24h(roots: list[Path]) -> float:
    """Dollars spent by wakes started in the last 24 hours: the sum of the
    cost column of every wakes.tsv. It was the React Now page's "spend ·
    24h" tile; since that page was dropped (2026-12-20) only the legacy
    home page and the spend_usd field of /api/v1/stats carry it."""
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H-%M")
    total = 0.0
    for (wake, _track), row in wake_meta(roots).items():
        if wake[:16] >= cutoff:
            try:
                total += float(row.get("cost") or 0)
            except (TypeError, ValueError):
                pass
    return total


# ── trouble, dormancy and the reason a wake ended badly ──────────────────

def queued_work(t: dict) -> int:
    """Unread inbox messages + active followups, track level and every instance.

    blocked-on-trigger followups are excluded: they wait on someone else.
    """
    n = t["inbox"] + t["open"]
    inst_root = t["dir"] / ".instances"
    if inst_root.is_dir():
        for e in inst_root.iterdir():
            if e.is_dir() and e.name.isdigit():
                n += len(mds(e / "followup"))
    return n


def dormant_reason(t: dict) -> str:
    """'paused' or 'never woken' when the track is dormant, else ''.

    A paused (manual/disabled/human flag) or never-woken track is dormant, not
    unhealthy, unless it is running, wedged, crashed or stale running.

    A paused track stays dormant even when it holds queued work: the pause is
    the originator's own act, so the work waits for an unpause and nothing
    failed. The Dormant group shows the queued count so the work is not
    hidden. An auto-mode track that never woke but has work waiting is not
    dormant: the dispatcher should have fired it.
    """
    if t["state"] == "running" or t["state"] in REAL_TROUBLE:
        return ""
    paused = t["mode"] in ("paused", "never wakes")
    if t["last_wake"] is None:
        reason = "never woken"
    elif paused:
        reason = "paused"
    else:
        return ""
    if not paused and queued_work(t):
        return ""
    return reason


def needs_attention(t: dict) -> bool:
    """Trouble state or error, and not dormant. Every unhealthy count uses this.

    A track in state "stopped" (the originator asked its wake to stop) is not
    trouble even though its last_error holds the stop text.
    """
    if t["state"] == "stopped":
        return False
    return bool(t["state"] in TROUBLE or t["error"]) and not dormant_reason(t)


def signal_words(err: str) -> str:
    """'signal:15' -> 'signal 15 (SIGTERM)'; anything else unchanged."""
    m = re.fullmatch(r"signal:(\d+)", err)
    if not m:
        return err
    try:
        return f"signal {m.group(1)} ({signal.Signals(int(m.group(1))).name})"
    except ValueError:
        return f"signal {m.group(1)}"


def exit_reason(t: dict) -> str:
    """Plain words for why the track's last wake ended badly; '' if it didn't."""
    state = t["state"]
    err = (t.get("error") or "").strip()
    kind = t.get("last_exit") or ""
    if state == "running":
        return ""
    if state == "stopped":
        return f"stopped on purpose: {err}"
    if state == "stale running":
        return "status says running, but no wake process is alive"
    if state in ("wedged", "crashed"):
        return f"{state}: {err}" if err else state
    if state != "unhealthy" and not err:
        return ""
    if kind == "budget":
        return f"ran out of budget: {err}" if err else "ran out of budget"
    if kind == "signal":
        return (f"killed by a signal: {signal_words(err)}" if err
                else "killed by a signal, no message recorded")
    if kind == "error" or not kind:
        if err:
            return f"error: {signal_words(err)}"
        return "error, no message recorded"
    return f"{kind}: {err}" if err else f"{kind}, no message recorded"


def state_pill(t: dict) -> tuple[str, str]:
    """(label, tone) of a track's state pill: the legacy mode_pill as data.

    Tones: accent (running), bad (trouble), neutral (stopped on purpose,
    disabled, never wakes, idle). The words are question 982's: a track
    switched off is "disabled"; "paused" is only a suspended wake.
    """
    if t["state"] == "running":
        cnt = t.get("live_count", 1)
        return (f"running x{cnt}" if cnt > 1 else "running"), "accent"
    if t["state"] == "stopped":
        return "stopped", "neutral"
    if t["state"] in TROUBLE or t["error"]:
        return str(t["state"]), "bad"
    if t["mode"] == "paused":
        return "disabled", "neutral"
    if t["mode"] == "never wakes":
        return "never wakes", "neutral"
    return "idle", "neutral"


def group_of(t: dict) -> str:
    """The Tracks list group a track is in: active, paused or never (FR1)."""
    if t["mode"] == "auto" or t["state"] == "running":
        return "active"
    return "paused" if t["mode"] == "paused" else "never"


def group_tracks(tracks: list[dict]) -> dict[str, list[dict]]:
    """Active and Paused by last wake, newest first; Never by name (FR1)."""
    groups: dict[str, list[dict]] = {"active": [], "paused": [], "never": []}
    for t in tracks:
        groups[group_of(t)].append(t)
    for key in ("active", "paused"):
        groups[key].sort(key=lambda x: -(x["last_wake"] or 0))
    groups["never"].sort(key=lambda x: x["name"])
    return groups


# ── the whole model, for callers that hold only the root (the API) ───────

def _heads_up_posts(path: Path, since: float) -> int:
    return sum(1 for p in _channels.read_posts(path)
               if p.get("heads_up") and _channels.post_ts(p) > since)


# meta.yaml path -> ((mtime_ns, size), members of an open channel). The tracks
# list asks once per track: 168 tracks by 6 topic channels was 1,008 parses.
_members_cache: dict[str, tuple[tuple[int, int], frozenset]] = {}


def _open_members(meta_path: Path) -> frozenset:
    """The members of an open topic channel, parsed once per file version.
    Empty for a closed channel and for a meta.yaml that cannot be read."""
    try:
        st = meta_path.stat()
        version = (st.st_mtime_ns, st.st_size)
        hit = _members_cache.get(str(meta_path))
        if hit is not None and hit[0] == version:
            return hit[1]
        meta = yaml.load(meta_path.read_text(), Loader=_YAML_LOADER) or {}
    except (OSError, yaml.YAMLError):
        return frozenset()
    members: frozenset = frozenset()
    if isinstance(meta, dict) and not meta.get("closed_at"):
        members = frozenset(str(m) for m in meta.get("members") or [])
    _members_cache[str(meta_path)] = (version, members)
    return members


def headsup_count(root: Path, track: str, last_wake_ts: float | None) -> int:
    """Unread heads-up posts for a track since its last wake: its live board
    plus every open topic channel it is a member of.

    Posts are read with core/channels.py (read_posts, post_ts), the same
    reader the Channels page uses.
    """
    since = last_wake_ts or 0.0
    channels = root / "agent" / "channels"
    count = _heads_up_posts(channels / "live" / track / "posts.jsonl", since)
    topics = channels / "topics"
    if not topics.is_dir():
        return count
    for slug_dir in topics.iterdir():
        if not slug_dir.is_dir():
            continue
        if track in _open_members(slug_dir / "meta.yaml"):
            count += _heads_up_posts(slug_dir / "posts.jsonl", since)
    return count


class Tracks:
    """The track model bound to one project root, for /api/v1.

    app.py's legacy wrappers call the functions above with its own
    (patchable) globals; the API has only the root and uses this.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.wake_roots = wake_roots(root)
        self.dirs = track_dirs(root)

    def wake_path(self, track: str, wake: str) -> Path | None:
        return wake_path(self.wake_roots, track, wake)

    def live_ids(self, d: Path) -> list[str]:
        return all_running_wake_ids(d, self.wake_path)

    def info(self, name: str) -> dict | None:
        d = self.dirs.get(name) if NAME_RE.match(name) else None
        if d is None:
            return None
        return track_info(name, d, live_ids=self.live_ids(d),
                          headsup_fn=lambda n, since: headsup_count(self.root, n, since))

    def all(self) -> list[dict]:
        return [t for t in (self.info(n) for n in self.dirs) if t is not None]


def fingerprint(root: Path, track: str | None = None,
                dirs: dict[str, Path] | None = None) -> list[str]:
    """Cheap ETag input for track state: the mtime of each track's status,
    lock, inbox and followup folders (and each instance's), its flags and
    its live board. One track when ``track`` is given. ``dirs`` is
    ``track_dirs(root)`` when the caller has listed them already."""
    out: list[str] = []

    def add(p: Path) -> None:
        try:
            out.append(str(p.stat().st_mtime_ns))
        except OSError:
            out.append("-")

    if dirs is None:
        dirs = track_dirs(root)
    names = [track] if track else sorted(dirs)
    for name in names:
        d = dirs.get(name)
        if d is None:
            out.append(f"{name}:none")
            continue
        out.append(name)
        # Not the state folders' own mtimes: a running wake rewrites its
        # turn budget there on every turn, which changes nothing shown.
        for _n, sd in instance_state_dirs(d):
            for leaf in ("status.yaml", "wake.lock", "inbox", "followup",
                         "followup/blocked-on-trigger", "progress-summary.json"):
                add(sd / leaf)
        for leaf in ("manual.flag", "disabled.flag", "human.flag", "last-wake.timestamp", ".instances",
                     "inbox/.routing-n0", "inbox/.routing-hold"):
            add(d / leaf)
        add(root / "agent" / "channels" / "live" / name / "posts.jsonl")  # heads-up count
    return out


def progress_summaries(d: Path, live_ids: list[str]) -> list[tuple[str, str, dt.datetime | None]]:
    """(instance label, summary, when) from each running instance's
    progress-summary.json; the label is '' for instance 0, else 'n<N>'.
    Only summaries that belong to a live wake are returned."""
    live = set(live_ids)
    out: list[tuple[str, str, dt.datetime | None]] = []
    if not live:
        return out
    for n, sd in instance_state_dirs(d):
        try:
            ps = json.loads((sd / "progress-summary.json").read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(ps, dict):
            continue
        wid = str(ps.get("wake_id") or "").strip()
        text = str(ps.get("summary") or "").strip()
        if (wid and wid not in live) or not text:
            continue
        out.append(("" if n == 0 else f"n{n}", text, parse_when(str(ps.get("timestamp") or ""))))
    return out


_SENTENCE_END = re.compile(r"(?<=[.!?])\s")


def first_sentence(text: str) -> str:
    """The first sentence of ``text``: up to the first full stop, question
    mark or exclamation mark that a space follows; all of it when none."""
    text = " ".join(str(text or "").split())
    return _SENTENCE_END.split(text, maxsplit=1)[0]


def running_focuses(d: Path, live_ids: list[str]) -> list[tuple[int, str, str, str]]:
    """(n, wake id, text, source) for each running instance, in instance
    order: what the track card shows as one line per instance.

    ``source`` says where the text is from: "focus" (the wake's own focus),
    "summary" (no focus yet: the first sentence of its latest progress
    summary) or "none" (neither: the text is empty and the card says
    "orienting")."""
    live = set(live_ids)
    out: list[tuple[int, str, str, str]] = []
    if not live:
        return out
    for n, sd in instance_state_dirs(d):
        st = read_status(sd)
        wid = str(st.get("wake_id") or "").strip()
        if st.get("state") != "running" or wid not in live:
            continue
        focus = " ".join(str(st.get("focus") or "").split())
        if focus:
            out.append((n, wid, focus, "focus"))
            continue
        summary = ""
        try:
            ps = json.loads((sd / "progress-summary.json").read_text())
            if isinstance(ps, dict) and str(ps.get("wake_id") or "").strip() in ("", wid):
                summary = first_sentence(ps.get("summary") or "")
        except (OSError, ValueError):
            pass
        out.append((n, wid, summary, "summary" if summary else "none"))
    return out


def report_counts(root: Path, names: list[str], limit: int = 40) -> dict[str, int]:
    """len(track_reports(root, n, limit)) for every name, from one scan of the
    report folders."""
    from agent.dashboard.core import reports as core_reports
    own: Counter = Counter()
    loose: list[str] = []
    for e in core_reports.all_reports(root):
        if e.get("track"):
            own[e["track"]] += 1
        else:
            loose.append(e["name"])
    return {n: min(limit, own[n] + sum(1 for f in loose if n in f)) for n in names}


def track_reports(root: Path, name: str, limit: int = 40) -> list[dict]:
    """A track's newest reports: its own reports/ folder, plus top-level
    reports whose file name contains the track (the legacy tab's rule)."""
    from agent.dashboard.core import reports as core_reports
    out = [e for e in core_reports.all_reports(root)
           if e.get("track") == name or (not e.get("track") and name in e["name"])]
    return out[:limit]
