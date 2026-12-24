"""The places under a home folder that hold its logins and keys, and whether a file is a key file under a second name
(a hard link, which no path rule sees)."""

from __future__ import annotations

import os
import stat
from functools import cached_property
from typing import Iterator, Sequence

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

_Identity = tuple[int, int]  # a file's device and inode: the same for each of its names


class KeyLinks:
    """Which files are key files under any of their names: the home's own keys, and those named like one in `folders`.
    Each list is built once, when the first file with a second name asks: make one of these per command.
    `most_in_folders`: how many files of `folders` are looked at."""

    def __init__(self, home: str, folders: Sequence[str] = (), *, most_in_folders: int | None = None) -> None:
        self._home, self._folders, self._most_in_folders = home, folders, most_in_folders

    def has(self, info: os.stat_result) -> bool:
        """Is the file with this stat a key file's second name? A list of the home's that could not be finished says
        yes to all."""
        if not stat.S_ISREG(info.st_mode) or info.st_nlink < 2:
            return False
        found = self._home_keys
        return found is None or (info.st_dev, info.st_ino) in found or (info.st_dev, info.st_ino) in self._named_keys

    @cached_property
    def _home_keys(self) -> frozenset[_Identity] | None:
        """None: not finished."""
        found = set()
        try:
            for looked_at, path in enumerate(self._find_home_files()):
                if looked_at >= _MAX_LOOKED_AT:
                    return None
                found |= _identify(path)
        except OSError:
            return None
        return frozenset(found)

    def _find_home_files(self) -> Iterator[str]:
        yield from (os.path.join(self._home, name) for name in _HOME_KEY_FILES)
        for name in _HOME_KEY_FOLDERS:
            for parent, _, names in os.walk(os.path.join(self._home, name), onerror=_stop_on_own_folder):
                yield from (os.path.join(parent, file) for file in names)

    @cached_property
    def _named_keys(self) -> frozenset[_Identity]:
        """The files in `folders` with a key file's name. Past the limit the rest are unknown: a data folder can hold
        any number of files."""
        found = set()
        left = _MAX_LOOKED_AT if self._most_in_folders is None else self._most_in_folders
        for folder in self._folders:
            for parent, folders, names in os.walk(folder):
                if ".git" in folders:
                    folders.remove(".git")  # git's own: thousands of files, named by hash
                left -= len(names)
                if left < 0:
                    return frozenset(found)
                for name in names:
                    if get_key_file_kind(name) is KeyFileKind.KEY_FILE:
                        found |= _identify(os.path.join(parent, name))
        return frozenset(found)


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
