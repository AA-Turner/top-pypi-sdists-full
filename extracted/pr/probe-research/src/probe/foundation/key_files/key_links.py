"""The places under a home folder that hold its logins and keys, and whether a file is a key file under a second name
(a hard link, which no path rule sees)."""

from __future__ import annotations

import os
import stat
import threading
import time
from contextlib import contextmanager
from typing import Callable, Iterator, Sequence

from probe.foundation.key_files.key_files import KeyFileKind, get_key_file_kind

#: Relative to the home, one file each: tools' logins, the coding agents' own and the GitHub CLI's (daemon-jail D11).
_HOME_KEY_FILES = (
    ".netrc", ".pgpass", ".git-credentials", ".docker/config.json", ".claude/.credentials.json", ".codex/auth.json",
    ".config/gh/hosts.yml",
)  # fmt: skip
_HOME_KEY_FOLDERS = (".ssh", ".aws", ".gnupg", ".config/gcloud", ".kube", ".docker", ".config/probe")
HOME_KEY_PLACES = (*_HOME_KEY_FOLDERS, *_HOME_KEY_FILES)
#: How many files are looked at in the home's places, and in the folders given: a login tool keeps logs and caches
#: beside its key (9,000 on one machine).
_MAX_LOOKED_AT = 200_000
#: How long one search of the home's places, and one of the folders given, may take (seconds).
MAX_HOME_SEARCH_S = 30.0
MAX_FOLDER_SEARCH_S = 10.0
#: A list older than this (seconds) is made again by the next check that needs it.
MAX_LIST_AGE_S = 600.0
#: How often (seconds) a check that waits for another search asks whether it should stop.
_STOP_POLL_S = 0.2

_Identity = tuple[int, int]  # a file's device and inode: the same for each of its names
ShouldStop = Callable[[], bool]


#: What the agent reads when `KeySearchStopped` ended its check.
NOT_CHECKED_YET = ("whether a file here is a key was not checked yet: the search for key files stopped before its end. "
                   "Run it again: the search goes on from there.")


class KeySearchStopped(Exception):
    """Not an answer: the search was stopped, or another one held it too long, so whether the file is a key is not
    known. The next check goes on with the search."""

    def __init__(self) -> None:
        super().__init__(NOT_CHECKED_YET)


def should_not_stop() -> bool:
    return False


class KeyLinks:
    """Which files are key files under any of their names: the home's own keys, and those named like one in `folders`.
    Make one of these per command: what it read once is its answer to the end.
    `lists`: a chat's, shared by its commands; without them each list is made for this command.
    `most_in_folders`: how many files of `folders` are looked at.
    `should_stop`: asked before each folder and file of a search; True ends it (`KeySearchStopped`)."""

    def __init__(self, home: str, folders: Sequence[str] = (), *, most_in_folders: int | None = None,
                 lists: KeyLists | None = None, should_stop: ShouldStop = should_not_stop) -> None:
        self._lists = lists or KeyLists(home, most_in_folders=most_in_folders)
        self._home, self._folders, self.should_stop = home, folders, should_stop
        # Not `cached_property`: before Python 3.12 it has one lock for all chats, held during the search.
        self._is_home_read = False
        self._home_keys: frozenset[_Identity] | None = None
        self._named_keys: frozenset[_Identity] | None = None

    def copy_for(self, folders: Sequence[str]) -> KeyLinks:
        """The same for other folders."""
        return KeyLinks(self._home, folders, lists=self._lists, should_stop=self.should_stop)

    def raise_if_stopped(self) -> None:
        if self.should_stop():
            raise KeySearchStopped

    def has(self, info: os.stat_result) -> bool:
        """Is the file with this stat a key file's second name? A list of the home's that could not be finished says
        yes to all. Raises `KeySearchStopped` when it is not known yet."""
        if not stat.S_ISREG(info.st_mode) or info.st_nlink < 2:
            return False
        identity = (info.st_dev, info.st_ino)
        if not self._is_home_read:
            self._home_keys = self._lists.get_home_keys(self.should_stop)
            self._is_home_read = True
        if self._home_keys is None or identity in self._home_keys:
            return True
        if self._named_keys is None:
            self._named_keys = self._lists.get_folder_keys(self._folders, self.should_stop)
        return identity in self._named_keys


