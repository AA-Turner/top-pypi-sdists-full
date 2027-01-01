"""reflection dispatcher — cron entry point.

One cron entry, forever. Iterates agent/runtime/tracks/*/ and fires per-track
wakes for tracks that have signal. Each holder's signals are read in this
process (agent/runtime/lib/signal_precheck.py, unit RN1 of
design.secondary-replica-boxes~6455c0c3); a background check process
(agent.lib.tick fire-if-signal) starts only for a holder with a signal or a
dead lock, and tracks run concurrently through those checks.

The full signal check and lock acquisition live in agent/lib/tick.py — the
Python module is the single source of truth for "should this track wake?"
The precheck only decides whether a check could do anything; it never
starts a wake itself.

Adding a track: mkdir -p agent/runtime/tracks/{name}/inbox/
Decommissioning: mv agent/runtime/tracks/{name} agent/runtime/tracks/.decommissioned/
No crontab change needed for either operation.

Dry-run mode (no wakes fired, signal state printed):
    reflect-dispatch --dry-run

Suggested crontab:
    * * * * * cd /mnt/ext/reflection && reflect-dispatch >> /tmp/reflect-dispatch.log 2>&1

Requirements: reflect-wake must accept --track <name> and export
REFLECT_TRACK to the Python runtime.

The console script ``reflect-dispatch`` in pyproject.toml points here.
``bin/reflect-dispatch`` was a bash predecessor retired 2026-05-11
(commit c752f324e) and deleted 2026-12-07.
"""
from __future__ import annotations

import fcntl
import json
import os
import queue
import re
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

# SD (authority-enforcement-v2): live-key injection imports
# (imported lazily inside _fire_tracks to avoid startup cost)


import yaml


from agent.lib.root import resolve_project_root
from agent.lib.scry_path import resolve_scry_data_dir, resolve_project_db, resolve_heartbeat_log
from agent.lib.killswitch import (
    LAST_TICK_MODE_NAME,
    HaltMode,
    check_halt,
    emit_post_panic_summary,
    panic_flag_path,
)
from agent.runtime.track_flags import is_manual
from agent.runtime.lib import crash_wait as _crash_wait

PROJECT_ROOT = resolve_project_root()
TRACKS_DIR = PROJECT_ROOT / "agent" / "runtime" / "tracks"
PROJECTS_DIR = PROJECT_ROOT / "agent" / "projects"


def _project_root_for_track(track_dir: Path) -> Path:
    """Compute REFLECT_PROJECT_ROOT for a track directory (DR18.1).

    Returns orchestrator root for global tracks; resolved project root for
    project-nested tracks.

    Uses string-prefix matching on the UNRESOLVED (no symlink traversal)
    absolute path — mirrors the bash _project_root_for_track() exactly.
    A project-nested track path like agent/projects/foo/agent/runtime/tracks/bar
    resolves to the foo project's real root; a global track returns PROJECT_ROOT.
    """
    # Normalize to absolute WITHOUT following symlinks
    if track_dir.is_absolute():
        abs_track_dir = track_dir
    else:
        abs_track_dir = PROJECT_ROOT / track_dir

    if not PROJECTS_DIR.is_dir():
        return PROJECT_ROOT

    # projects_abs: absolute path to agent/projects/ without symlink traversal
    projects_abs = PROJECT_ROOT / "agent" / "projects"

    try:
        rel = abs_track_dir.relative_to(projects_abs)
    except ValueError:
        return PROJECT_ROOT  # not inside projects/ — global track

    # First component of rel is the project name
    proj_name = rel.parts[0]
    proj_link = projects_abs / proj_name
    try:
        return proj_link.resolve()
    except Exception:
        return PROJECT_ROOT


def _check_double_dispatch() -> None:
    """DR21: Refuse if any linked project has a double-dispatch entry.

    A linked project should NOT also be running its own scoped dispatcher,
    whether via cron (all platforms) or a LaunchAgent (macOS).
    Detected by checking if any linked project's real path appears in the
    current crontab alongside reflect-dispatch, or if a matching LaunchAgent
    is loaded on macOS.

    Raises SystemExit(1) on violation, printing a remediation message.
    """
    if not PROJECTS_DIR.is_dir():
        return

    try:
        result = subprocess.run(
            ["crontab", "-l"],
            capture_output=True, text=True,
        )
        crontab_lines = result.stdout if result.returncode == 0 else ""
    except Exception:
        crontab_lines = ""

    # On macOS, also check per-project LaunchAgents.
    _on_macos = sys.platform == "darwin"
    _launchagent_label_fn = None
    _is_launchagent_loaded_fn = None
    if _on_macos:
        try:
            from agent.cli.ops.launchd import (
                is_launchagent_loaded as _is_launchagent_loaded_fn,  # type: ignore
                launchagent_label as _launchagent_label_fn,  # type: ignore
            )
        except ImportError:
            pass  # Launchd helpers unavailable; skip that branch

    for proj_link in sorted(PROJECTS_DIR.iterdir()):
        if not proj_link.is_dir():
            continue
        proj_name = proj_link.name
        if proj_name.startswith("."):
            continue
        try:
            real_proj = str(proj_link.resolve())
        except Exception:
            continue
        if not real_proj:
            continue  # dead symlink; skip
        # A project a test run left linked here is not a live project:
        # it must not make the live dispatcher refuse to run.
        try:
            from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
                is_leaked_test_project,
            )
            if is_leaked_test_project(Path(real_proj), PROJECT_ROOT):
                print(
                    f"[dispatch] ignoring linked project {proj_name} -> "
                    f"{real_proj}: it is inside a pytest temp folder",
                    file=sys.stderr,
                )
                continue
        except ImportError:
            pass

        for line in crontab_lines.splitlines():
            if real_proj in line and "reflect-dispatch" in line:
                msg = (
                    "ERROR: dispatch config invalid\n"
                    f"  {proj_name} ({real_proj}) is symlinked at agent/projects/{proj_name}\n"
                    f"  AND has a scoped cron line: {line}\n"
                    "\n"
                    "  Resolve by removing exactly one:\n"
                    f"  (a) remove the symlink:    reflect project unlink {proj_name}\n"
                    f"  (b) remove the cron line:  crontab -e   (delete the {proj_name} dispatch line)\n"
                    "\n"
                    "  Refusing to run. See agent/design/design.multi-project-reflection~f7fd5be0.md DR2.1."
                )
                # stderr only.  cron (2>&1) and the LaunchAgent
                # (StandardErrorPath) both send it to the dispatch log.
                # This function used to append to /tmp/reflect-dispatch.log
                # itself, so a test that called it wrote into the live log.
                print(msg, file=sys.stderr, flush=True)
                sys.exit(1)

        # macOS: check if the linked project has its own LaunchAgent loaded.
        if (
            _on_macos
            and _launchagent_label_fn is not None
            and _is_launchagent_loaded_fn is not None
        ):
            try:
                label = _launchagent_label_fn(Path(real_proj))
                if _is_launchagent_loaded_fn(label):
                    msg = (
                        "ERROR: dispatch config invalid\n"
                        f"  {proj_name} ({real_proj}) is symlinked at agent/projects/{proj_name}\n"
                        f"  AND has a loaded LaunchAgent: {label}\n"
                        "\n"
                        "  Resolve by removing exactly one:\n"
                        f"  (a) remove the symlink:        reflect project unlink {proj_name}\n"
                        f"  (b) remove the LaunchAgent:    reflect launchd uninstall --project {real_proj}\n"
                        "\n"
                        "  Refusing to run. See agent/design/design.multi-project-reflection~f7fd5be0.md DR2.1."
                    )
                    print(msg, file=sys.stderr, flush=True)
                    sys.exit(1)
            except Exception:
                pass  # Non-fatal; don't block startup on helper errors


def _dry_run() -> None:
    """Print signal state for all global tracks without firing any wakes.

    Mirrors the bash script's dry-run path: only global tracks are checked.
    Project-nested tracks are not iterated (they are a live-mode-only concern).
    """
    from agent.lib.tick import check_track_signal  # noqa: PLC0415

    if not TRACKS_DIR.is_dir():
        return

    for track_dir in sorted(TRACKS_DIR.iterdir()):
        if not track_dir.is_dir() or track_dir.is_symlink():  # symlink: old name
            continue
        name = track_dir.name
        if name.startswith("."):
            continue
        if is_manual(track_dir):
            continue
        if (track_dir / "human.flag").exists():
            continue
        try:
            sig = check_track_signal(name)
            if sig.should_fire:
                print(f"[{name}] would fire: {sig.reason}", flush=True)
            else:
                print(f"[{name}] no signal", flush=True)
        except Exception as exc:
            print(f"[{name}] error checking signal: {exc}", flush=True)


def _load_track_config(track_dir: Path) -> dict:
    """Load config.yaml from a track directory, returning {} on any failure."""
    cfg_path = track_dir / "config.yaml"
    if not cfg_path.is_file():
        return {}
    try:
        return yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


# The crash wait: how long the dispatcher does not start a holder after
# it removed the holder's dead wake.lock.  The rule and its file live in
# agent/runtime/lib/crash_wait.py (code.crash-wait~a07c2cfb).
_CRASH_BACKOFF_SECS = _crash_wait.WAIT_S


def _is_instance_busy(track_dir: Path, n: int) -> bool:
    """Return True if instance n has a wake.lock that names a live process.

    Side effect, for a lock that names a dead process (the wake was
    killed before it could remove its lock): the lock is removed and the
    holder's crash wait starts (mark .crash-backoff.timestamp, one
    track.recovered event).  The holder's own check process prints the
    tick-log line and starts no wake until the wait has ended
    (agent.lib.tick._crash_wait_skip).

    A lock that names no process (empty, unreadable) is not a death: it
    is removed and no crash wait starts.
    """
    holder = _crash_wait.holder_dir(track_dir, n)
    lock = holder / "wake.lock"
    if not lock.is_file():
        return False
    pid = _crash_wait.lock_pid(lock)
    if pid is None:
        try:
            lock.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    if _crash_wait.pid_alive(pid):
        return True
    wait = _crash_wait.reap_dead_lock(
        lock, track_dir.name, found_by=_crash_wait.FOUND_BY_ROUTING
    )
    if wait is not None:
        print(
            f"[dispatch] dead lock n={n} in {track_dir.name} (pid {pid}): "
            f"crash wait started, not started for {_CRASH_BACKOFF_SECS}s",
            file=sys.stderr,
        )
    return False


def _is_instance_in_crash_backoff(track_dir: Path, n: int) -> bool:
    """Return True if instance n is inside its crash wait: the dispatcher
    removed its dead wake.lock less than _CRASH_BACKOFF_SECS ago.

    Removes the mark once the wait has ended.
    """
    try:
        return _crash_wait.current(_crash_wait.holder_dir(track_dir, n)) is not None
    except Exception:  # noqa: BLE001
        return False


def _is_instance_rate_limit_held(track_dir: Path, n: int) -> bool:
    """True if instance n is inside a rate_limit hold: its last wake ended
    on the model API's rate-limit error and the hold has not ended.

    The hold is rate-limit-hold.json in the instance's state folder
    (code.rate-limit-hold~694bcb7c), not .crash-backoff.timestamp, so a
    reader can tell a refusal from a crash.  Routing treats a held
    instance as it treats one in crash back-off: new mail is not given
    to it.  The start check (agent.lib.tick._rate_limit_hold_skip) is
    what keeps a held instance from starting; there the rate_limit hold
    wins over backlog and over a next-wake-by in the past.

    Reads only; an unreadable file counts as no hold.
    """
    try:
        from agent.runtime.lib import rate_limit_hold as _rlh  # noqa: PLC0415

        return _rlh.active(_rlh.state_dir_for(track_dir, n)) is not None
    except Exception:  # noqa: BLE001
        return False


def _recover_dead_instance_work(track_dir: Path, n: int) -> int:
    """Recover stranded work from a dead instance n>=1.

    When instance n exits abnormally (OOM kill, unhandled error), its
    open followups and unconsumed inbox messages are stranded. This
    function moves them to the track root so the next wake can drain them.

    Returns the count of items recovered (followups + inbox messages).
    Safe to call when instance is idle (no-op if no stranded work).
    """
    if n < 1:
        return 0
    inst_dir = track_dir / ".instances" / str(n)
    if not inst_dir.is_dir():
        return 0
    recovered = 0

    # Recover open followups → track root followup/
    inst_followup = inst_dir / "followup"
    track_followup = track_dir / "followup"
    if inst_followup.is_dir():
        track_followup.mkdir(parents=True, exist_ok=True)
        for fup in sorted(inst_followup.glob("*.md")):
            if not fup.is_file():
                continue
            dest = track_followup / fup.name
            if dest.exists():
                # Already recovered by a prior run — skip
                continue
            try:
                import shutil
                shutil.copy2(str(fup), str(dest))
                print(
                    f"[dispatch] recovered followup from n={n}: {fup.name}",
                    file=sys.stderr,
                )
                recovered += 1
            except OSError as exc:
                print(
                    f"[dispatch] failed to recover followup {fup.name}: {exc}",
                    file=sys.stderr,
                )

    # Recover unconsumed inbox messages → track root inbox/
    inst_inbox = inst_dir / "inbox"
    track_inbox = track_dir / "inbox"
    if inst_inbox.is_dir():
        track_inbox.mkdir(parents=True, exist_ok=True)
        consumed_names = set()
        consumed_dir = inst_inbox / ".consumed"
        if consumed_dir.is_dir():
            consumed_names = {p.name for p in consumed_dir.glob("*.md")}
        for msg in sorted(inst_inbox.glob("*.md")):
            if not msg.is_file() or msg.name in consumed_names:
                continue
            dest = track_inbox / msg.name
            if dest.exists():
                continue
            try:
                import shutil
                shutil.copy2(str(msg), str(dest))
                print(
                    f"[dispatch] recovered inbox msg from n={n}: {msg.name}",
                    file=sys.stderr,
                )
                recovered += 1
            except OSError as exc:
                print(
                    f"[dispatch] failed to recover inbox msg {msg.name}: {exc}",
                    file=sys.stderr,
                )

    if recovered:
        print(
            f"[dispatch] {track_dir.name} n={n}: recovered {recovered} stranded item(s)",
            file=sys.stderr,
        )
    return recovered


def _count_active_instances(track_dir: Path, max_instances: int) -> int:
    """Count running instance n>=1 slots (does not count n=0)."""
    instances_dir = track_dir / ".instances"
    if not instances_dir.is_dir():
        return 0
    count = 0
    for n in range(1, max_instances):
        if _is_instance_busy(track_dir, n):
            count += 1
    return count


def _has_pending_inbox(track_dir: Path, n: int) -> bool:
    """True if instance n (n>=1) already holds routed, unconsumed messages."""
    inbox = track_dir / ".instances" / str(n) / "inbox"
    return inbox.is_dir() and _inbox_ready.has_ready_md(inbox)


def _n0_has_pending_inbox(track_dir: Path) -> bool:
    """True if instance 0 already holds routed, unconsumed messages.

    Without this a multi-instance track whose instance 0 waits for a wake
    slot (the box's wake cap) was given one more message every pass, and
    its next boot took them all (2026-12-31: 22 directives on one
    reflect-worker wake while idle instances had none). A track of one
    instance keeps getting all its mail at once.
    """
    inbox = track_dir / "inbox" / ".routing-n0"
    return inbox.is_dir() and _inbox_ready.has_ready_md(inbox)


def _next_free_instance(
    track_dir: Path, max_instances: int, claimed: set[int] | None = None
) -> int | None:
    """Return the smallest free n>=1 slot, or None if all full.

    A slot is not free if its wake is running, if it already holds routed
    but unconsumed messages, if it is in crash backoff, if it is inside
    a rate-limit hold, or if this routing pass already claimed it.
    Without the claimed and pending-inbox checks every message in one
    pass picked the same slot (2026-12-07: five cleanbook swarm lanes
    all routed to n=1).
    """
    claimed = claimed or set()
    for n in range(1, max_instances):
        if (
            n in claimed
            or _is_instance_busy(track_dir, n)
            or _has_pending_inbox(track_dir, n)
            or _is_instance_in_crash_backoff(track_dir, n)
            or _is_instance_rate_limit_held(track_dir, n)
        ):
            continue
        return n
    return None


def _instance_has_signal(track_dir: Path, n: int) -> bool:
    """True if instance n>=1 has pending inbox messages or open followups.

    Used by _fire_tracks to include stranded instances — ones with
    work already in their queue from a prior routing pass, even when no
    new message was routed to them this tick.  Without this check a
    crashed instance's inbox is a deadlock: _pick_instance sees the
    pending inbox and skips the slot (not free); _fire_tracks skips the
    instance (not newly routed); the work sits there forever.
    """
    if n < 1:
        return False
    inst_dir = track_dir / ".instances" / str(n)
    # Unconsumed inbox messages
    inbox = inst_dir / "inbox"
    if inbox.is_dir() and _inbox_ready.has_ready_md(inbox):
        return True
    # Active followups (top-level *.md, not inside subdirs)
    followup_dir = inst_dir / "followup"
    if followup_dir.is_dir() and any(
        f for f in followup_dir.glob("*.md") if f.is_file()
    ):
        return True
    return False


def _instance_dirs_on_disk(track_dir: Path) -> list[int]:
    """Numbers (n >= 1) of the .instances/<n>/ directories on disk, in order.

    Not bounded by max_instances: an instance directory left from a higher
    setting still holds followups and still gets mail
    (design.synthetic-track-instances~e05399ab, "An instance at or above
    max_instances").
    """
    return [n for n, _base in _holder_bases(track_dir) if n >= 1]


def _routing_applies(track_dir: Path, max_instances: int) -> bool:
    """True when the routing pass runs for this track.

    It runs when the track may have several instances (max_instances >= 2),
    and also on a track set to one instance that has inbox/.routing-n0/ or
    a numbered .instances/<n>/ directory: instance 0's BOOT reads only
    inbox/.routing-n0/ once that folder exists, and only the routing pass
    fills it; and a reply to an instance that still holds work has to be
    moved to that instance. A track that never had instances has neither,
    and instance 0 reads inbox/ itself.
    """
    if max_instances >= 2:
        return True
    if (track_dir / "inbox" / ".routing-n0").is_dir():
        return True
    return bool(_instance_dirs_on_disk(track_dir))


