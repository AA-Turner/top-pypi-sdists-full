"""FileRules: which files a code snapshot leaves out by their name or place (keys, caches, Probe's own files)."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from .....generated.code_state import NOT_CHECKABLE, NOT_CHECKED_IN_TIME, POSSIBLE_KEY
from ....held_files import HeldFile, HoldCause, mask_path
from ....recording_rules import recording_rules
from ... import owndirs
from ..allow_list import AllowList
from ..code import (
    TaggedCaches,
    _Ignored,
    _in_secret_dir,
    _printable,
    _skip_reason,
    _tracked_skip_reason,
    _utf8_clean,
    is_inside_tree,
)
from ..content_gate import SCAN_BUDGET_REASON

SECRET = "secret"
GENERATED = "generated"
#: Names no record or patch can hold.
UNFIT_NAMES = frozenset({"outside_tree", "non_utf8_name"})
#: A rule's stored reason, in the words a changed file is listed with.
NOT_SAVED_WORDS = {
    SECRET: POSSIBLE_KEY,
    "uninspectable": NOT_CHECKABLE,
    SCAN_BUDGET_REASON: NOT_CHECKED_IN_TIME,
    GENERATED: "in a cache or results folder",
    recording_rules.REASON: "in .probeignore",
    owndirs.REASON: "Probe's own file",
    "outside_tree": "its name leaves the repository",
    "non_utf8_name": "its name is not UTF-8",
}


class FileRules:
    """One capture's name rules over paths relative to ``root``. What it stops is kept in ``skipped``, a folder once."""

    def __init__(
        self, root: str, *, ignore: Any = None, allow_list: AllowList | None = None, is_keeping: bool = False
    ) -> None:
        self.root = root
        self.allow_list = allow_list
        self._is_keeping = is_keeping
        self.skipped: list[dict[str, Any]] = []
        #: Files the caller named (`include=`): `.probeignore` and cache folders do not stop them, a key's name does.
        self.included: frozenset[str] = frozenset()
        #: The folder above a new file that a tool made (`MadeFolders.find_top`): an environment, a run's results.
        self.find_made_folder: Callable[[str], str | None] = lambda path: None
        self._reported: set[str] = set()
        self._own = owndirs.current().within(os.path.realpath(root))
        self._queues = owndirs.OutboxQueues(root)  # another run's outbox, by its layout (D6)
        self._caches = TaggedCaches(root)
        self._ignored = _Ignored(ignore, root)

    def find_stop(
        self, path: str, *, is_tracked: bool, now_at: str | None = None, is_in_removed: bool = False
    ) -> str | None:
        """Why this file stays out of the snapshot, or None. A committed file is stopped by the exact key names only:
        `core/secrets.py` in git is code. ``now_at``: where a moved file is, the one to name and to allow.
        ``is_in_removed``: its change removes bytes too, which a key file's record says (`HeldFile.is_in_removed`)."""
        if not _utf8_clean(path) or not is_inside_tree(path):
            return self._report(_printable(path), "outside_tree" if _utf8_clean(path) else "non_utf8_name")
        own = self._own.top(path) if self._own is not None else None
        own = own if own is not None else self._queues.find_top(path)
        if own is not None and own.rpartition("/")[2].startswith(owndirs.CODE_PREFIX):
            return owndirs.REASON  # this capture's own folder, gone when it ends: nothing to tell
        if own is not None:
            return self._report(own, owndirs.REASON)
        is_included = path in self.included
        cache = None if is_included else self._caches.top(path) or (None if is_tracked else self.find_made_folder(path))
        if cache is not None:
            return self._report(cache, GENERATED)
        name = os.path.basename(path)
        reason = SECRET if _in_secret_dir(path) else (_tracked_skip_reason if is_tracked else _skip_reason)(name)
        is_ignored = not is_included and self._ignored.is_ignored(path)
        if reason == SECRET:
            if not is_ignored and self._is_read_anyway(path, now_at or path):
                return None
            return self._report_key_file(now_at or path, is_tracked, is_in_removed)
        if reason is not None:
            return self._report(path, reason, **({"tracked": True} if is_tracked else {}))
        return recording_rules.REASON if not is_included and self._ignored.path(path) else None

    def is_name_held(self, path: str, *, is_tracked: bool) -> bool:
        """Is this the name of a key file, which only `.probeallow` or the run's keep-secrets reason lets through?"""
        name = os.path.basename(path)
        return _in_secret_dir(path) or (_tracked_skip_reason if is_tracked else _skip_reason)(name) == SECRET

    def mark_in_removed(self, path: str) -> None:
        """A key file reported as a new one, untracked now, that the base commit has: allowed, its bytes there go too."""
        for entry in self.skipped:
            if entry["path"] == mask_path(path):
                entry["in_removed"] = True

    def skip_folder(self, path: str, reason: str) -> None:
        """A folder whose files are not looked at: named once."""
        self._report(path, reason)

    def report(self) -> tuple[list[dict[str, Any]], int]:
        """What was left out, and how many paths `.probeignore` excluded (the list names the first of them)."""
        ignored = self._ignored.report([])
        return [*self.skipped, *ignored], self._ignored.count

    def _is_read_anyway(self, path: str, now_at: str) -> bool:
        """Is a key file read, and maybe released? When `.probeallow` names it, or the run keeps secrets (never a key
        folder's file: nobody wrote those for a run)."""
        is_named = self.allow_list is not None and self.allow_list.has_path(now_at)
        return is_named or (self._is_keeping and not _in_secret_dir(path) and not _in_secret_dir(now_at))

    def _report_key_file(self, path: str, is_tracked: bool, is_in_removed: bool) -> str:
        """With its size, which `allow-file` compares: a file held by its name is never read."""
        try:
            size = os.lstat(os.path.join(self.root, path)).st_size
        except OSError:
            size = None
        record = HeldFile(mask_path(path), HoldCause.NAME, size=size, is_in_removed=is_in_removed).to_record()
        return self._report(record.pop("path"), record.pop("reason"), **record, **({"tracked": True} if is_tracked else {}))

    def _report(self, path: str, reason: str, **extra: Any) -> str:
        if path not in self._reported:
            self._reported.add(path)
            self.skipped.append({"path": path, "reason": reason, **extra})
        return reason