class KeyLists:
    """The lists `KeyLinks` reads: the home's keys, and each folder's. Each is made when a check first needs it and
    kept MAX_LIST_AGE_S. Any thread may ask: one searches, and the others wait for its lists."""

    def __init__(self, home: str, *, most_in_folders: int | None = None) -> None:
        self._home, self._most_in_folders = home, most_in_folders
        self._search = threading.Lock()
        self._lists: dict[str | None, _KeyList] = {}  # by folder; None: the home's

    def get_home_keys(self, should_stop: ShouldStop = should_not_stop) -> frozenset[_Identity] | None:
        """None: not finished."""
        keys = self._get_done(None)
        if keys is None:
            with self._hold_search(should_stop):
                keys = self._get_done(None) or self._fill(
                    None, _HomeKeyList, self._home, _Budget(_MAX_LOOKED_AT, MAX_HOME_SEARCH_S), should_stop)
        return frozenset(keys.found) if keys.is_whole else None

    def get_folder_keys(self, folders: Sequence[str], should_stop: ShouldStop = should_not_stop) -> frozenset[_Identity]:
        """The files in `folders` with a key file's name. Past the limits of one search the rest are unknown: a data
        folder can hold any number of files."""
        covers = [self._get_cover(folder) for folder in folders]
        if None not in covers:
            return _join_found(covers)
        with self._hold_search(should_stop):
            most = _MAX_LOOKED_AT if self._most_in_folders is None else self._most_in_folders
            budget = _Budget(most, MAX_FOLDER_SEARCH_S)
            # Joined under the lock: another search may go on with a list that is not done.
            covers = [self._get_cover(folder) or self._fill(folder, _FolderKeyList, folder, budget, should_stop)
                      for folder in folders]
            return _join_found(covers)

    @contextmanager
    def _hold_search(self, should_stop: ShouldStop = should_not_stop) -> Iterator[None]:
        # Longer than any search may take: the other one hangs on a dead disk.
        ends_at = time.monotonic() + MAX_HOME_SEARCH_S + MAX_FOLDER_SEARCH_S
        while not self._search.acquire(timeout=_STOP_POLL_S):
            if should_stop() or time.monotonic() >= ends_at:
                raise KeySearchStopped
        try:
            if should_stop():  # it ended while this one waited
                raise KeySearchStopped
            self._lists = {place: keys for place, keys in self._lists.items() if not keys.is_old()}
            yield
        finally:
            self._search.release()

    def _get_done(self, place: str | None) -> _KeyList | None:
        keys = self._lists.get(place)
        return keys if keys is not None and keys.is_done and not keys.is_old() else None

    def _get_cover(self, folder: str) -> _KeyList | None:
        """The list that holds the keys of `folder`: its own, or a whole one of a folder above it."""
        at, cover = folder, self._get_done(folder)
        while cover is None:
            above = os.path.dirname(at)
            if above == at or os.path.basename(at) == ".git":  # a walk from above leaves `.git` out
                return None
            at, cover = above, self._get_done(above)
            if cover is not None and not cover.is_whole:
                cover = None
        return cover

    def _fill(self, place: str | None, kind: type[_KeyList], folder: str, budget: _Budget,
              should_stop: ShouldStop) -> _KeyList:
        keys = self._lists.get(place)
        if keys is None or keys.is_done or keys.is_old():  # one that is not done goes on from where it was
            keys = self._lists[place] = kind(folder)
        try:
            keys.fill(budget, should_stop)
        except KeySearchStopped:
            raise
        except BaseException:  # its walk is over, so the next search would take it for whole
            del self._lists[place]
            raise
        return keys


