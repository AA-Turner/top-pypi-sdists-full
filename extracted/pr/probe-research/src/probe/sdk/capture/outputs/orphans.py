"""Orphans: capture windows whose job and log helper both died (one SIGKILL of the whole group, or the machine out of
memory). Nobody listed the job's files, so the box watcher, which sees the death, says so on the run and starts the
recovery, or `probe outbox drain` does, which waits for it (DESIGN.md, "Job and helper killed together")."""

from __future__ import annotations

import errno
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from ....foundation.durable.run_lock import is_run_held
from ....foundation.os_backend.os_backend import DETACHED
from ...held_files import mask_path
from .host_registry import (
    _entries, _has_files_here, _has_pids_elsewhere, _has_pids_here, _is_helper_at_work, _is_log_unseen, _record_alive,
)
from .log import state_dir
from .recovery import (
    RECOVER, RECOVER_UNSAID, _claim_fresh, _forked_writer_alive, _load_plan, _can_have_helper, _say_outputs_pending,
)

#: How soon a waiting command starts a recovery again that ended with files left.
_START_AGAIN_SECONDS = 5.0
#: How many recoveries in a row may get no file further before it stops starting them.
MAX_FRUITLESS_RECOVERIES = 3


class Obstacle(str, Enum):
    """Why a recovery started here could not send a window's files, each with what to tell the person."""

    HELPER = "may still be with Probe's log helper, which this container cannot see"
    UNLISTED = "are not listed yet, and only the container of their job can tell more"
    UNSEEN = "are in a folder this container cannot see"
    LOG_UNSEEN = "are sent, but its console log is in a folder this container cannot see"
    STUCK = f"could not be picked up: the last {MAX_FRUITLESS_RECOVERIES} tries got no file further"