def _parse_routing_log(routing_log: Path, msg_id: str) -> int | None:
    """Scan routing log (last 1000 lines) for a message; return its instance.

    ``msg_id`` matches either an entry's ``msg_id`` (the inbox file stem)
    or its ``id`` (the frontmatter UUID v4). Validated sends carry the
    UUID in ``in_reply_to`` (spec.inbox-protocol~0171a19a §3.6); older
    log entries carry only the stem.
    """
    if not routing_log.is_file():
        return None
    try:
        lines = routing_log.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in reversed(lines[-1000:]):
            try:
                entry = json.loads(line)
                if msg_id in (entry.get("msg_id"), entry.get("id")):
                    return int(entry["instance"])
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
    except OSError:
        pass
    return None


def _append_routing_log(routing_log: Path, entry: dict) -> None:
    """Append one JSON line to .instances/.routing-log.jsonl (append-only)."""
    routing_log.parent.mkdir(parents=True, exist_ok=True)
    try:
        line = json.dumps(entry, separators=(",", ":")) + "\n"
        with open(routing_log, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


# Holder resolution lives in agent/runtime/holders.py so the benchmark
# lifecycle reconciler can share it without importing the dispatcher
# (design.benchmark-lifecycle-loop~4ff27575 section 6).
from agent.runtime.holders import (  # noqa: E402
    STEM_TS_RE as _STEM_TS_RE,
    followup_source_stem as _followup_source_stem,
    held_work_files as _held_work_files,
    holder_bases as _holder_bases,
)
# One rule for "is this inbox file finished?" (code.inbox-ready~0ddd71d9).
from agent.runtime import inbox_ready as _inbox_ready  # noqa: E402
from agent.runtime import inbox_received as _inbox_received  # noqa: E402
from agent.runtime.lib import planning_backoff as _planning_backoff  # noqa: E402
# A reply waiting beside its original is routed after it (code.reply-order).
from agent.runtime.lib import reply_order as _reply_order  # noqa: E402
# Which instance sent which message (code.runtime-sent-log~98340f72).
from agent.runtime import sent_log as _sent_log  # noqa: E402
# Stuck mail behind a long wake: decide and log (code.inbox-reallocation~74e9f99d).
from agent.runtime.lib import inbox_reallocation as _realloc  # noqa: E402


def _find_held_work_ref(
    text: str, track_dir: Path, max_instances: int
) -> int | None:
    """Instance whose held work `text` names, or None.

    A file is named when `text` contains its stem, or (followups only) the
    stem of the message it was minted from. Several matches: the most
    recently modified matching file decides.
    """
    if not text:
        return None
    best: tuple[float, int] | None = None
    for n, p, is_fup in _held_work_files(track_dir, max_instances):
        keys = [p.stem]
        if is_fup:
            src = _followup_source_stem(p)
            if src:
                keys.append(src)
        if not any(k and k in text for k in keys):
            continue
        try:
            mtime = p.stat().st_mtime
        except OSError:
            continue
        if best is None or mtime > best[0]:
            best = (mtime, n)
    return best[1] if best is not None else None


def _find_held_work_by_msg_id(
    reply_to: str, text: str, track_dir: Path, max_instances: int
) -> int | None:
    """Rule 3 backstop (question 974, answer ki): a named message id.

    Directives and addenda name the original by its frontmatter id
    (a UUID), which the stem match above does not see. Each id named in
    ``reply_to`` or ``text`` is resolved to the message file the track
    was given (agent/lib/message_index), and the file's stem is matched
    against held work the same way: the original still in an instance's
    inbox, or the followup minted from it (its ``msg_id:`` frontmatter).
    An id that resolves to no file changes nothing.
    """
    from agent.lib import message_index  # noqa: PLC0415
    from agent.lib.reply_autofill import named_message_ids  # noqa: PLC0415
    stems: list[str] = []
    for mid in named_message_ids(f"{reply_to}\n{text}"):
        try:
            p = message_index.find_in_track(track_dir.parent, track_dir.name, mid)
        except Exception:  # noqa: BLE001 - a broken index must not stop routing
            continue
        if p is not None:
            stems.append(p.stem)
    if not stems:
        return None
    return _find_held_work_ref("\n".join(stems), track_dir, max_instances)


def pick_addressed_instance(
    frontmatter: dict,
    body: str,
    track_dir: Path,
    max_instances: int,
    routing_log: Path,
    notes: dict | None = None,
) -> tuple[int | None, str]:
    """Routing rules 1 to 3: the instance a message is addressed to.

    Returns (instance, reason), or (None, "") when none of the three
    rules answers. The one place these rules live: `_pick_instance`
    calls it for inbox mail, and `interrupt_track`
    (agent/cli/ops/track.py) calls it for an interrupt, which is
    addressed the way a message is (design.synthetic-track-instances~e05399ab,
    "An interrupt reaches the instance it is about").

      1. Explicit pin: `instance: n` frontmatter. Reason `pin`.
      2. Reply-stickiness: `in_reply_to` frontmatter, looked up in the
         routing log (reason `reply-sticky`), then in the track's sent
         log (reason `reply-to-sent`; skipped for an incoming readback).
      3. Held-work reference: subject or body names work an instance
         holds, n=0 included, by file stem or by a message id (UUID)
         resolved to its file (question 974). Reason `held-work-ref`.

    `max_instances` bounds where new work goes, not who is found. Rules 2
    and 3 find an instance at or above it. A pin to a number at or above
    it is obeyed only when `.instances/<n>/` exists; otherwise the pin is
    not obeyed, the message goes on to rules 2 and 3, and `notes` (when
    the caller passes a dict) gets `pin_ignored: <n>`. Without that a
    mistyped pin would start an instance above the bound.
    """
    # Rule 1: explicit pin
    pin = frontmatter.get("instance")
    if pin is not None:
        try:
            pin_n: int | None = int(pin)
        except (ValueError, TypeError):
            pin_n = None
        if pin_n is not None:
            above = pin_n >= max(max_instances, 1)
            if not above or (track_dir / ".instances" / str(pin_n)).is_dir():
                return pin_n, "pin"
            if notes is not None:
                notes["pin_ignored"] = pin_n

    # Rule 2: reply-stickiness. The routing log first (the instance that
    # received the message being answered), then the sent log (the instance
    # that sent it). A trailing ".md" is removed first: the originator's
    # email replies carry the request's file name.
    reply_to = frontmatter.get("in_reply_to")
    if reply_to:
        reply_ref = _sent_log.strip_md(str(reply_to))
        sticky = _parse_routing_log(routing_log, reply_ref)
        if sticky is not None:
            return sticky, "reply-sticky"
        # An incoming readback is not looked up in the sent log: it answers
        # a directive whose sender is often still in the wake that sent it,
        # and the readback would wait for that wake while the builder builds
        # unchecked. It goes on to rule 3 and rule 4.
        if str(frontmatter.get("kind", "")).strip() != "readback":
            sent_by = _sent_log.find_sender_instance(
                _sent_log.sent_log_path(track_dir), reply_ref
            )
            if sent_by is not None:
                return sent_by, "reply-to-sent"

    # Rule 3: held-work reference in subject or body, by file stem or
    # (backstop, question 974) by the message id the reply or body names.
    subject = str(frontmatter.get("subject", ""))
    text = f"{subject}\n{body}"
    held = _find_held_work_ref(text, track_dir, max_instances)
    if held is None:
        held = _find_held_work_by_msg_id(
            str(frontmatter.get("in_reply_to") or ""), text,
            track_dir, max_instances)
    if held is not None:
        return held, "held-work-ref"

    return None, ""


def _pick_instance(
    msg_id: str,
    frontmatter: dict,
    body: str,
    track_dir: Path,
    max_instances: int,
    routing_log: Path,
    claimed: set[int] | None = None,
    notes: dict | None = None,
) -> tuple[int | None, str]:
    """Apply routing rules (priority order) and return (instance_n, reason).

    Returns (None, "wait") when no idle instance is available — the caller
    leaves the message in the shared inbox for the next tick.

    Rules per design.synthetic-track-instances~e05399ab §Q2:
      1. Explicit pin: `instance: n` frontmatter
      2. Reply-stickiness: `in_reply_to` frontmatter → scan routing log
         (reason `reply-sticky`), then the track's sent log (reason
         `reply-to-sent`; skipped for an incoming readback) — see
         agent/runtime/sent_log.py.
      3. Held-work reference: body/subject names work an instance holds
         (n=0 included) — see _find_held_work_ref. Reason `held-work-ref`.
      4. Auto: one message per idle instance per pass; if no idle instance
         is available, return (None, "wait") — no backpressure to a busy
         instance. Waiting messages stay in the shared inbox until the
         next tick when an instance becomes free.

    Rule 4 chooses among instance 0 and the instances below
    `max_instances` only. With `max_instances` 1 that is instance 0, and
    a message waits for it. `notes`, when given, receives
    `pin_ignored: <n>` for a pin that was not obeyed (see
    pick_addressed_instance).
    """
    # Rules 1 to 3: the message is addressed to an instance.
    addressed, reason = pick_addressed_instance(
        frontmatter, body, track_dir, max_instances, routing_log, notes
    )
    if addressed is not None:
        return addressed, reason

    # Rule 4: auto — one idle instance per pass, no backpressure.
    # An instance inside a crash wait or a rate-limit hold is not idle:
    # instance 0 here, the others in _next_free_instance. When every
    # instance is running, waiting or held the message waits in the
    # shared inbox and goes to the first one that comes free, which may
    # be sooner than the wait or the hold ends.  The busy test comes
    # first: it is what starts the crash wait when it finds a dead lock.
    claimed = claimed if claimed is not None else set()
    if (
        0 not in claimed
        and not (max_instances > 1 and _n0_has_pending_inbox(track_dir))
        and not _is_instance_busy(track_dir, 0)
        and not _is_instance_in_crash_backoff(track_dir, 0)
        and not _is_instance_rate_limit_held(track_dir, 0)
    ):
        return 0, "auto"
    free = _next_free_instance(track_dir, max_instances, claimed)
    if free is not None:
        return free, "auto"
    # No idle instance — leave message in shared inbox for next tick.
    return None, "wait"


def _route_inbox(track_dir: Path, max_instances: int) -> set[int]:
    """Route unrouted inbox messages to per-instance inboxes.

    Runs under .instances/.routing.lock (advisory flock) so concurrent
    dispatcher ticks for the same track don't race.

    Each idle instance receives at most one new message per pass.
    Messages that cannot be assigned to an idle instance stay in the
    shared inbox and are picked up on the next tick.  Exceptions: pin,
    reply-sticky, reply-to-sent, and held-work-ref messages route to
    their named instance even when it is busy.

    Returns the set of instance numbers (n >= 1) that received routed
    messages this pass. Messages that stay in the shared inbox (n=0
    or unroutable) are not included.

    An unfinished file (empty, or a frontmatter block still open; see
    agent/runtime/inbox_ready.py) is not routed. It stays in inbox/ and
    is looked at again on the next tick, so a sender that creates the
    file first and fills it later has its message delivered once, whole.

    per design.synthetic-track-instances~e05399ab §Q2.
    """
    routed_instances: set[int] = set()
    instances_dir = track_dir / ".instances"
    instances_dir.mkdir(parents=True, exist_ok=True)
    routing_lock = instances_dir / ".routing.lock"
    routing_log = instances_dir / ".routing-log.jsonl"

    claimed: set[int] = set()  # slots given an auto-routed message this pass
    # (file name, instance) of each message rule 4 assigned, in pass order
    auto_assigned: list[tuple[str, int]] = []

    routing_lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock_fd = open(routing_lock, "w")
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX)
        except OSError:
            lock_fd.close()
            return
    except OSError:
        return

    try:
        inbox_dir = track_dir / "inbox"
        if not inbox_dir.is_dir():
            return

        # Re-queue any messages held from the previous tick so they can be
        # re-routed now that instances may have freed up.
        # inbox/.routing-hold/ is the holding area for messages that could
        # not be assigned to any idle instance last pass.  n=0's BOOT only
        # reads inbox/*.md (top-level), so held messages are invisible to it.
        hold_dir = inbox_dir / ".routing-hold"
        if hold_dir.is_dir():
            for held_file in sorted(hold_dir.glob("*.md")):
                try:
                    held_file.rename(inbox_dir / held_file.name)
                except OSError:
                    pass

        # Read everything first: a reply to a message still waiting here
        # is routed after it, wherever its file name sorts.
        pending: list[tuple[Path, dict, str]] = []
        for msg_file in sorted(inbox_dir.glob("*.md")):
            if not msg_file.is_file():
                continue
            if _inbox_ready.is_unfinished(msg_file):
                continue  # not the message yet; next tick looks again
            try:
                raw = msg_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            # Parse frontmatter
            frontmatter: dict = {}
            body = raw
            if raw.strip().startswith("---"):
                try:
                    rest = raw.strip().lstrip("-").lstrip("\n")
                    end = rest.find("---")
                    if end != -1:
                        fm_block = rest[:end]
                        parsed = yaml.safe_load(fm_block)
                        if isinstance(parsed, dict):
                            frontmatter = parsed
                        body = rest[end + 3:]
                except Exception:
                    pass
            pending.append((msg_file, frontmatter, body))

        # File name of each message handled this pass -> its instance,
        # or None when it was held.
        placed: dict[str, int | None] = {}
        for (msg_file, frontmatter, body), original in _reply_order.originals_first(pending):
            msg_id = msg_file.stem
            notes: dict = {}
            if original is not None and original in placed:
                # The message it answers was waiting here too: they go to
                # one instance, or both wait (design.addendum-one-send
                # section 3.2). Without this a reply to a held message is
                # given to an instance that comes free between the two.
                target_n, reason = placed[original], "reply-sticky"
            else:
                target_n, reason = _pick_instance(
                    msg_id, frontmatter, body, track_dir, max_instances,
                    routing_log, claimed, notes,
                )
            placed[msg_file.name] = target_n

            if target_n is None:
                # No idle instance available — move to inbox/.routing-hold/ so
                # n=0's BOOT sweep (inbox/*.md) does not consume it.  The hold
                # folder is re-queued back into inbox/ at the start of the next
                # routing pass, when an instance may have freed up.
                hold_dir = inbox_dir / ".routing-hold"
                hold_dir.mkdir(parents=True, exist_ok=True)
                try:
                    msg_file.rename(hold_dir / msg_file.name)
                except OSError:
                    pass
                continue

            if reason == "auto":
                claimed.add(target_n)
                auto_assigned.append((msg_file.name, target_n))

            iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            log_entry: dict = {
                "at": iso,
                "msg_id": msg_id,
                "instance": target_n,
                "reason": reason,
            }
            fm_uuid = frontmatter.get("id")
            if fm_uuid:
                log_entry["id"] = str(fm_uuid)
            if frontmatter.get("in_reply_to"):
                log_entry["in_reply_to"] = frontmatter["in_reply_to"]
            if "pin_ignored" in notes:
                # A pin to a number at or above max_instances that has no
                # directory: not obeyed, routed by rules 2 to 4.
                log_entry["pin_ignored"] = notes["pin_ignored"]

            if target_n == 0:
                # Move to inbox/.routing-n0/ so n=0 BOOT only sees messages
                # explicitly routed to it.  New arrivals that land in inbox/
                # between routing passes stay there and are processed by the
                # next routing pass — they never reach n=0's boot sweep.
                routing_n0_dir = inbox_dir / ".routing-n0"
                routing_n0_dir.mkdir(parents=True, exist_ok=True)
                try:
                    msg_file.rename(routing_n0_dir / msg_file.name)
                    _append_routing_log(routing_log, log_entry)
                except OSError as e:
                    print(
                        f"[route_inbox] failed to move {msg_file.name} to"
                        f" .routing-n0: {e}",
                        file=sys.stderr,
                    )
                continue

            # Move to .instances/{n}/inbox/
            dest_dir = instances_dir / str(target_n) / "inbox"
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / msg_file.name
            try:
                msg_file.rename(dest)
                _append_routing_log(routing_log, log_entry)
                routed_instances.add(target_n)
            except OSError as e:
                print(
                    f"[route_inbox] failed to move {msg_file.name} to n={target_n}: {e}",
                    file=sys.stderr,
                )

        # Inbox reallocation, unit 1 (design.inbox-reallocation~4203e49d):
        # decide which mail stuck behind a long wake would move, and log
        # it. It moves nothing. A failure here is logged and the pass has
        # already routed the track's new mail.
        try:
            _realloc.decide_and_log(
                track_dir, max_instances, auto_assigned, claimed,
                settings=lambda: _realloc.read_settings(
                    _project_root_for_track(track_dir),
                    PROJECT_ROOT / "agent" / "runtime" / "reflect.env",
                ),
            )
        except Exception as _ae:  # noqa: BLE001
            print(
                f"[route_inbox] reallocation step failed for {track_dir.name}:"
                f" {type(_ae).__name__}: {_ae}",
                file=sys.stderr,
            )

    finally:
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
            lock_fd.close()
        except Exception:
            pass

    return routed_instances


def _rebalance_released_followups(
    track_dir: Path, max_instances: int, now: float | None = None
) -> list[dict]:
    """Move released followups of busy instances to idle ones.

    Runs after the mail routing pass (agent/runtime/lib/followup_rebalance.py,
    originator directive c2371629). Mail routing rules 1 to 4 and the
    inbox reallocation log are not touched. A failure is logged and the
    tick goes on.
    """
    try:
        from agent.runtime.lib import followup_rebalance as _fr  # noqa: PLC0415

        return _fr.rebalance(
            track_dir, max_instances, now=now,
            settings=lambda: _fr.read_settings(
                _project_root_for_track(track_dir),
                PROJECT_ROOT / "agent" / "runtime" / "reflect.env",
            ),
        )
    except Exception as _fe:  # noqa: BLE001
        print(
            f"[dispatch] followup rebalance failed for {track_dir.name}:"
            f" {type(_fe).__name__}: {_fe}",
            file=sys.stderr,
        )
        return []


