# @scry.entry
# id: code.dashboard-core-track-instances~7b223d22
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:tracks", "tracks",
#        "topic:instances", "instances", "topic:consumed-messages",
#        "consumed-messages", "topic:react-migration", "react-migration",
#        "scope:reflect-mcp", "reflect-mcp", "dashboard-core"]
# summary: >
#   Per-instance helpers of the dashboard's track read model, moved out of
#   app.py for React migration unit P3 (spec.reflect-dashboard-tracks
#   FR3, FR4, FR5). instance_dir and track_instance_numbers name a track's
#   instances; instance_consumed_dirs, find_consumed_msg and
#   track_consumed_messages find consumed inbox mail across instances
#   (instance 0 also in inbox/.routing-n0/.consumed/), newest first by the
#   at header, cached until a consumed folder changes; read_routing_log
#   and instance_last_routing read .instances/.routing-log.jsonl;
#   instance_wake_followups lists the followups a wake created by the
#   time in their file names; transcript_last_focus recovers an idle
#   instance's last focus from its transcript. message_fields reads a
#   message's card fields; followup_subject and slug_title come from
#   core/followups.py (P6).
#   Also: instance helpers, consumed message lookup, routing log, initiating
#   messages, followups a wake created, last focus, turn-budget.json.
# rationale: >
#   The instance card and the Consumed tab need the same lookups in the
#   legacy page and in /api/v1; app.py imports these back by name.
# applies: >
#   changing where consumed messages are looked for, adding a line to the
#   instance card, debugging a missing consumed message or a wrong
#   instance followup list, reading the routing log
# seeded_questions:
#   - "Where does the dashboard look for a consumed message?"
#   - "How does the dashboard know which followups a wake created?"
#   - "instance_consumed_dirs routing-n0"
#   - "track_consumed_messages cache"
# @scry.entry.end
# @scry.bind p3 spec.reflect-dashboard-tracks~c1d1138a#FR3,FR4,FR5
"""Instance helpers of the track read model (tracks spec FR3 to FR5)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

import yaml

from agent.dashboard.core import followups as _followups
from agent.dashboard.core.reports import message_id, parse_when, split_frontmatter
from agent.lib.inbox_protocol import read_kind


def instance_dir(track_dir: Path, n: int) -> Path:
    """Directory for instance n (n=0 → track root; n≥1 → .instances/<n>/)."""
    return track_dir if n == 0 else track_dir / ".instances" / str(n)


def track_instance_numbers(track_dir: Path) -> list[int]:
    """Sorted list of instance numbers: always [0], plus 1..N if .instances/ has subdirs."""
    nums = {0}
    instances_dir = track_dir / ".instances"
    if instances_dir.is_dir():
        for entry in instances_dir.iterdir():
            if entry.is_dir() and entry.name.isdigit():
                nums.add(int(entry.name))
    return sorted(nums)


def read_routing_log(track_dir: Path) -> list[dict]:
    """All entries from .instances/.routing-log.jsonl, oldest first."""
    p = track_dir / ".instances" / ".routing-log.jsonl"
    out: list[dict] = []
    try:
        for line in p.read_text(errors="replace").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def instance_last_routing(entries: list[dict], n: int) -> dict | None:
    """Last routing log entry that dispatched to instance n."""
    for e in reversed(entries):
        if e.get("instance") == n:
            return e
    return None


def instance_running(track_dir: Path, n: int) -> bool:
    """True if instance n's wake.lock is non-empty (live PID)."""
    lock = instance_dir(track_dir, n) / "wake.lock"
    try:
        return bool(lock.read_text().strip())
    except OSError:
        return False


def instance_status(track_dir: Path, n: int) -> dict:
    """Read status.yaml for instance n; returns {} on any error."""
    st_path = instance_dir(track_dir, n) / "status.yaml"
    try:
        return yaml.safe_load(st_path.read_text()) or {}
    except OSError:
        return {}


