"""RepositoryReader: run git over a person's repository without writing one byte to it (agent feedback G11, D71).

Git gets a copy of the index and an object folder of ours; the repository's own objects are an alternate."""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from .....generated.code_state import GIT_TIMEOUT as TIMEOUT
from ...owndirs import CODE_PREFIX
from ..code import SnapshotError
from ..git import _dot_git_above, _repo_check

#: Settings every read uses. No hook, monitor or index split may write to (or run from) the repository, no Git LFS
#: filter may run (its clean step writes into `.git/lfs`), and two diff settings that change a patch's shape are fixed.
_FIXED_SETTINGS = (
    "core.fsmonitor=false", "core.hooksPath=/dev/null", "core.splitIndex=false", "core.safecrlf=false",
    "core.quotePath=true", "diff.suppressBlankEmpty=false", "diff.noprefix=false", "diff.mnemonicPrefix=false",
    "filter.lfs.clean=", "filter.lfs.smudge=", "filter.lfs.process=", "filter.lfs.required=false",
)  # fmt: skip
#: What a sandboxed caller's reads take from the repository's config: values git compares files by, never a command.
_SAFE_SETTINGS = (
    "core.autocrlf", "core.eol", "core.filemode", "core.ignorecase", "core.symlinks", "core.precomposeunicode",
)  # fmt: skip
#: Where the person's own config is, when a variable says.
_CONFIG_FILES = frozenset({"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"})
_CONFIG_SECONDS = 5.0


class GitUnreadable(SnapshotError):
    """Git could not read this repository; the message is the run's `git_unreadable` reason."""

    @property
    def is_timeout(self) -> bool:
        return str(self) == TIMEOUT


@dataclass(frozen=True)
class RepositoryPaths:
    """Where a repository is: ``folder`` is the launch folder from ``root`` (`""` at the root)."""

    root: str
    folder: str
    git_dir: str
    common_dir: str
    index: str
    objects: str