_PLANNER_TRUTHY = frozenset(("1", "true", "yes", "on"))


def _is_planner_disabled(project_root: Path) -> bool:
    """Return True when REFLECT_DISABLE_PLANNER is set to a truthy value.

    Uses the standard two-level reflect.env lookup: per-project file
    (at or above project_root) overrides the global
    agent/runtime/reflect.env.  Truthy values: '1', 'true', 'yes',
    'on' (case-insensitive).  Unset or any other value → planner on.
    """
    from agent.lib.git_author import read_reflect_env_key
    global_env = PROJECT_ROOT / "agent" / "runtime" / "reflect.env"
    raw = read_reflect_env_key(
        "REFLECT_DISABLE_PLANNER",
        repo_path=project_root,
        global_env_path=global_env,
    )
    if raw is None:
        return False
    return raw.strip().lower() in _PLANNER_TRUTHY


def _planning_holders(
    track_dir: Path, max_instances: int
) -> list[tuple[int, Path, Path]]:
    """(n, inbox_dir, state_dir) for every holder whose mail is planned.

    Per design.synthetic-track-instances~e05399ab "Planning briefing
    follows the message":
      no routing pass: n=0 reads inbox/, plan in state/
      routing pass:    n=0 reads inbox/.routing-n0/, plan in state/;
                       n>=1 reads .instances/{n}/inbox/, plan in
                       .instances/{n}/state/
    The routing pass runs when max_instances is 2 or more, and on a track
    set to 1 that has inbox/.routing-n0/ or an instance directory (see
    _routing_applies). Every instance directory on disk is a holder, also
    one at or above max_instances: its briefing follows its message.
    Mail in the shared inbox/ of a routed track has no holder yet and is
    not planned until _route_inbox moves it.
    """
    if not _routing_applies(track_dir, max_instances):
        return [(0, track_dir / "inbox", track_dir / "state")]
    out: list[tuple[int, Path, Path]] = [
        (0, track_dir / "inbox" / ".routing-n0", track_dir / "state")
    ]
    instances_dir = track_dir / ".instances"
    if instances_dir.is_dir():
        nums = sorted(
            int(d.name) for d in instances_dir.iterdir()
            if d.is_dir() and d.name.isdigit() and int(d.name) >= 1
        )
        for n in nums:
            inst = instances_dir / str(n)
            out.append((n, inst / "inbox", inst / "state"))
    return out


def _collect_inbox_items(inbox_dir: Path) -> list:
    """InboxItemRef for each *.md directly in inbox_dir (dotfiles skipped)."""
    from agent.runtime.benchmark.bmk9_planning_pass import InboxItemRef

    items: list = []
    if not inbox_dir.is_dir():
        return items
    for md_file in sorted(inbox_dir.iterdir()):
        if md_file.name.startswith(".") or not md_file.is_file():
            continue
        if md_file.suffix != ".md":
            continue
        if _inbox_ready.is_unfinished(md_file):
            continue  # planned once it is finished
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        # Frontmatter at:, else the file name stamp, else the write time;
        # never later than the write time (agent/runtime/inbox_received.py).
        msg_at = _inbox_received.received_at(md_file, text) or ""
        items.append(InboxItemRef(path=str(md_file), msg_at=msg_at, text=text))
    return items


# Planning in the tick (stall fix, 2026-12-17).
#
# Planning never holds up a wake start it has nothing to do with:
#   - A holder with no unlinked mail gets its tick process at once.
#   - A holder with unlinked mail is planned in its own thread, at the
#     same time as every other such holder.  Its tick process starts
#     when its planning ends, so the plan is in the briefing its wake
#     builds.  The planning has no time budget: the tick waits for it.
#   - A planner call is one attempt (no client retries) with a
#     _PLANNER_CALL_TIMEOUT_S timeout, so a 429 fails in under a second.
#   - A failed planning writes planning-backoff.json in the
#     holder's state folder (agent.runtime.lib.planning_backoff).  Every
#     tick is a new process; the file is what makes the next one skip.
#
# Why this number: a planner reply is at most 1,024 tokens from the
# small model, a few seconds when the provider is healthy.  20 s is
# several times that.  Before this, one call could last 285 s on a box
# with REFLECT_PLANNER_TIMEOUT=90.
#
# There is no budget for a planning round (originator, 2026-12-26
# 10:53Z: "I never wanted a budget." and "No fucking budget for
# planning.").  A round waits for every holder's planning to end.  The
# 25 s budget of 2026-12-17 dropped plans whenever the reconcile waited
# on a locked scry database.  Do not add one back.  The per-call timeout
# below and the tick's run deadline (watchdog) are not planning budgets.
_PLANNER_CALL_TIMEOUT_S = 20.0
_PLANNING_MAX_PARALLEL = 8
# One writer at a time from this process, so holders planned together
# do not spend the scry DB's lock wait on each other.
_PLAN_DB_LOCK = threading.Lock()


@dataclass
class _PlanJob:
    """One holder's unlinked mail, to be planned in this tick."""

    track_dir: Path
    track_name: str
    project_root: Path
    n: int
    inbox_dir: Path
    state_dir: Path
    items: list
    db_path: Path
    # Set by the run.  outcome: pending | planned | nothing | failed |
    # backoff-skip (an adopt-only job, see adopt_only).
    outcome: str = "pending"
    seconds: float = 0.0
    error: str = ""
    reconcile_seconds: float = 0.0  # of ``seconds``: the track reconcile
    # The reconcile's own result, on the job that ran it (rule L18).
    reconcile_result: object = None
    deliverables: int = 0
    tasks: int = 0
    plan_path: Path | None = None
    prepare: object = None  # _TrackOnce: the track's reconcile
    # The holder's planning lock (an open file), held from before the
    # linked check until the planning ends; see _take_plan_lock.
    plan_lock: object = None
    # q1034 fh: the holder's state holds thread-stubs.pending, so the
    # track has take-time threads for the pass to complete even with
    # no unlinked mail.
    stub_signal: bool = False
    # Adoption first (plan design 4.4, unit P20; see _adopt_first).
    # unlinked: the items that are neither readbacks nor linked.
    # early_items: those of them that are the first message of a plan
    # unit with no `adopted` event.  None: not listed yet.
    unlinked: list | None = None
    early_items: list | None = None
    early_done: bool = False
    early_seconds: float = 0.0
    early_adopted: list = field(default_factory=list)  # PlannedDeliverable
    # early_left: the first try failed and no later try has linked the
    # message.  early_second: what a second try opened (PlannedDeliverable).
    early_left: list = field(default_factory=list)
    early_second: list = field(default_factory=list)
    # The holder is inside a planning back-off window: the job adopts
    # its early_items and does nothing else (no reconcile, no model
    # call, no change to the back-off file).  skip_detail is the
    # back-off part of its log line.
    adopt_only: bool = False
    skip_detail: str = ""


_PLAN_LOCK_NAME = ".planning.lock"


def _take_plan_lock(state_dir: Path):
    """Take the holder's planning lock without waiting.

    Returns the open lock file, or None when another reflect-dispatch
    (a cron tick or a kick) holds it, i.e. is planning this holder's
    mail now.  Two runs that plan the same mail would spend a model
    call twice and could open a deliverable twice.  An error opening
    the file returns an object-less pass (fail-open): a broken lock
    must never stop planning.
    """
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        fh = open(state_dir / _PLAN_LOCK_NAME, "a+")
    except OSError:
        return _NO_LOCK
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


# Returned by _take_plan_lock when the lock file cannot be opened.
_NO_LOCK = object()


def _release_plan_lock_fh(fh) -> None:
    """Release a lock taken by _take_plan_lock."""
    if fh is None or fh is _NO_LOCK:
        return
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()
    except Exception:  # noqa: BLE001
        pass


def _release_plan_lock(job: "_PlanJob") -> None:
    """Release a job's planning lock.  Safe to call twice."""
    fh, job.plan_lock = job.plan_lock, None
    _release_plan_lock_fh(fh)


class _TrackOnce:
    """Run a function once, however many holders of a track ask."""

    def __init__(self, fn) -> None:
        self._fn = fn
        self._lock = threading.Lock()
        self._done = False

    def __call__(self):
        """What the function returned, for the one caller that ran it;
        None for every other."""
        with self._lock:
            if self._done:
                return None
            self._done = True
            return self._fn()


def _log_planning(
    track_name: str, n: int, items: int, seconds: float, outcome: str,
    detail: str = "",
) -> None:
    """One line per holder per tick in the dispatch log."""
    ts_now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = (
        f"{ts_now} dispatch-planning track={track_name} n={n} "
        f"items={items} seconds={seconds:.1f} outcome={outcome}"
    )
    if detail:
        line += f" {detail}"
    print(line, flush=True)


def _log_planning_result(job: _PlanJob) -> None:
    # What the early step did (P20), on every kind of line: a failed
    # planning still says what it adopted first.
    # A message counts as adopted when either try opened it, and as
    # failed only when both tries failed (addendum to P20, point 10).
    first = ""
    opened_first = len(job.early_adopted) + len(job.early_second)
    if opened_first:
        first += f" adopted_first={opened_first}"
    if job.early_left:
        first += f" adopt_first_failed={len(job.early_left)}"
    if job.adopt_only:
        # A holder in back-off: the same word as a plain skip, so counts
        # of back-off skips in the log stay comparable.
        _log_planning(
            job.track_name, job.n, len(job.items), job.seconds,
            "backoff-skip", (job.skip_detail + first).strip(),
        )
        return
    if job.outcome == "planned":
        detail = f"deliverables={job.deliverables} tasks={job.tasks}"
    elif job.outcome == "failed":
        b = _planning_backoff.read(job.state_dir)
        detail = f"error={job.error[:200]!r}"
        if b is not None:
            detail += (
                f" failures={b.failures} "
                f"next_try_in={int(b.remaining())}s"
            )
    else:
        detail = ""
    ran = job.reconcile_result
    if ran is not None:
        detail = (
            f"read={ran.read_s:.2f}s lock_wait={ran.lock_wait_s:.2f}s "
            f"lock_hold={ran.lock_hold_s:.2f}s {detail}"
        ).rstrip()
    if job.reconcile_seconds >= 0.05:
        detail = f"reconcile={job.reconcile_seconds:.1f}s {detail}".rstrip()
    detail = (detail + first).strip()
    _log_planning(
        job.track_name, job.n, len(job.items), job.seconds, job.outcome,
        detail,
    )


def _planning_jobs(
    track_dir: Path,
    track_name: str,
    project_root: Path,
    max_instances: int | None = None,
    lock_skipped: "set[int] | None" = None,
) -> list[_PlanJob]:
    """The holders of a track whose mail needs planning in this tick.

    ``lock_skipped``, when given, receives the n of each holder whose
    mail another reflect-dispatch run is planning now (it holds the
    holder's planning lock).  That run starts the holder's tick process
    when its planning ends, with the plan in the briefing; this run
    must not start it earlier.

    Makes no model call: it reads each holder's inbox, asks the scry DB
    which messages are linked, and reads the holder's back-off file.
    Returns [] when the planner is disabled (REFLECT_DISABLE_PLANNER),
    when every message is linked (the common case), and for a holder
    inside its back-off window.

    One exception to the last (plan design 4.4, unit P20): a holder in
    back-off whose unlinked mail holds the first message of a plan unit
    gets an adopt-only job.  That job opens the unit's deliverable by
    code and does nothing else; a back-off stops model calls and
    nothing else.

    With no scry database (rule L29; ``reflect init --no-scry``) there
    is nowhere to keep a plan, so there are no jobs at all: no model
    call, no adoption, no record, no back-off.  Each holder with mail
    gets one ``no-db-skip`` line.
    """
    if _is_planner_disabled(project_root):
        print(
            f"[dispatch][planning-pass] planner disabled by"
            f" REFLECT_DISABLE_PLANNER for {track_name}",
            file=sys.stderr,
        )
        return []
    try:
        from agent.runtime.benchmark.bmk9_planning_pass import (
            STUB_SIGNAL_NAME,
            _is_not_planned,
            is_item_linked,
        )
    except ImportError as exc:
        print(
            f"[dispatch][planning-pass] import failed for {track_name}: {exc}",
            file=sys.stderr,
        )
        return []

    db_path = resolve_project_db(project_root)

    if max_instances is None:
        try:
            max_instances = int(_load_track_config(track_dir).get("max_instances", 1))
        except Exception:
            max_instances = 1

    # L29: looked at once, before any holder's mail is judged.
    no_db = not db_path.exists()
    jobs: list[_PlanJob] = []
    now = time.time()
    for n, inbox_dir, state_dir in _planning_holders(track_dir, max_instances):
        items = _collect_inbox_items(inbox_dir)
        # q1034 fh: one stat, not a ledger read, says whether the track
        # has take-time threads waiting for tasks and estimates.
        stub_signal = (state_dir / STUB_SIGNAL_NAME).exists()
        if not items and not stub_signal:
            continue
        if no_db:
            _log_planning(track_name, n, len(items), 0.0, "no-db-skip")
            continue
        # The planning lock comes before the linked check: a run that
        # finds the lock free then reads what the run before it linked.
        # A run that finds it held leaves the holder to that run.
        plan_lock = _take_plan_lock(state_dir)
        if plan_lock is None:
            _log_planning(
                track_name, n, len(items), 0.0, "lock-skip",
                "planned by another dispatch run",
            )
            if lock_skipped is not None:
                lock_skipped.add(n)
            continue
        # Fast path: every item already linked (INV-BMK9-SKIP-ON-NO-UNLINKED).
        # A readback (L12) and a message that gets no followup (L14) are
        # never planned or linked (run_planning_pass), so they do not
        # count: a holder whose only unlinked mail is of these kinds has
        # nothing to plan, and its start is not held for a check that
        # would find nothing.
        unlinked = [
            item for item in items
            if not _is_not_planned(item)
            and not is_item_linked(item.path, db_path)
        ]
        if not unlinked and not stub_signal:
            _release_plan_lock_fh(plan_lock)
            continue
        early = _first_plan_items(unlinked, project_root)
        job = _PlanJob(
            track_dir=track_dir,
            track_name=track_name,
            project_root=project_root,
            n=n,
            inbox_dir=inbox_dir,
            state_dir=state_dir,
            items=items,
            db_path=db_path,
            plan_lock=plan_lock,
            unlinked=unlinked,
            early_items=early,
            stub_signal=stub_signal,
        )
        backoff = _planning_backoff.active(state_dir, now)
        if backoff is not None:
            detail = (
                f"failures={backoff.failures} "
                f"next_try_in={int(backoff.remaining(now))}s"
            )
            if not early:
                _release_plan_lock_fh(plan_lock)
                _log_planning(
                    track_name, n, len(items), 0.0, "backoff-skip", detail,
                )
                continue
            # The holder's tick process starts when the adoption ends,
            # so the unit's plan block is in the briefing its wake
            # builds.  Its other messages are skipped as before.
            job.adopt_only = True
            job.skip_detail = detail
        jobs.append(job)
    return jobs


def _first_plan_items(unlinked: list, project_root: Path) -> list:
    """The items of ``unlinked`` that are the first message of a plan
    unit with no ``adopted`` event (plan_adopt.opens_first).  Reads plan
    ledgers, writes nothing, never raises."""
    try:
        from agent.runtime.benchmark import plan_adopt
    except Exception:  # noqa: BLE001
        return []
    out: list = []
    for item in unlinked:
        try:
            if plan_adopt.opens_first(item.text or "", project_root):
                out.append(item)
        except Exception:  # noqa: BLE001
            continue
    return out


def _planning_alarm(root: Path | None, track_name: str, why: str) -> None:
    """Planning stopped: tell the originator (question 1029). One alarm an
    hour, however many tracks fail. Never raises. With no project root
    named there is no alarm: a guessed one could push from a test."""
    if root is None:
        return
    try:
        from agent.lib import alarms
        alarms.raise_alarm(
            root, f"Planning failed for {track_name}: {why[:160]}. "
                  "New directives may get no threads.", key="planning", url="/wakes")
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] planning alarm not raised: {exc}", file=sys.stderr)


def _planner_runtime(track_name: str):
    """(model_fn, planner_model, reflect_version), or None when the
    planner cannot run (no credentials, no LLM helper).

    Routes through the scheme-aware LLM helper so the planner works
    under proxy, api, cli, and aws_bedrock.
    """
    try:
        from agent.lib.credentials import bootstrap_reflect_credentials
        bootstrap_reflect_credentials()
    except Exception as _cred_exc:
        print(
            f"[dispatch][planning-pass] credential bootstrap failed for "
            f"{track_name}: {_cred_exc}; skipping planning pass",
            file=sys.stderr,
        )
        return None

    try:
        from agent.lib.llm import complete_with_usage as _llm_complete
        from agent.lib.llm import spending_as as _spending_as
    except ImportError as _exc:
        print(
            f"[dispatch][planning-pass] agent.lib.llm not available; "
            f"skipping planning pass for {track_name}: {_exc}",
            file=sys.stderr,
        )
        return None

    # The planner role in providers.yaml decides the model (directive
    # 306ab606, addendum b08ce37e); REFLECT_PLANNER_MODEL overrides it
    # through the same reflect.env reader. With no role entry and no
    # override, today's REFLECT_MODEL fallback stands.
    from agent.lib import provider as _provider
    planner_model = _provider.model_source("planner")["model"] or os.environ.get(
        "REFLECT_MODEL", "claude-haiku-5-5")
    # REFLECT_PLANNER_TIMEOUT may lower the timeout, never raise it.  A
    # box that set it to 90 made one planner call last 285 s (90 s x 3
    # attempts + 15), which is what each of the three stalled ticks of
    # 2026-12-17 was.
    try:
        timeout_s = float(os.environ.get("REFLECT_PLANNER_TIMEOUT", ""))
    except ValueError:
        timeout_s = _PLANNER_CALL_TIMEOUT_S
    if timeout_s <= 0 or timeout_s > _PLANNER_CALL_TIMEOUT_S:
        timeout_s = _PLANNER_CALL_TIMEOUT_S

    def model_fn(prompt: str) -> tuple[str, float]:
        """Call the planner model; return (json_text, cost_usd).

        One attempt: max_retries=0, so a 429 or a timeout raises at once
        and the caller records the back-off.  Cost is 0.0 for the Claude
        paths (captured by reflect's normal wake-level accounting); a
        provider-qualified model reports its OpenRouter cost.
        """
        with _spending_as("planner"):
            got = _llm_complete(
                prompt,
                model=planner_model,
                max_tokens=1024,
                timeout_s=timeout_s,
                max_retries=0,
            )
        # Strip markdown code fences if present
        content = got.text.strip()
        if content.startswith("```"):
            lines = content.splitlines()
            content = "\n".join(
                line for line in lines
                if not line.startswith("```")
            ).strip()
        return content, got.cost_usd

    # Unit H: one source for the running version (checkout pyproject first,
    # then package metadata). Installed metadata alone was stale (0.8.2).
    from agent.lib.version import running_version
    return model_fn, planner_model, running_version()


