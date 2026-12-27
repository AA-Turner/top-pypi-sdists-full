"""RecordedCommitSnapshot: a run that has its commit and diff, and somebody says where that commit is now (D66, D67):
it was pushed after the run, or its changes were committed."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .....generated.code_state import (
    CHANGES_NOT_SAVED,
    CODE_STATE_KEY,
    DIFF_SHA256_KEY,
    DROPPED_REMOTE_KEY,
    GIT_UNREADABLE,
    NOT_CHECKED,
    NOT_PUSHED,
    SNAPSHOT_ID_KEY,
    SUBMODULES_KEY,
    TRACKED,
    has_only_files_left_out,
)
from ..code import SnapshotError
from ..diff.changed_file import ChangedFile, describe_missing
from ..diff.diff import CaptureOptions, CodeSnapshot, CodeState
from .git_details import GitDetails
from .remote_commit import Answer, open_remote_commit

#: Between the two parts of a reason that names both an unpushed commit and lost changes (`_Repository.build_state`).
_REASON_SEPARATOR = "; "
#: In the reason of a run that started with too many new files to save (`launch_tree.py`): no commit's tree has them.
_NEW_FILES_WORDS = " new files ("


class RecordedCommitSnapshot(CodeSnapshot):
    """Keeps the run's snapshot, id and diff; only its remote and state change. Another commit is taken only when its
    files are the recorded ones: naming any other would lose the diff that is what ran."""

    is_set_by_hand = True

    def __init__(self, options: CaptureOptions, details: GitDetails, code: dict[str, Any], row: dict[str, Any]) -> None:
        super().__init__("", options)
        self.id = str(code[SNAPSHOT_ID_KEY])
        self.details = details
        self._code, self._row = dict(code), dict(row)
        old = row.get(CODE_STATE_KEY) or {}
        self.state = CodeState(old.get("state") or TRACKED, old.get("reason"), old.get("checked"))
        self._remote = open_remote_commit(details)

    @property
    def is_waiting_for_remote(self) -> bool:
        return True

    @property
    def changed_files(self) -> list[ChangedFile]:
        return []

    def list_files(self, should_stop: Callable[[], bool] = lambda: False) -> None:
        """The record has them."""

    def ask_remotes(self) -> bool:
        """`SnapshotError`, and nothing changes, unless the commit is there and is this run's code."""
        base = str(self._code.get("base_commit") or "").lower()
        if self._options.is_fenced:
            raise SnapshotError("run this outside the sandbox: it asks the repository for the commit")
        answer, named = self._remote.fetch(), self.details.commit
        if answer is Answer.MISSING:
            raise SnapshotError(f"{self._remote.reason}. Nothing was changed: push {named}, then run this again")
        if answer is not Answer.FOUND:
            raise SnapshotError(f"{self._remote.reason}. Nothing was changed")
        is_same = named == base
        if not is_same and self._remote.tree_id != self._code.get("tree_id"):
            raise SnapshotError(
                f"this run's code is recorded as commit {base[:12]} and its changes, and {named[:12]} holds other "
                f"files. Push {base[:12]}, then name it here"
            )
        self._use_commit(is_same)
        return True

    def _use_commit(self, is_same: bool) -> None:
        self._code.update({"remote": self.details.repo, DROPPED_REMOTE_KEY: None})
        self.state = self._find_other_trouble(is_same) or CodeState(TRACKED, None, True)
        if not is_same:  # the commit holds the changes: there is no diff any more
            self._code.update({"base_commit": self.details.commit, DIFF_SHA256_KEY: None})
            self._code["changed_files"] = [file for file in self._code.get("changed_files") or [] if file.get("not_saved")]

    def _find_other_trouble(self, is_same: bool) -> CodeState | None:
        """What this commit does not fix: a submodule of its own, or changes that were never saved. A state names one
        trouble only, so behind one of the outer repository's a submodule's may hide."""
        state, reason = self.state, self.state.reason or ""
        if state.state == TRACKED:
            return None
        modules = [module for module in self._code.get(SUBMODULES_KEY) or [] if module.get("path")]
        is_of_submodule = any(reason.startswith(f"{module['path']}: ") for module in modules)
        found = state if is_of_submodule or state.state == GIT_UNREADABLE else self._find_submodule_trouble(modules)
        if found is not None:
            self.is_set_by_hand = False  # what fixes it is the submodule, not this command
            return found
        lost = reason if state.state == CHANGES_NOT_SAVED else reason.partition(_REASON_SEPARATOR)[2]
        files = [ChangedFile.from_record(file) for file in self._code.get("changed_files") or [] if isinstance(file, dict)]
        if left_out := [file for file in files if file.is_missing]:
            return CodeState(CHANGES_NOT_SAVED, describe_missing(left_out), True)  # no commit with this tree has them
        if state.state == CHANGES_NOT_SAVED and has_only_files_left_out(self._code):
            return None  # an older client called data left out for its size a missing change
        if not is_same and _NEW_FILES_WORDS not in lost:
            return None  # the commit has what the diff did not
        return CodeState(CHANGES_NOT_SAVED, lost or None, True) if lost or state.state == CHANGES_NOT_SAVED else None

    def _find_submodule_trouble(self, modules: list[dict[str, Any]]) -> CodeState | None:
        changed = [str(file.get("path")) for file in self._code.get("changed_files") or [] if not file.get("not_saved")]
        for module in modules:
            path = module["path"]
            answer, reason = _ask_submodule(module.get("remote"), module.get("base_commit"))
            if answer is Answer.MISSING:
                return CodeState(NOT_PUSHED, f"{path}: {reason}", True)
            if answer not in (Answer.FOUND, Answer.NO_FOLDER):
                return CodeState(NOT_CHECKED, f"{path}: {reason}", False)
            if not module.get(DIFF_SHA256_KEY) and any(name.startswith(f"{path}/") for name in changed):
                return CodeState(CHANGES_NOT_SAVED, f"{path}: its changes were not saved", True)
        return None

    def build_record_code(self) -> dict[str, Any]:
        return {key: value for key, value in self._code.items() if value is not None and value != []}

    def build_row_meta(self) -> dict[str, Any]:
        named = {key: self._code.get(key) for key in ("remote", DROPPED_REMOTE_KEY, "base_commit", DIFF_SHA256_KEY, "changed_files")}
        meta = {**self._row, **named, CODE_STATE_KEY: self.state.to_meta(is_set_by_hand=self.is_set_by_hand)}
        return {key: value for key, value in meta.items() if value is not None and value != []}

    def close(self) -> None:
        if not self._remote.is_kept:
            self._remote.close()


def _ask_submodule(url: str | None, commit: str | None) -> tuple[Answer, str]:
    """Whether a submodule's recorded remote has its commit, and why not. Only an address somebody could type for a run
    is asked: this one is whatever the record says."""
    try:
        remote = open_remote_commit(GitDetails.parse(url, commit))
    except SnapshotError:
        return Answer.NONE, "its own remote is not an https or ssh address, so nobody asked it for the commit"
    try:
        return remote.fetch(), remote.reason or ""
    finally:
        if not remote.is_kept:
            remote.close()