class RepositoryReader:
    """Git over one repository, read-only, each command bounded by ``deadline`` (`time.monotonic()`)."""

    def __init__(self, paths: RepositoryPaths, *, deadline: float, is_fenced: bool = False) -> None:
        self.paths = paths
        self.deadline = deadline
        #: The caller runs in a sandbox: nothing the repository's config names may run, and no network (D71).
        self.is_fenced = is_fenced
        self._home = tempfile.mkdtemp(prefix=CODE_PREFIX)
        self._safe_settings: tuple[str, ...] = ()
        #: A sandboxed caller's repository config, read as text.
        self._theirs: dict[str, str] = {}
        self.objects = os.path.join(self._home, "objects")
        #: Our copy of the index, and one no command writes: what git tracked, and each file's times, at the launch.
        self.index = os.path.join(self._home, "index")
        self.first_index = os.path.join(self._home, "first-index")
        os.mkdir(self.objects)
        try:
            self._env = self._build_env()
        except BaseException:
            self.close()
            raise

    def _build_env(self) -> dict[str, str]:
        if os.path.isfile(self.paths.index):
            # With its times: git tells a file edited in the index's own second by comparing the two.
            shutil.copy2(self.paths.index, self.first_index)
            shutil.copy2(self.first_index, self.index)
        env = {key: value for key, value in os.environ.items() if not (self.is_fenced and key.startswith("GIT_"))}
        alternates = [self.paths.objects, *filter(None, [env.get("GIT_ALTERNATE_OBJECT_DIRECTORIES")])]
        env.update(
            GIT_INDEX_FILE=self.index,
            GIT_OBJECT_DIRECTORY=self.objects,
            GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join([_quote_alternate(alternates[0]), *alternates[1:]]),
            GIT_OPTIONAL_LOCKS="0",
            GIT_TERMINAL_PROMPT="0",
            GIT_LITERAL_PATHSPECS="1",
            # A partial clone fetches what it lacks from inside any read: never here, on the run's start.
            GIT_NO_LAZY_FETCH="1",
            GIT_ALLOW_PROTOCOL="none",
        )
        for key in ("GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS"):
            env.pop(key, None)
        if self.is_fenced:
            env.update(self._build_own_git_folder())
        return env

    def _build_own_git_folder(self) -> dict[str, str]:
        """A git folder of ours for a sandboxed caller: HEAD and refs copied as files, no config, no hooks."""
        own = os.path.join(self._home, "git")
        os.makedirs(os.path.join(own, "refs"))
        os.makedirs(os.path.join(own, "objects"))
        os.makedirs(os.path.join(own, "info"))
        shutil.copyfile(os.path.join(self.paths.git_dir, "HEAD"), os.path.join(own, "HEAD"))
        for name in ("packed-refs", "shallow", "info/exclude", "info/attributes"):
            source = os.path.join(self.paths.common_dir, name)
            if os.path.isfile(source):
                shutil.copyfile(source, os.path.join(own, name))
        refs = os.path.join(self.paths.common_dir, "refs")
        if os.path.isdir(refs):
            shutil.copytree(refs, os.path.join(own, "refs"), dirs_exist_ok=True)
        theirs = self._theirs = _read_own_settings(os.path.join(self.paths.common_dir, "config"), self._home)
        self._safe_settings = tuple(f"{name}={theirs[name]}" for name in _SAFE_SETTINGS if name in theirs)
        # The files the person told git to ignore everywhere: without it they would be new files here.
        ignore_file = os.path.expanduser(theirs.get("core.excludesfile", "")) or _read_person_ignore_file(self._home)
        if ignore_file:
            self._safe_settings += (f"core.excludesFile={ignore_file}",)
        is_sha256 = theirs.get("extensions.objectformat") == "sha256"
        with open(os.path.join(own, "config"), "w", encoding="utf-8") as fh:
            fh.write(f"[core]\n\trepositoryformatversion = {int(is_sha256)}\n\tbare = false\n")
            fh.write("[extensions]\n\tobjectformat = sha256\n" if is_sha256 else "")
        return {
            "GIT_DIR": own, "GIT_WORK_TREE": self.paths.root, "GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
        }  # fmt: skip

    def run(
        self, *args: str, stdin: bytes | None = None, ok: Sequence[int] = (0,), is_literal: bool = True,
        timeout: float = float("inf"), index: str | None = None,
    ) -> bytes:  # fmt: skip
        """The command's output. `GitUnreadable` past the deadline (or ``timeout``) or on an exit code not in ``ok``.
        ``is_literal``: a path means itself, never a pattern (`check-ignore` refuses that setting). ``index``: to read in
        place of ours."""
        settings = [part for value in (*_FIXED_SETTINGS, *self._safe_settings) for part in ("-c", value)]
        seconds_left = min(timeout, self.deadline - time.monotonic())
        if seconds_left <= 0:
            raise GitUnreadable(TIMEOUT)
        env = self._env | {"GIT_LITERAL_PATHSPECS": str(int(is_literal)), "GIT_INDEX_FILE": index or self.index}
        try:
            done = subprocess.run(
                ["git", *settings, *args], cwd=self.paths.root, env=env,
                input=stdin, capture_output=True,
                timeout=seconds_left, **({} if stdin is not None else {"stdin": subprocess.DEVNULL}),
            )  # fmt: skip
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):  # a killed git leaves its lock on our index
                os.unlink(f"{self.index}.lock")
            raise GitUnreadable(TIMEOUT) from None
        except OSError as exc:
            raise GitUnreadable(f"git is not runnable here ({type(exc).__name__})") from exc
        if done.returncode not in ok:
            lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
            raise GitUnreadable(lines[-1] if lines else f"git {args[0]} exited {done.returncode}")
        return done.stdout

    def read_text(self, *args: str, ok: Sequence[int] = (0, 1, 128)) -> str:
        """One value git may not have (a branch, an upstream); `""` then."""
        return os.fsdecode(self.run(*args, ok=ok)).strip()

    def list_paths(
        self, *args: str, stdin: bytes | None = None, timeout: float = float("inf"), is_literal: bool = True, index: str | None = None
    ) -> list[str]:
        """A `-z` listing, decoded as the file system spells names (never split on lines)."""
        out = self.run(*args, stdin=stdin, timeout=timeout, is_literal=is_literal, index=index)
        return [os.fsdecode(part) for part in out.split(b"\0") if part]

    def read_blobs(self, oids: Iterable[str], *, timeout: float = float("inf")) -> dict[str, bytes]:
        """Each object's bytes, in one git command."""
        wanted = list(dict.fromkeys(oids))
        out, found, at = self.run("cat-file", "--batch", stdin=_join_lines(wanted), timeout=timeout) if wanted else b"", {}, 0
        for oid in wanted:
            end = out.index(b"\n", at)
            header = out[at:end].split()
            if len(header) != 3:
                raise GitUnreadable(f"object {oid[:12]} is missing from this repository")
            size = int(header[2])
            found[oid] = out[end + 1 : end + 1 + size]
            at = end + size + 2
        return found

    def read_sizes(self, oids: Iterable[str]) -> dict[str, int]:
        """Each object's size; one this repository does not hold is left out."""
        wanted = list(dict.fromkeys(oids))
        lines = self.run("cat-file", "--batch-check", stdin=_join_lines(wanted)).split(b"\n") if wanted else []
        fields = [line.split() for line in lines]
        return {parts[0].decode(): int(parts[2]) for parts in fields if len(parts) == 3}

    def list_marked_binary(self, paths: Iterable[str]) -> set[str]:
        """Those `.gitattributes` calls binary (`*.csv binary`, `-diff`): git makes no line patch of them."""
        wanted = list(paths)
        stdin = b"".join(os.fsencode(path) + b"\0" for path in wanted)
        fields = self.list_paths("check-attr", "-z", "--stdin", "diff", stdin=stdin) if wanted else []
        return {path for path, value in zip(fields[::3], fields[2::3], strict=True) if value == "unset"}

    def list_remotes(self) -> list[str]:
        """Remote names, `origin` first."""
        if self.is_fenced:
            urls = [key for key in self._theirs if key.startswith("remote.") and key.endswith(".url")]
            names = [key[len("remote.") : -len(".url")] for key in urls]
        else:
            names = self.read_text("remote").splitlines()
        return sorted(names, key=lambda name: name != "origin")

    def read_remote_url(self, name: str) -> str | None:
        """The remote's URL as git would use it; as written in the config for a sandboxed caller."""
        return (self._theirs.get(f"remote.{name}.url") if self.is_fenced else self.read_text("remote", "get-url", name)) or None

    @property
    def object_folders(self) -> str:
        """The repository's own objects, as `GIT_ALTERNATE_OBJECT_DIRECTORIES` takes them."""
        return self._env["GIT_ALTERNATE_OBJECT_DIRECTORIES"]

    def open_at(self, folder: str) -> RepositoryReader:
        """This repository over another folder's files; what it writes lands in this reader's objects. Close it."""
        other = RepositoryReader(replace(self.paths, root=folder, folder=""), deadline=self.deadline, is_fenced=self.is_fenced)
        other._env = {"GIT_DIR": self.paths.git_dir, **other._env, "GIT_WORK_TREE": folder, "GIT_OBJECT_DIRECTORY": self.objects}
        return other

    def restore_index(self) -> None:
        """Our copy of the index as it was when this reader was made."""
        with contextlib.suppress(FileNotFoundError):
            os.unlink(self.index)
        if os.path.isfile(self.first_index):
            shutil.copy2(self.first_index, self.index)

    def close(self) -> None:
        """Delete our folder; the repository was never touched. A thread that still reads it stops at its next command."""
        self.deadline = 0.0
        shutil.rmtree(self._home, ignore_errors=True)


