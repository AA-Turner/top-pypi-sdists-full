"""LateChanges: what a second read leaves out of the launch tree because it may not be what was there at the start.

Every path is checked twice: before git reads it, which spares the reading, and after, for an edit made meanwhile."""

from __future__ import annotations

import os
from collections.abc import Collection, Iterable

from .......generated.code_state import CHANGED_AFTER_START
from ....code import SKIP_GENERATED_DIRS
from ...changed_file import ADDED, MAX_NAMED_ALIKE, MODIFIED, ChangedFile, describe_file_on_disk
from ...file_rules import FileRules
from ...repository import GitUnreadable, RepositoryReader
from ..file_kinds import is_code_or_config
from .folder_notes import list_missing_names
from ..index_writer import join_nul, remove_files, restore_entries
from .late import LateFiles
from ..made_files import MadeFolders
from ..working_files import InnerRepositories, TrackedFiles

#: Settings with which git looks at less of a file's stat than its times say.
_TIME_BLIND = frozenset({"core.trustctime\nfalse", "core.checkstat\nminimal"})
_IGNORE_FILE, _ATTRIBUTES_FILE = ".gitignore", ".gitattributes"


class LateChanges:
    """Of one repository. ``left_out`` is its launch tree's: each late file is named there, and none is stored.
    Nothing of an inner repository or of a folder a tool made is this one's to judge."""

    def __init__(
        self, reader: RepositoryReader, late: LateFiles, left_out: dict[str, ChangedFile], *,
        inner: InnerRepositories, made: MadeFolders, is_index_known: bool,
    ) -> None:  # fmt: skip
        self._reader = reader
        self._late = late
        self._left_out = left_out
        self._inner = inner
        self._made = made
        self._is_index_known = is_index_known
        self._shown_root = reader.paths.root
        self._root = os.path.realpath(self._shown_root)
        #: Folders (`""`: the root) below which nobody can say which files git ignored at the start.
        self._unsure_folders: set[str] = set()
        #: Late files git does not track, named or not: `list_unsaved_in_use` asks for those the command names.
        self.new_paths: set[str] = set()
        self._checked: set[str] = set()
        #: Of ``new_paths``, how many the run may need that ``left_out`` has no room for.
        self._n_unnamed = 0

    def find_changed_settings(self) -> None:
        """What git ignored at the start is not known below a changed `.gitignore`. `GitUnreadable` when what decides how git
        reads a file changed: then no file is sure."""
        self._late.look_again(self._root, *map(os.path.realpath, (self._reader.paths.git_dir, self._reader.paths.common_dir)))
        for path in self._list_settings_files():
            if not self._late.is_setting_same(path):
                raise self._build_unsure()
        for path in self._list_ignore_files():
            if not self._late.is_setting_same(path):
                self._unsure_folders.add("")
                self._leave_out(".", ADDED, f"what git ignores {CHANGED_AFTER_START}")
        for folder, note in self._late.notes.list_under(self._root):
            place = self._get_path(folder)
            if ".git" in place.split("/") or self._is_elsewhere(self._join(place, _IGNORE_FILE)):
                continue
            for name in (_IGNORE_FILE, _ATTRIBUTES_FILE):
                full = os.path.join(folder, name)
                may_be_there = note.names is None or name in note.names or (folder in self._late.touched and os.path.lexists(full))
                if not may_be_there or self._late.is_same(full):
                    continue
                if name == _ATTRIBUTES_FILE:
                    raise self._build_unsure()
                self._unsure_folders.add(place)
                self._leave_out(self._join(place, name), ADDED)

    def drop_changed(self, changed: list[str], tracked: TrackedFiles) -> list[str]:
        """``changed`` without the late files. One that changed since reads as unchanged when git last wrote the index later
        still, and is named too."""
        self._checked.update(changed)
        found = {path for path in changed if not self._is_same(path)}
        found |= {path for path in self._inner.absent if not self._is_same(f"{path}/.git")}  # checked out at the start
        if not self._is_index_known:
            found |= {path for path in tracked.paths.difference(changed) if not self._is_same(path)}
        for path in sorted(found):
            self._leave_out(path, MODIFIED)
        return [path for path in changed if path not in found]

    def drop_new(self, new: list[str]) -> list[str]:
        """``new`` without the late files."""
        self._checked.update(new)
        found = [path for path in new if not self._is_new_same(path)]
        self._leave_out_new(found)
        dropped = set(found)
        return [path for path in new if path not in dropped]

    def drop_clones(self, clones: list[str]) -> list[str]:
        """``clones`` without those the run made."""
        return [path for path in clones if not self._late.was_absent(os.path.join(self._root, path))]

    def report_lost(self, tracked: Collection[str], rules: FileRules, folder: str | None) -> None:
        """Name the new files of the launch ``folder`` that are gone since, and the folders whose files at the start nobody
        knows."""
        if folder is None:
            return
        notes, start = self._late.notes, os.path.join(self._root, folder) if folder else self._root
        lost = [
            self._get_path(os.path.join(place, name))
            for place, note in notes.list_under(start) if not (os.path.isdir(place) and self._late.is_untouched(place))
            for name in list_missing_names(place, note) if name not in SKIP_GENERATED_DIRS
        ]  # fmt: skip
        lost = [path for path in lost if path not in tracked and notes.get(os.path.join(self._root, path)) is None
                and not self._is_elsewhere(path)]  # fmt: skip
        prefix = os.path.join(start, "")
        no_names = [place for place, note in notes.list_under(start) if note.names is None and not self._late.is_untouched(place)]
        unknown = [self._get_path(place) or "." for place in [*notes.unsure, *no_names]
                   if (place == start or place.startswith(prefix)) and not self._late.was_absent(place)]  # fmt: skip
        unknown = [path for path in unknown if not self._is_elsewhere(f"{path}/x")]
        unknown += [] if notes.is_whole else [folder or "."]
        shown = self._drop_ignored([path for path in [*lost, *unknown] if ".git" not in path.split("/")], rules)
        self._leave_out_new([path for path in lost if path in shown])
        for path in unknown:
            if path in shown or path == ".":
                self._leave_out(path, ADDED)

    def settle(self, new_paths: Collection[str]) -> set[str]:
        """After git has read: take out of our index every path it read that has changed by now, and name it.
        ``new_paths``: those git does not track. Returns them. `GitUnreadable` when the clock turned out to be slow."""
        self.find_changed_settings()
        found = {path for path in self._checked - self._left_out.keys() - self.new_paths
                 if not (self._is_new_same(path) if path in new_paths else self._is_same(path))}  # fmt: skip
        new = sorted(found.intersection(new_paths))
        old = sorted(found.difference(new_paths))
        self._leave_out_new(new)
        for path in old:
            self._leave_out(path, MODIFIED)
        remove_files(self._reader, new)
        restore_entries(self._reader, old)
        if self._late.is_clock_slow:
            raise self._build_unsure()
        return found

    def _build_unsure(self) -> GitUnreadable:
        """Why no file is sure."""
        what = "the disk's clock is behind: files may have" if self._late.is_clock_slow else "git's settings"
        return GitUnreadable(f"{what} {CHANGED_AFTER_START}")

    def _is_elsewhere(self, path: str) -> bool:
        is_inner = self._inner.find_owner(path) is not None or any(_is_under(path, folder) for folder in self._inner.absent)
        return is_inner or self._made.find_top(path) is not None

    def _is_same(self, path: str) -> bool:
        return self._late.is_same(os.path.join(self._root, path))

    def _is_new_same(self, path: str) -> bool:
        if self._unsure_folders and any(_is_under(path, folder) for folder in self._unsure_folders):
            return False
        return self._is_same(path)

    def _leave_out(self, path: str, status: str, reason: str = CHANGED_AFTER_START, *, is_optional: bool = False) -> None:
        self._left_out[path] = describe_file_on_disk(self._shown_root, path, status, reason, is_optional=is_optional)

    def _leave_out_new(self, paths: Iterable[str]) -> None:
        """The run's code is whole without a file that was not there at the start, and without one that is neither code nor
        a config, unless the command names it (`list_unsaved_in_use`)."""
        found = {path: self._late.was_absent(os.path.join(self._root, path)) or not is_code_or_config(path) for path in paths}
        self.new_paths.update(found)
        named = sorted(found, key=lambda path: (found[path], path))
        for path in named[:MAX_NAMED_ALIKE]:
            self._leave_out(path, ADDED, is_optional=found[path])
        self._n_unnamed += sum(1 for path in named[MAX_NAMED_ALIKE:] if not found[path])
        if self._n_unnamed:
            self._leave_out(".", ADDED, f"{self._n_unnamed:,} more files {CHANGED_AFTER_START}")

    def _drop_ignored(self, paths: list[str], rules: FileRules) -> set[str]:
        kept = [path for path in paths if path == "." or rules.find_stop(path, is_tracked=False) is None]
        if not kept:
            return set()
        asked = join_nul(path for path in kept if path != ".")
        try:
            ignored = self._reader.run("check-ignore", "-z", "--stdin", "--no-index", stdin=asked, ok=(0, 1), is_literal=False)
        except GitUnreadable as exc:
            if exc.is_timeout:
                raise
            return set(kept)  # git refuses a path behind a link
        return set(kept).difference(os.fsdecode(path) for path in ignored.split(b"\0") if path)

    def _list_settings_files(self) -> list[str]:
        """Each config file git reads here, and those that may say how it reads a file (`filter`, `text`)."""
        paths, home = self._reader.paths, os.path.expanduser("~")
        # A sandboxed caller's reader holds its own copy of these.
        listed = [] if self._reader.is_fenced else self._reader.list_paths("config", "--list", "--show-origin", "-z")
        if _TIME_BLIND.intersection(value.lower() for value in listed):
            self._is_index_known = False  # git may take an edit for none
        origins = {value.removeprefix("file:") for value in listed if value.startswith("file:")}
        attributes = self._reader.read_text("config", "--type=path", "--get", "core.attributesFile")
        found = [*(os.path.join(self._root, path) for path in origins), os.path.join(home, ".gitconfig"),
                 _get_person_file("config"), attributes or _get_person_file("attributes"),
                 os.path.join(paths.common_dir, "config"), os.path.join(paths.common_dir, "info", "attributes")]  # fmt: skip
        return self._list_real(found)

    def _list_ignore_files(self) -> list[str]:
        own = self._reader.read_text("config", "--type=path", "--get", "core.excludesFile")
        return self._list_real([own or _get_person_file("ignore"), os.path.join(self._reader.paths.common_dir, "info", "exclude")])

    def _list_real(self, paths: list[str]) -> list[str]:
        return list(dict.fromkeys(os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path)) for path in paths))

    def _get_path(self, full: str) -> str:
        place = os.path.relpath(full, self._root).replace(os.sep, "/")
        return "" if place == "." else place

    @staticmethod
    def _join(folder: str, name: str) -> str:
        return f"{folder}/{name}" if folder else name


def _is_under(path: str, folder: str) -> bool:
    return not folder or path.startswith(f"{folder}/")


def _get_person_file(name: str) -> str:
    """Where git looks for the person's own `ignore`, `attributes` and `config` when nothing says."""
    folder = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(folder, "git", name)
