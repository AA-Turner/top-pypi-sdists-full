"""Orphans: capture windows whose job and log helper both died (one SIGKILL of the whole group, or the machine out of
memory). Nobody listed the job's files, so the box watcher, which sees the death, says so on the run and starts the
recovery, or `probe outbox drain` does, which waits for it (DESIGN.md, "Job and helper killed together")."""

from __future__ import annotations

import errno
import os
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from ....foundation.durable.run_lock import is_run_held
from ....foundation.os_backend.os_backend import DETACHED
from ...held_files import mask_path
from .host_registry import (
    _entries, _has_files_here, _has_pids_elsewhere, _has_pids_here, _is_from_another_host, _is_helper_at_work, _is_log_unseen,
    _record_alive, is_outbox_elsewhere,
)
from .liveness.claims import _claim_fresh
from .liveness.left_windows import is_left_to_outbox
from .liveness.other_hosts import OtherHosts
from .log import state_dir
from .recovery import (
    RECOVER, RECOVER_UNSAID, SweepPlan, _forked_writer_alive, _load_plan, _can_have_helper,
)
from .unfinished import PENDING_SAID_KEY, _say_outputs_pending

#: How soon a waiting command starts a recovery again that ended with files left.
_START_AGAIN_SECONDS = 5.0
#: How many recoveries in a row may get no file further before it stops starting them.
MAX_FRUITLESS_RECOVERIES = 3
#: The most recoveries one command runs at once: a shared home may have the windows of a whole cluster.
_RECOVERIES_AT_ONCE = 8
#: The most runs one line names.
_NAMED_RUNS = 5


class Obstacle(str, Enum):
    """Why a recovery started here could not send a window's files, each with what to tell the person."""

    HELPER = "may still be with Probe's log helper, which this container cannot see"
    UNLISTED = "are not listed yet, and only the container of their job can tell more"
    UNSEEN = "are in a folder this container cannot see"
    LOG_UNSEEN = "are sent, but its console log is in a folder this container cannot see"
    OUTBOX = "may be in an outbox this machine cannot see"
    STUCK = f"could not be picked up: the last {MAX_FRUITLESS_RECOVERIES} tries got no file further"


@dataclass(frozen=True)
class Orphan:
    path: Path
    record: dict[str, Any]

    def say_pending(self, client: Any, key: dict[str, str] | None = None) -> None:
        """No ``client``: through the run's outbox, with ``key``."""
        if self.record.get("sweeps") and not self.record.get("is_close_over"):
            _say_outputs_pending(client, self.path, self.record, key=key)

    @property
    def is_from_another_host(self) -> bool:
        return _is_from_another_host(self.record)

    @property
    def is_taken(self) -> bool:
        """Its helper lives and does all this itself, or a recovery has claimed it."""
        return bool(_is_helper_at_work(self.record)) or _claim_fresh(self.path)

    @property
    def is_listed(self) -> bool:
        """Whether the job's files are known, or were not to be captured. Its helper may still list them. Asked while the
        window is here: a recovery that ends drops the record first, then the plan."""
        return (not self._needs_files or bool(_is_helper_at_work(self.record)) or _load_plan(self.record) is not None
                or not self.path.exists())

    @property
    def _needs_files(self) -> bool:
        if not self.record.get("sweeps"):
            return False
        return not self.record.get("is_swept") or (is_outbox_elsewhere(self.record) and _load_plan(self.record) is not None)

    def count_files_left(self) -> int | None:
        """The files of its plan that nobody has queued yet, and all of them while that may be another machine's outbox;
        None when nobody listed them."""
        plan = _load_plan(self.record)
        return len(self._list_unsent(plan)) if plan is not None else None

    def _list_unsent(self, plan: SweepPlan) -> list[str]:
        return list(plan.files) if is_outbox_elsewhere(self.record) else plan.list_unsent(str(self.record["run_id"]))

    def find_obstacle(self, *, has_tried: bool = False) -> Obstacle | None:
        """What keeps a recovery started here from the window's files. Only for one that may be another container's: what
        is not here is gone from the job's own. ``has_tried``: one has looked, and left the window."""
        is_folder_here = _has_files_here(self.record)
        if is_folder_here and _has_pids_here(self.record):
            return None
        plan = _load_plan(self.record)
        if plan is None and self._needs_files:
            # With its pids here, its helper is known to be gone: nobody lists them any more, and the log can go.
            return Obstacle.UNLISTED if not _has_pids_here(self.record) or _is_log_unseen(self.record) else None
        if _can_have_helper(self.record, should_trust_pid=False):
            return Obstacle.HELPER
        if is_outbox_elsewhere(self.record):  # a recovery asks what Probe's server has of it, and sends what is here
            return Obstacle.OUTBOX if has_tried else None
        if is_folder_here:
            return None
        unsent = self._list_unsent(plan) if self._needs_files else []
        if not unsent:
            return Obstacle.LOG_UNSEEN if _is_log_unseen(self.record) else None
        return Obstacle.UNSEEN if len(plan.list_unseen(str(self.record.get("root")), unsent)) == len(unsent) else None

    def start_recovery(self, key: dict[str, str] | None, *, action: str = RECOVER) -> subprocess.Popen | None:
        """A process of its own, with the run's own ``key`` in its environment, as the log helper's has it. It sends what
        a plan names, never a file that could be another job's; without a plan the log alone, and the run says so."""
        from ....foundation.service_api.start import build_module_argv, get_package_dir
        from ...delivery.outbox.kept_key import KEY_VARIABLES

        env = {name: value for name, value in os.environ.items() if key is None or name not in KEY_VARIABLES}
        try:
            return subprocess.Popen(
                build_module_argv(sys.executable, "probe.sdk.outputs", [action, str(self.path)], get_package_dir()),
                env={**env, **(key or {})}, cwd=self.path.parent,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **DETACHED,
            )  # fmt: skip
        except OSError:
            return None  # the machine's next run starts it (`_recover_stale_logs`)