def instance_consumed_dirs(track_dir: Path, n: int) -> list[Path]:
    """Every directory instance n's consumed inbox messages land in.

    Since v0.9.58 (f38469048) the dispatcher stages instance 0's mail in
    inbox/.routing-n0/ and the wake consumes it into
    inbox/.routing-n0/.consumed/, so instance 0 has two consumed dirs.
    """
    inbox = instance_dir(track_dir, n) / "inbox"
    dirs = [inbox / ".consumed"]
    if n == 0:
        dirs.append(inbox / ".routing-n0" / ".consumed")
    return dirs


def find_consumed_msg(track_dir: Path, n: int, msg_id: str) -> Path | None:
    """Path of consumed message msg_id (file stem) for instance n, or None."""
    fname = msg_id if msg_id.endswith(".md") else f"{msg_id}.md"
    for d in instance_consumed_dirs(track_dir, n):
        p = d / fname
        if p.is_file():
            return p
    return None


FU_STATE_DIRS = (("open", ""), ("blocked", "blocked-on-trigger"), ("done", ".completed"))


def ts_key(raw: object, shift_s: int = 0) -> str:
    """ISO time -> filename-prefix key ('YYYY-MM-DDTHH-MM-SSZ'), '' if unparseable."""
    when = parse_when(raw)  # accepts datetimes too (yaml parses unquoted stamps)
    if not when:
        return ""
    when = when + dt.timedelta(seconds=shift_s)
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def instance_wake_followups(track_dir: Path, n: int, st: dict,
                            running: bool) -> list[tuple[Path, str]]:
    """(path, state) for followups instance n's current or last wake created.

    A followup belongs to the wake when its filename timestamp falls
    inside the wake's window: started_at to now (running) or to the
    status updated_at stamped at sleep (idle), with 5s slack either side.
    Searches open, blocked and completed, so an idle card still lists
    what its wake filed after the followups were closed.
    """
    start = ts_key(st.get("started_at"), -5)
    if not start:
        return []
    end = "" if running else ts_key(st.get("updated_at"), 5)
    if end and end < start:
        end = ""
    if not end:
        end = ts_key(dt.datetime.now(dt.timezone.utc), 5)
    fu_root = instance_dir(track_dir, n) / "followup"
    out: list[tuple[Path, str]] = []
    for state, sub in FU_STATE_DIRS:
        d = fu_root / sub if sub else fu_root
        try:
            names = [e.name for e in os.scandir(d) if e.is_file() and e.name.endswith(".md")]
        except OSError:
            continue
        out += [(d / nm, state) for nm in names if start <= nm[:20] <= end]
    out.sort(key=lambda r: r[0].name)
    return out


FOCUS_RE = re.compile(r'"name": "mcp__reflect-wake__set_focus", "input": \{"focus": ("(?:[^"\\]|\\.)*")')
_focus_cache: dict[Path, tuple[float, int, str]] = {}


def transcript_last_focus(path: Path | None) -> str:
    """Last set_focus value recorded in a wake transcript ('' if none).

    status.yaml clears focus when a wake exits, so an idle instance's last
    focus is recovered from its transcript. Cached by (mtime, size).
    """
    if path is None:
        return ""
    try:
        s = path.stat()
    except OSError:
        return ""
    hit = _focus_cache.get(path)
    if hit and hit[0] == s.st_mtime and hit[1] == s.st_size:
        return hit[2]
    focus = ""
    try:
        text = path.read_text(errors="replace")
        matches = FOCUS_RE.findall(text)
        if matches:
            focus = str(json.loads(matches[-1]))
    except (OSError, ValueError):
        focus = ""
    _focus_cache[path] = (s.st_mtime, s.st_size, focus)
    return focus


_consumed_cache: dict[Path, tuple[tuple, list]] = {}


def consumed_fingerprint(track_dir: Path) -> tuple:
    """The mtime of every consumed folder of the track (cheap)."""
    out = []
    for n in track_instance_numbers(track_dir):
        for d in instance_consumed_dirs(track_dir, n):
            try:
                out.append((str(d), d.stat().st_mtime_ns))
            except OSError:
                out.append((str(d), 0))
    return tuple(out)