def _plan_one_holder(job: _PlanJob, runtime):
    """Ask the planner about one holder's unlinked mail.

    Returns the PlanningPassOutput.  Writes nothing.  Exceptions from
    run_planning_pass propagate (it raises when every item failed).
    """
    from agent.runtime.benchmark.bmk9_planning_pass import run_planning_pass

    from agent.lib.wake_model import track_work_model

    model_fn, planner_model, reflect_version = runtime
    return run_planning_pass(
        inbox_items=job.items,
        followup_items=[],
        model_fn=model_fn,
        db_path=job.db_path,
        owning_track=job.track_name,
        model=planner_model,
        reflect_version=reflect_version,
        queue_depth=len(job.items),
        # Analogs are the finished records of the model that will do
        # the work (the track's wake model), not of the planner's model.
        work_model=track_work_model(job.track_dir),
        # Plan directives are set aside for _commit_plan to adopt by code.
        project_root=job.project_root,
    )


def _commit_plan(job: _PlanJob, result) -> None:
    """Write one holder's planning result: records, links, plan block.

    Each holder's new deliverables are appended to that holder's own
    plan file, keyed by message stem (P3: one holder never overwrites
    another's plan, and two passes before a wake both survive).  The DB
    writes re-read each row inside a BEGIN IMMEDIATE transaction, so
    holders planned at the same time, the scry daemon and the lifecycle
    reconciler do not overwrite each other.
    """
    from agent.runtime.benchmark.bmk9_planning_pass import (
        append_plans_to_state,
    )

    track_name, n, db_path = job.track_name, job.n, job.db_path
    records_committed = True
    with _PLAN_DB_LOCK:
        try:
            _insert_planning_records(
                db_path, result.new_deliverables, result.all_new_tasks,
                tracks_root=job.track_dir.parent,
            )
        except Exception as exc:
            records_committed = False
            print(
                f"[dispatch][planning-pass] DB insert failed for "
                f"{track_name} n={n}: {exc}",
                file=sys.stderr,
            )
        # Items that could not be planned stay unlinked; the next pass
        # retries them. Log each so the failure is visible.
        for _failed_path, _failed_err in getattr(result, "failed_items", []):
            print(
                f"[dispatch][planning-pass] item not planned for "
                f"{track_name} n={n}: {_failed_path}: {_failed_err}",
                file=sys.stderr,
            )
        # Write corrections (attached messages) back to their deliverables,
        # so the message is linked and the next pass does not judge it again.
        try:
            _update_attached_records(
                db_path, result.attached_deliverables,
                tracks_root=job.track_dir.parent,
            )
        except Exception as exc:
            print(
                f"[dispatch][planning-pass] attach update failed for "
                f"{track_name} n={n}: {exc}",
                file=sys.stderr,
            )
        # q1034 fh: completed thread stubs. Their tasks went in with
        # the insert above; the deliverable's new extras are written
        # only when the records committed, so a stub is never marked
        # complete while its tasks are missing.
        if records_committed and getattr(result, "completed_stubs", []):
            try:
                _complete_stub_records(
                    db_path, result.completed_stubs,
                    tracks_root=job.track_dir.parent,
                )
            except Exception as exc:
                print(
                    f"[dispatch][planning-pass] stub completion failed for "
                    f"{track_name} n={n}: {exc}",
                    file=sys.stderr,
                )
        # Plan directives: adopted by code, each in its own transaction,
        # so one that fails stops neither the others nor anything above.
        adopted = _adopt_plan_items(job, result)
    plan_path: Path | None = None
    if not records_committed:
        # P5: a plan block is appended only after the records it names
        # are committed.  The messages stay unlinked; if still in the
        # inbox on the next tick they are planned again.
        stems = sorted({
            Path(d.inbox_item_path).stem for d in result.new_deliverables
        })
        print(
            f"[dispatch][planning-pass] plan not written for "
            f"{track_name} n={n}: records not committed; "
            f"messages: {', '.join(stems) or '(none)'}",
            file=sys.stderr,
        )
    try:
        # An adopted unit's records are committed by its own adoption, so
        # its block is written whatever happened to the insert above.
        blocks = list(result.new_deliverables) if records_committed else []
        plan_path = append_plans_to_state(blocks + adopted, job.state_dir)
    except Exception as exc:
        print(
            f"[dispatch][planning-pass] briefing write failed for "
            f"{track_name} n={n}: {exc}",
            file=sys.stderr,
        )
    if plan_path is not None:
        job.plan_path = plan_path
    # Lesson search phrases for the wake briefing (request 603d7fb9).
    # Written whether or not the records committed: they name no
    # records, and a re-plan of the message overwrites them.
    try:
        from agent.runtime.lesson_retrieval import store_phrases
        phrases = getattr(result, "lesson_phrases", None)
        if isinstance(phrases, dict) and phrases:
            store_phrases(job.state_dir, phrases)
    except Exception as exc:
        print(
            f"[dispatch][planning-pass] lesson phrases write failed for "
            f"{track_name} n={n}: {exc}",
            file=sys.stderr,
        )
    # The counts include what the early step opened (_adopt_first).
    adopted = list(job.early_adopted) + adopted
    adopted_tasks = sum(len(pd.tasks) for pd in adopted)
    if plan_path is None:
        plan_path = job.plan_path
    try:
        job.deliverables = len(result.new_deliverables) + len(adopted)
        job.tasks = len(result.all_new_tasks) + adopted_tasks
    except TypeError:
        pass
    print(
        f"[dispatch][planning-pass] {track_name} n={n}: "
        f"{len(result.new_deliverables) + len(adopted)} deliverables, "
        f"{len(result.all_new_tasks) + adopted_tasks} tasks, "
        f"${result.total_planning_cost_usd:.5f}, "
        f"plan={plan_path}",
        file=sys.stderr,
    )


def _adopt_plan_items(job: _PlanJob, result) -> list:
    """Adopt the pass's plan directives as deliverables, by code.

    Plan design 4.4 (design.plan-format-and-dispatch~ca6b5fd3): a message
    with ``plan:`` and ``unit:`` gets its deliverable from the plan block,
    with no model call.  Returns the PlannedDeliverable of each unit that
    was opened, for the holder's plan file.  Never raises: one message
    whose adoption fails does not affect the others.  ``result`` is the
    pass's output, or the PlanningAllFailed it raised; both carry
    ``plan_items``.

    What reaches this point: a later message of an adopted unit (rule 1,
    counted by the deliverable's state, so after the reconcile), and the
    second try of a first message whose early try failed (_adopt_first).
    """
    items = getattr(result, "plan_items", None)
    if not isinstance(items, list) or not items:
        return []
    opened, _left = _adopt_items(job, items)
    _note_second_try(job, items, opened, _left)
    return opened


