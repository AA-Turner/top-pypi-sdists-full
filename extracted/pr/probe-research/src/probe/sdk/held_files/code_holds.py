"""CodeHolds: one repository's changed files that a check found, held back or let through (`FileHolds` decides)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .held_files import KEPT_BY_REASON, FileHolds, HeldFile, make_kept_meta

if TYPE_CHECKING:
    from ..capture.code import AllowList

#: `how` in the snapshot row's `allowed`: the file's line in `.probeallow` or the clone's private list.
_ALLOWED_BY_FILE = ".probeallow"
#: Why such a file is sent, whatever the run's own reason for others says.
PINNED_WHY = "`.probeallow` or `.git/info/probeallow` pins the bytes"


class CodeHolds:
    """A `.probeallow` line that pins the file's bytes lets it through whatever held it, and so does the run's
    keep-secrets reason. A line of the clone's private list covers the file as it is now, never what the change removes:
    another worktree can have the same bytes on another base."""

    def __init__(self, allow_list: AllowList | None, holds: FileHolds) -> None:
        self._allow_list = allow_list
        self._holds = holds
        self._pinned: list[HeldFile] = []
        self._allowed: dict[str, dict[str, Any]] = {}
        #: The snapshot row's `skipped` entries.
        self.held: list[dict[str, Any]] = []

    @property
    def is_keeping(self) -> bool:
        """Does the run keep secrets?"""
        return self._holds.why is not None

    @property
    def allowed(self) -> list[dict[str, Any]]:
        """The snapshot row's `allowed` entries, a file once."""
        return list(self._allowed.values())

    def should_hold(
        self, found: HeldFile, path: str, *, read_sha256: Callable[[], str | None], is_tracked: bool
    ) -> bool:
        """``path``: the file's own, where ``found`` has the one that is shown. ``read_sha256``: of its bytes, None when
        it has none; asked only for a file `.probeallow` names."""
        is_named = self._allow_list is not None and self._allow_list.has_path(path)
        sha256 = read_sha256() if is_named else None
        is_same = sha256 is not None and self._allow_list.is_allowed(path, sha256)
        is_pinned = is_same and self._allow_list.is_allowed(path, sha256, is_in_removed=found.is_in_removed)
        if not is_pinned and self._holds.should_hold(found):
            self.held.append({
                **found.to_record(), **({"tracked": True} if is_tracked else {}),
                **({"allowed_earlier": True} if is_named and not is_same else {}),  # its line pins other bytes
            })  # fmt: skip
            return True
        if is_pinned:
            self._pinned.append(found)
        record = {key: value for key, value in found.to_record().items() if key in ("found_in", "rules", "lines")}
        how = _ALLOWED_BY_FILE if is_pinned else KEPT_BY_REASON
        self._allowed[path] = {**self._allowed.get(path, {}), "path": path, **record, "how": how}
        return False

    def build_kept_meta(self) -> dict[str, Any] | None:
        """The diff's `meta.kept` when a held file is in it: why, and what had held it."""
        found = [*self._holds.kept, *self._pinned]
        if not found:
            return None
        why = self._holds.why or PINNED_WHY
        return make_kept_meta(why, [rule for held in found for rule in held.rule_names])
