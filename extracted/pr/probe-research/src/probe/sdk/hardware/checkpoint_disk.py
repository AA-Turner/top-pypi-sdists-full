"""The disk a checkpoint was just saved on: its free bytes, once per save. The server's `disk_filling` finding reads
only this, never a machine disk series. Why, and what records nothing: DESIGN.md ("Checkpoint disk")."""

from __future__ import annotations

import logging
import os
import shutil
import threading
import time
from collections.abc import Callable

from probe.foundation.os_backend import filesystems
from probe.generated.metric_names import HW_DISK_CHECKPOINT_AVAILABLE_BYTES
from probe.sdk.artifact.kinds import ArtifactKind, normalize_artifact_kind
from probe.sdk.run.metrics.values import _log_stamp

logger = logging.getLogger(__name__)

#: Twin: `HW_CHECKPOINT_DISK_AVAILABLE` in app/runs/findings/detectors/hardware.py.
CHECKPOINT_DISK_KEY = HW_DISK_CHECKPOINT_AVAILABLE_BYTES

#: Readings a disk that stopped answering may leave waiting; past it, saves are not read.
MAX_WAITING_READINGS = 4


class CheckpointDisk:
    """One run's readings. ``emit(free_bytes, coords, wall_clock)`` sends one point."""

    def __init__(self, emit: Callable[[float, dict, str], None]) -> None:
        self._emit = emit
        self._readings: list[threading.Thread] = []
        self._lock = threading.Lock()  # saves may come from several threads
        self._is_finished = False
        #: (path, when written, step) -> its reading's time.
        self._saves: dict[tuple, str] = {}

    def record(self, *, kind: str | None, path: str | os.PathLike | None, uri: str | None, meta: dict) -> str | None:
        """Read the disk of an artifact being logged, when it is a checkpoint this run saved to one; return the
        reading's time, which the artifact's row carries so the server pairs the two. A row sent again for the same
        save (its `best` or `deleted` flag changed) keeps the time it had. Never raises and never waits: the read is
        on a thread of its own, as `statvfs` can hang on a network disk that still saves."""
        try:
            if normalize_artifact_kind(kind)[0] is not ArtifactKind.CHECKPOINT:
                return None
            if meta.get("written_during_run") is False:
                return None  # a checkpoint the run loaded
            local = _get_local_path(path, uri)
            if local is None:
                return None
            save = (local, meta.get("written_at"), meta.get("step"))
            if save in self._saves:
                return self._saves[save]
            if meta.get("deleted"):
                return None  # pruned before this handle saw it
            read_at = _log_stamp()
            if save[1] is not None:
                self._saves[save] = read_at
        except Exception:  # noqa: BLE001 -- a warning's data never touches a save
            logger.debug("hw: checkpoint disk not read", exc_info=True)
            return None
        self._start_reading(local, read_at)
        return read_at  # even when no reading follows: the server then judges nothing, not an older checkpoint

    def _start_reading(self, path: str, read_at: str) -> None:
        try:
            with self._lock:
                self._readings = [reading for reading in self._readings if reading.is_alive()]
                if len(self._readings) >= MAX_WAITING_READINGS:
                    return
                reading = threading.Thread(target=self._read, args=(path, read_at),
                                           name="probe-checkpoint-disk", daemon=True)  # fmt: skip
                reading.start()
                self._readings.append(reading)
        except Exception:  # noqa: BLE001 -- no thread to read on
            logger.debug("hw: checkpoint disk not read", exc_info=True)

    def finish(self, timeout: float) -> None:
        """At the run's close: wait at most ``timeout`` seconds for readings under way; later ones send nothing."""
        end = time.monotonic() + timeout
        with self._lock:
            readings = list(self._readings)
        for reading in readings:
            reading.join(max(0.0, end - time.monotonic()))
        self._is_finished = True

    def _read(self, path: str, wall_clock: str) -> None:
        try:
            filesystems.refresh()  # a disk mounted since the process started
            mount = filesystems.get_mount(path)
            if mount is not None and mount.fstype in filesystems.OBJECT_STORE_FSTYPES:
                return  # a bucket mount makes its free space up
            usage = shutil.disk_usage(path)
            if usage.total <= 0 or self._is_finished:
                return  # 0 of 0: a FUSE mount that does not say
            self._emit(float(usage.free), {"mount": mount.point} if mount is not None else {}, wall_clock)
        except Exception:  # noqa: BLE001 -- a file already gone, a disk that will not say
            logger.debug("hw: checkpoint disk not read", exc_info=True)


def _get_local_path(path: str | os.PathLike | None, uri: str | None) -> str | None:
    """Where the checkpoint is on this machine; None for one kept in an object store."""
    if uri is not None:
        from probe.sdk.catalog.identity import to_local_path  # lazy: the front door loads the whole catalog

        local = to_local_path(uri)
        path = None if local is None else (path or local)
    if path is None or "://" in os.fspath(path):
        return None
    return os.path.abspath(path)