def _adopt_items(job: _PlanJob, items: list) -> tuple[list, list]:
    """Call plan adoption for each item.  Never raises.

    Returns ``(opened, left)``: the PlannedDeliverable of each unit that
    was opened, and the items that are still not linked (the adoption
    raised, or answered that the model call places the message).
    """
    opened: list = []
    left: list = []
    try:
        from agent.runtime.benchmark import plan_adopt
    except Exception as exc:  # noqa: BLE001
        print(
            f"[dispatch][planning-pass] plan adoption not available for "
            f"{job.track_name} n={job.n}: {exc}",
            file=sys.stderr,
        )
        return opened, list(items)
    for item in items:
        try:
            res = plan_adopt.adopt_message(
                item, root=job.project_root, db_path=job.db_path,
                queue_depth=len(job.items),
            )
        except Exception as exc:  # noqa: BLE001
            left.append(item)
            print(
                f"[dispatch][planning-pass] plan directive not adopted for "
                f"{job.track_name} n={job.n}: {item.path}: "
                f"{type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
            continue
        if res.action == "opened" and res.planned is not None:
            opened.append(res.planned)
        elif res.action == "model":
            left.append(item)
        print(
            f"[dispatch][planning-pass] plan directive {res.plan}#{res.unit} "
            f"{res.action} deliverable={res.deliverable_id} for "
            f"{job.track_name} n={job.n}",
            file=sys.stderr,
        )
    return opened, left


def _append_adopted(job: _PlanJob, opened: list) -> None:
    """Append the plan block of each opened unit to the holder's plan
    file.  Never raises."""
    if not opened:
        return
    try:
        from agent.runtime.benchmark.bmk9_planning_pass import (
            append_plans_to_state,
        )
        path = append_plans_to_state(opened, job.state_dir)
        if path is not None:
            job.plan_path = path
    except Exception as exc:  # noqa: BLE001
        print(
            f"[dispatch][planning-pass] briefing write failed for "
            f"{job.track_name} n={job.n}: {exc}",
            file=sys.stderr,
        )


def _adopt_first(job: _PlanJob) -> None:
    """Adopt the first message of each plan unit, before anything else.

    Plan design 4.4, unit P20.  Opening a unit's deliverable from its
    plan block needs no model and no current deliverable states, so it
    runs before the lifecycle reconcile and the model calls, and for a
    holder in back-off.  The holder's wake starts when its planning job
    ends, whatever the outcome, and BOOT then takes the message out of
    the inbox, so this tick is the only chance the unit has.

    The unit's block is appended to the holder's plan file here, so the
    wake's briefing has it when the rest of the job fails.  An item whose try fails is kept in ``early_left``
    and tried once more where the pass's other records are written.

    Runs once per job.  It waits on the scry database for plan adoption's own lock wait
    (plan_adopt.LOCK_WAIT_S per message) and takes no other database
    lock: _PLAN_DB_LOCK is held by a track's reconcile for its whole
    run.  Never raises.
    """
    if job.early_done:
        return
    job.early_done = True
    t0 = time.monotonic()
    try:
        if job.early_items is None:
            from agent.runtime.benchmark.bmk9_planning_pass import (
                _is_not_planned,
                is_item_linked,
            )
            job.unlinked = [
                item for item in job.items
                if not _is_not_planned(item)
                and not is_item_linked(item.path, job.db_path)
            ]
            job.early_items = _first_plan_items(
                job.unlinked, job.project_root
            )
        if job.early_items:
            opened, left = _adopt_items(job, job.early_items)
            job.early_adopted, job.early_left = opened, left
            _append_adopted(job, opened)
            job.deliverables = len(opened)
            job.tasks = sum(len(pd.tasks) for pd in opened)
    except Exception as exc:  # noqa: BLE001
        print(
            f"[dispatch][planning-pass] adoption before planning "
            f"failed for {job.track_name} n={job.n}: "
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
    job.early_seconds = time.monotonic() - t0


def _note_second_try(job: _PlanJob, tried: list, opened: list,
                     left: list) -> None:
    """Record what a second try did to the messages the first try left.

    ``tried`` went through _adopt_items again; ``opened`` and ``left``
    are what it returned.  A message of ``early_left`` that is no longer
    left is taken out of it, and the record a second try opened for it
    is kept in ``early_second``, so the planning line counts a message
    as failed only when both tries failed.
    """
    if not job.early_left:
        return
    tried_paths = {str(item.path) for item in tried}
    left_paths = {str(item.path) for item in left}
    was = {str(item.path) for item in job.early_left}
    job.early_left = [
        item for item in job.early_left
        if str(item.path) not in tried_paths or str(item.path) in left_paths
    ]
    job.early_second.extend(
        pd for pd in opened if str(pd.inbox_item_path) in was
    )


def _adopt_left_again(job: _PlanJob) -> None:
    """The second try for a job that ends without a commit.

    Plan design 4.4, addendum to unit P20 (points 8 to 10).  The job of
    a holder in back-off has no reconcile, no model call and so no
    commit, which is where the other jobs try again.  One try waits
    plan_adopt.LOCK_WAIT_S for scry's write lock, and a lifecycle
    reconcile can hold that lock a little longer, so this job tries the
    messages its first try left once more before it ends.

    Like the first try it waits on the scry database for LOCK_WAIT_S per message and
    does not take _PLAN_DB_LOCK, which a track's reconcile holds for
    its whole run.  It asks no model, runs no reconcile and does not
    touch the back-off file.  Never raises.
    """
    for item in list(job.early_left):
        opened, left = _adopt_items(job, [item])
        _note_second_try(job, [item], opened, left)
        _append_adopted(job, opened)
        job.deliverables += len(opened)
        job.tasks += sum(len(pd.tasks) for pd in opened)


def _nothing_left_to_plan(job: _PlanJob) -> bool:
    """True when the early step linked every unlinked message of the
    job: nothing is left for the reconcile to prepare or the model to
    judge."""
    if not job.early_done or not job.early_items or job.early_left:
        return False
    if job.unlinked is None:
        return False
    early = {id(item) for item in job.early_items}
    return all(id(item) in early for item in job.unlinked)


def _run_plan_job(job: _PlanJob, runtime) -> None:
    """Plan one holder and write the result.  Never raises.

    Sets job.outcome.  A failure writes the holder's back-off file; a
    planning that worked removes it.
    """
    # Plan design 4.4, unit P20: a unit's first message is adopted
    # before the reconcile and before the model is asked anything.
    _adopt_first(job)
    t0 = time.monotonic() - job.early_seconds
    if job.adopt_only or (
        _nothing_left_to_plan(job) and not job.stub_signal
    ):
        # A holder in back-off gets the adoption and nothing else.  A
        # holder whose every unlinked message was just adopted has
        # nothing left to reconcile for or to judge.  Neither asked the
        # model, so neither touches the back-off file.
        if job.adopt_only:
            # No commit follows, so the second try is made here.
            _adopt_left_again(job)
        job.outcome = "backoff-skip" if job.adopt_only else "planned"
        job.seconds = time.monotonic() - t0
        return
    try:
        if job.prepare is not None:
            # L7 (design.benchmark-lifecycle-loop~4ff27575): bring the
            # track's deliverable states up to date before any message
            # is judged, so a correction to work closed a minute ago
            # counts as rework, not reopen.  Once per track per tick.
            t_prepare = time.monotonic()
            job.reconcile_result = job.prepare()
            job.reconcile_seconds = time.monotonic() - t_prepare
        result = _plan_one_holder(job, runtime)
    except Exception as exc:  # noqa: BLE001
        # What needs no model is still written: the plan directives
        # of a pass whose every model call failed (a later message
        # of an adopted unit, the second try of a first message),
        # or, when the reconcile raised, that second try alone.
        again = getattr(exc, "plan_items", None)
        if again is None:
            again = job.early_left
        if again:
            with _PLAN_DB_LOCK:
                opened, _left = _adopt_items(job, list(again))
            _note_second_try(job, list(again), opened, _left)
            _append_adopted(job, opened)
        job.seconds = time.monotonic() - t0
        job.outcome = "failed"
        job.error = f"{type(exc).__name__}: {exc}"
        print(
            f"[dispatch][planning-pass] run_planning_pass failed for "
            f"{job.track_name}: {exc}",
            file=sys.stderr,
        )
        _planning_backoff.record_failure(job.state_dir, job.error)
        _planning_alarm(job.project_root, job.track_name, job.error)
        return
    try:
        if getattr(result, "was_skipped", False):
            job.outcome = "planned" if job.early_adopted else "nothing"
        else:
            _commit_plan(job, result)
            job.outcome = "planned"
        _planning_backoff.clear(job.state_dir)
        # q1034 fh: no open stubs left for the track — remove the
        # holder's signal so the next tick's job check stays one stat.
        if getattr(result, "stubs_remaining", 0) == 0:
            from agent.runtime.benchmark.bmk9_planning_pass import (
                STUB_SIGNAL_NAME,
            )
            try:
                (job.state_dir / STUB_SIGNAL_NAME).unlink(missing_ok=True)
            except OSError:
                pass
    except Exception as exc:  # noqa: BLE001
        job.outcome = "failed"
        job.error = f"{type(exc).__name__}: {exc}"
        print(
            f"[dispatch][planning-pass] writing the plan failed for "
            f"{job.track_name} n={job.n}: {exc}",
            file=sys.stderr,
        )
        _planning_alarm(job.project_root, job.track_name, job.error)
    job.seconds = time.monotonic() - t0


class _PlanningRound:
    """All the planning of one tick, run beside the wake starts.

    submit() starts a holder's planning in its own thread and returns at
    once.  finish() waits for every thread, with no time budget, and
    calls each job's ``on_done`` (the function that starts the holder's
    tick process) from the calling thread as its planning ends.
    """

    def __init__(self) -> None:
        self.jobs: list[_PlanJob] = []
        self._runtime = None
        self._runtime_tried = False
        self._pending: dict[int, tuple[_PlanJob, object]] = {}
        self._done: "queue.Queue[_PlanJob]" = queue.Queue()
        self._slots = threading.BoundedSemaphore(_PLANNING_MAX_PARALLEL)
        self._prepare: dict[str, _TrackOnce] = {}

    def submit(self, job: _PlanJob, on_done=None) -> bool:
        """Start planning ``job``.  False when the planner cannot run at
        all; the caller then starts the holder itself."""
        if not job.adopt_only:
            # An adopt-only job (a holder in back-off, unit P20) asks no
            # model, so it does not need the planner to be able to run.
            if not self._runtime_tried:
                self._runtime_tried = True
                self._runtime = _planner_runtime(job.track_name)
                if self._runtime is None:
                    _planning_alarm(job.project_root, job.track_name, "the planner cannot run")
            if self._runtime is None:
                _release_plan_lock(job)
                return False
        key = str(job.track_dir)
        if key not in self._prepare:
            def _reconcile_track(j: _PlanJob = job) -> None:
                # One DB writer at a time from this process: tracks are
                # reconciled in turn, as they were when planning ran
                # track by track.
                with _PLAN_DB_LOCK:
                    return _reconcile_before_planning(
                        j.track_dir, j.track_name, j.project_root, j.db_path
                    )

            self._prepare[key] = _TrackOnce(_reconcile_track)
        job.prepare = self._prepare[key]
        self._pending[id(job)] = (job, on_done)
        self.jobs.append(job)
        threading.Thread(
            target=self._work, args=(job,), daemon=True,
            name=f"planning-{job.track_name}-n{job.n}",
        ).start()
        return True

    def _work(self, job: _PlanJob) -> None:
        try:
            # Before the wait for a slot: the adoption of a unit's first
            # message is not queued behind other holders' model calls.
            _adopt_first(job)
            with self._slots:
                _run_plan_job(job, self._runtime)
        finally:
            _release_plan_lock(job)
            self._done.put(job)

    def _settle(self, job: _PlanJob, on_done, out: list) -> None:
        _log_planning_result(job)
        if on_done is None:
            return
        try:
            started = on_done()
        except Exception as exc:  # noqa: BLE001
            print(
                f"[dispatch] tick process start failed for "
                f"{job.track_name} n={job.n}: {exc}",
                file=sys.stderr,
            )
            return
        if started is not None:
            out.append(started)

    def finish(self) -> list:
        """Wait out the round.  Returns what the on_done calls returned.

        Every submitted job reaches ``_done`` (see _work's finally).  A
        planning that never ended would be cut off by the tick's run
        deadline, which is the watchdog's, not the round's.
        """
        out: list = []
        while self._pending:
            job = self._done.get()
            entry = self._pending.pop(id(job), None)
            if entry is not None:
                self._settle(job, entry[1], out)
        return out


def _planning_pass_hook(
    track_dir: Path,
    track_name: str,
    project_root: Path,
    max_instances: int | None = None,
) -> None:
    """S-BMK9: plan one track now, in the calling thread.

    Checks each holder's inbox (see _planning_holders) for linkage.  When
    all items are linked (the common case), returns immediately at zero
    cost.  Otherwise makes structured model calls to open deliverables +
    tasks, records inbox linkage, and appends each holder's plan to its
    own plan file (state/ for n=0, .instances/{n}/state/ for n>=1).

    The dispatch tick does not call this: it plans through
    _PlanningRound so that planning runs beside the wake starts.  Both
    use _planning_jobs and _run_plan_job, so a holder is planned the
    same way by either.

    Errors are swallowed and logged to stderr.  Skipped entirely when
    REFLECT_DISABLE_PLANNER is truthy (see _is_planner_disabled).
    """
    jobs = _planning_jobs(track_dir, track_name, project_root, max_instances)
    if not jobs:
        return
    runtime = _planner_runtime(track_name)
    if runtime is None:
        _planning_alarm(project_root, track_name, "the planner cannot run")
        for job in jobs:
            try:
                if job.adopt_only:
                    # Asks no model, so it runs without the planner.
                    _run_plan_job(job, None)
                    _log_planning_result(job)
            finally:
                _release_plan_lock(job)
        return
    prepare = _TrackOnce(
        lambda: _reconcile_before_planning(
            track_dir, track_name, project_root, jobs[0].db_path
        )
    )
    for job in jobs:
        job.prepare = prepare
        _set_phase(
            f"planning pass for {track_name} n={job.n} (planner LLM call)"
        )
        try:
            _run_plan_job(job, runtime)
        finally:
            _release_plan_lock(job)
        _log_planning_result(job)


def _reconcile_before_planning(
    track_dir: Path, track_name: str, project_root: Path, db_path: Path
) -> "ReconcileResult | None":
    """Run point 1 of the lifecycle reconciler. Never raises."""
    try:
        from agent.runtime.benchmark.bmk2_reconcile import reconcile_track_safely

        return reconcile_track_safely(
            track_name,
            project_root,
            where="planning-pass",
            tracks_root=track_dir.parent,
            db_path=db_path,
        )
    except Exception as exc:  # noqa: BLE001
        print(
            f"[dispatch][planning-pass] reconcile failed for {track_name}: {exc}",
            file=sys.stderr,
        )
        return None


def _update_attached_records(
    db_path: Path,
    attached: list["AttachedDeliverable"],
    tracks_root: Path | None = None,
) -> None:
    """Write planning-pass corrections back to existing deliverables.

    Unit C: each change is appended to the owning track's
    benchmark-ledger.jsonl ("link", or "correction" when a new link is
    a correction) before the row is written.

    L9 (design.benchmark-lifecycle-loop~4ff27575): read each row and
    write it inside one BEGIN IMMEDIATE transaction. The new message
    links are the entries of ``updated_extras['inbox_messages']`` whose
    msg_path the current row does not have yet; each correction link
    re-applies apply_correction to the *current* row, so the counters
    follow the lifecycle state at write time and fields another writer
    (the lifecycle reconciler) set since the pass read the row survive.
    A link already on the row is not applied twice.
    """
    if not attached or not db_path.exists():
        return
    from agent.runtime.benchmark.bmk2_lifecycle import apply_correction
    from agent.runtime.benchmark.records import Records
    from agent.runtime.benchmark.record_ledger import tracks_root_for

    records = Records.at(tracks_root or tracks_root_for(db_path))
    with records.write() as w:
        for a in attached:
            current = records.extras(a.deliverable_id)
            if current is None:
                continue
            have = {
                m.get("msg_path")
                for m in (current.get("inbox_messages") or [])
                if isinstance(m, dict)
            }
            new_links = [
                m for m in (a.updated_extras.get("inbox_messages") or [])
                if isinstance(m, dict) and m.get("msg_path") not in have
            ]
            if not new_links:
                continue
            merged = dict(current)
            for link in new_links:
                if link.get("is_correction"):
                    try:
                        merged = apply_correction(merged)
                    except Exception as exc:  # noqa: BLE001
                        print(
                            f"[dispatch][planning-pass] correction not counted "
                            f"on {a.deliverable_id}: {exc}",
                            file=sys.stderr,
                        )
                merged["inbox_messages"] = (
                    list(merged.get("inbox_messages") or []) + [dict(link)]
                )
            merged["planning_cost_usd"] = float(
                current.get("planning_cost_usd") or 0.0
            ) + float(getattr(a, "planning_cost_delta", 0.0) or 0.0)
            w.update(
                a.deliverable_id, merged,
                "correction" if any(
                    link.get("is_correction") for link in new_links
                ) else "link",
                "planner",
            )


def _complete_stub_records(
    db_path: Path,
    completed: list,
    tracks_root: Path | None = None,
) -> None:
    """Write the extras the pass built for completed thread stubs
    (q1034 fh): category, estimates, acceptance check, thread_stub
    cleared. Re-reads each row inside the transaction and keeps the
    lifecycle and linkage fields another writer may have changed since
    the pass read the row (L9); the pass's model cost is added to the
    row's current planning_cost_usd, not to the snapshot's."""
    if not completed or not db_path.exists():
        return
    from agent.runtime.benchmark.records import Records
    from agent.runtime.benchmark.record_ledger import tracks_root_for

    records = Records.at(tracks_root or tracks_root_for(db_path))
    # Fields the pass does not own on a stub: lifecycle, linkage, cost.
    kept = {
        "inbox_messages", "lifecycle_status", "verified_done",
        "reopen_count", "rework_count", "closed_at", "wakes",
        "owning_track", "planning_cost_usd",
    }
    with records.write() as w:
        for pd in completed:
            current = records.extras(pd.scry_id)
            if current is None:
                continue
            merged = dict(current)
            for key, value in pd.extras.items():
                if key not in kept:
                    merged[key] = value
            merged["planning_cost_usd"] = (
                float(current.get("planning_cost_usd") or 0.0)
                + float(getattr(pd, "cost_delta", 0.0) or 0.0)
            )
            w.update(pd.scry_id, merged, "stub-complete", "planner")


# P5 (design.synthetic-track-instances~e05399ab): how long the planner
# waits for the records write lock. Under the 20 s the dispatch tick can
# spare.
_PLANNING_INSERT_LOCK_WAIT_S = 16.0


def _insert_planning_records(
    db_path: Path,
    deliverables: list["PlannedDeliverable"],
    tasks: list["PlannedTask"],
    tracks_root: Path | None = None,
) -> None:
    """Record the planning pass's deliverables and tasks: one "declare"
    line each in the owning track's benchmark-ledger.jsonl.

    Returns only after the lines are appended and raises otherwise,
    including when the scry DB file does not exist, so the caller can
    skip the plan block (P5: no records, no plan). A record whose id
    already exists is left alone, which keeps a re-run on the same items
    idempotent. Deliverables go first, so a task's ledger is found
    through its deliverable.

    With no records to write it returns at once: it takes no lock and
    does not check that the DB file exists (G3).
    """
    if not deliverables and not tasks:
        return
    if not db_path.exists():
        raise FileNotFoundError(f"scry db not found: {db_path}")

    from agent.runtime.benchmark.record_ledger import tracks_root_for  # noqa: PLC0415
    from agent.runtime.benchmark.records import Records  # noqa: PLC0415

    now = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = [
        {"id": d.scry_id, "kind": "deliverable", "summary": d.summary,
         "status": "active", "weight": 0.7, "extras": d.extras,
         "created_at": now, "updated_at": now}
        for d in deliverables
    ] + [
        {"id": t.scry_id, "kind": "task", "summary": t.summary or t.scry_id,
         "status": "active", "weight": 0.7, "extras": t.extras,
         "created_at": now, "updated_at": now}
        for t in tasks
    ]
    records = Records.at(tracks_root or tracks_root_for(db_path))
    with records.write(timeout=_PLANNING_INSERT_LOCK_WAIT_S) as w:
        for row in rows:
            w.insert(row, "declare", "planner")


def _set_phase(phase: str) -> None:
    """Name the current step for the run-deadline log line."""
    try:
        from agent.runtime.lib.dispatch_watchdog import set_phase  # noqa: PLC0415
        set_phase(phase)
    except Exception:  # noqa: BLE001
        pass


# Folder of the per-track tick logs (reflect-tick-<track>.log).  A name,
# not a literal in each path, so a test that runs _fire_tracks can point
# it at its temp folder.
_TICK_LOG_DIR = "/tmp"

# The running tick's phase timer (agent.runtime.lib.tick_phases).  main()
# sets it; None when a function of this module is called outside a tick.
_tick_timer = None


def _phase(bucket: str, label: str | None = None) -> None:
    """Enter a tick phase: time from now on is counted under ``bucket``
    in the dispatch-tick-phases line, and ``label`` (or the bucket) is
    what the deadline log line names."""
    _set_phase(label or bucket)
    timer = _tick_timer
    if timer is not None:
        try:
            timer.enter(bucket)
        except Exception:  # noqa: BLE001
            pass


def _start_tick_process(
    name: str,
    instance_n: int,
    env: dict,
    cfg: dict,
    log_path: str,
) -> subprocess.Popen:
    """Start ``python -m agent.lib.tick fire-if-signal`` for one holder."""
    inst_env = env.copy()
    if instance_n >= 1:
        inst_env["REFLECT_INSTANCE"] = str(instance_n)
        inst_log_path = f"{_TICK_LOG_DIR}/reflect-tick-{name}-n{instance_n}.log"
    else:
        inst_log_path = log_path

    try:
        inst_log_fh = open(inst_log_path, "a")
    except Exception:
        inst_log_fh = subprocess.DEVNULL  # type: ignore[assignment]

    cmd = [sys.executable, "-m", "agent.lib.tick",
           "fire-if-signal", name]
    if instance_n >= 1:
        cmd += ["--instance", str(instance_n)]

    # Memory cap: wrap in systemd-run scope if track specifies memory_max
    # and systemd-run --user is available (probe cached after first call).
    mem_max = str(cfg.get("memory_max", "")).strip()
    if mem_max and _probe_systemd_run_user():
        if not inst_env.get("XDG_RUNTIME_DIR"):
            inst_env["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
        cmd = [
            "systemd-run", "--user", "--scope",
            "-p", f"MemoryMax={mem_max}",
            "--",
        ] + cmd

    return subprocess.Popen(
        cmd,
        env=inst_env,
        stdout=inst_log_fh,
        stderr=inst_log_fh,
    )


def _start_record_commit(project_root: Path) -> bool:
    """Start a record-commit round when one is due.  Returns at once
    and never raises: a failure in the step, or in importing it, is
    printed and the tick goes on."""
    try:
        from agent.runtime.record_commit import start_if_due  # noqa: PLC0415
        return bool(start_if_due(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] record-commit launch error: {exc}",
              file=sys.stderr)
        return False


def _start_records_render(project_root: Path) -> bool:
    """Start a detached render of agent/records when the setting
    REFLECT_RECORDS_RENDER is on (off by default) and a benchmark ledger
    changed (design.event-log-in-scry~171ba0ab section 4).  Never raises."""
    try:
        from agent.runtime.benchmark.render_records import start_if_due  # noqa: PLC0415
        return bool(start_if_due(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] records-render launch error: {exc}",
              file=sys.stderr)
        return False


def _start_worktree_sweep(project_root: Path) -> bool:
    """Start a round of the hourly worktree step when one is due (unit
    WT2, design.worktree-lifecycle-and-free-space~cce2e594 section 6,
    rule ST2).  Returns at once and never raises: a failure in the
    step, in importing it or in starting it is printed and the tick
    goes on."""
    try:
        from agent.runtime.worktree_sweep import start_if_due  # noqa: PLC0415
        return bool(start_if_due(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] worktree-sweep launch error: {exc}",
              file=sys.stderr)
        return False


def _start_git_gc(project_root: Path) -> bool:
    """Start a detached ``git gc`` when loose objects are near the count
    at which git's own auto gc gives up (agent/runtime/git_gc.py).
    Returns at once and never raises."""
    try:
        from agent.runtime.git_gc import start_if_due  # noqa: PLC0415
        return bool(start_if_due(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] git-gc launch error: {exc}", file=sys.stderr)
        return False


def _start_inbox_answers(project_root: Path) -> bool:
    """Start one detached sweep for typed replies whose answers were not
    examined (design.inbox-reply-answers section 3).  Never raises."""
    try:
        from agent.runtime.inbox_answers import start_sweep  # noqa: PLC0415
        return start_sweep(project_root)
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] inbox-answers launch error: {exc}",
              file=sys.stderr)
        return False


def _run_plan_sweep(project_root: Path) -> None:
    """Run the plan sweep and print what it could not do, one line each:
    its result is the only record of those errors.  Never raises."""
    try:
        from agent.lib import plan_dispatch  # noqa: PLC0415
        result = plan_dispatch.sweep(root=project_root)
        for error in result.get("errors", []):
            print(f"[dispatch] plan sweep: {' '.join(str(error).split())}",
                  file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] plan sweep error: {exc}", file=sys.stderr)


def _start_question_lint_daily(project_root: Path) -> bool:
    """Start the daily log of the unregistered-question share when
    today's line is missing.  Never raises."""
    try:
        from agent.lib.question_lint import start_daily  # noqa: PLC0415
        return bool(start_daily(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] question-lint launch error: {exc}",
              file=sys.stderr)
        return False


def _start_scry_vec_sync(project_root: Path) -> bool:
    """Start one detached sync of the scry vector sidecar when one is due
    (first build done, last sync over 10 minutes ago).  Never raises."""
    try:
        from agent.runtime.scry_vec_step import start_if_due  # noqa: PLC0415
        return bool(start_if_due(project_root))
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] scry-vec sync launch error: {exc}",
              file=sys.stderr)
        return False


def _disk_alert_step(raw_args: list[str]) -> None:
    """Run the disk check of this tick (unit WT4, design
    design.worktree-lifecycle-and-free-space~cce2e594 section 9.2).

    ``agent.runtime.disk_alert.run`` reads every real mounted
    filesystem and writes the originator one message when the used
    share of one goes above 85%, and again above 95%.  It runs on every
    live tick, before the proxy preflight, so the message is sent when
    no wake can start and when the dashboard is down.  A dry-run tick
    does not run it: nothing is sent and the state file is not written.

    An error in the read or in the send is printed and swallowed: the
    check must never stop a tick.
    """
    if "--dry-run" in raw_args:
        return
    try:
        from agent.runtime import disk_alert  # noqa: PLC0415

        line = disk_alert.run(PROJECT_ROOT)
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        print(f"{ts} dispatch.disk-check: {line}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] disk check failed: {exc}", file=sys.stderr)


def _schedule_alert_step(raw_args: list[str]) -> None:
    """Run the schedule check of this tick (design
    design.scheduled-recurring-tasks~664ac68f, DR12.1).

    ``agent.runtime.schedule_alert.run`` reads the findings of
    ``agent.lib.schedule_findings.collect`` (the function ``reflect
    doctor`` builds its schedule rows from) for every tracks folder the
    tick fires, and sends the track that holds a schedule file the
    scheduler will not fire one message in its own inbox.  It runs on
    every live tick, beside the disk message.  A dry-run tick does not
    run it: nothing is sent and the state file is not written.

    An error is printed and swallowed: the check must never stop a tick.
    """
    if "--dry-run" in raw_args:
        return
    try:
        from agent.runtime import schedule_alert  # noqa: PLC0415

        line = schedule_alert.run(PROJECT_ROOT)
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        print(f"{ts} dispatch.schedule-check: {line}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[dispatch] schedule check failed: {exc}", file=sys.stderr)


