"""Span arrays kept on disk instead of in memory."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


from .checkpoint import Checkpointing


@dataclass(frozen=True)
class Spill:
    """Keep span arrays on disk, not in memory.

    Logprobs, top-K candidates and sampling log masses leave memory as each
    sampled span arrives, and token ids once the rollout completes; all are
    read back when training or other code accesses them. Rollout worker
    processes write their own spans and send the trainer references.

    Attributes:
        directory: Where to write them when the trainer has no
            ``Checkpointing``. The trainer uses a locked subdirectory of its
            own, without fsync, deletes each file once no trajectory
            references it, and removes the subdirectory at process exit;
            leftovers of a process that crashed are removed by the next one.
            With ``Checkpointing``, arrays are kept in the run directory's
            checkpoint segments instead, so leave this unset.
    """

    directory: str | Path | None = None

    def __post_init__(self):
        if self.directory is not None and "://" in str(self.directory):
            raise ValueError(
                "Spill.directory must be a local or shared filesystem path"
            )


def resolve_spill(spill, checkpoint: Checkpointing | None):
    """Return (spill checkpoint segments, scratch directory or None)."""
    if spill is not None and not isinstance(spill, (bool, Spill)):
        raise TypeError("spill must be rl.Spill, a bool, or None")
    legacy = None if checkpoint is None else checkpoint.spill_arrays
    if legacy is not None and spill is not None:
        raise ValueError(
            "set either AsyncTrainer(spill=...) or the deprecated "
            "Checkpointing.spill_arrays, not both"
        )
    if spill is None:
        spill = legacy if legacy is not None else checkpoint is not None
    if spill is False:
        return False, None
    directory = spill.directory if isinstance(spill, Spill) else None
    if checkpoint is not None:
        if directory is not None and os.path.realpath(directory) != os.path.realpath(
            checkpoint.run_dir
        ):
            raise ValueError(
                "with Checkpointing, spilled arrays live in its run_dir; "
                "omit Spill.directory"
            )
        return True, None
    if directory is None:
        raise ValueError(
            "spilling without Checkpointing needs a directory: rl.Spill(directory)"
        )
    return False, Path(directory)


def _remove_orphans(root):
    """Remove scratch directories whose process no longer holds their lock.

    Call with the root's lock held.
    """
    import fcntl

    for directory in root.glob("river-spill-*"):
        try:
            # "r+" never creates the file: an owner's close() removes its
            # directory without the root lock, so it may vanish here.
            lock = (directory / ".lock").open("r+")
        except OSError:
            continue
        with lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                # Held by a live process, or not lockable here: keep it.
                continue
            shutil.rmtree(directory, ignore_errors=True)
