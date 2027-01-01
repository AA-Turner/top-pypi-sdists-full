# <!-- @scry.entry
# id: code.inbox-reallocation~74e9f99d
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:routing"
#   - "routing"
#   - "topic:instances"
#   - "instances"
#   - "topic:reallocation"
#   - "reallocation"
#   - "stuck-mail"
# summary: >
#   Inbox reallocation, unit 1: at the end of a track's routing pass,
#   find the mail that is unread behind a long-running wake, decide for
#   each message whether it would move to a free instance or stay and
#   why, and append the decision to
#   <track>/.instances/.reallocation-log.jsonl. It moves no file and
#   writes nothing else. Settings in reflect.env (or the environment):
#   REFLECT_REALLOC_MODE (off | log, default log),
#   REFLECT_REALLOC_UNREAD_S (T, default 1800),
#   REFLECT_REALLOC_WAKE_S (W, default 2700). Called by _route_inbox in
#   agent/runtime/dispatch.py; the rules for the work a message is
#   about are in inbox_reallocation_work.py. Also: decide_and_log,
#   stuck mail, busy instance, long-running wake, would-move, stay,
#   instance_if_ordered, reallocation log, decision log, T and W
#   thresholds, rule 4 picker by reads only, dead wake.lock left alone.
# rationale: >
#   On 2026-12-17 the originator's four answers waited 96 minutes
#   behind a 154-minute wake and were moved by hand. Unit 1 of
#   design.inbox-reallocation~4203e49d logs a day of decisions before
#   unit 2 moves anything.
# applies: >
#   reading .reallocation-log.jsonl, changing the stuck thresholds,
#   switching the reallocation step off, building the move of unit 2,
#   changing rule 4's picker in dispatch.py (idle_pick mirrors it)
# seeded_questions:
#   - "Where are the stuck-mail decisions logged?"
#   - "How do I switch inbox reallocation off?"
#   - "What do T and W mean for stuck mail and where are they set?"
#   - "What is instance_if_ordered in the reallocation log?"
#   - "REFLECT_REALLOC_MODE REFLECT_REALLOC_UNREAD_S REFLECT_REALLOC_WAKE_S"
# implements:
#   - "design.inbox-reallocation~4203e49d"
# @scry.entry.end -->
"""Inbox reallocation, unit 1: decide and log, move nothing.

Design: design.inbox-reallocation~4203e49d sections 4, 5, 6 and 8.
`decide_and_log` runs at the end of `_route_inbox`, under the track's
routing lock. It makes no model call, no network call and starts no
process. The only file it writes is the decision log.
"""
from __future__ import annotations

import bisect
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from agent.runtime import inbox_ready as _inbox_ready
from agent.runtime.holders import holder_bases
from agent.runtime.lib import crash_wait as _crash_wait
from agent.runtime.lib import inbox_reallocation_work as _work

LOG_NAME = ".reallocation-log.jsonl"
MODE_KEY = "REFLECT_REALLOC_MODE"
UNREAD_KEY = "REFLECT_REALLOC_UNREAD_S"  # T
WAKE_KEY = "REFLECT_REALLOC_WAKE_S"  # W
DEFAULT_UNREAD_S = 1800
DEFAULT_WAKE_S = 2700


def _now() -> float:
    """The clock of the step. A test replaces it."""
    return time.time()


def log_path(track_dir: Path) -> Path:
    return Path(track_dir) / ".instances" / LOG_NAME


@dataclass(frozen=True)
class Settings:
    mode: str = "log"  # off | log
    unread_s: int = DEFAULT_UNREAD_S
    wake_s: int = DEFAULT_WAKE_S


def read_settings(
    project_root: Path | None = None, global_env: Path | None = None
) -> Settings:
    """The three settings, read now. For each key: the process
    environment, then reflect.env at or above `project_root`, then the
    global reflect.env, then the default. A value that is not a whole
    number of seconds (0 or more) counts as not set."""
    def raw(key: str) -> str:
        from agent.lib.git_author import read_reflect_env_key  # noqa: PLC0415
        return (read_reflect_env_key(key, project_root, global_env) or "").strip()

    def seconds(key: str, default: int) -> int:
        try:
            val = int(raw(key))
        except ValueError:
            return default
        return val if val >= 0 else default

    mode = "off" if raw(MODE_KEY).lower() == "off" else "log"
    return Settings(mode, seconds(UNREAD_KEY, DEFAULT_UNREAD_S), seconds(WAKE_KEY, DEFAULT_WAKE_S))


