# <!-- @scry.entry
# id: code.followup-rebalance~5d882eb5
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:followup"
#   - "followup"
#   - "topic:instances"
#   - "instances"
#   - "topic:routing"
#   - "routing"
#   - "followup-rebalance"
#   - "released-followup"
# summary: >
#   Moves a released followup out of a busy instance's followup/ into an
#   idle sibling's, so released work starts within minutes instead of
#   waiting for the busy instance's wake to end. A followup moves when
#   it has a "## Released <time>" section, was released after the
#   owner's running wake began, has not been written since the release,
#   and has waited REFLECT_FOLLOWUP_REBALANCE_S (default 180) seconds.
#   A followup of a plan unit also stays while another open followup of
#   the same plan and unit in the owner's followup/ was written by the
#   owner's running wake (written since the wake began, and not only by
#   its own release): the wake has touched the unit through that file.
#   The taker is the first instance rule 4 would give (0, then the
#   lowest below max_instances) that is not running, not in a crash
#   wait, not in a rate-limit hold and holds no unread mail or open
#   followup. The move is one rename, after the file is annotated with
#   a "## Rebalanced" section naming the worktrees and branches it
#   mentions, the owner's focus and initiating messages at the move,
#   and a paragraph telling the taker to check that the owner is not
#   already building it. Each move is a line in <track>/.instances/
#   .rebalance-log.jsonl and a followup.rebalanced event. Called by
#   the dispatcher right after _route_inbox. Also: released followup
#   not starting, busy owner, idle instance takes work, rebalance,
#   REFLECT_FOLLOWUP_REBALANCE, REFLECT_FOLLOWUP_REBALANCE_S,
#   .rebalance-log.jsonl, followup.rebalanced, Stagebase U2 incident,
#   instance 2 busy instances 6 to 9 idle, held followup reallocation,
#   touched per plan unit, same plan and unit, addendum followup, P20
#   moved to instance 8, taker check, owner_focus,
#   design.followup-rebalance-by-unit.
# rationale: >
#   On 2026-12-22 a followup released at 19:59Z into busy instance 2
#   waited 40 minutes while four instances sat idle, because rule 4
#   routes mail only and nothing moved a followup an instance already
#   held. Originator directive c2371629. On 2026-12-24 it moved plan
#   unit P20's followup away from the instance building P20's addendum;
#   architect request 8b6cafa3 made "touched" a test per plan unit.
# applies: >
#   changing when released work moves, tuning the wait, reading
#   .rebalance-log.jsonl, debugging a followup that did not start,
#   changing which instance counts as idle for held work
# seeded_questions:
#   - "Why did a released followup not start in an idle instance?"
#   - "Where is the followup rebalance logged?"
#   - "How do I switch the followup rebalance off?"
#   - "REFLECT_FOLLOWUP_REBALANCE_S wait before an idle instance takes work"
#   - "followup.rebalanced event"
#   - "Why did the rebalancer not move a released plan unit's followup?"
#   - "rebalancer same plan and unit skip"
# depends_on:
#   - "design.followup-rebalance-by-unit~9812054e"
# @scry.entry.end -->
"""Rebalance released followups from a busy instance to an idle one.

The dispatcher calls `rebalance` once per tick per track, after the mail
routing pass. Nothing here runs a model or starts a process: the taker is
started by the tick that follows, because an instance with an open
followup is started by `fire_if_signal_cli`.

What may move (all must hold):

* the owner has a wake.lock that names a live process;
* the followup is a top-level ``followup/*.md`` of the owner with a
  ``## Released <UTC>`` section, and no ``## Rebalanced`` section after it;
* the release came after the owner's wake began
  (``last-wake-start.timestamp``): a wake that began later had the
  followup in its briefing;
* the file was not written after the release (its modification time is
  at most SLACK_S past the release): the running wake has not touched it;
* ``wait_s`` seconds have passed since the release;
* when the followup declares a plan and a unit: no other top-level
  ``followup/*.md`` of the owner declares the same plan and unit and
  was written by the owner's running wake. "Written by the wake" is a
  modification time at or after ``last-wake-start.timestamp`` that is
  not that file's own release (more than SLACK_S past its last
  ``## Released``, or no such section, as in a followup the boot
  wrote). The wake has touched the unit through that other file
  (design.followup-rebalance-by-unit~9812054e). Either file may be an
  addendum's. A file in ``.completed/`` or ``blocked-on-trigger/``
  holds nothing.

The ``## Rebalanced`` section the mover appends gives the taker the
owner's ``focus`` and ``initiating_messages`` as status.yaml held them at
the move, and a paragraph that tells it to check, before it builds, that
the owner's wake is not already building the work. Code cannot see an
owner that builds a unit without writing any of its files.

The move is crash safe: the file is annotated in place (atomic replace),
then moved with one rename, so it is in exactly one instance at any
time. A failed rename puts the text and the modification time back.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from agent.runtime import inbox_ready as _inbox_ready
from agent.runtime.holders import holder_bases
from agent.runtime.lib import crash_wait as _crash_wait

LOG_NAME = ".rebalance-log.jsonl"
MODE_KEY = "REFLECT_FOLLOWUP_REBALANCE"
WAIT_KEY = "REFLECT_FOLLOWUP_REBALANCE_S"
# Three minutes: the dispatcher ticks every 60 s, so this is at least two
# ticks, enough for an owner that is about to finish to take the work
# itself, and short against the 40 minute wake of the 2026-12-22 incident.
DEFAULT_WAIT_S = 180
# release() writes the file and renames it within a second; a write more
# than this long after the release is the running wake's.
SLACK_S = 5
DEFAULT_WORKTREES_ROOT = Path("/mnt/ext/worktrees")

_RELEASED_RE = re.compile(r"^## Released (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s*$", re.M)
_REBALANCED_RE = re.compile(r"^## Rebalanced (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s*$", re.M)


def _now() -> float:
    return time.time()


def _rename(src: Path, dst: Path) -> None:
    """The one rename that moves the file. A test replaces it."""
    os.rename(src, dst)


@dataclass(frozen=True)
class Settings:
    mode: str = "on"  # on | off
    wait_s: int = DEFAULT_WAIT_S


def read_settings(
    project_root: Path | None = None, global_env: Path | None = None
) -> Settings:
    """Mode and wait, read now: the process environment, then reflect.env
    at or above `project_root`, then the global reflect.env, then the
    default. A wait that is not a whole number of seconds (0 or more)
    counts as not set."""
    def raw(key: str) -> str:
        from agent.lib.git_author import read_reflect_env_key  # noqa: PLC0415
        return (read_reflect_env_key(key, project_root, global_env) or "").strip()

    try:
        wait = int(raw(WAIT_KEY))
    except ValueError:
        wait = DEFAULT_WAIT_S
    if wait < 0:
        wait = DEFAULT_WAIT_S
    return Settings("off" if raw(MODE_KEY).lower() == "off" else "on", wait)


def log_path(track_dir: Path) -> Path:
    return Path(track_dir) / ".instances" / LOG_NAME


def _epoch(iso: str) -> float:
    import calendar  # noqa: PLC0415
    return float(calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")))


def _iso(epoch: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def _read_int(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _wake_id(base: Path) -> str | None:
    try:
        text = (base / "status.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("wake_id:"):
            val = line.split(":", 1)[1].strip().strip("'\"")
            return val if val and val != "null" else None
    return None


def _running(base: Path) -> bool:
    pid = _crash_wait.lock_pid(base / "wake.lock")
    return pid is not None and _crash_wait.pid_alive(pid)


def _is_idle(track_dir: Path, n: int, base: Path, now: float) -> bool:
    """Rule 4's tests for a free instance, by reads only, and no work of
    its own waiting: not running, not in a crash wait, not in a
    rate-limit hold, no unread mail, no open followup."""
    if (base / "wake.lock").is_file():
        return False  # a lock, live or dead: the dispatcher's reaper decides
    wait = _crash_wait.read(base)
    if wait is not None and now < wait.until:
        return False
    try:
        from agent.runtime.lib import rate_limit_hold as _rlh  # noqa: PLC0415
        if _rlh.active(_rlh.state_dir_for(track_dir, n), now) is not None:
            return False
    except Exception:  # noqa: BLE001 (as dispatch._is_instance_rate_limit_held)
        pass
    inbox = base / "inbox" / ".routing-n0" if n == 0 else base / "inbox"
    if inbox.is_dir() and _inbox_ready.has_ready_md(inbox):
        return False
    fdir = base / "followup"
    if fdir.is_dir() and any(p.is_file() for p in fdir.glob("*.md")):
        return False
    return True


def _owner_status(base: Path) -> tuple[str, list[str]]:
    """(focus, initiating_messages) from the owner's status.yaml, read
    with a YAML parser because ``focus`` can span lines. ('', []) when
    the file cannot be read."""
    try:
        import yaml  # noqa: PLC0415
        data = yaml.safe_load(
            (base / "status.yaml").read_text(encoding="utf-8", errors="replace"))
    except Exception:  # noqa: BLE001 (OSError, yaml.YAMLError: the move goes on)
        return "", []
    if not isinstance(data, dict):
        return "", []
    focus = " ".join(str(data.get("focus") or "").split())
    msgs = data.get("initiating_messages")
    msgs = [str(m) for m in msgs] if isinstance(msgs, list) else []
    return focus, msgs


# @scry.bind touched-per-unit~2c52373a design.followup-rebalance-by-unit~9812054e#Decision "touched" is read per plan unit
def _wake_is_on_the_unit(path: Path, fdir: Path, start: int) -> bool:
    """True when `path` declares a plan and a unit, and another top-level
    followup in `fdir` declares the same two and was written by the wake
    that began at `start`. A file whose last write is its own release was
    not written by the wake: two parked files of one unit that a release
    wrote together do not hold each other."""
    from agent.lib.plan_ledger import followup_meta  # noqa: PLC0415
    mine = followup_meta(path)
    if not (mine["plan"] and mine["unit"]):
        return False
    for other in sorted(fdir.glob("*.md")):
        if other.name == path.name:
            continue
        try:
            mtime = other.stat().st_mtime
        except OSError:
            continue
        if mtime < start:
            continue  # as the wake's boot found it
        meta = followup_meta(other)
        if (meta["plan"], meta["unit"]) != (mine["plan"], mine["unit"]):
            continue
        try:
            released = _RELEASED_RE.findall(
                other.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if released and mtime <= _epoch(released[-1]) + SLACK_S:
            continue  # written by its release, not by the wake
        return True
    return False


def _worktrees(text: str, track: str, wake_id: str | None,
               root: Path) -> tuple[list[str], list[str]]:
    """(named, claimed): worktree paths and branches the followup text
    names, and worktrees the owner's running wake has claimed (it may
    hold them for other work)."""
    named: list[str] = []
    for pat in (r"/\S*worktrees/[\w.\-]+", rf"\b{re.escape(track)}/[\w.\-]+"):
        for m in re.finditer(pat, text):
            tok = m.group(0).rstrip(".,;:)")
            if tok not in named:
                named.append(tok)
    claimed: list[str] = []
    if wake_id and root.is_dir():
        try:
            dirs = sorted(root.iterdir())
        except OSError:
            dirs = []
        for d in dirs:
            try:
                body = (d / ".reflect-claim").read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if f"wake_id={wake_id}" in body.splitlines():
                claimed.append(str(d))
    return named, claimed


_TAKER_CHECK = (
    "Before you build: instance {n}'s wake may already be building this.\n"
    "Read its status.yaml, its followup/ and the track's live board. If it\n"
    "is building it, post on the live board where this file is, and do not\n"
    "build and do not report; the instance that lands the work closes this\n"
    "file.\n"
)


def _section(at: str, frm: int, to: int, reason: str,
             named: list[str], claimed: list[str],
             focus: str = "", initiating: list[str] | None = None) -> str:
    out = (
        f"## Rebalanced {at}\n"
        f"from: instance {frm}\n"
        f"to: instance {to}\n"
        f"reason: {reason}\n"
    )
    out += ("worktrees and branches the followup names: " + ", ".join(named) + "\n"
            if named else "worktrees and branches the followup names: none\n")
    if claimed:
        out += ("worktrees claimed by the owner's running wake (may be for "
                "other work): " + ", ".join(claimed) + "\n")
    out += f"owner's focus at the move: {focus or 'none'}\n"
    out += ("messages the owner's wake was started for: "
            + (", ".join(initiating) if initiating else "none") + "\n")
    out += "\n" + _TAKER_CHECK.format(n=frm)
    return out


def _annotate_and_move(src: Path, dst: Path, section: str) -> bool:
    """Append `section` to `src` (atomic replace), then rename it to `dst`.
    False, with the text and modification time put back, when either
    step fails."""
    try:
        st = src.stat()
        original = src.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    sep = "" if original.endswith("\n\n") else ("\n" if original.endswith("\n") else "\n\n")
    tmp = src.with_name("." + src.name + ".rebalance-tmp")
    try:
        tmp.write_text(original + sep + section, encoding="utf-8")
        os.replace(tmp, src)
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            raise OSError(f"{dst} exists")
        _rename(src, dst)
        return True
    except OSError:
        try:
            tmp.write_text(original, encoding="utf-8")
            os.replace(tmp, src)
            os.utime(src, (st.st_atime, st.st_mtime))
        except OSError:
            pass
        return False


def _candidates(track_dir: Path, now: float, wait_s: int) -> list[dict]:
    out: list[dict] = []
    for n, base in holder_bases(track_dir):
        if not _running(base):
            continue
        start = _read_int(base / "last-wake-start.timestamp")
        fdir = base / "followup"
        if start is None or not fdir.is_dir():
            continue
        for p in sorted(fdir.glob("*.md")):
            try:
                st = p.stat()
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            released = _RELEASED_RE.findall(text)
            if not released:
                continue
            rel_at = _epoch(released[-1])
            if rel_at < start:
                continue  # in the wake's briefing from its first turn
            if st.st_mtime > rel_at + SLACK_S:
                continue  # the running wake has written it
            if now - rel_at < wait_s:
                continue
            again = _REBALANCED_RE.findall(text)
            if again and _epoch(again[-1]) >= rel_at:
                continue  # moved once for this release
            # Last, so a tick with no candidate does not load the plan code.
            if _wake_is_on_the_unit(p, fdir, start):
                continue  # the running wake has touched the unit
            out.append({"n": n, "base": base, "path": p, "text": text,
                        "mtime": st.st_mtime, "released_at": rel_at})
    out.sort(key=lambda c: (c["released_at"], c["path"].name))
    return out


def rebalance(
    track_dir: Path,
    max_instances: int,
    *,
    now: float | None = None,
    settings: Callable[[], Settings] | None = None,
    worktrees_root: Path | None = None,
) -> list[dict]:
    """Move released followups of busy instances to idle ones.

    Returns one dict per move (the log line). Runs under the track's
    routing lock, so it does not race the mail routing pass.
    """
    track_dir = Path(track_dir)
    now = _now() if now is None else now
    cfg = settings() if settings is not None else read_settings()
    if cfg.mode == "off":
        return []
    instances_dir = track_dir / ".instances"
    # Cheap exit: no instance has a wake running, nothing can be stuck.
    if not any(_running(base) for _n, base in holder_bases(track_dir)):
        return []
    cands = _candidates(track_dir, now, cfg.wait_s)
    if not cands:
        return []

    instances_dir.mkdir(parents=True, exist_ok=True)
    try:
        lock_fd = open(instances_dir / ".routing.lock", "w")
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX)
    except OSError:
        return []
    moved: list[dict] = []
    try:
        taken: set[int] = set()
        bases = dict(holder_bases(track_dir))
        for c in cands:
            owner, src = c["n"], c["path"]
            if not src.is_file() or src.stat().st_mtime != c["mtime"]:
                continue  # changed since it was read
            taker = None
            for n in [0, *range(1, max(max_instances, 1))]:
                if n == owner or n in taken:
                    continue
                base = bases.get(n) or (track_dir if n == 0 else instances_dir / str(n))
                if _is_idle(track_dir, n, base, now):
                    taker = (n, base)
                    break
            if taker is None:
                break  # none idle now; the next tick looks again
            n, base = taker
            owner_wake = _wake_id(c["base"])
            named, claimed = _worktrees(
                c["text"], track_dir.name, owner_wake,
                worktrees_root if worktrees_root is not None else DEFAULT_WORKTREES_ROOT)
            waited = int(now - c["released_at"])
            reason = (
                f"released at {_iso(c['released_at'])}; instance {owner}'s wake"
                f"{' ' + owner_wake if owner_wake else ''} was still running {waited}s later"
                f" and had not written the file; instance {n} was idle"
            )
            at = _iso(now)
            dst = base / "followup" / src.name
            focus, initiating = _owner_status(c["base"])
            section = _section(at, owner, n, reason, named, claimed,
                               focus, initiating)
            if not _annotate_and_move(src, dst, section):
                continue
            taken.add(n)
            entry = {
                "at": at,
                "track": track_dir.name,
                "followup": src.name,
                "from_instance": owner,
                "to_instance": n,
                "reason": reason,
                "released_at": _iso(c["released_at"]),
                "waited_s": waited,
                "owner_wake_id": owner_wake,
                "owner_focus": focus,
                "worktrees": named,
            }
            _append_log(log_path(track_dir), entry)
            _emit(track_dir, entry)
            moved.append(entry)
    finally:
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
            lock_fd.close()
        except Exception:  # noqa: BLE001
            pass
    return moved


def _append_log(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (json.dumps(entry, separators=(",", ":")) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except OSError:
        pass


def _emit(track_dir: Path, entry: dict) -> None:
    try:
        from agent.runtime.events import emit_event  # noqa: PLC0415
        emit_event(
            "followup.rebalanced",
            track=track_dir.name,
            wake_id="",
            payload=dict(entry),
            runtime_root=track_dir.parent.parent,
        )
    except Exception:  # noqa: BLE001 (an event is not the move)
        pass
