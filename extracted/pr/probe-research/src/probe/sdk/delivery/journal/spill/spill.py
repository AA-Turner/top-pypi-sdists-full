"""SpillFolder: each write a busy append lock turned away, as its own file under `<outbox>/spill/` before `log()`
says queued; landed in order by an atomic rename into `ops/`, by its process or, once that process is gone, by any
drain (`move_orphans`). A killed process, a close and a process exit lose nothing (T20)."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import time
from typing import Any
import uuid
import weakref

from probe.foundation.durable.durable import (
    SYNC_FILE, SYNC_FULL, AppendLockBusy, fsync_directory, read_plain_file, write_text_atomic,
)
from probe.foundation.os_backend import os_backend as oscompat

SPILL_DIR = "spill"
#: Held (flock) by the process that owns the folder while it may still write there; free means any drain may land it.
OWNER_LOCK = ".owner.lock"
#: A folder still being set up (`.<name>.new`) left behind by a crash this long ago is removed.
_STALE_SETUP_S = 3600.0
#: Folders this process owns: a forked child closes its copies of their owner locks (a DataLoader worker would
#: otherwise keep a folder claimed after its owner let go or died).
_OWNED: "weakref.WeakSet[SpillFolder]" = weakref.WeakSet()
_log = logging.getLogger("probe.outbox")


class AlreadyLanded(Exception):
    """The spilled file is gone: another lander moved it into the queue first."""


class SpillFolder:
    """One process's spilled writes for one outbox: `<outbox>/spill/<pid>-<token>/<seq>-<op_id>.json`, each the
    whole op (context, attribution, its stable `op_id`). The folder is claimed by a flock on `OWNER_LOCK` before it
    appears under its real name, so no drain lands it while its owner can still add to it."""

    def __init__(self, outbox_dir: str | Path):
        root = Path(outbox_dir) / SPILL_DIR
        root.mkdir(parents=True, exist_ok=True)
        name = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"
        setup = root / f".{name}.new"
        setup.mkdir(mode=0o700)
        self._owner = open(setup / OWNER_LOCK, "a+")
        oscompat.flock(self._owner.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
        self.path = root / name
        os.replace(setup, self.path)
        fsync_directory(root)
        self._next = 0
        _OWNED.add(self)

    def write(self, op: dict[str, Any]) -> Path:
        """``op`` on disk (file and folder fsynced) as the next file in this folder's order; raises OSError."""
        self._next += 1
        path = self.path / f"{self._next:012d}-{op['op_id']}.json"
        write_text_atomic(path, json.dumps(op, separators=(",", ":")) + "\n", mode=0o600, sync=SYNC_FULL)
        return path

    def release(self) -> None:
        """Give the folder up (a close): a drain may now land what is left. This process writes no more here."""
        try:
            self._owner.close()
        except OSError:
            pass


def _close_owned_in_child() -> None:
    for folder in list(_OWNED):
        folder.release()
    _OWNED.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_close_owned_in_child)


def move_spilled(journal: Any, path: Path, *, should_bound_lock: bool, is_loss_owned: bool = False) -> str:
    """Move the spilled op at ``path`` into ``journal``'s queue under its append lock: stamped in place, then one
    rename, so it is in `spill/` or in `ops/`, never both and never neither. Returns its op id. Raises
    `AlreadyLanded` (someone else moved it), `AppendLockBusy`, `OutboxFull` or OSError. ``is_loss_owned``: its
    writer settles a loss (`Journal._append`), so a refusal records no gap here."""
    try:
        op = json.loads(path.read_text())
    except FileNotFoundError:
        raise AlreadyLanded(str(path)) from None
    if not isinstance(op, dict) or not op.get("op_id"):
        raise ValueError(f"not a spilled op: {path.name}")

    def move(target: Path, stamped: dict) -> None:
        if not path.exists():  # under the append lock: a second lander finds it gone
            raise AlreadyLanded(str(path))
        write_text_atomic(path, json.dumps(stamped, separators=(",", ":")) + "\n", mode=0o600, sync=SYNC_FILE)
        os.replace(path, target)
        fsync_directory(target.parent)

    return journal._append(op, sync=SYNC_FILE, should_bound_lock=should_bound_lock, write_op=move,
                           is_loss_owned=is_loss_owned)


