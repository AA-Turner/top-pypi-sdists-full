"""FolderNotes: which folder each path was when the run began, and the names in it, so a later read can tell a folder
the run wrote into from one that was put in its place."""

from __future__ import annotations

import os
import threading
from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from .....owndirs import CODE_PREFIX
from ....code import SKIP_GENERATED_DIRS
from ...repository import GitUnreadable, find_paths
from ..made_files import is_environment

#: A start that read git within this starts no walk: it notes only the folders a run touches first.
_WAIT_SECONDS = 1.0
#: Names kept in all, and of one folder: past either, a folder is known by its identity alone.
_MAX_NAMES = 500_000
_MAX_FOLDER_NAMES = 50_000
_MAX_FOLDERS = 200_000
#: Folders of a `.git` that hold no setting and no submodule's `.git`, and are the largest.
_SKIP_IN_GIT = frozenset({"objects", "refs", "logs", "hooks", "lfs", "worktrees"})
#: `env` is also what people call their RL environment.
_SKIP = SKIP_GENERATED_DIRS - {".git", "env"}
_OPEN_FLAGS = getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)


@dataclass(frozen=True)
class FolderNote:
    """``names`` None: there were too many to keep. ``times``: `mtime` and `ctime`, in nanoseconds."""

    identity: tuple[int, int]
    times: tuple[int, int]
    names: frozenset[str] | None


class FolderNotes:
    """Notes the folders around ``launch_folder`` on a thread of its own. A folder is noted only while both its times say
    that nothing in it changed since the start, so a note is true of the start however late it is taken."""

    def __init__(self, launch_folder: str, started_at: int) -> None:
        self._launch_folder = os.path.realpath(launch_folder)
        self._started_at = started_at
        self._notes: dict[str, FolderNote] = {}
        #: Folders seen that had changed by then: what they held at the start is not known.
        self.unsure: set[str] = set()
        #: Where the walk began. A path below none of them has no notes.
        self.tops: set[str] = set()
        #: Whether every folder was seen.
        self.is_whole = False
        self._n_names = 0
        self._wait_seconds = _WAIT_SECONDS
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self, *, is_later: bool = False) -> None:
        """``is_later``: the run began a while ago, so the walk is wanted, and at once."""
        self._wait_seconds = 0 if is_later else _WAIT_SECONDS
        if os.name == "nt":
            return  # its `st_ctime` is when a file was made: nothing says when a folder last changed
        self._thread = threading.Thread(target=self._note_all, name="probe-code-folders", daemon=True)
        try:
            self._thread.start()
        except RuntimeError:  # a thread limit: with no notes, less is sure
            self._thread = None

    def wait(self, seconds: float) -> None:
        """Until every folder was seen, or no longer than this."""
        if self._thread is not None:
            self._thread.join(max(0.0, seconds))
        self.stop()
        self.tops = self.tops or set(self._list_tops())

    def stop(self) -> None:
        self._stop.set()

    def close(self) -> None:
        """Stop, and let go of the names: a run lives for days."""
        self.stop()
        self._notes, self.unsure, self.is_whole = {}, set(), False

    def get(self, folder: str) -> FolderNote | None:
        return self._notes.get(folder)

    def list_under(self, root: str) -> Iterator[tuple[str, FolderNote]]:
        prefix = os.path.join(root, "")
        return ((path, note) for path, note in list(self._notes.items()) if path == root or path.startswith(prefix))

    def _note_all(self) -> None:
        try:
            root, *others = self._list_tops()
            self.tops = {root, *others}
            above = [self._launch_folder]
            while above[-1] != root:
                above.append(os.path.dirname(above[-1]))
            git_folders = [folder for folder in others if ".git" in folder.split(os.sep)]
            git_folders += filter(os.path.isdir, [os.path.join(root, ".git")])
            # At once, as other runs and shells write there too. A folder of settings is not looked into.
            children = {folder: self._note(folder) for folder in dict.fromkeys([*above[1:], self._launch_folder, *git_folders, *others])}
            if self._stop.wait(self._wait_seconds):
                return
            starts = [self._launch_folder, *above[1:], *git_folders]
            self.is_whole = self._walk(deque(child for folder in starts for child in children[folder]))
        except (OSError, ValueError):
            return  # less is sure

    def _walk(self, waiting: deque[str]) -> bool:
        while waiting:
            if self._stop.is_set() or len(self._notes) + len(self.unsure) > _MAX_FOLDERS:
                return False
            folder = waiting.popleft()
            if folder not in self._notes and folder not in self.unsure:
                waiting.extend(self._note(folder))
        return True

    def _list_tops(self) -> list[str]:
        """The repository's root, then where its settings are: git folders outside it (a worktree's), the person's own."""
        try:
            paths = find_paths(self._launch_folder)
        except GitUnreadable:
            paths = None
        root = paths.root if paths is not None else self._launch_folder
        git_folders = [os.path.realpath(path) for path in (paths.git_dir, paths.common_dir)] if paths is not None else []
        outside = [path for path in git_folders if not path.startswith(os.path.join(root, ""))]
        return list(dict.fromkeys([root, *outside, *_list_settings_folders()]))

    def _note(self, folder: str) -> list[str]:
        """Note one folder; the folders in it that are worth a look."""
        try:
            handle = os.open(folder, os.O_RDONLY | _OPEN_FLAGS)
        except PermissionError:
            return []  # nor can the run or git read it
        except OSError:
            self.unsure.add(folder)  # gone, or a link by now
            return []
        try:
            with os.scandir(handle) as entries:
                found = [(entry.name, entry.is_dir(follow_symlinks=False)) for entry in entries]
            info = os.fstat(handle)  # after the listing: untouched until now, so the names are those of the start
        except OSError:
            self.unsure.add(folder)
            return []
        finally:
            os.close(handle)
        if max(info.st_mtime_ns, info.st_ctime_ns) > self._started_at:
            self.unsure.add(folder)
        else:
            has_room = len(found) <= _MAX_FOLDER_NAMES and self._n_names + len(found) <= _MAX_NAMES
            self._n_names += len(found) if has_room else 0
            names = frozenset(name for name, _ in found) if has_room else None
            self._notes[folder] = FolderNote((info.st_dev, info.st_ino), (info.st_mtime_ns, info.st_ctime_ns), names)
        is_in_git = ".git" in folder.split(os.sep)
        skipped = _SKIP_IN_GIT if is_in_git else _SKIP
        inside = [os.path.join(folder, name) for name, is_folder in found
                  if is_folder and name not in skipped and not name.startswith(CODE_PREFIX)]  # fmt: skip
        return [path for path in inside if is_in_git or not is_environment(path)]


def list_missing_names(folder: str, note: FolderNote) -> Iterable[str]:
    """The names it held at the start that are not there now."""
    if note.names is None:
        return []
    try:
        return note.names.difference(os.listdir(folder))
    except OSError:
        return note.names


def _list_settings_folders() -> list[str]:
    """Where git keeps the person's own settings, each folder above them that may have been made since included."""
    home = os.path.realpath(os.path.expanduser("~"))
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return [home, *(os.path.realpath(path) for path in (config, os.path.join(config, "git")) if os.path.isdir(path))]
