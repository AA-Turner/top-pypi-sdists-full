"""CodeSnapshot: the code a run started from, as the last pushed commit plus one compressed diff (agent feedback D61).

`capture_code` reads it on the run's thread with no network. Off that thread `read_again` reads what git had no time for
and `ask_remotes` corrects the base (D60, D81)."""

from __future__ import annotations

import copy
import fnmatch
import os
import time
import uuid
from collections import deque
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB

from .....generated.code_state import (
    CHANGED_AFTER_START,
    CHANGES_NOT_READ,
    CHANGES_NOT_SAVED,
    CODE_STATE_KEY,
    FOLDER_ID_KEY,
    GIT_UNREADABLE,
    MAX_CODE_DIFF_BYTES,
    NOT_CHECKED,
    NOT_PUSHED,
    NOT_TRACKED,
    READ_AGAIN_KEY,
    SNAPSHOT_ID_KEY,
    SUBMODULES_KEY,
    TRACKED,
    UNANSWERED_KEY,
    build_code_diff_name,
    clean_repo_path,
)
from ....held_files import HoldCause
from ....keep_secrets import is_text_kept, use_keep_reason
from ..code import LOCKFILE_NAMES, SnapshotError, _printable, _utf8_clean, make_printable
from ..verified_file import hash_file
from .captured_repository import CapturedRepository
from .changed_file import ADDED, MODIFIED, ChangedFile, describe_missing
from .code_state import NO_ANSWER, CodeState
from .file_list import list_folder_files
from .file_rules import FileRules
from .launch_tree import FolderNotes, LateFiles, build_folder_id, list_included, list_unsaved_in_use
from .pushed_base import Pushed
from .repository import TIMEOUT, GitUnreadable, RepositoryReader, open_repository

#: How long a run's start may wait for the diff; past it the run opens with its commit alone (D60, `read_again`).
OPEN_TIMEOUT_SECONDS = 10.0
#: Changed files named in one record; `changed_file_count` has the full count. One whose entry is all a restore or a
#: reader has of it (not saved, or deleted and not in the patch) is always named.
MAX_LISTED_CHANGES = 5_000
#: The snapshot row's newline-joined path list is what search matches a run's code on, and every read of the row
#: carries it.
MAX_PATHS_TEXT_BYTES = 512 * BYTES_PER_KIB
#: Clones inside the repository that it does not track: each is read like a submodule, up to this many.
MAX_UNTRACKED_REPOSITORIES = 20
#: Of the time there is, kept from the inner repositories for naming what the command uses and the snapshot lacks.
LAST_SECONDS = 1.0

#: A repository inside another to read: the outer one, the folder in it, whether it is read fenced.
_InnerPlace = tuple[CapturedRepository, str, bool]


@dataclass(frozen=True)
class StoredDiff:
    """One `code_diff` upload; ``submodule_path`` None for the repository's own."""

    name: str
    data: bytes
    sha256: str
    #: Of ``data``, which is empty once the snapshot is closed.
    size_bytes: int
    submodule_path: str | None = None
    #: `meta.kept` of the upload: a file a check found is in it, and why it may go.
    kept: dict[str, Any] | None = None


@dataclass(frozen=True)
class CaptureOptions:
    """What the caller asked of one snapshot."""

    include: Sequence[str] = ()
    #: `.probeignore` and `ignore=` (`recording_rules.IgnoreRules`).
    ignore: Any = None
    #: The command this run starts: a file it names that git ignores is listed as not saved (D69).
    argv: Sequence[str] = ()
    #: The source files this process has imported (`list_loaded_files`), judged like those the command names.
    loaded_files: Sequence[str] = ()
    is_fenced: bool = False
    timeout: float = OPEN_TIMEOUT_SECONDS
    #: When the run began (nanoseconds since the epoch), for a snapshot taken later: a file that may have changed since is
    #: named, never stored (`LateFiles`). None: now.
    since: int | None = None


