"""CapturedRepository: one repository of a snapshot, its files at launch, its pushed base and its diff."""

from __future__ import annotations

import copy
import time
from collections.abc import Iterable
from dataclasses import replace
from typing import Any

from .....generated.code_state import (
    CHANGES_NOT_SAVED,
    DIFF_SHA256_KEY,
    NOT_CHECKED,
    NOT_PUSHED,
    NOT_TRACKED,
    REMOTE_NOT_SAVED,
    TRACKED,
)
from ....held_files import FileHolds
from ..allow_list import AllowList
from ..git_remote import get_fetchable_remote, is_folder_address, resolve_remote
from .changed_file import ADDED, MODIFIED, ChangedFile, LargeFileBudget
from .code_state import CodeState
from .file_rules import FileRules
from .launch_tree import LateFiles, LaunchTree, MadeFolders, ReadRepository, build_launch_tree, list_outside_files, write_launch_tree
from .patch_scan import PatchScanner
from .pushed_base import Pushed, PushedBase, ask_remote, find_known_base
from .repository import GitUnreadable, RepositoryPaths, RepositoryReader
from .repository_diff import DiffBuilder, RepositoryDiff, mark_folder

#: Time kept for writing the patch once the secret scan stops.
_PACK_SECONDS = 1.0
#: How long the remote's answer and the diff it changes may take, off the run's thread.
_ASK_SECONDS = 60.0
#: Why a commit whose remote is a folder counts as not pushed.
ONLY_HERE = "its remote is a folder, on this machine only: push it to one others can reach"
#: On a run whose remote `get_fetchable_remote` refuses (`http://`, `git://`, `codecommit::`).
CLONE_BY_HAND = "to restore it, clone its remote by hand: Probe fetches only from https and ssh"


