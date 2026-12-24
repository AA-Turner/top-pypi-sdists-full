"""HeldMembers: the files inside a held archive that look like they hold a key: name, rules and lines, never a value."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from ..keep_secrets import WITHHELD_PATH

#: Most members one record names; the rest are counted (agent feedback B8).
MEMBERS_MAX = 10
#: Most characters of a member's name shown: its end, which says which file.
_NAME_MAX_CHARS = 200
#: A longer name is no real path, and is not worth checking for a key: a fixed label stands in for it.
_NAME_READ_MAX_CHARS = 4096
#: A record's keys about members, as `to_record` writes them.
_RECORD_KEYS = ("members", "members_more", "members_unread")


@dataclass(frozen=True)
class HeldMember:
    #: As it is shown and stored: `make_member_name` was applied.
    path: str
    rules: tuple[str, ...] = ()
    lines: tuple[int, ...] = ()

    def to_record(self) -> dict[str, Any]:
        return {"path": self.path, "rules": list(self.rules), **({"lines": list(self.lines)} if self.lines else {})}


@dataclass(frozen=True)
class HeldMembers:
    """The first `MEMBERS_MAX` by name, and how many more there are."""

    named: tuple[HeldMember, ...] = ()
    more: int = 0
    #: The archive was not read to its end, so there may be others.
    is_cut_short: bool = False

    def to_record(self) -> dict[str, Any]:
        """What the archive's own record gains. A read that stopped early says so even when it named no member."""
        return {
            **({"members": [member.to_record() for member in self.named]} if self.named else {}),
            **({"members_more": self.more} if self.more else {}),
            **({"members_unread": True} if self.is_cut_short else {}),
        }


def make_member_name(name: str) -> str:
    """A member's name as it is shown: a key in it masked, anything unprintable (a line break, a byte that is not
    UTF-8) escaped, and only the end of a long one."""
    from .held_files import mask_path

    if len(name) > _NAME_READ_MAX_CHARS:
        return WITHHELD_PATH
    shown = "".join(char if char.isprintable() else char.encode("unicode_escape").decode() for char in mask_path(name))
    return shown if len(shown) <= _NAME_MAX_CHARS else f"...{shown[-_NAME_MAX_CHARS:]}"


def get_member_fields(record: dict[str, Any]) -> dict[str, Any]:
    """What a stored record says about members, for a list that shows it."""
    return {key: record[key] for key in _RECORD_KEYS if record.get(key)}


def find_archives(paths: Iterable[str], records: Iterable[dict[str, Any]]) -> list[str]:
    """The held archives ``paths`` (spellings of one path) may mean a file inside of. The more of the archive's own
    path is given, the surer: only the best matches are returned, more than one when several fit as well."""
    matches: dict[str, tuple[bool, int]] = {}
    for record in records:
        archive = str(record.get("path"))
        given = [count for path in paths if (count := _count_given(archive, record.get("members"), path)) is not None]
        if given:
            matches[archive] = max(given)
    return sorted(archive for archive, given in matches.items() if given == max(matches.values()))


def _count_given(archive: str, members: Any, path: str) -> tuple[bool, int] | None:
    """``(all of it, else how many parts)`` of the held file's path that ``path`` starts with, before the file inside: all
    (`outputs/b/runs.tar.gz/src/a.py`, whatever it holds), its last ones (`runs.tar.gz/src/a.py`), or none
    (`src/a.py`). None: it is no file of this archive that the record names."""
    from .held_files import mask_path

    parts, archive_parts = posixpath.normpath(path).split("/"), archive.split("/")
    named = {
        posixpath.normpath(str(member.get("path")))
        for member in (members if isinstance(members, list) else ()) if isinstance(member, dict)
    }
    for given in range(min(len(parts) - 1, len(archive_parts)), -1, -1):
        if given and mask_path("/".join(parts[:given])) != "/".join(archive_parts[-given:]):
            continue
        is_whole = given == len(archive_parts)
        if is_whole or posixpath.normpath(make_member_name("/".join(parts[given:]))) in named:
            return is_whole, 0 if is_whole else given
    return None
