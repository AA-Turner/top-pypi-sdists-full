"""FailedRunFinder: the runs of a queue's failed writes, kept in status.json (`StatusField.FAILED_RUNS`) so the
every-command outbox line can name them."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Sequence

from probe.sdk.delivery.status_fields import FailedRuns, QueueStatus, StatusField

#: Runs named; the rest are a count. A training loop's status file stays small.
MAX_NAMED_RUNS = 3
#: Failed files read while the append lock is held: with more unread ones no run is named until the next recount,
#: which reads them before it takes the lock (`FailedRunFinder.read_new_letters`).
MAX_READS_UNDER_LOCK = 100

#: failed/ folder -> its files' names -> the run each is for (None: no run), for as long as this process lives: a
#: credential queue's `Journal` is a new one on every drain pass. A queued write's run never changes.
_RUNS_OF_FILES: dict[str, dict[str, str | None]] = {}


def remember_failed_run(path: Path, op: Any) -> None:
    """The write `op` is in failed/ at `path` now, put there by this process: its run is known, so
    `FailedRunFinder` never reads the file."""
    _RUNS_OF_FILES.setdefault(str(path.parent), {})[path.name] = _get_run(op)


def _get_run(op: Any) -> str | None:
    run = op.get("run_ref") if isinstance(op, dict) else None
    return run if isinstance(run, str) and run else None


class FailedRunFinder:
    """One queue's failed writes -> their runs. A file is read once per process: never when this process put it there
    (`remember_failed_run`), nor while the folders list the same names as when status.json was last counted."""

    def __init__(self, *folders: Path) -> None:
        self._folders = folders

    def read_new_letters(self, status_file: Path) -> None:
        """Read what `find` will need, before the append lock is taken. Never raises."""
        paths = self._list_letters()
        if not paths:
            return
        try:
            previous = json.loads(status_file.read_text())[StatusField.FAILED_RUNS]
        except (OSError, ValueError, KeyError, TypeError):
            previous = None
        if parse_failed_runs(previous, _hash_names(paths)) is None:
            self._load_runs(paths, limit=None)

    def find(self, previous: Any) -> FailedRuns | None:
        """The runs of the failed writes there now; `previous` (status.json's) when the same ones are there. None: no
        failed write, or too many unread to read under the lock."""
        paths = self._list_letters()
        if not paths:
            return None
        names = _hash_names(paths)
        kept = parse_failed_runs(previous, names)
        if kept is not None:
            return kept
        run_of = self._load_runs(paths, limit=MAX_READS_UNDER_LOCK)
        if run_of is None:
            return None
        runs = [run_of[name] for name in paths if name in run_of]
        named = list(dict.fromkeys(run for run in runs if run))
        # A file that could not be read just now is read again next time: this answer holds for no list of names.
        return FailedRuns(names=names if len(runs) == len(paths) else "", runs=named[:MAX_NAMED_RUNS],
                          more=len(named[MAX_NAMED_RUNS:]), unnamed=len(paths) - sum(1 for run in runs if run))

    def _list_letters(self) -> dict[str, Path]:
        """Each failed write's file by a name of its own, oldest first (a queue file's name starts with its time)."""
        found: dict[str, Path] = {}
        for folder in self._folders:
            try:
                names = sorted(name for name in os.listdir(folder) if name.endswith(".json"))
            except OSError:
                continue
            found.update({f"{folder.parent.name}/{name}": folder / name for name in names})
        return found

    def _load_runs(self, paths: dict[str, Path], limit: int | None) -> dict[str, str | None] | None:
        """The run of each file, reading those this process does not know yet; a file that cannot be read just now is
        left out. None, having read none, when there are more than `limit` to read."""
        run_of: dict[str, str | None] = {}
        for folder in self._folders:
            remembered = _RUNS_OF_FILES.setdefault(str(folder), {})
            for file_name, run in list(remembered.items()):  # a copy: another thread may be draining this queue
                name = f"{folder.parent.name}/{file_name}"
                if name in paths:
                    run_of[name] = run
                else:
                    remembered.pop(file_name, None)
        unread = [name for name in paths if name not in run_of]
        if limit is not None and len(unread) > limit:
            return None
        for name in unread:
            try:
                op = json.loads(paths[name].read_text())
            except OSError:
                continue
            except ValueError:  # a torn write: nothing in it to name
                op = None
            remember_failed_run(paths[name], op)
            run_of[name] = _get_run(op)
        return run_of


def fold_failed_runs(statuses: Sequence[QueueStatus]) -> FailedRuns | None:
    """Several queues' failed runs as one. None when one holds failed writes it does not name (an older release wrote its
    status.json): naming only the others' would read as all of them. `more` is None when it cannot be known: a run one
    queue only counts may be one another queue names."""
    named: list[str] = []
    counts: list[int | None] = []
    unnamed = 0
    for status in statuses:
        if not status.get(StatusField.FAILED):
            continue
        found = parse_failed_runs(status.get(StatusField.FAILED_RUNS))
        if found is None:
            return None
        named.extend(run for run in found["runs"] if run not in named)
        counts.append(found["more"])
        unnamed += found["unnamed"]
    if not counts:
        return None
    if len(counts) == 1:
        more = counts[0]
    else:
        more = None if any(count != 0 for count in counts) else len(named[MAX_NAMED_RUNS:])
    return FailedRuns(names="", runs=named[:MAX_NAMED_RUNS], more=more, unnamed=unnamed)


def _hash_names(names: Any) -> str:
    return hashlib.sha256("\n".join(names).encode("utf-8", "surrogateescape")).hexdigest()[:16]


def parse_failed_runs(value: Any, names: str | None = None) -> FailedRuns | None:
    """status.json's `failed_runs`, or None: absent, not this shape, or (with `names`) not of these files."""
    if not isinstance(value, dict) or (names is not None and value.get("names") != names):
        return None
    runs, more, unnamed = value.get("runs"), value.get("more"), value.get("unnamed")
    if not isinstance(runs, list) or not all(isinstance(run, str) for run in runs):
        return None
    if not _is_count(unnamed) or not (more is None or _is_count(more)):
        return None
    return FailedRuns(names=str(value.get("names") or ""), runs=runs, more=more, unnamed=unnamed)


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0