def _join_found(lists: Sequence[_KeyList]) -> frozenset[_Identity]:
    return frozenset().union(*(keys.found for keys in lists))


class _Budget:
    """What one search may spend, over all its folders. `is_fresh`: no folder has spent of it."""

    def __init__(self, files: int, seconds: float) -> None:
        self.files_left, self._ends_at = files, time.monotonic() + seconds
        self.is_fresh = True

    def is_spent(self) -> bool:
        return self.files_left < 0 or time.monotonic() >= self._ends_at


class _KeyList:
    """The key files under one folder. `is_done`: never searched again. `is_whole`: nothing in it was left out.
    `_owed`: files counted for the folder it is at; a search that goes on from there pays for them again."""

    def __init__(self, folder: str) -> None:
        self.found: set[_Identity] = set()
        self.is_done = self.is_whole = False
        self._has_gap = False
        self._owed = 0
        self._made_at = time.monotonic()
        self._steps = self._walk(folder)

    def is_old(self) -> bool:
        return time.monotonic() - self._made_at > MAX_LIST_AGE_S

    def fill(self, budget: _Budget, should_stop: ShouldStop) -> None:
        """Search on from where the last call ended. Out of a budget it had to itself, the list is done, with a gap;
        out of what another folder left it, it is not: the next search goes on with it."""
        had_it_all, budget.is_fresh = budget.is_fresh, False
        budget.files_left -= self._owed
        while not self.is_done:
            if should_stop():
                raise KeySearchStopped
            looked_at = None
            if budget.is_spent():
                if not had_it_all:
                    return
                self._has_gap = True
            else:
                looked_at = next(self._steps, None)
            if looked_at is None:
                self.is_whole = not self._has_gap
                self.is_done = True
            else:
                budget.files_left -= looked_at

    def _walk(self, folder: str) -> Iterator[int]:
        """Puts what it finds in `found`; yields before each look, with how many files more it has counted."""
        raise NotImplementedError

    def _count(self, files: int) -> int:
        self._owed = files
        return files

    def _note_gap(self, _failed: OSError) -> None:
        self._has_gap = True


class _HomeKeyList(_KeyList):
    """Every file of the home's key places."""

    def _walk(self, home: str) -> Iterator[int]:
        try:
            for name in _HOME_KEY_FILES:
                yield self._count(1)
                self.found |= _identify(os.path.join(home, name))
            for name in _HOME_KEY_FOLDERS:
                for parent, _, names in os.walk(os.path.join(home, name), onerror=_stop_on_own_folder):
                    yield self._count(0)  # an empty folder takes time too
                    for file in names:
                        yield self._count(1)
                        self.found |= _identify(os.path.join(parent, file))
        except OSError as failed:
            self._note_gap(failed)


class _FolderKeyList(_KeyList):
    """The files under a folder that are named like a key file."""

    def _walk(self, folder: str) -> Iterator[int]:
        for parent, folders, names in os.walk(folder, onerror=self._note_gap):
            if ".git" in folders:
                folders.remove(".git")  # git's own: thousands of files, named by hash
            yield self._count(len(names))
            for name in names:
                if get_key_file_kind(name) is KeyFileKind.KEY_FILE:
                    yield 0  # counted with its folder
                    self.found |= _identify(os.path.join(parent, name))


def _identify(path: str) -> set[_Identity]:
    try:
        info = os.stat(path)
    except OSError:
        return set()  # no file there
    return {(info.st_dev, info.st_ino)}


def _stop_on_own_folder(failed: OSError) -> None:
    """A folder that can't be listed: missing is empty, and another user's holds no file this one could have linked."""
    try:
        is_own = os.stat(failed.filename).st_uid == os.getuid()
    except OSError:
        return
    if is_own and not isinstance(failed, NotADirectoryError):
        raise failed