def open_repository(cwd: str, *, deadline: float, is_fenced: bool = False) -> RepositoryReader | None:
    """The repository ``cwd`` is in, or None for a folder in none. `GitUnreadable` when git cannot say, or no time is
    left to ask it."""
    if time.monotonic() >= deadline:
        raise GitUnreadable(TIMEOUT)
    paths = find_paths(cwd) if is_fenced else _ask_paths(cwd, deadline)
    return RepositoryReader(paths, deadline=deadline, is_fenced=is_fenced) if paths is not None else None


def _ask_paths(cwd: str, deadline: float) -> RepositoryPaths | None:
    is_inside, reason = _repo_check(cwd, timeout=max(0.1, deadline - time.monotonic()))
    if not is_inside:
        if _dot_git_above(cwd):
            raise GitUnreadable(reason or "its .git folder is not a git repository")
        return None
    asked = ["--show-toplevel", "--absolute-git-dir", "--git-common-dir", "--git-path", "index", "--git-path", "objects"]
    try:
        done = subprocess.run(
            ["git", "rev-parse", *asked], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}, timeout=max(0.1, deadline - time.monotonic()),
        )  # fmt: skip
    except subprocess.TimeoutExpired:
        raise GitUnreadable(TIMEOUT) from None
    lines = os.fsdecode(done.stdout).split("\n")
    if done.returncode != 0 or len(lines) != 6:
        raise GitUnreadable("git could not say where this repository is")
    root, git_dir, *relative = lines[:5]
    common, index, objects = (os.path.normpath(os.path.join(cwd, path)) for path in relative)
    return RepositoryPaths(root, _get_folder(cwd, root), git_dir, common, index, objects)