def move_orphans(journal: Any) -> int:
    """Land every spilled write whose process is gone or gave its folder up, oldest folder first and each folder in
    order; returns how many. Stops at a busy lock (the next pass goes on). Never raises."""
    landed = 0
    for folder in _list_folders(journal.dir):
        owner = _claim(folder)
        if owner is None:
            continue
        try:
            for path in sorted(folder.glob("*.json")):
                try:
                    move_spilled(journal, path, should_bound_lock=True)
                    landed += 1
                except AlreadyLanded:
                    continue
                except AppendLockBusy:
                    return landed
                except ValueError:  # not an op (a torn file after a power cut): it can never land
                    _log.warning("outbox: removing unreadable spilled write %s", path)
                    path.unlink(missing_ok=True)
            if not any(folder.glob("*.json")):
                _remove_folder(folder)
        except Exception:  # noqa: BLE001 -- a refusal for room or a bad file waits for a later pass
            continue
        finally:
            owner.close()
    return landed


def count_orphans(outbox_dir: str | Path) -> int:
    """Spilled writes no live process owns: work a drain must start for. Never raises."""
    count = 0
    try:
        for folder in _list_folders(Path(outbox_dir)):
            owner = _claim(folder)
            if owner is not None:
                owner.close()
                count += sum(1 for _ in folder.glob("*.json"))
    except OSError:
        pass
    return count


def count_spilled(outbox_dir: str | Path) -> int:
    """Every spilled write not in the queue yet, its process alive or gone: not delivered. Never raises."""
    try:
        return sum(1 for _ in (Path(outbox_dir) / SPILL_DIR).glob("*/*.json"))
    except OSError:
        return 0


def read_spilled(outbox_dir: str | Path) -> tuple[list[dict], list[str]]:
    """(each spilled write not landed yet -- `count_spilled`'s files -- as its op, the paths that could not be read:
    a folder whose listing failed other than by not existing, a torn file, a link, a FIFO). Read only; a file is never
    followed or blocked on. A file landed meanwhile is in the queue, so it is left out. Never raises."""
    ops: list[dict] = []
    unreadable: list[str] = []
    root = Path(outbox_dir) / SPILL_DIR
    try:
        names = sorted(os.listdir(root))
    except FileNotFoundError:
        return ops, unreadable
    except OSError:
        return ops, [str(root)]
    for name in names:
        folder = root / name
        if name.startswith(".") or not folder.is_dir():
            continue  # a folder still being set up holds no write yet
        try:
            files = sorted(entry for entry in os.listdir(folder) if entry.endswith(".json"))
        except FileNotFoundError:
            continue  # emptied and removed meanwhile
        except OSError:
            unreadable.append(str(folder))
            continue
        for entry in files:
            try:
                op = json.loads(read_plain_file(folder / entry))
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                op = None
            if isinstance(op, dict):
                ops.append(op)
            else:
                unreadable.append(str(folder / entry))
    return ops, unreadable


def holds_live_spill(outbox_dir: str | Path) -> bool:
    """Whether the queue's spill folder still matters: a spilled write, a folder a live process owns, or one being set
    up. A gone process's empty folder and a setup a crash left (`_STALE_SETUP_S`) do not: review of #6809, they kept a
    credential queue from ever being pruned (the #2041 pile-up). Unreadable counts as mattering. Never raises."""
    try:
        entries = list((Path(outbox_dir) / SPILL_DIR).iterdir())
    except FileNotFoundError:
        return False
    except OSError:
        return True
    for entry in entries:
        try:
            if entry.name.startswith("."):
                if not entry.name.endswith(".new") or time.time() - entry.stat().st_mtime <= _STALE_SETUP_S:
                    return True
                continue
            if any(entry.glob("*.json")):
                return True
            owner = _claim(entry)
            if owner is None:
                return True
            owner.close()
        except OSError:
            return True
    return False


def _list_folders(outbox_dir: Path) -> list[Path]:
    root = Path(outbox_dir) / SPILL_DIR
    try:
        entries = sorted(root.iterdir(), key=lambda entry: _get_folder_age(entry))
    except OSError:
        return []
    folders = []
    for entry in entries:
        if entry.name.startswith("."):
            _remove_stale_setup(entry)
        elif entry.is_dir():
            folders.append(entry)
    return folders


def _get_folder_age(entry: Path) -> float:
    try:
        return (entry / OWNER_LOCK).stat().st_mtime
    except OSError:
        return 0.0


def _claim(folder: Path):
    """The folder's owner lock when nobody holds it (its owner is gone or let it go), else None."""
    try:
        handle = open(folder / OWNER_LOCK, "a+")
    except OSError:
        return None
    try:
        oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def _remove_folder(folder: Path) -> None:
    for leftover in folder.iterdir():
        try:
            leftover.unlink()
        except OSError:
            return
    try:
        folder.rmdir()
    except OSError:
        pass


def _remove_stale_setup(entry: Path) -> None:
    try:
        if entry.name.endswith(".new") and time.time() - entry.stat().st_mtime > _STALE_SETUP_S:
            _remove_folder(entry)
    except OSError:
        pass
