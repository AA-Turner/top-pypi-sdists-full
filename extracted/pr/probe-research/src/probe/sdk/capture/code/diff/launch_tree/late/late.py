"""LateFiles: whether what is at a path now was there when the run began, for a read that comes later (DESIGN.md)."""

from __future__ import annotations

import os
import stat

from ...repository import RepositoryPaths
from .folder_notes import FolderNote, FolderNotes

#: A file's time comes from a clock that ticks every 4 to 10 ms, so it can say a little before the change was made.
_TICK_NS = 10_000_000
_SECOND_NS = 1_000_000_000


class LateFiles:
    """``started_at``: nanoseconds since the epoch, by this machine's clock. What is not sure counts as changed."""

    def __init__(self, started_at: int, notes: FolderNotes) -> None:
        self._started_at = started_at - _TICK_NS
        self.notes = notes
        #: Whether this disk's clock runs behind the one the run began by: then no time says that a file is from before.
        self.is_clock_slow = False
        #: Noted folders that changed since the start, as of the last `look_again`.
        self.touched: set[str] = set()
        self._same_folders: dict[str, bool] = {}
        self._links: set[str] = set()

    def look_again(self, *roots: str) -> None:
        """Forget what was seen, for a folder may have been moved since, and see which noted folders below ``roots`` changed."""
        self._same_folders = {}
        self._links = set()
        self.touched = {folder for root in dict.fromkeys(roots) for folder, note in self.notes.list_under(root) if self._is_touched(folder, note)}

    def is_same(self, full: str) -> bool:
        """Whether this path holds what it held at the start, nothing included: the folder it is in is the same one, and it
        has not changed since. `mtime` alone can be set back (`cp -p`, `tar`, `touch -d`), and a folder moved into place keeps the
        times of the files in it."""
        folder = os.path.dirname(full)
        if folder == full or not self._is_same_folder(folder):
            return False
        if folder in self._links:
            return True  # the link itself is as it was, and git follows none
        try:
            info = os.lstat(full)
        except (FileNotFoundError, NotADirectoryError):
            return self._was_absent_in(folder, os.path.basename(full))
        except OSError:
            return False
        if stat.S_ISDIR(info.st_mode):
            return self._is_same_folder(full)
        return not self._is_new_name(folder, os.path.basename(full), info) and self._is_old(info)

    def was_absent(self, full: str) -> bool:
        """Whether nothing was at this path at the start, for sure."""
        folder = os.path.dirname(full)
        if not self._is_same_folder(folder):
            parent = os.path.dirname(folder)
            return parent != folder and folder not in self.notes.tops and self.was_absent(folder)
        return self._was_absent_in(folder, os.path.basename(full))

    def is_setting_same(self, full: str) -> bool:
        """`is_same`, and by its own times alone where no folder was noted (`/etc/gitconfig`)."""
        is_noted = any(full.startswith(os.path.join(top, "")) for top in self.notes.tops)
        return self.is_same(full) if is_noted else not self.is_changed(full)

    def is_index_known(self, index: str) -> bool:
        """Whether git last wrote this copy of an index (a copy keeps `mtime`) before the run began. A file changed since
        then has other times than the index says, so git lists it."""
        try:
            return os.stat(index).st_mtime_ns <= self._started_at
        except FileNotFoundError:
            return True  # nothing was ever added

    def is_commit_known(self, paths: RepositoryPaths) -> bool:
        """Whether this repository is at the commit it was at when the run began: git writes one of these when it moves."""
        if not all(self.is_same(os.path.realpath(path)) for path in (paths.root, os.path.join(paths.git_dir, "HEAD"), paths.index)):
            return False
        moved = [os.path.join(paths.git_dir, "logs", "HEAD"), os.path.join(paths.common_dir, "packed-refs"), *_list_branch(paths)]
        return not any(self.is_changed(path) for path in moved)

    def is_changed(self, full: str) -> bool:
        """Whether the file at this path changed since the start, by its own times alone; False when there is none."""
        try:
            return not self._is_old(os.lstat(full))
        except (FileNotFoundError, NotADirectoryError):
            return False
        except OSError:
            return True

    def is_untouched(self, folder: str) -> bool:
        """Whether every name in it is the one of the start; true of a folder that is not there."""
        try:
            info = os.lstat(folder)
        except (FileNotFoundError, NotADirectoryError):
            return True
        except OSError:
            return False
        return self._is_old(info)

    def _is_same_folder(self, folder: str) -> bool:
        if folder not in self._same_folders:
            self._same_folders[folder] = self._compare_folder(folder)
        return self._same_folders[folder]

    def _compare_folder(self, folder: str) -> bool:
        note, is_top = self.notes.get(folder), folder in self.notes.tops
        parent = os.path.dirname(folder)
        if not is_top and (parent == folder or not self._is_same_folder(parent)):
            return False
        try:
            info = os.lstat(folder)
        except (FileNotFoundError, NotADirectoryError):
            return self._was_top_absent(folder) if is_top else self._was_absent_in(parent, os.path.basename(folder))
        except OSError:
            return False
        if not is_top and self._is_new_name(parent, os.path.basename(folder), info):
            return False
        if not stat.S_ISDIR(info.st_mode):
            self._links.add(folder)
            return self._is_old(info)  # a link: git follows none, so what is behind it is not this repository's
        if note is not None:
            return (info.st_dev, info.st_ino) == note.identity
        return self._is_old(info) or (not is_top and self.is_untouched(parent))

    def _was_absent_in(self, folder: str, name: str) -> bool:
        """``folder`` is the same one."""
        note = self.notes.get(folder)
        if note is not None and note.names is not None and name not in note.names:
            return True
        return self.is_untouched(folder) and not os.path.lexists(os.path.join(folder, name))

    def _was_top_absent(self, folder: str) -> bool:
        """Whether a top nobody has now, such as a home folder that was never made, was not there at the start either."""
        while not os.path.lexists(folder):
            folder = os.path.dirname(folder)
        return self.is_untouched(folder)

    def _is_new_name(self, folder: str, name: str, info: os.stat_result) -> bool:
        """Whether ``folder``, the same one, had nothing of this name at the start. Times that say it had are a slow clock's,
        or those of a file moved in on a disk that keeps them."""
        note = self.notes.get(folder)
        if note is None or note.names is None or name in note.names:
            return False
        self.is_clock_slow |= self._is_old(info)
        return True

    def _is_touched(self, folder: str, note: FolderNote) -> bool:
        """Whether a noted folder changed since the start. One with other times than were noted did, so if those are from
        before the start as well, the clock is behind."""
        try:
            info = os.lstat(folder)
        except OSError:
            return True
        is_old = self._is_old(info)
        if is_old and (info.st_dev, info.st_ino) == note.identity and (info.st_mtime_ns, info.st_ctime_ns) != note.times:
            self.is_clock_slow = True
        return not is_old

    def _is_old(self, info: os.stat_result) -> bool:
        return not self.is_clock_slow and max(_get_latest(info.st_mtime_ns), _get_latest(info.st_ctime_ns)) <= self._started_at


def _get_latest(time_ns: int) -> int:
    """The latest a change can have been: some disks keep whole seconds."""
    return time_ns if time_ns % _SECOND_NS else time_ns + _SECOND_NS - 1


def _list_branch(paths: RepositoryPaths) -> list[str]:
    """The file of the branch `HEAD` names."""
    try:
        with open(os.path.join(paths.git_dir, "HEAD"), encoding="utf-8", errors="surrogateescape") as fh:
            name = fh.read().strip()
    except OSError:
        return []
    return [os.path.join(paths.common_dir, name.removeprefix("ref: "))] if name.startswith("ref: refs/") else []