class CapturedRepository:
    """The outer repository (``path`` empty), a submodule, or a clone inside it. ``parent`` holds this one."""

    #: The folder of this repository whose files were read from a copy (`hand_set/frozen_copy.py`).
    folder = ""

    def __init__(self, reader: RepositoryReader, path: str, ignore: Any, parent: CapturedRepository | None = None) -> None:
        self.reader = reader
        self.path = path
        self.parent = parent
        self.budget = LargeFileBudget(path, parent.budget if parent is not None else None)
        self._ignore = ignore
        #: The run's keep-secrets reason as it is now: a later build runs off its thread, where nobody can ask.
        self._holds = FileHolds()
        self._allow_list = _load_allow_list(reader.paths)
        self.head = reader.read_text("rev-parse", "--verify", "-q", "HEAD") or None
        self.branch = reader.read_text("symbolic-ref", "--short", "-q", "HEAD") or None
        #: Why its changes are not known, once git ran out of time for them; its commit stands.
        self.unread: str | None = None
        #: Set when its files are read after the run began.
        self.late: LateFiles | None = None
        self._forget_files()
        self.base: PushedBase | None = None
        self.diff: RepositoryDiff | None = None
        #: ``diff``'s, until `finish_diff`.
        self._builder: DiffBuilder | None = None
        self._is_starting = True
        self._scanner = PatchScanner(reader, deadline=reader.deadline - _PACK_SECONDS)

    @property
    def keep_reason(self) -> str | None:
        """Why the run keeps secrets, or None: it does not."""
        return self._holds.why

    @property
    def files_read(self) -> ReadRepository:
        """The files that run, for the rules that look at them where they are."""
        return self

    @property
    def is_dirty(self) -> bool:
        """Whether the files differ from the last commit."""
        if any(not file.is_optional for file in self.tree.left_out.values()) or self.tree.too_many or self.tree.not_in_git or not self.head:
            return True
        return self.reader.read_text("rev-parse", f"{self.head}^{{tree}}") != self.tree.oid

    @property
    def is_waiting_for_remote(self) -> bool:
        return not self.reader.is_fenced and self.head is not None and self.base is not None and self.base.is_open

    def find_base(self) -> None:
        """The base this machine knows. No network, and before any file is read: with it alone the run names a commit."""
        if self.base is None or self.base.pushed is Pushed.UNREAD:
            self.base = find_known_base(self.reader, self.head, self._resolve_remote)

    def read_changes(self, *, new_file_folder: str | None, include: Iterable[str] = ()) -> None:
        """The launch tree, unless it was written before the time ran out, and the diff from the base to it."""
        if not self.tree.oid:
            self.tree = build_launch_tree(self.reader, self.rules, new_file_folder=new_file_folder, include=include,
                                          budget=self.budget, late=self.late)  # fmt: skip
            self._outside = list_outside_files(self.reader, self.tree, self._ignore)
            write_launch_tree(self.reader, self.tree, self.late)
        self._use_base(self.base)

    def mark_unread(self, reason: str) -> None:
        """Git ran out of time: the commit stands, and ``reason`` is said of the changes. A launch tree already written is
        kept for `start_over`."""
        self.unread, self.diff, self._builder = reason, None, None
        if not self.tree.oid:
            self._forget_files()

    def start_over(self, deadline: float, late: LateFiles) -> CapturedRepository:
        """The same repository, commit and index as at the launch, to read its changes again off the run's thread. This one
        keeps what it says: another thread may read it."""
        again = copy.copy(self)
        again.unread, again.late, again._is_starting = None, late, True
        self.reader.deadline = deadline
        again._scanner = PatchScanner(self.reader, deadline=deadline - _PACK_SECONDS)
        self.budget.restart_time()
        if not self.tree.oid:
            self.reader.restore_index()
            again._forget_files()
        return again

    def finish_diff(self) -> None:
        """Add the large text files' patches and pack the diff: after every repository's other files, which these may never
        cost their time."""
        if self._builder is not None:
            self._builder.finish()
        self._builder, self._is_starting = None, False

    def ask_remote(self) -> None:
        if self.head is None or self.base is None or not self.is_waiting_for_remote:
            return
        self.reader.deadline = time.monotonic() + _ASK_SECONDS
        self._scanner = PatchScanner(self.reader, deadline=self.reader.deadline)
        try:
            self.budget.restart_time()
            self._use_base(ask_remote(self.reader, self.head, self.base))
        except GitUnreadable:
            pass  # the base and diff read at launch stand, together

    def load_remote(self) -> str | None:
        """The remote a snapshot of this repository names first."""
        names = self.reader.list_remotes()
        return self._resolve_remote(self.reader.read_remote_url(names[0])) if names else None

    def build_state(self) -> CodeState:
        """What stops a rebuild of the whole repository; one file left out is the snapshot's to weigh."""
        base, diff = self.base, self.diff
        if self.tree.not_in_git:
            return CodeState(NOT_TRACKED, self._place(self.tree.not_in_git))
        missing = self.unread or self.tree.too_many or (diff.too_large if diff is not None else None)
        if base is None or base.pushed in (Pushed.NOT_PUSHED, Pushed.UNSEEN):
            reasons = [base.reason if base is not None else None, missing]
            is_checked = base is None or base.pushed is Pushed.NOT_PUSHED
            return CodeState(NOT_PUSHED, self._place("; ".join(filter(None, reasons))), is_checked)
        is_checked = base.pushed is Pushed.PUSHED
        if base.pushed is Pushed.UNREAD:  # then nothing else was read, its remote's address maybe neither
            return CodeState(CHANGES_NOT_SAVED, self._place(missing or ""), is_checked)
        if base.remote is None:  # a restore would have nowhere to fetch the commit from
            return CodeState(NOT_CHECKED, self._place(REMOTE_NOT_SAVED), False)
        is_fetchable = get_fetchable_remote(base.remote) is not None
        if not is_fetchable and is_folder_address(base.remote):
            return CodeState(NOT_PUSHED, self._place("; ".join(filter(None, [ONLY_HERE, missing]))), is_checked)
        if missing:
            return CodeState(CHANGES_NOT_SAVED, self._place(missing), is_checked)
        return CodeState(TRACKED, None if is_fetchable else self._place(CLONE_BY_HAND), is_checked)

    def build_record(self) -> dict[str, Any]:
        packed = self.diff.packed if self.diff is not None else None
        return {
            "remote": self.base.remote if self.base is not None else None,
            "base_commit": self.base.commit if self.base is not None else None,
            "head": self.head,
            DIFF_SHA256_KEY: packed.sha256 if packed is not None else None,
        }  # fmt: skip

    def list_names(self) -> list[str]:
        folder = self.reader.paths.folder
        where = ["--", folder] if folder and not self.path else []
        return self.reader.list_paths("ls-tree", "-r", "--name-only", "-z", self.tree.oid, *where)

    def list_held(self) -> list[dict[str, Any]]:
        entries = [*(self.diff.held if self.diff is not None else ()), *self.rules.report()[0]]
        return mark_folder(entries, self.path) if self.path else entries

    def list_allowed(self) -> list[dict[str, Any]]:
        entries = self.diff.allowed if self.diff is not None else []
        return mark_folder(entries, self.path) if self.path else list(entries)

    def list_changed_files(self) -> list[ChangedFile]:
        if self.unread is not None:
            return [ChangedFile(self.path or ".", MODIFIED, not_saved=self.unread)]
        files = [*(self.diff.changed_files if self.diff is not None else self.tree.left_out.values()), *self._outside]
        too_large = self.diff.too_large if self.diff is not None else None
        wide = [file.not_saved for file in files if file.path == "."] + [self.tree.too_many, too_large]
        if any(wide):  # what says it of the whole repository, as one entry
            files = [file for file in files if file.path != "."]
            files.append(ChangedFile(".", MODIFIED if too_large else ADDED, not_saved="; ".join(filter(None, wide))))
        return [file.place_in_folder(self.path) for file in files] if self.path else files

    def drop_diff(self, reason: str) -> None:
        """Keep the commit and the names of what changed, and say why no more."""
        if self.diff is not None and self.diff.packed is not None:
            self.diff.packed, self.diff.too_large = None, reason

    def close(self) -> None:
        """Delete the temporary folder and let go of the diff's bytes: the run lives for days, its hash and size stay."""
        self.reader.close()
        if self.diff is not None and self.diff.packed is not None:
            self.diff.packed = replace(self.diff.packed, data=b"")

    def _forget_files(self) -> None:
        root = self.reader.paths.root
        self.tree = LaunchTree("", MadeFolders(root, set))
        self.rules = FileRules(root, ignore=self._ignore, allow_list=self._allow_list, is_keeping=self._holds.why is not None)
        self._outside: list[ChangedFile] = []

    def _use_base(self, base: PushedBase) -> None:
        """Set the base and build the diff from it to the launch-time files, together (D81). With no files read there is
        only a base."""
        if self.unread is None and base.commit is not None and (self.base is None or self.base.commit != base.commit or self.diff is None):
            builder = DiffBuilder(
                self.reader, self.tree, self.rules, base.commit, self._scanner, self._holds.start_over(), self.budget
            )
            diff = builder.build()
            if not self._is_starting:  # another thread may read this: never half a diff
                builder.finish()
            self.diff, self._builder = diff, builder if self._is_starting else None
        self.base = base

    def _resolve_remote(self, url: str | None) -> str | None:
        return resolve_remote(url, self.reader.paths.root, self.parent.load_remote if self.parent is not None else lambda: None)

    def _place(self, reason: str) -> str | None:
        """The reason with this repository's folder in front, when it is not the outer one."""
        return ": ".join(filter(None, [self.path, reason])) or None


def _load_allow_list(paths: RepositoryPaths) -> AllowList | None:
    """`.probeallow` at the repository's root and the clone's private list, or None when they cannot be read: held files
    stay held."""
    try:
        return AllowList.load(paths.root, should_use_git=False, common_dir=paths.common_dir)
    except Exception:  # noqa: BLE001 -- it may never cost a capture
        return None