def _read_int(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _wake_id(base: Path) -> str | None:
    """`wake_id` of the running wake, from the holder's status.yaml."""
    try:
        text = (base / "status.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("wake_id:"):
            val = line.split(":", 1)[1].strip().strip("'\"")
            return val if val and val != "null" else None
    return None


def idle_pick(track_dir: Path, max_instances: int, claimed: set[int], now: float) -> int | None:
    """The instance rule 4's picker would give, worked out by reads only.

    Mirrors `_pick_instance` from "Rule 4" down and `_next_free_instance`
    in dispatch.py: instance 0 first, then the lowest free numbered
    instance below `max_instances`. A lock that names a process makes
    the instance not free, also when that process is dead: the picker
    would remove such a lock and start the instance's crash wait. This
    function removes nothing and writes no mark. A crash-wait mark
    whose wait has ended does not make the instance busy and is left.
    """
    from agent.runtime.lib import rate_limit_hold as _rlh  # noqa: PLC0415

    def idle(n: int) -> bool:
        holder = _crash_wait.holder_dir(track_dir, n)
        if _crash_wait.lock_pid(holder / "wake.lock") is not None:
            return False
        wait = _crash_wait.read(holder)
        if wait is not None and now < wait.until:
            return False
        try:
            return _rlh.active(_rlh.state_dir_for(track_dir, n), now) is None
        except Exception:  # noqa: BLE001 (as _is_instance_rate_limit_held)
            return True

    if 0 not in claimed and idle(0):
        return 0
    for n in range(1, max_instances):
        if n in claimed:
            continue
        inbox = track_dir / ".instances" / str(n) / "inbox"
        if inbox.is_dir() and _inbox_ready.has_ready_md(inbox):
            continue
        if idle(n):
            return n
    return None


def instances_if_ordered(
    oldest_names: list[str],
    auto_assigned: list[tuple[str, int]],
    pick_after: Callable[[set[int]], int | None],
) -> dict[str, int | None]:
    """For each would-move group (named by the file name of its oldest
    message): the instance it would have got in the pass's order.

    Rule 4 hands instances out in one sequence: those it gave in the
    loop, then those its picker would give after the loop. A group
    placed by its oldest file name takes the instance of the first
    rule-4 message that sorts after it; a second group takes the next.
    Nothing is claimed: `pick_after` gets a copy of the claimed set.
    """
    names = [name for name, _n in auto_assigned]
    given = [n for _name, n in auto_assigned]
    extra: list[int] = []
    out: dict[str, int | None] = {}
    for k, oldest in enumerate(sorted(oldest_names)):
        pos = bisect.bisect_left(sorted(names), oldest) + k
        while pos >= len(given) + len(extra):
            nxt = pick_after(set(extra))
            if nxt is None:
                break
            extra.append(nxt)
        seq = given + extra
        out[oldest] = seq[pos] if pos < len(seq) else None
    return out


def _stuck_groups(track_dir, n, base, start, now, cfg, logs_box):
    """Decided groups of one busy instance: [(members, [(decision, cause)])]."""
    inbox = base / "inbox" / ".routing-n0" if n == 0 else base / "inbox"
    if not inbox.is_dir():
        return []
    stats: list[tuple[Path, float]] = []
    for p in _inbox_ready.ready_md_files(inbox):
        try:
            stats.append((p, p.stat().st_mtime))
        except OSError:
            continue
    # A file is routed after it is written, so one younger than T by its
    # modification time cannot be stuck: no log is read for it.
    if not any(now - mtime >= cfg.unread_s for _p, mtime in stats):
        return []
    if logs_box[0] is None:
        logs_box[0] = _work.Logs(track_dir)
    logs = logs_box[0]
    unread: dict[str, _work.Message] = {}
    for p, mtime in stats:
        line = logs.routed(p.stem)
        if line is not None and line.get("instance") != n:
            line = None  # routed elsewhere, then put here by hand
        at = _work.epoch(line.get("at")) if line is not None else None
        unread[p.stem] = _work.Message(
            p, line, at if at is not None else mtime, mtime, _work.read_head(p)
        )
    if not any(now - m.since >= cfg.unread_s for m in unread.values()):
        return []
    fups = _work.Followups(base)
    groups: dict[str, list[_work.Message]] = {}
    for stem in sorted(unread):
        msg = unread[stem]
        msg.work = _work.resolve(msg, logs, fups, unread)
        key = str(msg.work.path) if msg.work is not None else f"\0{stem}"
        groups.setdefault(key, []).append(msg)
    out = []
    for members in groups.values():
        if max(now - m.since for m in members) < cfg.unread_s:
            continue  # the group's oldest message is not stuck yet
        own = [_work.own_class(m, n, start, logs) for m in members]
        out.append((members, _work.decide_group(own)))
    return out


def decide_and_log(
    track_dir: Path,
    max_instances: int,
    auto_assigned: list[tuple[str, int]] | None = None,
    claimed: set[int] | None = None,
    settings: Callable[[], Settings] | None = None,
) -> int:
    """Decide every stuck message of the track and log new decisions.

    `auto_assigned` is, in order, (file name, instance) for each message
    rule 4 assigned in this pass; `claimed` is the pass's claimed set.
    Returns the number of lines written.
    """
    track_dir = Path(track_dir)
    now = _now()
    busy = []
    for n, base in holder_bases(track_dir):
        pid = _crash_wait.lock_pid(base / "wake.lock")
        if pid is not None and _crash_wait.pid_alive(pid):
            busy.append((n, base))
    if not busy:
        return 0
    cfg = settings() if settings is not None else read_settings()
    if cfg.mode != "log":
        return 0
    logs_box: list = [None]
    decided = []  # (n, start, wake_id, members, classes)
    for n, base in busy:
        start = _read_int(base / "last-wake-start.timestamp")
        if start is None or now - start < cfg.wake_s:
            continue
        groups = _stuck_groups(track_dir, n, base, start, now, cfg, logs_box)
        wake_id = _wake_id(base) if groups else None
        for members, classes in groups:
            decided.append((n, start, wake_id, members, classes))
    if not decided:
        return 0

    movers = [min(m.path.name for m in g[3]) for g in decided if g[4][0][0] == _work.WOULD_MOVE]
    pass_claimed = set(claimed or ())
    if_ordered = instances_if_ordered(
        movers,
        list(auto_assigned or ()),
        lambda extra: idle_pick(track_dir, max_instances, pass_claimed | extra, now),
    ) if movers else {}

    path = log_path(track_dir)
    last = {str(e.get("msg_id")): (e.get("decision"), e.get("cause")) for e in _work.read_jsonl(path)}
    iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
    out: list[str] = []
    for n, start, wake_id, members, classes in decided:
        group = [m.stem for m in members]
        target = if_ordered.get(min(m.path.name for m in members))
        for msg, (decision, cause) in zip(members, classes):
            if last.get(msg.stem) == (decision, cause):
                continue
            line = msg.line or {}
            fup = msg.work
            out.append(json.dumps({
                "at": iso,
                "msg_id": msg.stem,
                "id": msg.get("id") or line.get("id"),
                "in_reply_to": msg.get("in_reply_to") or line.get("in_reply_to"),
                "from_instance": n,
                "first_reason": line.get("reason"),
                "first_routed_at": line.get("at"),
                "unread_s": int(now - msg.since),
                "wake_id": wake_id,
                "wake_running_s": int(now - start),
                "work": fup.path.name if fup is not None else None,
                "work_state": fup.state if fup is not None else None,
                "decision": decision,
                "cause": cause,
                "group": group,
                "instance_if_ordered": target if decision == _work.WOULD_MOVE else None,
            }, separators=(",", ":")))
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, ("\n".join(out) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    return len(out)