def consumed_count(track_dir: Path) -> int:
    """How many consumed messages the track has, without reading them."""
    total = 0
    for n in track_instance_numbers(track_dir):
        for d in instance_consumed_dirs(track_dir, n):
            try:
                total += sum(1 for e in os.scandir(d) if e.is_file() and e.name.endswith(".md"))
            except OSError:
                pass
    return total


def track_consumed_messages(track_dir: Path) -> list[tuple[Path, str, float]]:
    """Collect consumed inbox messages across the track root and all instances.

    Returns a list of (path, instance_label, sort_key) tuples, sorted newest
    first. instance_label is '' for the root (instance 0) or 'n1', 'n2', etc.
    for numbered instance dirs. sort_key is the parsed `at` timestamp (or
    filename prefix) as a float for ordering. The list is kept until a
    consumed folder changes: a busy track holds thousands of these files
    and each one is opened to read its `at`.
    """
    key = consumed_fingerprint(track_dir)
    hit = _consumed_cache.get(track_dir)
    if hit and hit[0] == key:
        return hit[1]
    rows: list[tuple[Path, str, float]] = []
    for inst_n in track_instance_numbers(track_dir):
        label = "" if inst_n == 0 else f"n{inst_n}"
        for consumed in instance_consumed_dirs(track_dir, inst_n):
            if not consumed.is_dir():
                continue
            for p in consumed.glob("*.md"):
                try:
                    fm, _ = split_frontmatter(p.read_text(errors="replace")[:2048])
                except OSError:
                    fm = {}
                when = parse_when(fm.get("at")) or parse_when(p.name[:20])
                sort_key = when.timestamp() if when else 0.0
                rows.append((p, label, sort_key))
    rows.sort(key=lambda r: r[2], reverse=True)
    _consumed_cache[track_dir] = (key, rows)
    return rows


def message_fields(p: Path) -> dict:
    """The card fields of an inbox message file: subject, from, at, kind."""
    try:
        fm, _ = split_frontmatter(p.read_text(errors="replace")[:4096])
    except OSError:
        fm = {}
    when = parse_when(fm.get("at")) or parse_when(p.name[:20])
    return {"name": p.name, "subject": str(fm.get("subject") or p.stem),
            "sender": str(fm.get("from") or ""), "at": when,
            "kind": read_kind(fm.get("kind")),
            "id": message_id(fm)}


# ── followups helpers (core/followups.py, unit P6) ───────────────────────

TS_PREFIX_RE = _followups.TS_PREFIX_RE
slug_title = _followups.slug_to_title
followup_subject = _followups.subject


def _strip_stamps(s: str) -> str:
    s = TS_PREFIX_RE.sub("", s).strip("-_ ")
    return TS_PREFIX_RE.sub("", s).strip("-_ ")  # auto-created names carry two


def message_subject(track_dir: Path, n: int, msg_id: str) -> str:
    """A routed or initiating message id as its subject (the legacy
    _routing_msg_subject): the file's subject when found in the instance's
    inbox folders (or the root's), else the id as a title."""
    if not msg_id:
        return ""
    fname = msg_id if msg_id.endswith(".md") else f"{msg_id}.md"
    inst_inbox = instance_dir(track_dir, n) / "inbox"
    search = [inst_inbox, *instance_consumed_dirs(track_dir, n), inst_inbox / ".read"]
    if n != 0:
        root_inbox = track_dir / "inbox"
        search += [root_inbox, root_inbox / ".consumed", root_inbox / ".read"]
    for d in search:
        p = d / fname
        if p.is_file():
            try:
                hdr, _ = split_frontmatter(p.read_text(errors="replace"))
                if hdr.get("subject"):
                    return str(hdr["subject"])
            except Exception:  # noqa: BLE001
                pass
            break
    stem = _strip_stamps(msg_id)
    return slug_title(stem) if stem else msg_id


# ── the instance card as data (FR5) ──────────────────────────────────────

