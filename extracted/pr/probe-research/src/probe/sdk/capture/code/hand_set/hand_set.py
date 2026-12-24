"""HandSetSnapshot: a run's code when somebody names the commit it came from (agent feedback D66, D67): the files that
ran by name and hash, and whether they are that commit's."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .....foundation.safe_warn import safe_warn
from .....generated.code_state import CHECK_PENDING, NOT_CHECKED
from ..code import SnapshotError
from ..diff.changed_file import ChangedFile
from ..diff.diff import MAX_LISTED_CHANGES, CaptureOptions, CodeSnapshot, CodeState, capture_code
from .file_check import check_files
from .frozen_copy import capture_frozen_copy
from .git_details import COMMIT_ENV, GitDetails, NamedCode, load_env_details
from .remote_commit import Answer, open_remote_commit
from .used_files import UsedFiles

_NOT_YET = CodeState(NOT_CHECKED, CHECK_PENDING, False)
_FENCED = CodeState(NOT_CHECKED, "a sandboxed agent may not ask the repository", False)


class HandSetSnapshot(CodeSnapshot):
    """Holds no diff: the commit is the code. ``files``: the list to check, and ``held`` what was kept off it; None
    until `list_files` reads the folder. ``is_named_for_run``: by whoever started or fixed this run, not by a machine's
    `PROBE_GIT_*`."""

    is_set_by_hand = True

    def __init__(
        self, folder: str, options: CaptureOptions, details: GitDetails, *, is_named_for_run: bool,
        files: list[dict[str, Any]] | None = None, is_file_list_whole: bool = True, held: list[dict[str, Any]] | None = None,
    ) -> None:  # fmt: skip
        super().__init__(folder, options)
        self.details = details
        self.files, self.is_file_list_whole, self._held = files, is_file_list_whole, held
        self._is_named_for_run = is_named_for_run
        self._is_commit_recorded = True
        self.state = _FENCED if options.is_fenced else _NOT_YET
        self._remote = open_remote_commit(details)
        self._differing: list[ChangedFile] = []

    @property
    def is_waiting_for_remote(self) -> bool:
        return self.state is _NOT_YET

    @property
    def missing_reason(self) -> str | None:
        """Why the commit or its folder is not at the repository, once it said so."""
        return self._remote.reason if self._remote.answer in (Answer.MISSING, Answer.NO_FOLDER) else None

    @property
    def held(self) -> list[dict[str, Any]]:
        return super().held if self._held is None else self._held

    @property
    def changed_files(self) -> list[ChangedFile]:
        return self._differing

    def mark_unanswered(self) -> None:
        super().mark_unanswered()
        self._is_commit_recorded = False

    def ask_remotes(self) -> bool:
        """Fetch the commit's file list (network, up to `FETCH_BUDGET_SECONDS`) and compare."""
        check = check_files(self.files, self.is_file_list_whole, self._remote, is_named_for_run=self._is_named_for_run,
                            held=self.held, used=UsedFiles(self.root, self._options.argv, self._options.loaded_files))  # fmt: skip
        self.state = check.state
        folder = self.details.path
        self._differing = [file.place_in_folder(folder) if folder else file for file in check.differing]
        return True

    def list_files(self, should_stop: Callable[[], bool] = lambda: False) -> None:
        if self.files is None:
            super().list_files(should_stop)

    def build_record_code(self) -> dict[str, Any]:
        if not self._is_commit_recorded:
            return super().build_record_code()
        changed = [file.to_record() for file in self._differing[:MAX_LISTED_CHANGES]]
        code = {
            **super().build_record_code(), "vcs": "git", "remote": self.details.repo, "base_commit": self.details.commit,
            "folder": self.details.path or None, "changed_files": changed or None,
            "changed_file_count": len(self._differing) if len(self._differing) > MAX_LISTED_CHANGES else None,
        }  # fmt: skip
        return {key: value for key, value in code.items() if value is not None}

    def close(self) -> None:
        if not self._remote.is_kept:
            self._remote.close()
        super().close()


def capture_named_code(
    cwd: str | None, options: CaptureOptions, named: NamedCode | None = None, *, is_strict: bool = False
) -> CodeSnapshot:
    """`capture_code`, with what somebody said of its git: ``named``, else the machine's `PROBE_GIT_*`. A folder whose own git has a commit keeps it, pushed or not, diff and all; ``is_strict`` then refuses
    a commit named for it instead of saying so."""
    if named is not None and named.git is not None:
        try:
            return capture_frozen_copy(cwd, options, named.git, named.commit)
        except SnapshotError as exc:
            if is_strict:
                raise
            safe_warn.warn(f"probe: --git was not used: {exc}")
            return capture_code(cwd, options)
    code = capture_code(cwd, options)
    details = named.details if named is not None else load_env_details()
    if details is None:
        return code
    if not code.repositories:
        code.close()
        return HandSetSnapshot(code.root, options, details, is_named_for_run=named is not None)
    if named is None and details.commit in (code.repositories[0].head, code.build_record_code().get("base_commit")):
        return code  # the machine names what is here
    source = "the ones you named" if named is not None else f"{COMMIT_ENV}'s"
    message = f"{code.root} is in git itself, so its own commit and changes are recorded, not {source}"
    if named is not None and is_strict:
        code.close()
        raise SnapshotError(f"{message}. Leave out --repo and --commit")
    safe_warn.warn(f"probe: {message}.")
    return code