class CodeSnapshot:
    """One snapshot of one folder. Close it: it holds a temporary folder with the launch-time files."""

    #: Somebody named its repository (`hand_set/`); else it was read where the run started.
    is_set_by_hand = False
    #: What is said of an inner repository whose folder is none.
    _no_repository = "its .git folder is not a git repository"

    def __init__(self, folder: str, options: CaptureOptions) -> None:
        self.id = str(uuid.uuid4())
        self.root = folder
        self.folder_id = build_folder_id(folder)
        self.state = CodeState(NOT_TRACKED)
        self.git_error: str | None = None
        #: The repository the folder is in, then the ones inside it. Empty when no code is recorded.
        self.repositories: list[CapturedRepository] = []
        #: A folder with no code recorded: its file names, sizes and git hashes, once `list_files` ran.
        self.files: list[dict[str, Any]] | None = None
        self.is_file_list_whole = True
        self._options = options
        self._is_keeping_secrets = is_text_kept()
        self._told: set[tuple[str, str]] = set()
        self._rules: FileRules | None = None
        #: Files no repository's diff lists: named by the caller or the command, or a clone past the limit.
        self._extra_files: list[ChangedFile] = []
        #: Files the run uses that the snapshot lacks (`list_unsaved_in_use`).
        self._in_use: list[ChangedFile] = []
        self._clone_count = 0
        self._names: list[str] = []
        self._is_dirty: bool | None = None
        self._is_unanswered = False
        #: The inner repositories nothing is recorded of, each with why.
        self._unreadable: dict[str, str] = {}
        #: Those git ran out of time for, before their commit was known or after.
        self._timed_out: list[_InnerPlace] = []
        self._timeout = options.timeout
        self._started_at = options.since or time.time_ns()
        self._is_read_again = False
        self._notes = FolderNotes(folder, self._started_at)
        #: The repository the folder is in, while git has not said whether it holds a file of the folder.
        self._doubtful: CapturedRepository | None = None
        #: Set when files are read after the run began.
        self._late: LateFiles | None = None

    @property
    def diffs(self) -> list[StoredDiff]:
        """What to upload, the repository's own diff first."""
        found = []
        for repository in self.repositories:
            packed = repository.diff.packed if repository.diff is not None else None
            if packed is not None:
                path = repository.path or None
                name = build_code_diff_name(self.id, submodule_path=path)
                found.append(StoredDiff(name, packed.data, packed.sha256, packed.size_bytes, path, repository.diff.kept))
        return found

    @property
    def held(self) -> list[dict[str, Any]]:
        """Files left out as possible keys, or by a rule: the snapshot row's `skipped`."""
        entries = [entry for repository in self.repositories for entry in repository.list_held()]
        return entries if self.repositories else (self._rules.report()[0] if self._rules is not None else [])

    @property
    def allowed(self) -> list[dict[str, Any]]:
        return [entry for repository in self.repositories for entry in repository.list_allowed()]

    def take_new_holds(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The held files and those let through that nobody was told of yet: another base can add some."""
        held = [entry for entry in self.held if ("held", entry["path"]) not in self._told]
        allowed = [entry for entry in self.allowed if ("allowed", entry["path"]) not in self._told]
        self._told |= {("held", entry["path"]) for entry in held} | {("allowed", entry["path"]) for entry in allowed}
        return held, allowed

    @property
    def changed_files(self) -> list[ChangedFile]:
        """Each file that differs from its commit once, by path, as it is shown and stored: a file left out has any key
        in its path hidden, unless the run keeps secrets. What the command names wins: it says more."""
        files = self._list_own_changes()
        if self._is_keeping_secrets:
            return files
        return sorted({file.path: file for file in (file.mask_paths() for file in files)}.values(), key=lambda file: file.path)

    def _list_own_changes(self) -> list[ChangedFile]:
        """The same, with the files' own paths."""
        listed = [file for repository in self.repositories for file in repository.list_changed_files()]
        lost = [ChangedFile(_printable(place), MODIFIED, not_saved=reason, is_repository=True) for place, reason in self._unreadable.items()]
        return sorted({file.path: file for file in [*listed, *lost, *self._extra_files, *self._in_use]}.values(), key=lambda file: file.path)

    def mark_unanswered(self) -> None:
        """Probe did not say what code the run has. This then names no commit, and any code the run recorded wins over it
        (the server's `app/runs/execution/merge.py`); a run that recorded none is marked."""
        self.close()
        self.repositories, self._extra_files, self._in_use, self._is_dirty = [], [], [], None
        self._unreadable, self._doubtful = {}, None
        self._is_unanswered, self.git_error = True, None
        self.state = CodeState(NOT_CHECKED, NO_ANSWER, False)

    @property
    def is_dirty(self) -> bool | None:
        """Whether the files differ from the last commit; None when no code is recorded."""
        return self._is_dirty

    def drop_diffs(self) -> None:
        """The caller asked for no upload: the commit and the names of what changed are all that is kept."""
        for repository in self.repositories:
            repository.drop_diff("you asked not to upload them")
        if self.repositories:
            self.state = self._decide_state()

    def mark_not_stored(self, diff: StoredDiff, reason: str) -> None:
        """This diff could not be stored: its repository keeps the commit and the names of what changed."""
        for repository in self.repositories:
            if repository.path == (diff.submodule_path or ""):
                repository.drop_diff(reason)
        self.state = self._decide_state()

    @property
    def is_waiting_for_remote(self) -> bool:
        """Whether a remote's answer can still change the base."""
        return any(repository.is_waiting_for_remote for repository in self.repositories)

    def ask_remotes(self) -> bool:
        """Ask each repository's remote (network, up to half a minute each) and rebuild the diff of one whose base
        moved, from the files as they were at launch. True when anything a reader sees changed."""
        if not self.repositories:
            return False
        before = (self.state, [(repository.base, repository.diff and repository.diff.tree_id) for repository in self.repositories])
        for repository in self.repositories:
            repository.ask_remote()
        self._apply_size_limit()
        self.state = self._decide_state()
        return before != (self.state, [(r.base, r.diff and r.diff.tree_id) for r in self.repositories])

    @property
    def has_unread_changes(self) -> bool:
        """Whether git ran out of time once it knew the repository: `read_again` may still learn the changes."""
        is_unread = bool(self.repositories) and (self.repositories[0].unread is not None or bool(self._timed_out))
        return is_unread or self._doubtful is not None

    @property
    def has_late_files(self) -> bool:
        """Whether a file the run needs may have changed since it began, or nobody knows."""
        return any(CHANGED_AFTER_START in file.not_saved for file in self.changed_files if file.is_missing)

    def read_again(self, timeout: float) -> CodeSnapshot:
        """This snapshot with the changes git had no time for, for `take_over`; this one stays as it is. The files are as
        they are now, so one that may have changed since the start is named, never stored (`LateFiles`). `SnapshotError` when
        git cannot read them for another reason, or its settings changed."""
        deadline, first = time.monotonic() + timeout, self._doubtful or self.repositories[0]
        again = copy.copy(self)
        again._timeout, again._late, again._timed_out = timeout, LateFiles(self._started_at, self._notes), []
        again.repositories, again._unreadable = list(self.repositories), dict(self._unreadable)
        again._doubtful = again.git_error = None
        again._is_read_again = True
        again._extra_files = list(self._extra_files)
        waiting: list[_InnerPlace] | None = self._timed_out
        for repository in self.repositories:
            repository.reader.deadline = deadline
        if first.unread is not None:
            again.repositories, waiting = [first.start_over(deadline, again._late)], None
        self._notes.wait(timeout / 2)
        try:
            with use_keep_reason(first.keep_reason):  # nobody on this thread knows the run's
                again._read_repositories(deadline, waiting)
        except BaseException:
            ours = {id(repository.reader) for repository in [first, *self.repositories]}  # still to ask their remotes
            for repository in again.repositories:
                if id(repository.reader) not in ours:
                    repository.close()
            raise
        return again

    def take_over(self, again: CodeSnapshot) -> None:
        """Become ``again`` (`read_again`), under the same id."""
        vars(self).update(vars(again))

    def list_files(self, should_stop: Callable[[], bool] = lambda: False) -> None:
        """Name the files of a folder whose code is not recorded. Reads every file up to 1 MB: never on the run's
        thread."""
        self._rules = FileRules(self.root, ignore=self._options.ignore)
        self.files, self.is_file_list_whole = list_folder_files(self.root, self._rules, should_stop=should_stop)

    def build_record_code(self) -> dict[str, Any]:
        """The execution record's `code` section (the shape: `probe_contracts/code_state.py`)."""
        code: dict[str, Any] = {SNAPSHOT_ID_KEY: self.id, **({FOLDER_ID_KEY: self.folder_id} if self.folder_id else {})}
        if not self.repositories:
            if self.git_error:  # with no commit: a reader takes it for "git could not be read" until the row says why
                code["vcs"] = "git"
            if self._is_unanswered:
                code[UNANSWERED_KEY] = True
            if self.files is not None:
                code.update(files=self.files, is_file_list_whole=self.is_file_list_whole)
            return code
        first, *inner = self.repositories
        changed, listed = self.changed_files, self._list_record_files()
        return make_printable(_drop_empty({
            **code,
            "vcs": "git",
            **first.build_record(),
            "branch": first.branch,
            "folder": first.reader.paths.folder or None,
            "tree_id": first.diff.tree_id if first.diff is not None else None,
            "changed_files": [file.to_record() for file in listed],
            "changed_file_count": len(changed) if len(changed) > len(listed) else None,
            SUBMODULES_KEY: [
                _drop_empty({"path": repository.path, **repository.build_record(),
                             "tree_id": repository.diff.tree_id if repository.diff is not None else None})
                for repository in inner
            ],
        }))  # fmt: skip

    def _list_record_files(self) -> list[ChangedFile]:
        changed = self.changed_files
        needed = {file.path for file in changed if file.is_missing or file.is_data_reference or file.is_deleted_by_name}
        others = [file.path for file in changed if file.path not in needed][: max(0, MAX_LISTED_CHANGES - len(needed))]
        named = needed.union(others)
        return [file for file in changed if file.path in named]

    def build_row_meta(self) -> dict[str, Any]:
        """The `code_snapshot` row's meta: the record's code, so a row that lands alone still says it, plus the state."""
        held, n_probeignore = self.held, sum(repository.rules.report()[1] for repository in self.repositories)
        paths_text, is_cut = self._build_paths_text()
        code = {key: value for key, value in self.build_record_code().items() if key not in ("files", "is_file_list_whole")}
        return make_printable(_drop_empty({
            **code,
            CODE_STATE_KEY: self.state.to_meta(is_set_by_hand=self.is_set_by_hand),
            READ_AGAIN_KEY: self._is_read_again or None,
            "dirty": self._is_dirty,
            "git_error": self.git_error,
            "skipped": held,
            "allowed": self.allowed,
            "n_probeignore": n_probeignore or None,
            "n_withheld": sum(1 for entry in held if entry.get("found_in") not in (None, HoldCause.NAME)) or None,
            "paths_text": paths_text,
            "paths_text_truncated": True if is_cut else None,
        }))  # fmt: skip

    def _build_paths_text(self) -> tuple[str, bool]:
        """The names of the files that ran: the launch folder's, and what changed elsewhere in the repository."""
        if self.repositories:
            shown = self.changed_files
            hidden = {file.path for file in self._list_own_changes()} - {file.path for file in shown}
            names = ({*self._names} - hidden) | {file.path for file in shown if not file.is_optional}
        else:
            names = {file["path"] for file in self.files or ()}
        text = "\n".join(make_printable(sorted(names)))
        encoded = text.encode("utf-8", "replace")
        if len(encoded) <= MAX_PATHS_TEXT_BYTES:
            return text, False
        return encoded[:MAX_PATHS_TEXT_BYTES].decode("utf-8", "ignore").rsplit("\n", 1)[0], True

    def close(self) -> None:
        self._notes.close()
        for repository in [*self.repositories, *filter(None, [self._doubtful])]:
            repository.close()

    def capture(self) -> None:
        """Read everything on this machine. Git trouble is a state, never an error; a wrong ``include`` raises."""
        deadline = time.monotonic() + self._timeout
        self._notes.start(is_later=self._options.since is not None)
        if self._options.since is not None:
            self._notes.wait(self._timeout / 2)
            self._late = LateFiles(self._started_at, self._notes)
        try:
            first = self._open_first(deadline)
            if first is not None:
                self.repositories.append(first)
                self._read_repositories(deadline)
        except (GitUnreadable, OSError) as exc:
            self.close()
            self.repositories = []
            self.git_error = str(exc) or type(exc).__name__
            self.state = CodeState(GIT_UNREADABLE, self.git_error)
        except BaseException:
            self.close()
            raise
        finally:
            if not self.has_unread_changes:
                self._notes.close()

    def _read_repositories(self, deadline: float, waiting: list[_InnerPlace] | None = None) -> None:
        """The rules of every folder, a frozen copy's too (`hand_set/frozen_copy.py`): only how one is read is its own.
        ``waiting``: the inner repositories to read, once the outer one was."""
        first = self.repositories[0]
        if waiting is None:
            try:
                if not self._read_first(first):
                    return
                self._names, self._is_dirty = first.list_names(), first.is_dirty
            except GitUnreadable as exc:
                if not exc.is_timeout:
                    raise
                first.mark_unread(self._describe_timeout())
                if first.base is None:  # a repository above that may hold nothing of this folder names no commit for it
                    self.repositories, self._doubtful, self.git_error = [], first, TIMEOUT
                    self.state = CodeState(GIT_UNREADABLE, TIMEOUT)
                else:
                    self.state = self._decide_state()
                return
            waiting = self._list_inner(first)
        self._read_all_inner(waiting, deadline - LAST_SECONDS)
        for repository in self.repositories:
            repository.finish_diff()
        read = [repository.files_read for repository in self.repositories if repository.unread is None]
        for repository in (*self.repositories, *read):  # the inner ones may have used all the time there was
            repository.reader.deadline = max(deadline, time.monotonic() + LAST_SECONDS)
        in_use = list_unsaved_in_use(read, self.root, self._options.argv, self._options.loaded_files, self._late)
        self._in_use = [file.place_in_folder(first.folder) if first.folder else file for file in in_use]
        self._apply_size_limit()
        self.state = self._decide_state()

    def _open_first(self, deadline: float) -> CapturedRepository | None:
        """The repository the folder is in, its commit known and no file read; None when the folder is in none."""
        reader = open_repository(self.root, deadline=deadline, is_fenced=self._options.is_fenced)
        if reader is None:
            return None
        try:
            first = CapturedRepository(reader, "", self._options.ignore)
        except BaseException:
            reader.close()
            raise
        first.late = self._late
        return first

    def _read_first(self, first: CapturedRepository) -> bool:
        """Its base and diff; False when the folder's code is not in it."""
        folder = first.reader.paths.folder
        if not _has_tracked_file(first.reader, folder):
            # A repository somewhere above (dotfiles in a home folder) says nothing of this folder's code (D73).
            self.close()
            self.repositories = []
            self.state = CodeState(NOT_TRACKED, "no file of this folder is in git")
            return False
        first.find_base()
        include, self._extra_files = list_included(self.root, self._options.include, first.reader.paths.root)
        first.read_changes(new_file_folder=folder, include=include)
        return True

    def _describe_timeout(self) -> str:
        return f"{CHANGES_NOT_READ} {self._timeout:.0f} s"

    def _read_all_inner(self, places: list[_InnerPlace], deadline: float) -> None:
        """Every repository inside the outer one, the nearest first: when time runs out, the rest go without."""
        waiting = deque(places)
        while waiting:
            outer, path, is_fenced = waiting.popleft()
            place = _join(outer.path, path)
            self._unreadable.pop(place, None)
            unread = next((repository for repository in self.repositories if repository.path == place), None)
            if unread is not None:  # its commit is known from the first read
                inner = unread.start_over(deadline, self._late)
                self.repositories = [inner if repository is unread else repository for repository in self.repositories]
            else:
                inner = self._open_inner(outer, path, min(deadline, outer.reader.deadline), is_fenced=is_fenced)
            if inner is not None and self._read_inner(inner, outer.tree.inner_include.get(path, ())):
                waiting.extend(self._list_inner(inner))
            elif TIMEOUT == self._unreadable.get(place) or (inner is not None and inner.unread is not None):
                self._timed_out.append((outer, path, is_fenced))

    def _list_inner(self, repository: CapturedRepository) -> list[_InnerPlace]:
        """`(repository, a folder in it, whether that one is read fenced)`, for each repository to read inside it."""
        inner = repository.tree.inner
        for path in inner.without_git:
            self._unreadable[_join(repository.path, path)] = "a submodule without its .git"
        room = max(0, MAX_UNTRACKED_REPOSITORIES - self._clone_count)
        self._clone_count += len(inner.clones)
        for path in inner.clones[room:]:
            name = _join(repository.path, path)
            self._extra_files.append(ChangedFile(name, ADDED, not_saved="a git repository of its own", is_repository=True))
        # Nobody chose to run what a clone's config names: it may have come in an archive somebody unpacked here.
        return [*((repository, path, repository.reader.is_fenced) for path in inner.submodules),
                *((repository, path, True) for path in inner.clones[:room])]  # fmt: skip

    def _open_inner(
        self, outer: CapturedRepository, path: str, deadline: float, *, is_fenced: bool
    ) -> CapturedRepository | None:
        """The repository at ``path``. One that git cannot read costs only itself: the outer one's code is still recorded."""
        place = _join(outer.path, path)
        if clean_repo_path(place) != place or not _utf8_clean(place):  # the server refuses a diff at any other
            self._unreadable[place] = "its name cannot be stored"
            return None
        full = os.path.join(outer.reader.paths.root, path)
        reader = None
        try:
            reader = open_repository(full, deadline=deadline, is_fenced=is_fenced)
            if reader is None or not os.path.samefile(reader.paths.root, full):
                raise GitUnreadable(self._no_repository)
            inner = self._build_inner(outer, reader, path, place)
        except BaseException as exc:
            if reader is not None:
                reader.close()
            if not isinstance(exc, (GitUnreadable, OSError)):
                raise
            self._unreadable[place] = str(exc)
            return None
        inner.late = self._late
        self.repositories.append(inner)
        return inner

    def _build_inner(self, outer: CapturedRepository, reader: RepositoryReader, path: str, place: str) -> CapturedRepository:
        if self._late is not None and not self._late.is_commit_known(reader.paths):
            raise GitUnreadable(CHANGED_AFTER_START)  # a commit, a checkout: which one ran is not known
        return CapturedRepository(reader, place, self._options.ignore, outer)

    def _read_inner(self, inner: CapturedRepository, include: Iterable[str]) -> bool:
        """Whether it was read. What goes wrong here costs this repository alone, and no time left only its changes."""
        folder, place = self.repositories[0].reader.paths.folder, inner.path
        # New files only where the launch folder is: all of a submodule under it, none of one beside it (D73).
        is_under = not folder or place == folder or place.startswith(f"{folder}/")
        try:
            inner.find_base()
            inner.read_changes(new_file_folder="" if is_under else None, include=include)
        except (GitUnreadable, OSError) as exc:
            is_timeout = isinstance(exc, GitUnreadable) and exc.is_timeout
            # Without the address of its remote no restore could fetch the commit, and the outer one's would fail with it.
            has_address = inner.base is not None and (inner.base.pushed is not Pushed.UNREAD or inner.base.remote is not None)
            if has_address and (is_timeout or CHANGED_AFTER_START in str(exc)):
                inner.mark_unread(self._describe_timeout() if is_timeout else str(exc))
                return False
            inner.close()
            self.repositories.remove(inner)
            self._unreadable[place] = str(exc)
            return False
        return True

    def _apply_size_limit(self) -> None:
        """One limit for the run, however many repositories it has: the outer one's diff first."""
        size = 0
        for repository in self.repositories:
            packed = repository.diff.packed if repository.diff is not None else None
            if packed is None:
                continue
            if size + packed.size_bytes > MAX_CODE_DIFF_BYTES:
                limit = MAX_CODE_DIFF_BYTES // BYTES_PER_MIB
                repository.drop_diff(f"{(size + packed.size_bytes) / BYTES_PER_MIB:.0f} MB with the other repositories, over {limit} MB")
            else:
                size += packed.size_bytes

    def _decide_state(self) -> CodeState:
        """The worst of its parts: one that cannot be rebuilt is code that cannot be."""
        unreadable = [f"{place}: {why}" for place, why in self._unreadable.items() if why != CHANGED_AFTER_START]
        if unreadable:
            return CodeState(GIT_UNREADABLE, unreadable[0])
        states = [repository.build_state() for repository in self.repositories]
        for wanted in (NOT_TRACKED, NOT_CHECKED, NOT_PUSHED, CHANGES_NOT_SAVED):
            found = next((state for state in states if state.state == wanted), None)
            if found is not None:
                return found
        first = self.repositories[0].reader
        # A clone nobody added is never asked about: that is said of it, not of the run.
        unasked = [repository.path for repository in self.repositories if repository.reader.is_fenced and not first.is_fenced]
        is_checked = all(state.is_checked for repository, state in zip(self.repositories, states, strict=True)
                         if repository.path not in unasked)  # fmt: skip
        missing = [file for file in self.changed_files if file.is_missing]
        if missing:
            return CodeState(CHANGES_NOT_SAVED, describe_missing(missing), is_checked)
        notes = [next((state.reason for state in states if state.reason), None), _describe_unasked(unasked)]
        return CodeState(TRACKED, "; ".join(filter(None, notes)) or None, is_checked)


def capture_code(cwd: str | None = None, options: CaptureOptions = CaptureOptions()) -> CodeSnapshot:
    """Snapshot the code of ``cwd`` as it is now. No network. The caller closes it."""
    folder = os.path.abspath(cwd or os.getcwd())
    if not os.path.isdir(folder):
        raise SnapshotError(f"{folder} is not a directory")
    snapshot = CodeSnapshot(folder, options)
    snapshot.capture()
    return snapshot


def read_lockfiles(folder: str) -> list[dict[str, str]]:
    """Path and sha256 of the dependency files at the folder's root: what a rebuild of the environment starts from."""
    found = []
    for name in sorted(os.listdir(folder)):
        full = os.path.join(folder, name)
        if (name in LOCKFILE_NAMES or fnmatch.fnmatch(name, "requirements*.txt")) and os.path.isfile(full):
            try:
                found.append({"path": name, "sha256": hash_file(full)[0]})
            except OSError:
                continue
    return found


def _has_tracked_file(reader: RepositoryReader, folder: str) -> bool:
    return not folder or bool(reader.run("ls-files", "-z", "--cached", "--", folder))


def _describe_unasked(clones: list[str]) -> str | None:
    more = f" and {len(clones) - 1} more" if len(clones) > 1 else ""
    return f"{_printable(clones[0])}{more}: not checked with its remote" if clones else None


def _join(folder: str, path: str) -> str:
    return f"{folder}/{path}" if folder else path


def _drop_empty(fields: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None and value != []}


__all__ = ["CaptureOptions", "CodeSnapshot", "CodeState", "StoredDiff", "capture_code", "read_lockfiles"]
