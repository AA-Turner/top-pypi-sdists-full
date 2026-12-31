"""Rebuild a run's code from its commit and its stored diffs (agent feedback D61, D69, D80).

The commit is fetched from the recorded remote into a folder of ours and the diff applied there; the result must be
the very git tree the run recorded before one file is written to ``dest``."""

from __future__ import annotations

import contextlib
import os
import subprocess
import tempfile
import zlib
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from probe.generated.units import BYTES_PER_MIB

from ....generated.code_state import is_safe_repo_path
from ...capture.code.diff.patch import MAX_PATCH_BYTES
from ...capture.code.git_remote import build_fetch_env, get_fetchable_remote, is_commit_id, repair_remote
from .restore import FETCH_TIMEOUT, RestoreError, _write, has_drive, open_restore_folder

_LFS_HEAD = b"version https://git-lfs.github.com/spec/"
#: What git may never do here: run a hook or a filter of this machine's, or change line ends.
_SETTINGS = (
    "core.hooksPath=/dev/null", "core.autocrlf=false", "core.fsmonitor=false", "gc.auto=0", "filter.lfs.clean=",
    "filter.lfs.smudge=", "filter.lfs.process=", "filter.lfs.required=false", "advice.detachedHead=false",
)  # fmt: skip


class ChangesNotSaved(RestoreError):
    """The run recorded a repository's commit, and that its changes on top of it were not saved."""


@dataclass(frozen=True)
class DownloadedDiff:
    """One stored diff, gzipped as it is stored. ``folder`` is the submodule it belongs to (`""`: the repository);
    ``path`` the one held file it holds, from the outer repository's root; None for a whole diff."""

    data: bytes
    sha256: str
    folder: str = ""
    path: str | None = None


@dataclass
class _Report:
    """The restore's answer, in the shape `restore_snapshot` answers in."""

    files: list[dict[str, Any]] = field(default_factory=list)
    is_exact: bool = True

    def add(self, path: str, status: str, reason: str | None = None) -> None:
        self.files.append({"path": path, "source": "commit", "status": status, **({"reason": reason} if reason else {})})
        self.is_exact = self.is_exact and status in ("restored", "verified")

    def to_dict(self, code: dict[str, Any]) -> dict[str, Any]:
        def count(*statuses: str) -> int:
            return sum(1 for file in self.files if file["status"] in statuses)

        after_run = [file["path"] for file in self.files if file["status"] == "restored_after_run"]
        not_saved = [file for file in self.files if file["status"] == "not_saved"]
        return {
            "files": self.files,
            "n_restored": count("restored", "verified", "restored_after_run"),
            "n_unavailable": count("unavailable"),
            "n_withheld": 0,
            "withheld": [],
            "n_not_saved": len(not_saved),
            "not_saved": [{"path": file["path"], "reason": file.get("reason")} for file in not_saved],
            **({"restored_after_run": after_run} if after_run else {}),
            "n_referenced": 0,
            "referenced": [],
            "base_commit": code.get("base_commit"),
            "remote": repair_remote(code.get("remote")),
            "folder": code.get("folder") or "",
            "tree_id": code.get("tree_id"),
            "tree_matches": self.is_exact,
        }


def restore_commit(
    code: dict[str, Any], dest: str, diffs: Iterable[DownloadedDiff], *, is_dry: bool = False, can_replace: bool = False
) -> dict[str, Any]:
    """Rebuild the code a record's ``code`` section names into ``dest``: a new or empty folder, unless ``can_replace``
    (then files there that are not the run's are left alone). A diff the record names and ``diffs`` lacks, a commit
    nobody can fetch, or a tree that is not the recorded one raises `RestoreError` before anything is written: half of
    the code is not the code. A repository inside the run's, or one whose changes are large, may not have been saved: it
    is left out and named `unavailable`, and the others are written."""
    diffs = list(diffs)
    report = _Report()
    with tempfile.TemporaryDirectory(prefix="probe-restore-") as work:
        modules = [_check_folder(module.get("path")) for module in code.get("submodules") or []]
        parts, missing = [], {}
        for index, (folder, source) in enumerate(zip(["", *modules], [code, *(code.get("submodules") or [])], strict=True)):
            part = os.path.join(work, str(index))
            try:
                _rebuild(source, folder, part, diffs, report, modules)
                parts.append((folder, part))
            except ChangesNotSaved as exc:
                missing[folder or "."] = exc
        if not parts:
            raise next(iter(missing.values()))
        not_saved = {
            str(file.get("path")): file for file in code.get("changed_files") or []
            if isinstance(file, dict) and file.get("not_saved")
        }  # fmt: skip
        released = {diff.path for diff in diffs if diff.path is not None}
        # A rename left out of the diff keeps the commit's file at its old path, where the run had none.
        deleted = {
            str(file.get("path") if file.get("status") == "deleted" else file.get("old_path"))
            for file in code.get("changed_files") or []
            if isinstance(file, dict) and (file.get("status") == "deleted" or (file.get("old_path") and file.get("not_saved")))
        }
        written = set()
        with contextlib.nullcontext(dest) if is_dry else open_restore_folder(dest, can_replace=can_replace) as target:
            for folder, part in parts:
                written |= _write_part(part, folder, target, report, not_saved, released, deleted, is_dry=is_dry,
                                       can_replace=can_replace)  # fmt: skip
        for path, exc in missing.items():
            why = not_saved.pop(path, {}).get("not_saved")
            report.add(path, "unavailable", f"{exc}{f': {why}' if why else ''}")
        for path, file in not_saved.items():
            if file.get("is_repository"):
                report.add(path, "unavailable", f"nothing of this repository was saved: {file['not_saved']}")
            elif path not in written and path not in released:
                report.add(path, "not_saved", str(file["not_saved"]))
    return report.to_dict(code)


