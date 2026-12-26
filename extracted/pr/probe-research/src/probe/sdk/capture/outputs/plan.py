"""What a sweep set out to send, on disk until every file of it has settled, and the one rule for what a recovery may
send: only that (DESIGN.md, "What a recovery may send"). The job's sweep writes it, or the log helper for a job that
died before (`../logs/last_files.py`)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING

from ...keep_secrets import get_keep_reason
from ..logs import last_files
from ..logs.handover import FOLDER_FD_ENV
from ..logs.last_files import OPAQUE_POLICY_ENV

if TYPE_CHECKING:
    from .unfinished import KnownFiles


def get_plan_path(baseline: Path) -> Path:
    return Path(last_files.get_plan_path(str(baseline)))


@dataclass(frozen=True)
class SweepPlan:
    """The files of one sweep, each with the size and time it had, so a later process sends these bytes and no others:
    the folder may be another run's by then."""

    #: Path in the folder -> (size, mtime_ns).
    files: dict[str, tuple[int, int]]
    #: `OutputCapture._logged`: the files the script stored itself.
    logged: dict[str, dict] = field(default_factory=dict)
    keep_reason: str | None = None
    is_opaque_blocked: bool = False
    #: The folder had more files than a sweep lists.
    is_truncated: bool = False
    #: Path -> `last_files.make_proof` of it at the death: such a file may grow and still be known.
    proofs: dict[str, str] = field(default_factory=dict)
    #: The ones changed when the job was gone already, though before they were listed: named, never sent.
    late: frozenset[str] = frozenset()
    #: The ones changed when the job itself was gone, by a process it had left or by the next step: ``keep_reason`` was
    #: not given for these, so one that looks like it holds a key is held.
    unkept: frozenset[str] = frozenset()

    @classmethod
    def make(cls, run_id: str, files: dict[str, tuple[int, int]], logged: dict[str, dict], *, is_truncated: bool) -> SweepPlan:
        return cls(files, logged, get_keep_reason(run_id), os.environ.get(OPAQUE_POLICY_ENV) == "block", is_truncated)

    @classmethod
    def load(cls, path: Path) -> SweepPlan | None:
        try:
            data = json.loads(path.read_text())
            files = {rel: (int(size), int(mtime_ns)) for rel, (size, mtime_ns) in data["files"].items()}
            logged = {full: {**facts, "stat": tuple(facts["stat"])} for full, facts in data["logged"].items()}
            flags = [bool(data[name]) for name in ("is_opaque_blocked", "is_truncated")]
            return cls(files, logged, data["keep_reason"], *flags, dict(data["proofs"]), *(frozenset(data[name]) for name in ("late", "unkept")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None

    def save(self, path: Path) -> None:
        """On the disk before this returns: a plan a power cut emptied is no plan. Never raises: without one, a recovery
        sends the log alone and the run says its outputs are not all stored."""
        from ....foundation.durable.durable import write_text_atomic

        try:
            write_text_atomic(path, json.dumps({**vars(self), "late": sorted(self.late), "unkept": sorted(self.unkept)}), mode=0o600)
        except (OSError, TypeError, ValueError):
            pass

    def is_same(self, root: str, rel: str) -> bool:
        """Is the file still the one the sweep saw? Asked before its bytes are read, and again after: another job may
        write there at any moment."""
        return rel not in self.late and self._get_facts(root, rel) == self.files[rel]

    def has_grown(self, root: str, rel: str) -> bool:
        """Is there more in it now? Whether it still begins as it did, only its bytes say (`read_start`)."""
        size, mtime_ns = self._get_facts(root, rel) or (0, 0)
        return rel in self.proofs and size > self.files[rel][0] and mtime_ns >= self.files[rel][1]

    def read_start(self, root: str, rel: str) -> bytes | None:
        """The bytes that a file which has grown had at the death. Not the rest: the launch script may have written it,
        or the next job. None: it begins with other bytes."""
        size = self.files[rel][0]
        if not self.has_grown(root, rel):
            return None
        try:
            with open(os.path.join(root, rel), "rb") as fh:
                data = fh.read(size)
        except OSError:
            return None
        proof = last_files.make_proof(lambda offset, count: data[offset : offset + count], size)
        return data if len(data) == size and proof == self.proofs[rel] else None

    def split_by_change(self, root: str) -> tuple[dict[str, tuple[int, int]], list[str]]:
        """The files that are still there as they were, or longer, and the ones changed or removed since: whose bytes
        those are now, nobody can say."""
        same = {rel: facts for rel, facts in self.files.items() if self.is_same(root, rel) or self.has_grown(root, rel)}
        return same, [rel for rel in self.files if rel not in same]

    def list_unsent(self, run_id: str) -> list[str]:
        """The files that nobody has queued yet, by the run's ledger."""
        ledger = _Ledger(run_id)
        return [rel for rel, facts in self.files.items() if not ledger.unchanged(rel, *facts)]

    def list_unseen(self, root: str, unsent: list[str]) -> list[str]:
        """Of ``unsent``, the ones that ``root`` does not show to this container, which may not have the job's folder at
        all, or another one in its place: a file that is missing or has other bytes proves the folder only while each file
        of the plan is there and one is as it was."""
        now = {rel: self._get_facts(root, rel) for rel in self.files}
        same = {rel for rel, facts in now.items() if facts == self.files[rel] or self.has_grown(root, rel)}
        return [] if same and None not in now.values() else [rel for rel in unsent if rel not in same]

    @staticmethod
    def _get_facts(root: str, rel: str) -> tuple[int, int] | None:
        try:
            info = os.lstat(os.path.join(root, rel))
        except OSError:
            return None
        return info.st_size, info.st_mtime_ns


class RecoveryPlanMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _open_plan(self) -> SweepPlan | None:
        """What this recovery may send: the dead job's plan, less what the run's rules leave out, which the log helper
        cannot tell. None: the log only. No recovery makes one: its folder has moved on."""
        plan = SweepPlan.load(get_plan_path(self._baseline_file)) if self._baseline_file is not None else None
        if plan is None:
            return None
        rules = self._get_rules(self._sweep_ignore())
        self._follow_folder()
        rules.found_at = self.root
        files = rules.filter_files(plan.files)
        return replace(plan, files={rel: files[rel] for rel in sorted(files, key=_shallow_first_key)})

    def _take_over_queue(self, plan: SweepPlan, known: KnownFiles, deadline: float) -> SweepPlan:
        """The job's outbox is not the one here (`is_outbox_elsewhere`): of what the run's ledger and the plan call sent,
        only that stays which is ``known``, to Probe's server or in this outbox. The window is this outbox's from now on."""
        with _ledger_lock(self.run_id, deadline):
            ledger = _Ledger(self.run_id)
            lost = [rel for rel in plan.files if rel in ledger.files
                    and not known.has_queued(rel, ledger.files[rel], ledger.stats.get(rel) or [0, 0])]
            if lost:
                ledger.forget(lost)
        self._rewrite_record(journal_dir=str(self.journal.dir), outbox_id=ensure_id_of_outbox(self.journal), is_swept=False)
        logged = {full: facts for full, facts in plan.logged.items()
                  if facts.get("sha256") in known.stored | known.queued.get(full, set())}
        return replace(plan, logged=logged)

    def _follow_folder(self) -> None:
        """A recovery's: the folder, or one above it, may have a new name since the job died. The helper that started
        this held it open."""
        if self._folder_fd is not None:
            self.root = _find_path(self._folder_fd) or self.root


def take_folder_fd() -> int | None:
    """The dead job's folder as the helper opened it, for this process alone."""
    value = os.environ.pop(FOLDER_FD_ENV, "")
    return int(value) if value.isdigit() else None


def _find_path(fd: int) -> str | None:
    """The path that the open folder has now; None where the system does not say."""
    try:
        path = os.readlink(f"/proc/self/fd/{fd}")
        return path if os.path.samestat(os.stat(path), os.fstat(fd)) else None
    except OSError:
        pass
    try:
        import fcntl

        return os.fsdecode(fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024)).rstrip(b"\0")) or None
    except (ImportError, AttributeError, OSError):
        return None


from probe.sdk.capture.outputs.host_registry import _ledger_lock, ensure_id_of_outbox  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.queue import _Ledger  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.sweep import _shallow_first_key  # noqa: E402 -- pieces need each other; the front door loads this one first