def latest_wake_of(wake_roots: list[Path], track: str, n: int) -> str:
    """The most recent wake id of instance n, or ''."""
    from agent.lib import wake_id as _wid
    best = ""
    for root in wake_roots:
        try:
            for entry in os.scandir(root / track):
                wid = entry.name
                if _wid.is_wake_id(wid) and _wid.instance_of(wid) == n and wid > best:
                    best = wid
        except OSError:
            pass
    return best


def _read_json(p: Path) -> dict:
    try:
        v = json.loads(p.read_text())
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def _transcript_turns(path: Path | None) -> int | None:
    if path is None:
        return None
    try:
        with path.open(errors="replace") as f:
            n = sum(1 for line in f if '"AssistantMessage"' in line)
    except OSError:
        return None
    return n or None


def instance_card(track: str, track_dir: Path, n: int, routing: list[dict], *,
                  wake_roots: list[Path], wake_path_fn, meta: dict) -> dict:
    """What instance n's running wake is doing, or what its last wake did.

    The same facts the legacy _instance_card draws, as data: times are
    datetimes (the page formats ages), costs are numbers.
    """
    sd = instance_dir(track_dir, n)
    running = instance_running(track_dir, n)
    st = instance_status(track_dir, n)
    tb = _read_json(sd / "turn-budget.json") if running else {}
    wake = str(st.get("wake_id") or "").strip() if running else ""
    if not wake:
        wake = latest_wake_of(wake_roots, track, n)

    directives = []
    for mid in (st.get("initiating_messages") or [])[:3]:
        mid = str(mid)
        mp = find_consumed_msg(track_dir, n, mid)
        title = ""
        if mp is not None:
            try:
                hdr, _ = split_frontmatter(mp.read_text(errors="replace")[:4096])
                title = str(hdr.get("subject") or "")
            except OSError:
                pass
        directives.append({"title": title or message_subject(track_dir, n, mid),
                           "name": mp.name if mp is not None else None})

    made = instance_wake_followups(track_dir, n, st, running)
    seen = {p.name for p, _ in made}
    try:
        made += [(p, "open") for p in sorted((sd / "followup").glob("*.md")) if p.name not in seen]
    except OSError:
        pass
    followups = [{"name": p.name, "title": followup_subject(p), "state": state} for p, state in made]

    last = instance_last_routing(routing, n)
    routed = None
    if last:
        routed = {"at": parse_when(last.get("at") or ""), "reason": str(last.get("reason") or "auto"),
                  "subject": message_subject(track_dir, n, str(last.get("msg_id") or ""))}

    turns = tb.get("turns") if isinstance(tb.get("turns"), int) else None
    cost_usd = tb.get("cost_usd") if isinstance(tb.get("cost_usd"), (int, float)) else None
    transcript = wake_path_fn(track, wake) if wake else None
    if running and turns is None and cost_usd is None:
        turns = _transcript_turns(transcript)  # the legacy progress line

    summary = None
    ps = _read_json(sd / "progress-summary.json") if wake else {}
    ps_wid = str(ps.get("wake_id") or "").strip()
    text = str(ps.get("summary") or "").strip() if not (ps_wid and ps_wid != wake) else ""
    if text:
        summary = {"label": "summary" if running else "last wake summary", "text": text,
                   "at": parse_when(str(ps.get("timestamp") or ""))}
    elif not running and str(st.get("last_summary") or "").strip():
        summary = {"label": "sleep summary", "text": str(st["last_summary"]).strip(), "at": None}

    card = {
        "n": n, "label": "instance 0 (primary)" if n == 0 else f"instance {n}",
        "running": running, "wake": wake or None,
        "focus": str(st.get("focus") or "") or None if running else None,
        "last_focus": None, "started_at": parse_when(st.get("started_at")) if running else None,
        "turns": turns if running else None, "cost_usd": cost_usd if running else None,
        "blocked_on": str(st.get("blocked_on") or "") or None if running else None,
        "ended_at": None, "last_cost": None, "summary": summary,
        "directives": directives, "followups": followups, "routing": routed,
    }
    if not running and wake:
        card["last_focus"] = transcript_last_focus(transcript) or None
        card["ended_at"] = parse_when(st.get("updated_at"))
        card["last_cost"] = meta.get((wake, track))
    return card