def _rebuild(
    source: dict[str, Any], folder: str, part: str, diffs: list[DownloadedDiff], report: _Report, modules: list[str],
) -> None:  # fmt: skip
    """One repository of the snapshot, its commit and diff, as files under ``part/files``."""
    commit, remote = source.get("base_commit"), repair_remote(source.get("remote"))
    where = folder or "this run's code"
    if not isinstance(commit, str) or not is_commit_id(commit):
        raise RestoreError(f"{where} has no commit on record")
    if not remote:
        raise RestoreError(f"{where} is at commit {commit[:12]}, and no git address for it is on record")
    fetchable = get_fetchable_remote(remote)
    if fetchable is None:
        raise RestoreError(
            f"{where} is at commit {commit[:12]} of {remote!r}: Probe fetches only from an https or ssh address. If you "
            "trust that one, clone it yourself and check the commit out"
        )
    os.makedirs(os.path.join(part, "files"))
    git = _Git(part)
    git.run("init", "-q", "--template=", part)
    _fetch(git, fetchable, commit)
    git.run("read-tree", commit)
    named = source.get("diff_sha256")
    if named:
        packed = next((d for d in diffs if d.folder == folder and d.path is None and d.sha256 == named), None)
        if packed is None:
            raise RestoreError(f"the changes on top of commit {commit[:12]} ({where}) are not stored")
        git.run("apply", "--cached", "--whitespace=nowarn", "-", stdin=_unpack(packed))
    tree, recorded = git.run("write-tree").decode().strip(), source.get("tree_id")
    if recorded and tree != recorded and not named:
        raise ChangesNotSaved(f"the changes on top of commit {commit[:12]} ({where}) were not saved")
    if recorded and tree != recorded:
        raise RestoreError(f"{where}: commit {commit[:12]} and its changes give other files than the run recorded")
    for diff in diffs:
        if diff.path is None or _find_owner(diff.path, modules) != folder:
            continue
        # A held file's patch names it from the outer repository's root, wherever it is.
        depth = 1 + (folder.count("/") + 1 if folder else 0)
        try:
            git.run("apply", "--cached", f"-p{depth}", "--whitespace=nowarn", "-", stdin=_unpack(diff))
        except RestoreError as exc:
            report.add(diff.path, "unavailable", str(exc))
    git.check_out()


def _find_owner(path: str, modules: list[str]) -> str:
    """The innermost repository ``path`` is in (`""`: the outer one)."""
    return max((module for module in modules if path.startswith(f"{module}/")), key=len, default="")


def _fetch(git: _Git, remote: str, commit: str) -> None:
    """The commit alone when the remote gives one by name, else every branch (an older git server)."""
    env = build_fetch_env(should_accept_new_host=True)
    for wanted in (["--depth", "1", "--", remote, commit], ["--", remote, "+refs/heads/*:refs/remotes/r/*"]):
        try:
            git.run("fetch", "--quiet", "--no-tags", *wanted, env=env, timeout=FETCH_TIMEOUT)
            git.run("cat-file", "-e", f"{commit}^{{commit}}")
            return
        except RestoreError as exc:
            reason = str(exc)
    raise RestoreError(f"cannot fetch commit {commit[:12]} from {remote}: {reason}")