def find_paths(cwd: str) -> RepositoryPaths | None:
    """`_ask_paths` without git: it reads (and may run) what the repository's config names, and it can hang."""
    root = os.path.realpath(cwd)
    while not os.path.lexists(os.path.join(root, ".git")):
        parent = os.path.dirname(root)
        if parent == root:
            return None
        root = parent
    git_dir = os.path.join(root, ".git")
    try:
        if os.path.isfile(git_dir):  # a worktree or a submodule: a file naming the real folder
            with open(git_dir, encoding="utf-8", errors="surrogateescape") as fh:
                git_dir = os.path.normpath(os.path.join(root, fh.read().strip().removeprefix("gitdir:").strip()))
        common = git_dir
        if os.path.isfile(os.path.join(git_dir, "commondir")):
            with open(os.path.join(git_dir, "commondir"), encoding="utf-8", errors="surrogateescape") as fh:
                common = os.path.normpath(os.path.join(git_dir, fh.read().strip()))
        if not os.path.isfile(os.path.join(git_dir, "HEAD")):
            raise GitUnreadable("its .git folder has no HEAD")
    except OSError as exc:
        raise GitUnreadable(f"its .git could not be read ({type(exc).__name__})") from exc
    index, objects = os.path.join(git_dir, "index"), os.path.join(common, "objects")
    return RepositoryPaths(root, _get_folder(cwd, root), git_dir, common, index, objects)


def _get_folder(cwd: str, root: str) -> str:
    folder = os.path.relpath(os.path.realpath(cwd), os.path.realpath(root)).replace(os.sep, "/")
    return "" if folder == "." else folder


def _read_own_settings(config: str, cwd: str) -> dict[str, str]:
    """The repository's config read as a plain file: no include is followed and nothing it names runs."""
    if not os.path.isfile(config):
        return {}
    done = subprocess.run(
        ["git", "config", "--file", config, "--no-includes", "-z", "--list"], cwd=cwd, capture_output=True,
        stdin=subprocess.DEVNULL,
        env={"PATH": os.environ.get("PATH", ""), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull},
    )  # fmt: skip
    entries = (os.fsdecode(part).partition("\n") for part in done.stdout.split(b"\0") if part)
    return {name: value for name, _, value in entries}


def _read_person_ignore_file(folder: str) -> str:
    """The person's own `core.excludesFile`, or `""`. One setting read as text, from ``folder``, in no repository:
    nothing the config names runs."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_") or key in _CONFIG_FILES}
    try:
        done = subprocess.run(
            ["git", "config", "--includes", "--type=path", "--get", "core.excludesFile"], cwd=folder, capture_output=True,
            stdin=subprocess.DEVNULL, env={**env, "GIT_CEILING_DIRECTORIES": os.path.dirname(folder)},
            timeout=_CONFIG_SECONDS,
        )  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return ""
    return os.fsdecode(done.stdout).strip()


def _quote_alternate(path: str) -> str:
    """The object folder as the alternates variable takes it: quoted when a `:` in it would read as two folders."""
    if os.pathsep not in path and not path.startswith('"'):
        return path
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _join_lines(values: Sequence[str]) -> bytes:
    return "".join(f"{value}\n" for value in values).encode()