def list_unfinished(run_id: str | None = None, *, unreadable: list[str] | None = None) -> list[Orphan]:
    """The windows on this machine, or of one run, whose job is dead and whose files are not all queued, whoever sees to
    it. Not one a process forked from the job goes on with. ``unreadable`` gets what may hide one."""
    return _list_windows(run_id, _has_pids_here, unreadable)


def list_orphans(run_id: str) -> list[Orphan]:
    """Not a window whose helper lives (it does all this itself), nor one a process forked from the job goes on with."""
    windows = _list_windows(run_id, lambda record: not _has_pids_elsewhere(record), None)
    return [orphan for orphan in windows if not orphan.is_taken]


def _list_windows(run_id: str | None, has_pids_here: Callable[[dict], bool], unreadable: list[str] | None) -> list[Orphan]:
    """Whether the job of a window goes on, its pids say where ``has_pids_here``. In another container of the pod they mean
    nothing, and a forked writer's marker looks dead: the run's lock, which any process of it holds, says it."""

    def is_going(path: Path, record: dict) -> bool:
        if has_pids_here(record):
            return _record_alive(record) or _forked_writer_alive(path) is not None
        return is_run_held(str(record["run_id"]))

    try:
        entries = _entries(unreadable)
    except OSError as exc:  # its folder cannot be made: where there is none, nothing was captured
        if unreadable is not None and exc.errno not in (errno.ENOENT, errno.EROFS):
            unreadable.append(str(state_dir()))
        return []
    return [
        Orphan(path, record) for path, record in entries
        if record.get("run_id") and run_id in (None, record["run_id"]) and not is_left_to_outbox(record) and not is_going(path, record)
    ]  # fmt: skip


@dataclass(frozen=True)
class _Try:
    """One recovery that a waiting command started."""

    process: subprocess.Popen | None
    started_at: float
    files_left: int | None
    #: How many before it, in a row, got no file further.
    fruitless_count: int = 0

    @property
    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def count_fruitless(self, files_left: int | None) -> int:
        return 0 if _is_further(self.files_left, files_left) else self.fruitless_count + 1