def _paused_mail_alert(name: str, track_dir: Path, tracks_base: Path) -> None:
    """Run the paused-track mail alert (FR10) for a track the dispatcher
    is about to skip because it is paused.

    spec.dispatch-precheck~c8d8dff4 FR10: a paused track that holds an
    inbox message newer than its ``manual.flag`` gets one message in
    the originator's inbox per batch of mail.  The probe lives in
    ``agent.lib.tick._dp_manual_escalation`` and is also called from
    step 0 of ``fire_if_signal_cli``; the dispatcher never starts that
    check for a paused track, so without this call the alert is not
    reached.  Both paths may see one track in the same tick: the
    probe's sentinel makes the second call write nothing.

    The track named ``originator`` is never probed: it is the inbox the
    alert is written to.

    The alert goes to the originator track of the project the paused
    track belongs to.  A linked project with no ``originator`` track
    has no such inbox (and creating one would add an unread folder the
    dispatcher then walks as a track), so its alert goes to the
    orchestrator's originator inbox.

    An error is printed and swallowed: the alert must never stop a tick.
    """
    if name == "originator":
        return
    try:
        from agent.lib.tick import _dp_manual_escalation  # noqa: PLC0415

        if (tracks_base / "originator").is_dir():
            # tracks_base is <project root>/agent/runtime/tracks
            alert_root = tracks_base.parent.parent.parent
        else:
            alert_root = PROJECT_ROOT
        _dp_manual_escalation(name, track_dir, alert_root)
    except Exception as exc:  # noqa: BLE001
        print(
            f"[dispatch] paused-track mail alert failed for {name}: {exc}",
            file=sys.stderr,
            flush=True,
        )


def _fire_tracks(
    tracks_base: Path,
    planning_round: "_PlanningRound | None" = None,
    only: str | None = None,
    load_reading=None,
    cap_round=None,
) -> list[subprocess.Popen]:
    """Launch background processes for all tracks with signal.

    Returns the list of Popen handles so the caller can wait on them.

    A holder with unlinked mail is handed to ``planning_round`` and its
    tick process starts when its planning ends (see _PlanningRound);
    every other holder's tick process starts here, at once.  With a
    round passed in, the caller calls its finish() and gets the held
    holders' handles from it.  With none, this function runs its own
    round and returns every handle.

    ``only`` names the one track to fire (a kick); every other folder
    is passed over, and the paused-track alert, which belongs to the
    cron tick, is not run.

    ``load_reading`` is this tick's load reading (agent.runtime.lib.
    load_gate).  When it is held, every start check is given the hold
    in its environment and starts no wake.

    ``cap_round`` is this run's cap on running wakes (agent.runtime.lib.
    wake_cap).  Every start check is given it, and the checks of holders
    with waiting work are left to its start_waiting(), which the caller
    calls once after the last project's tracks.
    """
    procs: list[subprocess.Popen] = []
    if not tracks_base.is_dir():
        return procs
    own_round = planning_round is None
    rnd = planning_round if planning_round is not None else _PlanningRound()

    # RN1 (design.secondary-replica-boxes~6455c0c3): read each holder's
    # signals in this process and start a check process only for a
    # holder with a signal or a dead lock
    # (agent.runtime.lib.signal_precheck). A quiet n=0 holder records
    # its own skip there (FR5 counter + FR6 heartbeat line), so the
    # daily liveness fire still comes. A kick (``only``) always starts
    # the check. If the precheck cannot be built, every holder gets its
    # check, as before.
    _precheck = None
    _gp_tracks: set[str] = set()
    _hp_tracks: set[str] = set()
    _precheck_now = int(time.time())
    if only is None:
        try:
            from agent.runtime.lib import signal_precheck as _precheck  # noqa: PLC0415
            _gp_tracks = _precheck.gp_active_tracks()
            _hp_tracks = _precheck.hp_owner_tracks(
                tracks_base.parent.parent.parent)
        except Exception as _sp_err:  # noqa: BLE001
            print(
                f"[dispatch] signal precheck unavailable: {_sp_err}",
                file=sys.stderr,
            )
            _precheck = None

    for track_dir in sorted(tracks_base.iterdir()):
        if not track_dir.is_dir() or track_dir.is_symlink():  # symlink: old name
            continue
        name = track_dir.name
        if name.startswith("."):
            continue  # skip hidden / .decommissioned
        if only is not None and name != only:
            continue
        # Phase 1: exclude .instances/ from track discovery
        # (design.synthetic-track-instances~e05399ab §Q1 read-mirror exclusion)
        if ".instances" in track_dir.parts:
            continue
        if not (track_dir / "wake.md").is_file():
            # A folder is a track only when it holds a wake.md.  For
            # any other folder this pass does nothing: no mail routing,
            # no planning, no check process, no tick log, no skip line
            # or count and no paused-track alert.  This comes before
            # the is_manual test so that a paused folder with no
            # wake.md is not alerted on either.
            continue
        if is_manual(track_dir):
            # Paused: no check process is started for it, so the mail
            # alert (FR10) is run here.  This comes before the
            # human.flag test on purpose: a track with both flags
            # (reflection's `main`) is alerted on too.
            if only is None:
                _paused_mail_alert(name, track_dir, tracks_base)
            continue  # track in manual mode — not cron-fired
        if (track_dir / "human.flag").exists():
            continue  # P9: human track — no wake supervisor

        # DR18.1: compute per-track project root
        track_project_root = str(_project_root_for_track(track_dir))

        env = os.environ.copy()
        env["REFLECT_PROJECT_ROOT"] = track_project_root
        # cost_aggregator wake-end hook: enable globally so every wake-end
        # appends a wake_cost row to state.db. The hook is exception-
        # swallowing and gated inside process_wake_from_hook, so this
        # cannot crash wake exit. See completion directive 2026-05-21.
        env["COST_AGGREGATOR_AUTOHOOK"] = "1"
        # Load gate: hand this tick's reading to the start check.
        try:
            from agent.runtime.lib import load_gate as _lg  # noqa: PLC0415
            _lg.apply_to_env(env, load_reading)
        except Exception:  # noqa: BLE001
            pass
        # Wake cap: the start check refuses a wake past it.
        if cap_round is not None:
            cap_round.apply_to_env(env)
        else:
            env.pop("REFLECT_DISPATCH_WAKE_CAP", None)

        # SD (authority-enforcement-v2): inject live Stripe keys for the
        # sanctioned payments track only. Keys live at
        # ~/.config/reflection/secrets/ (out-of-tree, moved by originator
        # per authority-v2-originator-runbook.md). Wakes run as the same
        # OS user as the originator — env-injection-only (file-permission
        # separation to a different user is unavailable).
        try:
            from agent.runtime.authority_domains import (
                SANCTIONED_PAYMENTS_TRACK,
                STRIPE_KEY_ENV_MAP,
                STRIPE_SECRETS_DIR,
            )
            if name == SANCTIONED_PAYMENTS_TRACK:
                secrets_dir = Path(STRIPE_SECRETS_DIR).expanduser()
                for key_file, env_name in STRIPE_KEY_ENV_MAP:
                    key_path = secrets_dir / key_file
                    if key_path.exists():
                        try:
                            env[env_name] = key_path.read_text().strip()
                        except Exception as exc:
                            print(
                                f"SD: failed to read {key_path}: {exc}",
                                file=sys.stderr,
                            )
        except ImportError:
            pass  # authority_domains not yet updated — skip injection

        log_path = f"{_TICK_LOG_DIR}/reflect-tick-{name}.log"
        try:
            log_fh = open(log_path, "a")
        except Exception:
            log_fh = subprocess.DEVNULL  # type: ignore[assignment]

        # Synthetic instances routing pass
        # (design.synthetic-track-instances~e05399ab §Q2 and "An instance
        # at or above max_instances"):
        # Route unassigned inbox messages to per-instance inboxes, then
        # read every instance's signals every tick (RN1: in this process
        # via signal_precheck; a check process starts only for a holder
        # with a signal or a dead lock). Reading every tick — not just
        # newly routed ones — ensures stranded instances (inbox messages
        # from a prior pass, or open followups) never deadlock waiting
        # for a new message to trigger them.
        # max_instances bounds where NEW work goes (rule 4). It does not
        # bound the routing pass or the signal reads: the pass runs on
        # every track that has inbox/.routing-n0/ or an instance directory,
        # and every instance directory on disk gets its signal read, so an
        # instance at or above a lowered max_instances still reads its mail
        # and finishes what it holds. A wake starts only on unread mail, an
        # open followup or an elapsed next-wake-by, so an instance that
        # holds nothing is not started.
        _phase("routing", f"routing inbox for {name}")
        cfg = _load_track_config(track_dir)
        try:
            max_instances = int(cfg.get("max_instances", 1))
        except (TypeError, ValueError):
            max_instances = 1
        instance_indices: list[int] = [0]  # always read n=0's signals

        if _routing_applies(track_dir, max_instances):
            # Same-tick self-targeting (spec DR6): mail a due schedule
            # writes here is moved by the pass below, and the check of the
            # instance that gets it starts in this tick. Instance 0's fire
            # decision does not count mail still in inbox/, so a schedule
            # fired after the pass would wait for the next one. Only where
            # the precheck fires schedules anyway (not on a kick).
            if _precheck is not None:
                try:
                    from agent.lib import tick as _tick  # noqa: PLC0415
                    _tick._fire_scheduled_tasks(
                        track_dir,
                        load_held=(load_reading is not None
                                   and load_reading.held))
                except Exception as _se:  # noqa: BLE001
                    print(
                        f"[dispatch] schedules failed for {name}: {_se}",
                        file=sys.stderr,
                    )
            try:
                _route_inbox(track_dir, max_instances)
            except Exception as _re:
                print(
                    f"[dispatch] _route_inbox failed for {name}: {_re}",
                    file=sys.stderr,
                )
            # Released followups held by a busy instance move to an idle
            # one before the signal checks below, so the taker starts at
            # this tick.
            _rebalance_released_followups(track_dir, max_instances)
            # Fire all n>=1 instances every tick — not just newly routed
            # ones: the instances below max_instances, and every other
            # instance directory on disk (read after the routing pass, which
            # may have made one). An instance inside its crash wait gets
            # its check too: the check starts no wake until the wait has
            # ended (agent.lib.tick._crash_wait_skip), and it is what
            # prints the wait's one tick-log line when the routing pass
            # above was the reader that found the dead lock.
            wanted = set(range(1, max_instances))
            wanted.update(_instance_dirs_on_disk(track_dir))
            for n in sorted(wanted):
                if n not in instance_indices:
                    instance_indices.append(n)

        # An inbox file that stays unfinished is not silent: once it is
        # 10 minutes old it is written to the track's tick log, once per
        # file. reflect doctor lists it as well.
        _inbox_ready.note_stale_unfinished(
            track_dir,
            Path(log_path),
            Path(f"{_TICK_LOG_DIR}/reflect-tick-{name}.unfinished.json"),
        )

        # S-BMK9: planning.  This check makes no model call: it lists the
        # holders that have unlinked mail and are not inside a back-off
        # window, and the holders in back-off that hold the first
        # message of a plan unit (an adopt-only job).  When all mail is
        # linked (the common case) it is a few file reads.
        _phase("planning-check", f"checking {name} for mail to plan")
        jobs_by_n: dict[int, _PlanJob] = {}
        lock_skipped: set[int] = set()
        try:
            for _job in _planning_jobs(
                track_dir,
                name,
                _project_root_for_track(track_dir),
                max_instances=max_instances,
                lock_skipped=lock_skipped,
            ):
                jobs_by_n[_job.n] = _job
        except Exception as _ppe:
            print(
                f"[dispatch] planning_pass_hook error for {name}: {_ppe}",
                file=sys.stderr,
            )

        _phase("starts", f"starting tick processes for {name}")
        for instance_n in instance_indices:
            if instance_n in lock_skipped:
                # Another run is planning this holder's mail and starts
                # its tick process when it is done.
                continue
            def _starter(
                _name=name, _n=instance_n, _env=env, _cfg=cfg, _log=log_path
            ):
                return _start_tick_process(_name, _n, _env, _cfg, _log)

            job = jobs_by_n.pop(instance_n, None)
            holder_dir = (track_dir if instance_n == 0
                          else track_dir / ".instances" / str(instance_n))
            if job is not None and rnd.submit(job, on_done=_starter):
                # Planned beside the other starts; its tick process
                # starts when the planning ends.
                if cap_round is not None:
                    cap_round.note_waiting(holder_dir)
                continue
            if cap_round is not None and cap_round.defer(
                    holder_dir, instance_n, _starter):
                continue
            # RN1: a holder with no signal and no dead lock gets no
            # check process. Holders with waiting work were deferred
            # above and holders with mail to plan were submitted with
            # a starter; both have a signal, so only the direct start
            # is gated here.
            if _precheck is not None:
                try:
                    _needs = _precheck.holder_needs_check(
                        name, track_dir, instance_n,
                        root=Path(track_project_root), now=_precheck_now,
                        gp_tracks=_gp_tracks, hp_tracks=_hp_tracks,
                        # The hold is in the check's env, not in ours.
                        load_held=load_reading is not None and load_reading.held)
                except Exception:  # noqa: BLE001
                    _needs = True  # a broken precheck never holds a holder
                if not _needs:
                    continue
            procs.append(_starter())

        # Holders with mail to plan whose tick process was not started
        # above. An instance inside its crash wait is not one of them:
        # the precheck starts its tick process (the wait's mark is
        # active). One kind of holder can
        # still reach this loop: an instance folder .instances/<n>/, at
        # or above max_instances, that was made during this pass, after
        # the folders were listed for instance_indices and before
        # _planning_jobs listed the holders. Its mail is planned here
        # and its tick process starts at the next pass.
        for job in jobs_by_n.values():
            rnd.submit(job)

    if own_round:
        _phase("planning-wait", "waiting on planning")
        procs.extend(rnd.finish())
    return procs


def _load_reflect_env_for_dispatch() -> None:
    """Load agent/runtime/reflect.env into os.environ for dispatch-time checks.

    Not credentials.load_reflect_env(), so dispatch.py has no import-time
    side-effects from credentials.py. Any env var already set wins.
    """
    from agent.lib import reflect_env  # noqa: PLC0415

    reflect_env.load(reflect_env.global_file(PROJECT_ROOT))


def _proxy_preflight_check() -> bool:
    """Return True when the proxy is unavailable and wakes should be skipped.

    Only applies to the ``proxy`` credential scheme (the default). With the
    ``api`` or ``aws_bedrock`` scheme — or when REFLECT_USE_API=1 — there is
    no proxy to check, so this function returns False immediately.

    For the proxy scheme, reads ANTHROPIC_BASE_URL (after loading
    reflect.env) to find the host and port, then attempts a TCP connection
    with a 2-second timeout. Returns True (block wakes) if the connection is
    refused or times out; False (proceed) if it succeeds.

    Errors during the check are swallowed — a broken preflight must never
    prevent legitimate wakes from firing.
    """
    try:
        _load_reflect_env_for_dispatch()

        scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "").strip()
        if scheme in ("api", "aws_bedrock", "cli"):
            return False
        if os.environ.get("REFLECT_USE_API"):
            return False
        # Default proxy scheme
        base_url = os.environ.get("ANTHROPIC_BASE_URL", "http://localhost:9000")
        # Parse host and port from the URL (no urllib required — simple split)
        try:
            # Strip scheme prefix
            rest = base_url
            if "://" in rest:
                rest = rest.split("://", 1)[1]
            # Strip any path
            rest = rest.split("/")[0]
            if ":" in rest:
                host, port_str = rest.rsplit(":", 1)
                port = int(port_str)
            else:
                host = rest
                port = 80
        except Exception:
            host, port = "localhost", 9000

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2.0)
        try:
            result = sock.connect_ex((host, port))
        finally:
            sock.close()

        if result != 0:
            return True  # proxy unreachable — skip wakes this tick
        return False
    except Exception:
        return False  # defensive: never block wakes on a check failure


# ---------------------------------------------------------------------------
# systemd-run memory-cap probe (OOM hardening 2026-12-07)
# ---------------------------------------------------------------------------
# Probe result is cached at module level so we don't re-probe every tick.
# None = not yet probed; True = usable; False = unavailable / failed.
_SYSTEMD_RUN_USER_OK: bool | None = None


