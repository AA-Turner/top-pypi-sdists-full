"""`service.log`'s history: cut over at start to `service.log.<UTC stamp>`, newest few kept (plan D8).

One backup was not enough: a restart storm cut the log over at every start and lost the failed run's log."""

from __future__ import annotations

import contextlib
import os
import time
from pathlib import Path

from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB

#: The log is cut over at start once it passes this.
MAX_LOG_BYTES = 256 * BYTES_PER_KIB
#: Backups kept: the newest this many, and of those only as many as fit in MAX_HISTORY_BYTES.
KEEP_BACKUPS = 5
MAX_HISTORY_BYTES = 20 * BYTES_PER_MIB
#: The one backup older releases wrote: read while it is the only one, pruned like the others.
LEGACY_SUFFIX = ".1"


def rotate_log(path: Path, *, now: float | None = None) -> None:
    """At start: past MAX_LOG_BYTES, `path` moves to `<name>.<UTC stamp>` (microseconds: two starts in
    one second never collide), then old backups are pruned. Never raises."""
    rotated = None
    with contextlib.suppress(OSError):
        if path.stat().st_size > MAX_LOG_BYTES:
            at = time.time() if now is None else now
            stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime(at)) + f".{int(at % 1 * 1_000_000):06d}Z"
            rotated = path.with_name(f"{path.name}.{stamp}")
            os.replace(path, rotated)
    with contextlib.suppress(OSError):
        prune_backups(path, newest=rotated)


def get_backups(path: Path) -> list[Path]:
    """`path`'s backups, newest first: the stamped ones, then an older release's `.1`."""
    try:
        names = os.listdir(path.parent)
    except OSError:
        return []
    prefix = path.name + "."
    stamped = sorted((n for n in names if n.startswith(prefix) and n[len(prefix):][:1].isdigit()
                      and n[len(prefix):].endswith("Z")), reverse=True)
    legacy = [path.name + LEGACY_SUFFIX] if path.name + LEGACY_SUFFIX in names else []
    return [path.with_name(n) for n in stamped + legacy]


def get_newest_backup(path: Path) -> Path | None:
    """The backup a report or a person reads first, or None."""
    backups = get_backups(path)
    return backups[0] if backups else None


def prune_backups(path: Path, *, newest: Path | None = None) -> None:
    """Keep the newest KEEP_BACKUPS within MAX_HISTORY_BYTES; the newest one is kept whatever its size
    (it holds the run that just ended). `newest`: the backup just rotated, counted newest whatever its
    stamp says (a clock set back would otherwise sort it last and prune the run that just ended)."""
    backups = get_backups(path)
    if newest is not None and newest in backups:
        backups = [newest, *(backup for backup in backups if backup != newest)]
    total = 0
    for index, backup in enumerate(backups):
        try:
            size = backup.stat().st_size
        except OSError:
            continue
        total += size
        if index > 0 and (index >= KEEP_BACKUPS or total > MAX_HISTORY_BYTES):
            with contextlib.suppress(OSError):
                backup.unlink()