@dataclass(frozen=True)
class Orphan:
    path: Path
    record: dict[str, Any]

    def say_pending(self, client: Any) -> None:
        if self.record.get("sweeps") and not self.record.get("is_close_over"):
            _say_outputs_pending(client, str(self.record["run_id"]), self.path, self.record)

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
        return bool(self.record.get("sweeps")) and not self.record.get("is_swept")

    def count_files_left(self) -> int | None:
        """The files of its plan that nobody has queued yet; None when nobody listed them."""
        plan = _load_plan(self.record)
        return len(plan.list_unsent(str(self.record["run_id"]))) if plan is not None else None

    def find_obstacle(self) -> Obstacle | None:
        """What keeps a recovery started here from the window's files. Only for one that may be another container's: what
        is not here is gone from the job's own."""
        is_folder_here = _has_files_here(self.record)
        if is_folder_here and _has_pids_here(self.record):
            return None
        plan = _load_plan(self.record)
        if plan is None and self._needs_files:
            # With its pids here, its helper is known to be gone: nobody lists them any more, and the log can go.
            return Obstacle.UNLISTED if not _has_pids_here(self.record) or _is_log_unseen(self.record) else None
        if _can_have_helper(self.record, should_trust_pid=False):
            return Obstacle.HELPER
        if is_folder_here:
            return None
        unsent = plan.list_unsent(str(self.record["run_id"])) if self._needs_files else []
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
        if record.get("run_id") and run_id in (None, record["run_id"]) and not is_going(path, record)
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
        self._files_left: dict[Path, int | None] = {}

    def look(self, now: float, *, should_start: bool = True) -> bool:
        """Whether a recovery moved since the last look: it queued a file, or is over. A row about the run is no file.
        Read before the outbox is, or what one queued last would be missed."""
        before, unreadable = {orphan.path: orphan for orphan in self.unfinished}, []
        self.unfinished = [orphan for orphan in list_unfinished(self.run_id, unreadable=unreadable) if self._is_ours(orphan)]
        self.unreadable = [mask_path(path) for path in unreadable if self._should_say_unreadable and self._can_hide_ours(path)]
        files_left = {orphan.path: orphan.count_files_left() for orphan in self.unfinished}
        over = [orphan for path, orphan in before.items() if path not in files_left]
        self.unlisted += [orphan for orphan in over if orphan.path in self._unlisted_paths]
        self._unlisted_paths = {orphan.path for orphan in self.unfinished if not orphan.is_listed}
        has_moved = bool(over) or any(_is_further(self._files_left.get(path), left) for path, left in files_left.items())
        self._files_left = files_left
        self.run_ids |= {str(orphan.record["run_id"]) for orphan in self.unfinished}
        self.obstacles = {orphan.path: why for orphan in self.unfinished if (why := self._find_obstacle(orphan)) is not None}
        for orphan in self.list_movable() if should_start else ():
            self._start_if_nobody_has(orphan, now)
        return has_moved

    def list_movable(self) -> list[Orphan]:
        return [orphan for orphan in self.unfinished if orphan.path not in self.obstacles]

    def count_files(self) -> int:
        """The files of dead jobs that are not in the outbox yet, and at least one for each job that is not over, and for
        each record that cannot be read."""
        known = sum(self._files_left.get(orphan.path) or 1 for orphan in self.unfinished)
        return known + len(self.unlisted) + len(self.unreadable)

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

    def explain_stopped(self, again: str) -> list[str]:
        """Why files are left that no longer wait would bring, a line for each cause. ``again``: how to go on here."""
        lines = [f"{path} cannot be read: whether a killed job left output files there is not known" for path in self.unreadable]
        for obstacle in Obstacle:
            orphans = [orphan for orphan in self.unfinished if self.obstacles.get(orphan.path) is obstacle]
            if not orphans:
                continue
            counts = [self._files_left.get(orphan.path) for orphan in orphans]
            what = f"{sum(counts) or 'the last'} output file(s)" if None not in counts else "the output files"
            runs = ", ".join(sorted({str(orphan.record["run_id"]) for orphan in orphans}))
            how = {
                Obstacle.STUCK: f"{again}, and copy them if it says this again",
                Obstacle.HELPER: "run this command where the job ran, or here again later",
            }.get(obstacle, "run this command where the job ran")
            lines.append(f"{what} of run {runs} in {_join_folders(orphans)} {obstacle.value}: {how}")
        if self.unlisted:  # said once: the recovery ended, and dropped all this machine knew of the job
            lines.append("killed before Probe listed its output files, so nobody can say which files in "
                         f"{_join_folders(self.unlisted)} are the job's, and none was sent: copy what you need before this "
                         "machine ends")
        return lines

    def _can_hide_ours(self, path: str) -> bool:
        """A record's file is named after its run."""
        return self.run_id is None or not path.endswith(".json") or Path(path).name.startswith(f"{self.run_id}.")

    def _find_obstacle(self, orphan: Orphan) -> Obstacle | None:
        last = self._tries.get(orphan.path)
        if orphan.is_taken or (last is not None and last.is_running):
            return None
        obstacle = orphan.find_obstacle()
        if obstacle is None and last is not None:
            is_stuck = last.count_fruitless(self._files_left[orphan.path]) >= MAX_FRUITLESS_RECOVERIES
            obstacle = Obstacle.STUCK if is_stuck else None
        return obstacle

    def _start_if_nobody_has(self, orphan: Orphan, now: float) -> None:
        from ....foundation.service_api.env import CALLER_FENCED_ENV
        from ...delivery.outbox.kept_key import KeptKey

        last = self._tries.get(orphan.path)
        if last is not None and (last.is_running or now - last.started_at < _START_AGAIN_SECONDS) or orphan.is_taken:
            return
        if os.environ.get(CALLER_FENCED_ENV) == "1":
            return  # it would read files outside the fence, as the watcher's would
        kept = KeptKey.find(orphan.record["journal_dir"]) if orphan.record.get("journal_dir") else None
        key = kept.load_usable() if kept is not None else None
        files_left = self._files_left[orphan.path]
        fruitless_count = last.count_fruitless(files_left) if last is not None else 0
        self._tries[orphan.path] = _Try(orphan.start_recovery(key, action=RECOVER_UNSAID), now, files_left, fruitless_count)


def _is_further(before: int | None, now: int | None) -> bool:
    return before is not None and now is not None and now < before


def _join_folders(orphans: list[Orphan]) -> str:
    return ", ".join(sorted({mask_path(str(orphan.record.get("root"))) for orphan in orphans}))