def _write_part(
    part: str, folder: str, dest: str, report: _Report, not_saved: dict[str, dict], released: set[str | None],
    deleted: set[str], *, is_dry: bool, can_replace: bool,
) -> set[str]:  # fmt: skip
    """Copy one repository's files into ``dest``; the paths it wrote, from the outer repository's root."""
    root = os.path.join(part, "files")
    written = set()
    for name in _walk(root):
        path = f"{folder}/{name}" if folder else name
        if path in deleted:
            continue  # held back or too large for the diff, yet the run no longer had it
        full = os.path.join(root, name)
        link = os.readlink(full) if os.path.islink(full) else None
        data = None if link is not None else _read(full)
        mode = "100755" if link is None and os.access(full, os.X_OK) else "100644"
        if not is_dry:
            try:
                _write(dest, {"path": path, "mode": mode}, data, link, can_replace=can_replace)
            except (RestoreError, OSError) as exc:
                report.add(path, "unavailable", str(exc))
                continue
        written.add(path)
        if path in released:
            report.add(path, "restored_after_run")
        elif path in not_saved:
            report.add(path, "not_saved", f"{not_saved[path]['not_saved']}; this is the commit's version")
        elif data is not None and data.startswith(_LFS_HEAD):
            report.add(path, "not_saved", "Git LFS pointer: `git lfs pull` in a clone brings the file")
        else:
            report.add(path, "verified" if is_dry else "restored")
    return written


def _walk(root: str) -> list[str]:
    found = []
    for folder, folders, names in os.walk(root):
        links = [name for name in folders if os.path.islink(os.path.join(folder, name))]
        folders[:] = [name for name in folders if name not in links]
        found += [os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/") for name in [*names, *links]]
    return sorted(found)


def _read(full: str) -> bytes:
    with open(full, "rb") as fh:
        return fh.read()


def _check_folder(path: Any) -> str:
    """A submodule's folder, refused unless it stays inside the restored tree: the record is data, not a promise."""
    if not path or not is_safe_repo_path(path) or path.startswith("-") or has_drive(path):
        raise RestoreError(f"refusing the submodule folder {path!r}: it leaves the repository")
    return path


def _unpack(diff: DownloadedDiff) -> bytes:
    unpacker = zlib.decompressobj(31)
    try:
        data = unpacker.decompress(diff.data, MAX_PATCH_BYTES + 1)
    except zlib.error as exc:
        raise RestoreError(f"a stored diff cannot be unpacked: {exc}") from exc
    if len(data) > MAX_PATCH_BYTES:
        raise RestoreError(f"a stored diff unpacks to more than {MAX_PATCH_BYTES // BYTES_PER_MIB} MB, which no snapshot stores")
    if not unpacker.eof:
        raise RestoreError("a stored diff cannot be unpacked: it is cut short")
    return data


class _Git:
    """git in one throwaway repository; its files go to ``folder/files``."""

    def __init__(self, folder: str) -> None:
        self.folder = folder
        self._flags = [part for value in _SETTINGS for part in ("-c", value)]

    def run(self, *args: str, stdin: bytes | None = None, env: dict | None = None, timeout: float | None = None) -> bytes:
        clean = {key: value for key, value in (env or os.environ).items() if key not in _REPOSITORY_VARIABLES and not key.startswith("PROBE_")}
        try:
            done = subprocess.run(["git", *self._flags, *args], cwd=self.folder, env=clean, input=stdin or b"",
                                  capture_output=True, timeout=timeout)  # fmt: skip
        except subprocess.TimeoutExpired:
            raise RestoreError(f"git {args[0]} gave no answer in {timeout:.0f} s") from None
        except OSError as exc:
            raise RestoreError(f"git is not runnable here ({type(exc).__name__})") from exc
        if done.returncode != 0:
            lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
            raise RestoreError(lines[-1] if lines else f"git {args[0]} exited {done.returncode}")
        return done.stdout

    def check_out(self) -> None:
        """Write the index's files out, line ends as the repository's own attributes say."""
        tree = self.run("write-tree").decode().strip()
        os.unlink(os.path.join(self.folder, ".git", "index"))
        self.run(f"--work-tree={os.path.join(self.folder, 'files')}", "read-tree", "--reset", "-u", tree)


#: Variables naming a repository (set inside a git hook): git would work in that one instead of ours.
_REPOSITORY_VARIABLES = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR", "GIT_NAMESPACE", "GIT_PREFIX",
})  # fmt: skip


def has_commit_and_diff(code: Any) -> bool:
    """Whether a record's ``code`` is a commit and diff, not an older client's list of stored files."""
    return isinstance(code, dict) and bool(code.get("snapshot_id"))


__all__ = ["DownloadedDiff", "RestoreError", "has_commit_and_diff", "restore_commit"]