def _probe_systemd_run_user() -> bool:
    """Return True if 'systemd-run --user --scope' is available.

    Result is cached after the first call. Injects XDG_RUNTIME_DIR when
    absent (cron sessions don't set it). Gracefully degrades to False on
    any failure — the caller falls back to running without memory cap.
    """
    global _SYSTEMD_RUN_USER_OK
    if _SYSTEMD_RUN_USER_OK is not None:
        return _SYSTEMD_RUN_USER_OK

    try:
        probe_env = os.environ.copy()
        if not probe_env.get("XDG_RUNTIME_DIR"):
            probe_env["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
        result = subprocess.run(
            ["systemd-run", "--user", "--scope", "--", "true"],
            capture_output=True,
            timeout=5,
            env=probe_env,
        )
        _SYSTEMD_RUN_USER_OK = result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        _SYSTEMD_RUN_USER_OK = False
    return _SYSTEMD_RUN_USER_OK


def _reconcile_stale_running_wakes(tracks_base: Path) -> int:
    """Reconcile status.yaml files showing state='running' for dead wakes.

    Runs every tick over ALL tracks and ALL instances, including paused
    (manual.flag) tracks. For each status.yaml with state='running':
      - If no wake.lock exists → wake is gone → reconcile to idle.
      - If wake.lock exists but PID is dead → reconcile to idle.
      - If wake.lock exists and PID is alive → leave alone.

    Sets state=idle, last_exit=reconciled, reconciled_at=<now> and clears
    focus, plan, blocked_on, progress, wake_id.

    Returns the count of instances reconciled this pass. Errors per
    instance are swallowed and logged — reconcile must never stall tick.
    """
    if not tracks_base.is_dir():
        return 0

    reconciled = 0
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    for track_dir in sorted(tracks_base.iterdir()):
        if (not track_dir.is_dir() or track_dir.name.startswith(".")
                or track_dir.is_symlink()):
            continue
        # Build (state_dir, lock_path) pairs: n=0 and all n>=1 instances.
        # Note: human.flag tracks (the originator) have no status.yaml, so
        # they are safely skipped by the `if not status_path.is_file()`
        # check below — no explicit skip needed here.
        checks: list[tuple[Path, Path]] = [
            (track_dir, track_dir / "wake.lock"),
        ]
        instances_dir = track_dir / ".instances"
        if instances_dir.is_dir():
            for inst_dir in sorted(instances_dir.iterdir()):
                if inst_dir.is_dir() and inst_dir.name.isdigit():
                    checks.append(
                        (inst_dir, inst_dir / "wake.lock")
                    )

        for state_dir, lock_path in checks:
            status_path = state_dir / "status.yaml"
            if not status_path.is_file():
                continue
            try:
                payload = (
                    yaml.safe_load(
                        status_path.read_text(encoding="utf-8")
                    ) or {}
                )
            except Exception:
                continue

            if payload.get("state") != "running":
                continue

            # Determine whether the wake process is still alive.
            wake_alive = False
            if lock_path.is_file():
                try:
                    pid = int(
                        lock_path.read_text().strip().splitlines()[0]
                    )
                    os.kill(pid, 0)
                    wake_alive = True
                except (ValueError, OSError, ProcessLookupError):
                    pass  # lock exists but PID is dead or unreadable

            if wake_alive:
                continue  # genuinely running — do not touch

            # Wake is gone. Reconcile to idle.
            inst_label = (
                "n=0"
                if state_dir == track_dir
                else f"n={state_dir.name}"
            )
            payload.update({
                "state": "idle",
                "last_exit": "reconciled",
                "reconciled_at": now,
                "updated_at": now,
                "focus": None,
                "plan": None,
                "blocked_on": None,
                "progress": None,
                "wake_id": None,
            })
            tmp = status_path.with_suffix(".yaml.tmp")
            try:
                tmp.write_text(
                    yaml.safe_dump(
                        payload,
                        default_flow_style=False,
                        sort_keys=True,
                        allow_unicode=True,
                    ),
                    encoding="utf-8",
                )
                os.replace(str(tmp), str(status_path))
                reconciled += 1
                print(
                    f"[dispatch] reconciled stale running: "
                    f"{track_dir.name} {inst_label}",
                    file=sys.stderr,
                )
            except OSError as exc:
                print(
                    f"[dispatch] reconcile write failed for"
                    f" {status_path}: {exc}",
                    file=sys.stderr,
                )
                try:
                    tmp.unlink(missing_ok=True)
                except Exception:
                    pass

    return reconciled


_SCRY_CORRUPT_WINDOW_SECS = 15 * 60  # 15 min — rotation-rate heartbeat window
_SCRY_CORRUPT_SLUG = "_scry-corrupt-rate"


def _emit_scry_corrupt_rate(now: float) -> None:
    """Monitor-only stopgap for scry DB corruption (architect directive
    2026-05-21T23-04-11Z).

    Counts `project.db.corrupt-*` snapshots in the scry data directory
    whose mtime falls within the last _SCRY_CORRUPT_WINDOW_SECS, then appends
    a greppable TSV line to heartbeat.log:

        {iso_ts_dashes}\\t_scry-corrupt-rate\\t{count}\\t-

    Steady state: count == 0. Spike: count >= 1 in window.

    Failures are swallowed — instrumentation must never stall dispatch.
    """
    try:
        data_dir = resolve_scry_data_dir(PROJECT_ROOT)
        cutoff = now - _SCRY_CORRUPT_WINDOW_SECS
        count = 0
        if data_dir.is_dir():
            for entry in os.scandir(data_dir):
                name = entry.name
                if not name.startswith("project.db.corrupt-"):
                    continue
                try:
                    if entry.stat(follow_symlinks=False).st_mtime >= cutoff:
                        count += 1
                except OSError:
                    continue
        iso = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
        line = f"{iso}\t{_SCRY_CORRUPT_SLUG}\t{count}\t-\n"
        log_path = resolve_heartbeat_log(PROJECT_ROOT)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        # Defensive: never stall the dispatcher on instrumentation failure.
        pass


_DISPATCH_USAGE = """\
Usage: reflect-dispatch [--dry-run] [--track NAME] [--help]

One cron entry, forever. Iterates agent/runtime/tracks/*/ and fires
per-track wakes for tracks that have signal.  Tracks run concurrently
via background processes (one uv run per track, delegated to
agent.lib.tick).

Options:
  --dry-run   Print signal state for all tracks without firing any
              wakes.
  --track NAME
              Run the routing, the planning check and the tick for the
              one track NAME and nothing else.  This is the kick path
              of reflect-kicker.  It does not take the singleton lock
              and skips the all-track passes (reconcile, disk and
              schedule alerts, notifiers, sweeps).  It still honours
              halt.flag and panic.flag.
  -h, --help  Print this message and exit.

Suggested crontab:
    * * * * *  cd /mnt/ext/reflection && reflect-dispatch \\
                   >> /tmp/reflect-dispatch.log 2>&1
"""

# How long a kick (--track) waits for its tick processes after the
# planning wait.
_KICK_TICK_WAIT_S = 5.0

_KNOWN_FLAGS = frozenset({"--dry-run", "-h", "--help", "--track"})


def _parse_track_arg(raw_args: list[str]) -> str | None:
    """The NAME of ``--track NAME`` / ``--track=NAME``, or None.

    Exits 1 when the flag has no usable name.
    """
    name: str | None = None
    i = 0
    while i < len(raw_args):
        a = raw_args[i]
        if a == "--track":
            if i + 1 >= len(raw_args):
                print("reflect-dispatch: --track needs a track name",
                      file=sys.stderr)
                raise SystemExit(1)
            name = raw_args[i + 1]
            i += 2
            continue
        if a.startswith("--track="):
            name = a.split("=", 1)[1]
        i += 1
    if name is not None and (
        not name or "/" in name or name.startswith(".")
    ):
        print(f"reflect-dispatch: bad track name {name!r}", file=sys.stderr)
        raise SystemExit(1)
    return name


# REFLECT_DISPATCH_LOCK overrides the path so tests can exercise the lock
# without contending with (or blocking) the live cron dispatcher.
_DISPATCH_LOCK_PATH = Path(
    os.environ.get("REFLECT_DISPATCH_LOCK", "/tmp/reflect-dispatch.lock")
)
# Tick subprocess timeout: tick processes that don't fire exit in <1 s;
# those that DO fire exec into reflect-wake and become long-running agents.
# We wait this long for a tick to either exit or exec; after that the
# process is running as a wake and we no longer need to track it.
# Must be well under the 60 s cron interval so the dispatcher doesn't
# accumulate (2026-12-13 incident: proc.wait() blocked forever on wakes).
_TICK_WAIT_TIMEOUT_SECS = 50
# The wait also ends this long after the run began, so a run whose
# startup, routing and starts took 8 to 12 s still ends before the next
# cron minute.  Counting only from the end of the starts made those runs
# last 57 to 62 s, and each one over 60 s cost the next minute's tick a
# dispatch-tick-skip (20 in /tmp/reflect-dispatch.log between 13:11Z on
# 2026-12-17 and 02:26Z on 2026-12-18).
_RUN_WAIT_CAP_SECS = 55


def _tick_wait_deadline(run_started_at: float, starts_done_at: float) -> float:
    """The monotonic time the tick wait ends: 50 s after the starts, but
    never later than 55 s after the run began."""
    return min(starts_done_at + _TICK_WAIT_TIMEOUT_SECS, run_started_at + _RUN_WAIT_CAP_SECS)


def _load_pause_tick() -> None:
    """Pause or resume the heavy work of running wakes by load
    (code.dispatch-load-pause~8288430c).  Runs before the halt checks, so
    a halted dispatcher still resumes.  Never fails the tick."""
    try:
        from agent.runtime.lib import load_gate, load_pause  # noqa: PLC0415
        from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
            each_linked_project_root,
        )
        reading = load_gate.evaluate(root=PROJECT_ROOT)
        load_pause.tick(
            list(each_linked_project_root(PROJECT_ROOT)),
            None if reading is None else reading.load,
            state_root=PROJECT_ROOT,
            heartbeat_log=resolve_heartbeat_log(PROJECT_ROOT),
        )
    except Exception as exc:  # noqa: BLE001
        print(f"dispatch.load-pause.error: {exc}", file=sys.stderr, flush=True)


def _watch_step(raw_args: list[str]) -> None:
    """A cron tick that got this far: record it for the dashboard's watch, and
    look at the dashboard (question 1117). Never raises."""
    if "--dry-run" in raw_args:
        return
    try:
        from agent.lib import watchdogs  # noqa: PLC0415
        watchdogs.note_tick(PROJECT_ROOT)
        watchdogs.check_dashboard(PROJECT_ROOT)
    except Exception as exc:  # noqa: BLE001 - an alarm bug never stops a tick
        print(f"[dispatch] watchdog step failed: {exc}", file=sys.stderr)


def _install_hold_step(raw_args: list[str]) -> bool:
    """Whether this machine has not claimed the instance.  A held cron tick
    mails the originator what is new in their inbox, which is how the one
    action item reaches them; nothing else is sent."""
    from agent.runtime.lib import install_hold  # noqa: PLC0415

    dry_run = "--dry-run" in raw_args
    if not install_hold.held(PROJECT_ROOT, dry_run=dry_run):
        return False
    if not dry_run and _parse_track_arg(raw_args) is None:
        try:
            from agent.lib.inbox_notifier import notify_new  # noqa: PLC0415
            notify_new()
        except Exception as exc:  # noqa: BLE001
            print(f"[dispatch] notify_new error: {exc}", file=sys.stderr)
    return True