class CaptureWait:
    """The unfinished windows a command waits for, from look to look: it starts each recovery that nobody has, but for
    those that could send nothing."""

    def __init__(self, run_id: str | None, is_ours: Callable[[Orphan], bool], *, should_say_unreadable: bool = True) -> None:
        self.run_id, self._is_ours, self._should_say_unreadable = run_id, is_ours, should_say_unreadable
        self.unfinished: list[Orphan] = []
        #: What keeps some of them where they are, however long the command waits.
        self.obstacles: dict[Path, Obstacle] = {}
        #: The runs of all windows seen so far: what their recoveries queued is in the outbox by now, or was refused.
        self.run_ids: set[str] = set()
        #: Over, with nobody left who can say which files were the job's.
        self.unlisted: list[Orphan] = []
        #: Records, or their folder, that cannot be read: each may be a window.
        self.unreadable: list[str] = []
        self._unlisted_paths: set[Path] = set()
        self._tries: dict[Path, _Try] = {}
        self._seen_at: dict[Path, float] = {}
        self._files_left: dict[Path, int | None] = {}
        #: Outbox -> the key it kept at the first look: a pass that empties it drops the key.
        self._keys: dict[str, dict[str, str] | None] = {}
        self._others = OtherHosts(
            run_id, lambda window: not is_left_to_outbox(window.record) and is_ours(Orphan(window.path, window.record)), self._load_key
        )

    def look(self, now: float, *, should_start: bool = True) -> bool:
        """Whether a recovery moved since the last look: it queued a file, or is over. A row about the run is no file.
        Read before the outbox is, or what one queued last would be missed."""
        before, unreadable = {orphan.path: orphan for orphan in self.unfinished}, []
        self.unfinished = [orphan for orphan in list_unfinished(self.run_id, unreadable=unreadable) if self._is_ours(orphan)]
        self._keys = {folder: key for folder, key in self._keys.items() if key is not None}  # one may be there by now
        has_moved = self._others.look(now)
        self.unfinished += [Orphan(window.path, window.record) for window in self._others.over]
        unreadable += self._others.unreadable
        self.unreadable = [mask_path(path) for path in unreadable if self._should_say_unreadable and self._can_hide_ours(path)]
        files_left = {orphan.path: orphan.count_files_left() for orphan in self.unfinished}
        over = [orphan for path, orphan in before.items() if path not in files_left]
        self.unlisted += [orphan for orphan in over if orphan.path in self._unlisted_paths]
        self._unlisted_paths = {orphan.path for orphan in self.unfinished if not orphan.is_listed}
        has_moved = has_moved or bool(over) or any(_is_further(self._files_left.get(path), left) for path, left in files_left.items())
        self._files_left = files_left
        self.run_ids |= {str(orphan.record["run_id"]) for orphan in self.unfinished}
        self.obstacles = {orphan.path: why for orphan in self.unfinished if (why := self._find_obstacle(orphan)) is not None}
        for orphan in self.unfinished if should_start else ():
            key = self._load_key(orphan.record)  # now: the pass to come may drop it
            if orphan.path not in self.obstacles:
                self._start_if_nobody_has(orphan, now, key)
            # Who has it says it itself, but may have died before that, or had no network.
            is_left = orphan.path in self.obstacles or now - self._seen_at.setdefault(orphan.path, now) >= _START_AGAIN_SECONDS
            if is_left and orphan.path not in self._tries and not orphan.record.get(PENDING_SAID_KEY):
                orphan.say_pending(None, key)
        return has_moved

    def list_movable(self) -> list[Orphan]:
        return [orphan for orphan in self.unfinished if orphan.path not in self.obstacles]

    @property
    def is_waiting(self) -> bool:
        """Whether a later look may find more done."""
        return bool(self.list_movable()) or any(verdict.can_change for _window, verdict in self._others.unknown.values())

    @property
    def is_server_missed(self) -> bool:
        """Whether Probe's server could not be asked about a job of another machine."""
        return any(verdict.is_unreachable for _window, verdict in self._others.unknown.values())

    def count_files(self) -> int:
        """The files of dead jobs that are not in the outbox yet, and at least one for each job that is not over, or may
        not be, and for each record that cannot be read."""
        known = sum(self._files_left.get(orphan.path) or 1 for orphan in self.unfinished)
        return known + len(self.unlisted) + len(self.unreadable) + len(self._others.unknown)

    def describe_movable(self) -> str | None:
        """What the command still waits for, in words."""
        counts = [self._files_left.get(orphan.path) for orphan in self.list_movable()]
        if not counts:
            return None
        known, unknown = sum(count or 0 for count in counts), counts.count(None)
        jobs = "the killed job" if self.run_id else f"{len(counts)} killed job(s)"
        if not known:  # 0 files: all are queued, and the recovery has not said so on the run yet
            return f"the output files of {jobs}" if unknown else f"the last of the output files of {jobs}"
        return f"{known} output file(s) of {jobs}" + (f" and those of {unknown} not counted yet" if unknown else "")

    def describe_unknown(self) -> str | None:
        """The jobs that may still be going on another machine, in words."""
        count = len(self._others.unknown)
        return f"{count} job(s) of other machines are over" if count else None

    def explain_stopped(self, again: str) -> list[str]:
        """Why files are left that no longer wait would bring, a line for each cause. ``again``: how to go on here."""
        lines = [f"{path} cannot be read: whether a killed job left output files there is not known" for path in self.unreadable]
        for obstacle in Obstacle:
            orphans = [orphan for orphan in self.unfinished if self.obstacles.get(orphan.path) is obstacle]
            if not orphans:
                continue
            counts = [self._files_left.get(orphan.path) for orphan in orphans]
            what = f"{sum(counts) or 'the last'} output file(s)" if None not in counts else "the output files"
            if obstacle is Obstacle.OUTBOX and not any(count != 0 for count in counts):
                what = "the console log"
            runs = _join_runs(orphan.record for orphan in orphans)
            hosts = _join_hosts(orphan.record for orphan in orphans)
            how = {
                Obstacle.STUCK: f"{again}, and copy them if it says this again",
                Obstacle.HELPER: f"run this command where the job ran{hosts}, or here again later",
            }.get(obstacle, f"run this command where the job ran{hosts}")
            lines.append(f"{what} of run {runs} in {_join_folders(orphans)} {obstacle.value}: {how}")
        lines += self._explain_unknown()
        if self.unlisted:  # said once: the recovery ended, and dropped all this machine knew of the job
            lines.append("killed before Probe listed its output files, so nobody can say which files in "
                         f"{_join_folders(self.unlisted)} are the job's, and none was sent: copy what you need before this "
                         "machine ends")
        return lines

    def _explain_unknown(self) -> list[str]:
        windows: dict[str, list[dict]] = {}
        for window, verdict in self._others.unknown.values():
            windows.setdefault(verdict.why, []).append(window.record)
        return [
            f"whether run {_join_runs(records)} still goes on another machine is not known ({why}), so its output files were "
            f"left alone: run this command where the job ran{_join_hosts(records)}, or here again later"
            for why, records in windows.items()
        ]

    def _load_key(self, record: dict) -> dict[str, str] | None:
        """The key the outbox of the window keeps, or kept."""
        from ...delivery.outbox.kept_key import KeptKey

        folder = str(record.get("journal_dir") or "")
        if folder not in self._keys:
            kept = KeptKey.find(folder) if folder else None
            self._keys[folder] = kept.load_usable() if kept is not None else None
        return self._keys[folder]

    def _can_hide_ours(self, path: str) -> bool:
        """A record's file is named after its run."""
        return self.run_id is None or not path.endswith(".json") or Path(path).name.startswith(f"{self.run_id}.")

    def _find_obstacle(self, orphan: Orphan) -> Obstacle | None:
        last = self._tries.get(orphan.path)
        if orphan.is_taken or (last is not None and last.is_running):
            return None
        obstacle = orphan.find_obstacle(has_tried=last is not None)
        if obstacle is None and last is not None:
            is_stuck = last.count_fruitless(self._files_left[orphan.path]) >= MAX_FRUITLESS_RECOVERIES
            obstacle = Obstacle.STUCK if is_stuck else None
        return obstacle

    def _start_if_nobody_has(self, orphan: Orphan, now: float, key: dict[str, str] | None) -> None:
        from ....foundation.service_api.env import CALLER_FENCED_ENV

        last = self._tries.get(orphan.path)
        if last is not None and (last.is_running or now - last.started_at < _START_AGAIN_SECONDS) or orphan.is_taken:
            return
        if os.environ.get(CALLER_FENCED_ENV) == "1":
            return  # it would read files outside the fence, as the watcher's would
        if sum(started.is_running for started in self._tries.values()) >= _RECOVERIES_AT_ONCE:
            return
        files_left = self._files_left[orphan.path]
        fruitless_count = last.count_fruitless(files_left) if last is not None else 0
        self._tries[orphan.path] = _Try(orphan.start_recovery(key, action=RECOVER_UNSAID), now, files_left, fruitless_count)


def _is_further(before: int | None, now: int | None) -> bool:
    return before is not None and now is not None and now < before


def _join_runs(records: Iterable[dict]) -> str:
    runs = sorted({str(record["run_id"]) for record in records})
    return ", ".join(runs[:_NAMED_RUNS]) + (f" and {len(runs) - _NAMED_RUNS} more" if len(runs) > _NAMED_RUNS else "")


def _join_hosts(records: Iterable[dict]) -> str:
    """Where that is, when it is not here."""
    hosts = sorted({str(record["host"]) for record in records if _is_from_another_host(record)})
    return f" ({', '.join(hosts[:_NAMED_RUNS])})" if hosts else ""


def _join_folders(orphans: list[Orphan]) -> str:
    return ", ".join(sorted({mask_path(str(orphan.record.get("root"))) for orphan in orphans}))