def main() -> None:
    """Entry point for reflect-dispatch."""
    # Flag parsing — must happen before any side effects (heartbeat,
    # telemetry, halt check).  Unknown flags print usage and exit
    # non-zero; --help / -h print usage and exit 0.
    _raw_args = sys.argv[1:]
    _skip_next = False
    for _idx, _flag in enumerate(_raw_args):
        if _skip_next:  # the NAME of --track NAME
            _skip_next = False
            continue
        if _flag in ("-h", "--help"):
            print(_DISPATCH_USAGE, end="")
            raise SystemExit(0)
        if _flag == "--track":
            _skip_next = True
            continue
        if _flag.startswith("--track="):
            continue
        if _flag not in _KNOWN_FLAGS:
            print(f"reflect-dispatch: unknown flag: {_flag!r}", file=sys.stderr)
            print(_DISPATCH_USAGE, end="", file=sys.stderr)
            raise SystemExit(1)

    _only_track = _parse_track_arg(_raw_args)
    if _only_track is not None:
        # A kick can name a track by the name it had before a rename.
        from agent.lib.track_alias import canonical  # noqa: PLC0415
        _only_track = canonical(_only_track, TRACKS_DIR)
    if _only_track is not None and os.environ.get("REFLECT_TRACK"):
        # authority.md G4: a wake does not start another track's wake.
        # reflect-kicker runs this with REFLECT_TRACK removed; a process
        # with it set is a track's wake calling the kick path itself.
        print(
            "reflect-dispatch: --track is refused inside a wake "
            "(authority.md G4: a wake does not start another track's wake)",
            file=sys.stderr,
        )
        raise SystemExit(4)

    # Singleton lock: a second reflect-dispatch exits immediately while one is
    # already running.  Uses a non-blocking flock on /tmp/reflect-dispatch.lock
    # so the lock is OS-released the moment this process exits (even on crash).
    # Without this, every minute a new dispatcher piled up behind long-running
    # wakes (2026-12-13 incident: 44 dispatcher processes, oldest 7h14m).
    # Dry-run skips the lock — it only reads state and completes in <1 s.
    #
    # Stale-holder takeover + run deadline (2026-12-17 incident: one run
    # hung 58 min in the planning pass holding this lock, so every tick
    # skipped). The lock file records "pid start_epoch"; a holder older
    # than the deadline plus a margin is killed and the lock taken over.
    # The run itself exits at the deadline, logging the phase it was in.
    # See code.dispatch-watchdog~eb56f098.
    from agent.runtime.lib import dispatch_watchdog as _wd  # noqa: PLC0415
    _dispatch_lock_fd = None
    if _only_track is not None and "--dry-run" not in _raw_args:
        # A kick for one track: no singleton lock (it must not wait out
        # a tick, and a tick must not wait out a kick).  The planning
        # lock of each holder keeps a kick and a tick from planning the
        # same mail twice.  The run deadline still applies.
        _wd.arm_deadline(_wd.deadline_seconds())
    elif "--dry-run" not in _raw_args:
        _deadline_s = _wd.deadline_seconds()
        try:
            _dispatch_lock_fd = _wd.acquire_lock(
                _DISPATCH_LOCK_PATH,
                stale_after_s=_deadline_s + _wd.TAKEOVER_MARGIN_S,
            )
            if _dispatch_lock_fd is None:
                ts_now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                print(
                    f"{ts_now} dispatch-tick-skip: another reflect-dispatch is running "
                    f"(lock held at {_DISPATCH_LOCK_PATH})",
                    flush=True,
                )
                return
        except Exception as _lock_err:
            # Lock acquisition failed for unexpected reason — proceed anyway
            # (fail-open: a broken lock must never prevent dispatch).
            ts_now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            print(
                f"{ts_now} dispatch-lock-warn: {_lock_err} (continuing without lock)",
                file=sys.stderr,
                flush=True,
            )
            _dispatch_lock_fd = None
        _wd.arm_deadline(_deadline_s)

    # Phase timings: every tick ends with one dispatch-tick-phases line,
    # and a tick that passes its deadline prints the timings so far.
    # The run's start, for the cap on the tick wait (_tick_wait_deadline);
    # the same moment the dispatch-tick-phases total= is counted from.
    _run_started_at = time.monotonic()
    global _tick_timer
    from agent.runtime.lib.tick_phases import PhaseTimer  # noqa: PLC0415
    _tick_timer = PhaseTimer()
    _tick_timer.enter("startup")
    if "--dry-run" not in _raw_args:
        _wd.set_deadline_note(_tick_timer.line)

    # Heartbeat: always write a timestamped line so /tmp/reflect-dispatch.log
    # mtime advances on every cron tick, even when no track fires and stdout
    # would otherwise be empty.  Without this, the `dispatch-log-fresh` check
    # in `reflect doctor` reports a false-negative on quiet nodes.
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if _only_track is not None:
        print(f"{ts} dispatch-kick track={_only_track}", flush=True)
        # The tick processes inherit this; fire-if-signal logs it
        # beside the mail it fired for (the kicker's miss rate).
        os.environ["REFLECT_WAKE_TRIGGER"] = "kick"
    else:
        print(f"{ts} dispatch-tick", flush=True)

    # Telemetry: show disclosure if TTY (manual runs), record per-tick.
    try:
        from agent.lib.telemetry import (
            show_notice_if_needed,
            record_command,
            flush_pending_if_due,
        )
        show_notice_if_needed()
        record_command("reflect-dispatch")
        flush_pending_if_due()
    except Exception:  # noqa: BLE001
        pass

    # Kill-switch precheck (spec.emergency-kill-switch~2c92b50f FR2).
    # MUST happen before any per-track work, including the scry-corrupt
    # emit and the scheduler. Halt is a freeze — it never fires wakes,
    # never honors backlog override, never fans out broadcasts.
    _halt_state_path = PROJECT_ROOT / "agent" / "runtime" / "locks" / LAST_TICK_MODE_NAME
    _prev_mode = None
    try:
        if _halt_state_path.is_file():
            _prev_mode = _halt_state_path.read_text(encoding="utf-8").strip() or None
    except OSError:
        pass

    _mode = check_halt(PROJECT_ROOT)
    if _only_track is not None and _mode is not HaltMode.NORMAL:
        # A kick under a halt or a panic starts nothing and leaves the
        # state file to the cron tick, which owns the panic edge.
        print(f"{ts} dispatch.halted mode={_mode.value} (kick skipped)",
              flush=True)
        return
    if _only_track is None and "--dry-run" not in _raw_args:
        _load_pause_tick()

    if _mode is HaltMode.PANIC:
        # FR2.1 — panic skip-all. One event per 60s (rate-limited).
        print(f"{ts} dispatch.halted mode=panic", flush=True)
        try:
            _halt_state_path.parent.mkdir(parents=True, exist_ok=True)
            _halt_state_path.write_text("panic", encoding="utf-8")
        except OSError:
            pass
        if _only_track is None:
            _watch_step(_raw_args)
        return
    if _mode is HaltMode.GRACEFUL:
        # FR2.2 — graceful skip-new. In-flight wakes drain naturally
        # (no SIGKILL); this dispatcher tick simply does not start any
        # new wakes.
        print(f"{ts} dispatch.halted mode=graceful", flush=True)
        try:
            _halt_state_path.parent.mkdir(parents=True, exist_ok=True)
            _halt_state_path.write_text("graceful", encoding="utf-8")
        except OSError:
            pass
        if _only_track is None:
            _watch_step(_raw_args)
        return

    # A copy of the instance on a machine that has not claimed it starts
    # nothing (code.install-hold~e4b08f89).  After the halt checks, so a
    # halt or a panic still says what it says.
    if _install_hold_step(_raw_args):
        print(f"{ts} dispatch.halted mode=install-hold", flush=True)
        if _only_track is None:
            _watch_step(_raw_args)
        return

    # FR2.5 — post-panic state-summary edge trigger.
    # If the previous tick was panic and now it isn't, emit summary
    # once before resuming normal work.
    if _prev_mode == "panic" and _only_track is None:
        try:
            emit_post_panic_summary(PROJECT_ROOT)
        except Exception as e:
            # Never let the summary block normal resumption.
            print(f"{ts} dispatch.post-panic-summary-error: {e}", flush=True)
    if _only_track is None:
        try:
            _halt_state_path.parent.mkdir(parents=True, exist_ok=True)
            _halt_state_path.write_text("normal", encoding="utf-8")
        except OSError:
            pass

    # Monitor-only: emit scry-corruption rotation rate (architect stopgap
    # directive 2026-05-21T23-04-11Z; companion CR to scry-spec covers the
    # structural fix). Greppable slug: `_scry-corrupt-rate`.
    if _only_track is None:
        _emit_scry_corrupt_rate(time.time())

    _phase("reconcile", "reconciling stale running states")
    # Reconcile stale running states: runs every tick over ALL tracks and
    # ALL instances (including paused ones) so the dashboard never shows a
    # wake as running when no process is alive. Errors are swallowed inside
    # the function; a failed reconcile must never stall dispatch.
    try:
        from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
            each_linked_project_root,
        )
        _reconcile_count = 0
        for _proj_root in (
            [] if _only_track is not None
            else each_linked_project_root(PROJECT_ROOT)
        ):
            _proj_tracks = _proj_root / "agent" / "runtime" / "tracks"
            _reconcile_count += _reconcile_stale_running_wakes(_proj_tracks)
        if _reconcile_count:
            print(
                f"{ts} dispatch.reconcile: cleared {_reconcile_count} "
                "stale running state(s)",
                flush=True,
            )
    except Exception as _rc_exc:
        print(
            f"{ts} dispatch.reconcile.error: {_rc_exc}",
            file=sys.stderr,
            flush=True,
        )

    # Ensure PATH includes common local bin dirs (mirrors bash script)
    home = os.environ.get("HOME", "")
    existing_path = os.environ.get("PATH", "")
    local_bins = f"{home}/.local/bin:/usr/local/bin"
    if local_bins not in existing_path:
        os.environ["PATH"] = f"{local_bins}:{existing_path}"

    # Change into project root so relative paths work
    os.chdir(PROJECT_ROOT)

    args = _raw_args
    dry_run = "--dry-run" in args

    # DR21: double-dispatch fail-fast (always, even in dry-run)
    _phase("config-check", "double-dispatch check")
    if _only_track is None:
        _check_double_dispatch()

    if dry_run:
        _dry_run()
        return

    # Disk message (unit WT4): one message to the originator when a
    # filesystem passes 85% used, and one when it passes 95%.  Before
    # the preflight, which can end the tick.
    _phase("disk-check", "reading free space")
    if _only_track is None:
        _disk_alert_step(_raw_args)

    # Schedule message (design DR12.1): the track that holds a schedule
    # file the scheduler will not fire gets one message, before the
    # tracks are fired so it can start a wake on this tick.
    _phase("schedule-check", "checking schedule files")
    if _only_track is None:
        _schedule_alert_step(_raw_args)

    _phase("preflight", "proxy preflight")
    # Proxy preflight: when the credential scheme is proxy (default), verify
    # the proxy accepts a TCP connection before starting any wakes. A dead
    # proxy causes each wake to burn ~3 min on 10 API retries before failing;
    # skip the entire dispatch tick instead (OOM hardening 2026-12-07 item 1).
    if _proxy_preflight_check():
        print(
            f"{ts} dispatch.preflight.proxy-unavailable — skipping wakes this tick",
            flush=True,
        )
        return

    _phase("helpers", "starting notifier, summarizer and record commit")
    # A kick (--track) runs none of these: they are all-track work and
    # belong to the cron tick.
    _notify_thread = None
    _push_scan = None
    if _only_track is None:
        # Inbox email notification: scan originator inbox for new messages and
        # send email notifications to inbox_emails() recipients. Runs before
        # tracks fire so the notification fires even when no track wakes.
        # Runs in a background thread (non-blocking); logged on exception;
        # joined with a 30s timeout before dispatch exits.
        def _run_notify_new() -> None:
            try:
                from agent.lib.inbox_notifier import notify_new  # noqa: PLC0415
                notify_new()
            except Exception as _exc:
                import traceback  # noqa: PLC0415
                print(f"[dispatch] notify_new error: {_exc}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)

        _notify_thread = threading.Thread(
            target=_run_notify_new, daemon=True, name="inbox-notifier"
        )
        _notify_thread.start()

        # iPhone push: the same scan for the push events (a track waiting on
        # the originator, a report back). Own record and own switch, so it is
        # independent of the email notifier above. Joined with a 30s timeout
        # after the wakes are started; it writes the dispatch.push-scan line.
        from agent.runtime.lib.push_scan import PushScan  # noqa: PLC0415
        _push_scan = PushScan(PROJECT_ROOT)
        _push_scan.start()

        # Wake progress summarizer: launch as a detached subprocess so it
        # runs outside the dispatcher's critical path.  The summarizer uses
        # its own lock file to prevent stacking; if the previous pass is still
        # running, the new invocation exits immediately.  Skipped in dry-run.
        # Stdout+stderr appended to /tmp/reflect-progress-summarizer.log so
        # failures are diagnosable (previously both went to /dev/null).
        _PS_LOG = "/tmp/reflect-progress-summarizer.log"
        if "--dry-run" not in _raw_args:
            try:
                _ps_log_fd = open(_PS_LOG, "a")
                subprocess.Popen(
                    [sys.executable, "-m", "agent.runtime.progress_summarizer"],
                    cwd=str(PROJECT_ROOT),
                    start_new_session=True,
                    stdout=_ps_log_fd,
                    stderr=_ps_log_fd,
                )
                # Popen inherits the fd; close our copy so it doesn't leak
                # across future Popen calls in this dispatcher tick.
                _ps_log_fd.close()
            except Exception as _ps_exc:
                print(
                    f"[dispatch] progress-summarizer launch error: {_ps_exc}",
                    file=sys.stderr,
                )

        # Tour mode's air feed (design.tour-mode-stream~125687f0): one
        # detached pass a tick, only when agent/runtime/tour.yaml turns it
        # on.  A failure here does not stop the tick.  Skipped in dry-run.
        if "--dry-run" not in _raw_args:
            try:
                from agent.runtime.tour_exporter import launch  # noqa: PLC0415
                launch(PROJECT_ROOT)
            except Exception as _tour_exc:
                print(f"[dispatch] tour-exporter launch error: {_tour_exc}",
                      file=sys.stderr)
            # The feed to the Twitch render server, only after
            # `reflect tour on` (agent/lib/tour_render/push.py).
            try:
                from agent.lib.tour_render.push import launch as _push  # noqa: PLC0415
                _push(PROJECT_ROOT)
            except Exception as _push_exc:
                print(f"[dispatch] tour-push launch error: {_push_exc}",
                      file=sys.stderr)

        # Record commit step (design.record-commit~c3d6a066): start one
        # round as a detached process when one is due, which is 60 minutes
        # after the start of the last round that committed or found nothing
        # to commit, and 10 minutes after a round that failed.  No round is
        # started until the step's log holds one round that committed (the
        # first round is run by hand).  The dispatcher does not wait for the
        # round, and a failure here does not stop the tick.  Skipped in
        # dry-run.  The round's output goes to /tmp/reflect-record-commit.log.
        if "--dry-run" not in _raw_args:
            _start_record_commit(PROJECT_ROOT)

        # Records render (design.event-log-in-scry~171ba0ab): one file per
        # deliverable under agent/records, from the benchmark ledgers.  Does
        # nothing while REFLECT_RECORDS_RENDER is off.  Skipped in dry-run;
        # output goes to /tmp/reflect-records-render.log.
        if "--dry-run" not in _raw_args:
            _start_records_render(PROJECT_ROOT)

        # Worktree step (unit WT2): once an hour, a detached round removes
        # every worktree that is landed, clean and not in use, keeping the
        # slugs with a land queued or running.  No round starts until the
        # log holds one round run by hand.  Skipped in dry-run; output goes
        # to /tmp/reflect-worktree-sweep.log.
        if "--dry-run" not in _raw_args:
            _start_worktree_sweep(PROJECT_ROOT)

        # Git housekeeping: once an hour, a detached `git gc` when loose
        # objects pile up, so auto gc does not stop on a gc.log.  Skipped
        # in dry-run; output goes to /tmp/reflect-git-gc.log.
        if "--dry-run" not in _raw_args:
            _start_git_gc(PROJECT_ROOT)

        # Inbox reply pass (design.inbox-reply-answers~8d930f4b): a detached
        # sweep of typed replies with no final ledger row.  Skipped in
        # dry-run; output goes to /tmp/reflect-inbox-answers.log.
        if "--dry-run" not in _raw_args:
            _start_inbox_answers(PROJECT_ROOT)

        # Plan sweep (design.plan-format-and-dispatch~ca6b5fd3, P4): retry
        # an accepted plan that has unsent units and raise the 15-minute
        # alarm. It reads a few small ledgers and never raises.
        if "--dry-run" not in _raw_args:
            _run_plan_sweep(PROJECT_ROOT)

        # Folder zips are deleted 24 hours after they were built
        # (design.folder-zip-download~958d20c9 section 3).
        if "--dry-run" not in _raw_args:
            from agent.dashboard.core import folder_zip_jobs  # noqa: PLC0415
            folder_zip_jobs.sweep_if_any(PROJECT_ROOT)

        # Answer delivery sweep (question 848): repeat failed delivery
        # steps and tell the originator about answers that reached no
        # track. It reads the question index and never raises.
        if "--dry-run" not in _raw_args:
            try:
                from agent.lib import question_delivery_sweep as _qd_sweep  # noqa: PLC0415
                _qd = _qd_sweep.sweep(root=PROJECT_ROOT)
                if _qd["retried"] or _qd["noticed"] or _qd["errors"]:
                    print(f"[dispatch] answer delivery: retried={_qd['retried']} "
                          f"noticed={_qd['noticed']} undelivered={_qd['undelivered']} "
                          f"errors={_qd['errors']}", flush=True)
            except Exception as _qd_exc:  # noqa: BLE001
                print(f"[dispatch] answer delivery sweep error: {_qd_exc}",
                      file=sys.stderr)

        # Scry-vec step: every 10 minutes after the first build, a detached
        # sync keeps the vector index of scry marker text current.  Skipped in
        # dry-run; output goes to /tmp/reflect-scry-vec-sync.log.
        if "--dry-run" not in _raw_args:
            _start_scry_vec_sync(PROJECT_ROOT)

        # Question lint step (B7): once a UTC day, a detached run logs the
        # share of originator messages with an unregistered question block
        # to agent/runtime/state/question-lint-weekly.jsonl.
        if "--dry-run" not in _raw_args:
            _start_question_lint_daily(PROJECT_ROOT)

    # Load gate (code.dispatch-load-gate~3c93af1a): read the 1-minute
    # load once.  Above the threshold the start checks started below
    # start no new wake (they read REFLECT_DISPATCH_LOAD_HOLD,
    # which _fire_tracks sets in their environment); routing,
    # planning and every running wake carry on.  The cron tick records
    # the state for the dashboard and one heartbeat.log line; a kick
    # (--track) is held too but records nothing.
    _load_reading = None
    try:
        from agent.runtime.lib import load_gate as _load_gate  # noqa: PLC0415
        _load_reading = _load_gate.evaluate(root=PROJECT_ROOT)
        if _only_track is None:
            _load_gate.record(
                PROJECT_ROOT, _load_reading, resolve_heartbeat_log(PROJECT_ROOT)
            )
        if _load_reading is not None and _load_reading.held:
            print(
                f"{ts} dispatch.load-hold: load {_load_reading.load:.2f} over "
                f"{_load_reading.threshold:.2f} — no new wakes this tick",
                flush=True,
            )
    except Exception as _lg_err:  # noqa: BLE001
        print(f"{ts} dispatch.load-gate.error: {_lg_err}", file=sys.stderr, flush=True)

    # Wake cap (code.dispatch-wake-cap~b12652c1): no new wake while the
    # box already runs that many.
    _cap_round = None
    try:
        from agent.runtime.lib import wake_cap as _wake_cap  # noqa: PLC0415
        _cap_round = _wake_cap.round_for_run(
            PROJECT_ROOT, kick=_only_track is not None)
    except Exception as _wc_err:  # noqa: BLE001
        print(f"{ts} dispatch.wake-cap.error: {_wc_err}", file=sys.stderr, flush=True)

    _phase("routing", "firing tracks")
    # Live mode: fire background processes for all tracks with signal,
    # then wait for them all to complete.  Planning runs beside the
    # starts (one round for the whole tick, see _PlanningRound): only a
    # holder whose own mail is being planned waits for it.
    procs: list[subprocess.Popen] = []
    _planning_round = _PlanningRound()

    # Tracks across every linked project (orchestrator-owned first;
    # then each linked project, DR7). Composes from the cross-project
    # aggregation helper per design.per-project-agent-ownership~e130546a §4.3.
    from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
        each_linked_project_root,
    )
    for proj_root in each_linked_project_root(PROJECT_ROOT):
        proj_tracks = proj_root / "agent" / "runtime" / "tracks"
        if not proj_tracks.is_dir():
            continue
        procs.extend(
            _fire_tracks(proj_tracks, _planning_round, only=_only_track,
                         load_reading=_load_reading, cap_round=_cap_round)
        )
    # Holders with waiting work, across every project: answers first, then
    # oldest mail.
    if _cap_round is not None:
        _phase("starts", "starting waiting holders, answers then oldest mail")
        procs.extend(_cap_round.start_waiting(
            ordered=not (_load_reading is not None and _load_reading.held)))

    # The tick wait is counted from here, so time spent waiting on
    # planning comes out of the wait instead of adding to the tick.
    _starts_done_at = time.monotonic()
    _held = len(_planning_round.jobs)
    _phase("planning-wait", f"waiting on planning for {_held} holder(s)")
    procs.extend(_planning_round.finish())

    # Wait for tick processes with a timeout. Tick processes that don't fire
    # exit in <1 s. Those that DO fire exec into reflect-wake — their PID
    # becomes a long-running agent we do NOT want to block on. After
    # _TICK_WAIT_TIMEOUT_SECS they are running as wakes and we move on.
    # (2026-12-13 incident: unlimited proc.wait() caused 44 dispatcher
    # processes to pile up, each holding open for 7+ hours.)
    # The budget is shared across all procs, not per proc: waiting 50 s on
    # each wake in turn made busy runs last minutes (2026-12-14..17 log:
    # ~360 runs overran into the next tick).
    _phase("tick-wait", f"waiting on {len(procs)} tick process(es)")
    _wait_until = _tick_wait_deadline(_run_started_at, _starts_done_at)
    if _only_track is not None:
        # A kick: tick processes that do not fire exit in under a
        # second and the ones that fire became wakes; waiting longer
        # only keeps the kicker from kicking this track again.
        _wait_until = min(_wait_until, time.monotonic() + _KICK_TICK_WAIT_S)
    for proc in procs:
        try:
            proc.wait(timeout=max(0.0, _wait_until - time.monotonic()))
        except subprocess.TimeoutExpired:
            # Process exec'd into a reflect-wake and is running normally.
            # Detach: the wake manages its own lifecycle via wake.lock.
            pass
        except Exception:
            pass

    # Recorded after the tick wait, when every check has had time to take
    # its wake lock or give up.  A kick records nothing.
    if _cap_round is not None and _only_track is None:
        _cap = _cap_round.record(resolve_heartbeat_log(PROJECT_ROOT))
        if _cap.get("held"):
            print(
                f"{ts} dispatch.wake-cap-hold: {_cap['running']} of "
                f"{_cap['cap']} running, {_cap['waiting']} waiting",
                flush=True,
            )

    # Join the notifier thread last (up to 30s; daemon so it won't hang exit)
    _phase("notify-join", "joining inbox-notifier thread")
    try:
        if _notify_thread is not None:
            _notify_thread.join(timeout=30)
    except Exception:
        pass

    # A tick that ends before the push scan does would send nothing, or end
    # between a push and the line that records it.
    _phase("push-join", "joining push-notifier thread")
    if _push_scan is not None:
        _push_scan.join(timeout=30)

    _phase("channels", "channel auto-close")
    # Channel auto-close (C2 — design.track-channels-v2~a528b513):
    # Runs after wakes so that freshly updated last-wake.timestamp values
    # are visible.  Non-blocking; errors are swallowed and logged.
    try:
        from agent.lib.channels import auto_close_idle_channels  # noqa: PLC0415
        closed = auto_close_idle_channels() if _only_track is None else []
        if closed:
            print(
                f"{ts} dispatch.channels.auto-closed: {', '.join(closed)}",
                flush=True,
            )
    except Exception as _ch_exc:
        print(
            f"{ts} dispatch.channels.auto-close-error: {_ch_exc}",
            file=sys.stderr,
            flush=True,
        )

    # Where the tick's time went, one line per tick.
    try:
        _tick_timer.stop()
        _tick_timer.count("procs", len(procs))
        _tick_timer.count("planning_jobs", _held)
        if _held:
            _tick_timer.count(
                "planning_slowest",
                f"{max(j.seconds for j in _planning_round.jobs):.1f}s",
            )
        _ts_end = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        print(f"{_ts_end} dispatch-tick-phases {_tick_timer.line()}", flush=True)
    except Exception as _pt_exc:  # noqa: BLE001
        print(f"[dispatch] phase timing error: {_pt_exc}", file=sys.stderr)

    if _only_track is None:
        _phase("watchdog", "probing the dashboard")
        _watch_step(_raw_args)

    # Release the singleton dispatch lock (OS-released on process exit too,
    # but explicit release here makes the lifecycle visible and testable).
    _wd.set_deadline_note(None)
    _wd.disarm_deadline()
    if _dispatch_lock_fd is not None:
        try:
            fcntl.flock(_dispatch_lock_fd.fileno(), fcntl.LOCK_UN)
            _dispatch_lock_fd.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
