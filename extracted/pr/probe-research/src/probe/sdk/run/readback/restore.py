"""Rebuild a snapshotted working tree, or say exactly what is missing.

For runs captured before commit + diff snapshots: a manifest, and one row per file (or one ``code-bytes`` archive).
Each manifest entry names one of two sources, and this resolves both:

    source="git"   -> `git cat-file blob <blob>` from the recorded remote
    source="blob"  -> the run's per-file capture row (kind=code), or a member of
                      the code-bytes archive for runs stored that way

Every restored file is verified against the ``sha256`` the manifest recorded, and
the rebuilt tree is verified against ``tree_sha256``. A hash mismatch makes the
file UNAVAILABLE; it is never written and then hoped about. That rule is
inherited from ``probe.sandbox-state/1``, where bytes are served from a shared
archive only when the per-file hash agrees -- degrade to "unavailable", never to
a wrong answer.
"""

from __future__ import annotations

import contextlib
import gzip
import hashlib
import ntpath
import os
import re
import secrets
import subprocess
import tarfile
import tempfile
import unicodedata
from collections.abc import Callable, Iterator
from typing import Any

from ....foundation.os_backend import os_backend
from ...errors import RosError
from ...capture.code.git_remote import build_fetch_env, get_fetchable_remote, is_commit_id
from ...capture.code.verified_file import hash_file
from ...capture.code.code import is_inside_tree, tree_digest, wire_name
from ...delivery.link_life import LinkLife

#: A depth-1 fetch of one commit. Bounded for the same reason every other remote
#: call here is: an audit of many runs must not wedge on one unreachable host.
FETCH_TIMEOUT = 120.0
#: A fetch's reason for a file the run holds no capture row for: a held file that keeps it stays ``withheld``.
NO_CAPTURED_BYTES = "no captured bytes for this file"


class RestoreError(RosError):
    """The snapshot cannot be rebuilt from what was recorded."""


def _fetch_base(recorded_remote: str, commit: str, workdir: str) -> bool:
    """Materialise ``commit`` in a throwaway repo. False if it cannot be had.

    A depth-1 fetch of the commit brings its whole tree, so every ``source="git"``
    blob becomes readable from one network call rather than one per file.
    """
    remote = get_fetchable_remote(recorded_remote)
    if remote is None or not is_commit_id(commit):
        return False
    env = build_fetch_env(should_accept_new_host=True)
    subprocess.run(["git", "init", "-q", "."], cwd=workdir, capture_output=True, text=True, env=env)
    try:
        proc = subprocess.run(
            ["git", "fetch", "--depth", "1", "--quiet", "--", remote, commit],
            cwd=workdir,
            capture_output=True,
            text=True,
            env=env,
            timeout=FETCH_TIMEOUT,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False
    return proc.returncode == 0


_IS_WINDOWS = os.name == "nt"


def has_drive(path: str) -> bool:
    """`C:evil` leaves the folder it is joined to on Windows; anywhere else it is a plain file name."""
    return _IS_WINDOWS and bool(ntpath.splitdrive(path)[0])


def is_git_folder_path(path: str) -> bool:
    """Whether ``path`` leads into a `.git`, by any name a file system takes for it (`.GIT`, `.git.`, `git~1`, an
    invisible character in it): git runs programs that a config in there names."""
    parts = re.split(r"[\\/]", "".join(char for char in path if unicodedata.category(char) != "Cf"))
    return any(part.lower().partition(":")[0].rstrip(". ") in (".git", "git~1") for part in parts)


def check_is_new_folder(folder: str) -> None:
    """`RestoreError` when ``folder``, a real path, is there and is anything but an empty folder (or cannot be read)."""
    if not os.path.lexists(folder):
        return
    try:
        with os.scandir(folder) as found:
            is_empty = next(found, None) is None
    except OSError:
        is_empty = False
    if not is_empty:
        raise RestoreError(
            f"{folder} is not a new or empty folder, so nothing was written. Use another one: only the researcher, "
            "running this by hand, can replace files"
        )


@contextlib.contextmanager
def open_restore_folder(dest: str, *, can_replace: bool) -> Iterator[str]:
    """Make the folder a restore writes into, right before its first file, and give the path to write under.

    Without ``can_replace`` it must be new or empty, and is held until the restore ends, so two restores never fill
    one folder. The real path is used throughout: `new/..` names a folder with files before `new` exists."""
    if can_replace:
        os.makedirs(dest, exist_ok=True)
        yield dest
        return
    folder = os.path.realpath(dest)
    check_is_new_folder(folder)  # before `makedirs`, which could add a folder to one with files in it
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    try:
        os.mkdir(folder)
        is_ours = True
    except FileExistsError:
        is_ours = False
    with _hold_folder(folder, is_ours=is_ours):
        check_is_new_folder(folder)
        yield folder


@contextlib.contextmanager
def _hold_folder(folder: str, *, is_ours: bool) -> Iterator[None]:
    """Lock ``folder`` against another restore. Where a folder has no lock (Windows, some network disks), only the
    restore that made it (``is_ours``) may write into it."""
    with contextlib.ExitStack() as opened:
        try:
            held = os.open(folder, os.O_RDONLY)
            opened.callback(os.close, held)
            os_backend.flock(held, os_backend.LOCK_EX | os_backend.LOCK_NB)
        except BlockingIOError:
            raise RestoreError(f"another restore is writing into {folder}, so nothing was written") from None
        except OSError:
            if not is_ours:
                raise RestoreError(
                    f"{folder} cannot be locked on this disk, so nothing was written. Name a folder that is not there yet"
                ) from None
        yield


def _write(dest_root: str, entry: dict, data: bytes | None, link: str | None, *, can_replace: bool) -> None:
    """Write one restored entry under ``dest_root`` -- and only under it.

    Without ``can_replace`` a file that is already there is never touched, even one that came after
    `open_restore_folder` looked: the open (and `symlink`) fails instead.

    The manifest is server data. A symlink entry ``a -> /anywhere`` followed by a
    file entry ``a/victim.txt`` would otherwise make ``makedirs`` follow the link
    and ``unlink`` + ``open`` land OUTSIDE the destination (found by review).
    So no parent component of the target may be a symlink, and the parent's
    real path must sit inside the destination's real path, checked right before
    the write. A symlink AT the target is replaced, never followed.

    A write that fails (a full disk) leaves the file that was there, or none, never part of one.
    """
    if has_drive(entry["path"]):
        raise RestoreError(f"refusing to write {entry['path']!r}: it names a drive")
    if is_git_folder_path(entry["path"]):
        raise RestoreError(f"refusing to write {entry['path']!r}: it is in a git folder")
    root = os.path.realpath(dest_root)
    target = os.path.join(dest_root, entry["path"])
    parent = os.path.dirname(target) or dest_root
    rel = os.path.relpath(parent, dest_root)
    probe = dest_root
    for component in () if rel == "." else rel.split(os.sep):
        probe = os.path.join(probe, component)
        if os.path.islink(probe):
            raise RestoreError(f"refusing to write {entry['path']!r} through a symlinked directory")
    os.makedirs(parent, exist_ok=True)
    real_parent = os.path.realpath(parent)
    if real_parent != root and not real_parent.startswith(root + os.sep):
        raise RestoreError(f"refusing to write {entry['path']!r} outside the destination")
    if can_replace and os.path.lexists(target):
        if os.path.isdir(target) and not os.path.islink(target):
            raise RestoreError(f"refusing to replace directory {entry['path']!r} with a file")
    # Swapped in with a rename, never a hard link: some disks have none.
    made = os.path.join(parent, f".probe-restore-{secrets.token_hex(8)}") if can_replace else target
    is_made = False  # an open that failed made nothing: a file at `made` is somebody else's
    try:
        if link is not None:
            os.symlink(link, made)
            is_made = True
        else:
            with open(made, "xb") as fh:
                is_made = True
                fh.write(data or b"")
            # A restored tree whose entrypoint lost +x does not run.
            if entry.get("mode") == "100755":
                os.chmod(made, 0o755)
        if made != target:
            if os.name == "nt" and os.path.islink(target):
                os.unlink(target)  # Windows renames nothing over a link to a folder, even one that is gone
            os_backend.replace(made, target)
    except BaseException:
        if is_made:
            with contextlib.suppress(OSError):
                os.unlink(made)
        raise


def _is_valid_manifest_entry(entry: Any) -> bool:
    """Every entry needs string path+mode; withheld entries below 1 MiB omit sha256."""
    if not isinstance(entry, dict):
        return False
    if not isinstance(entry.get("path"), str) or not isinstance(entry.get("mode"), str):
        return False
    sha = entry.get("sha256")
    if entry.get("source") == "withheld":
        return sha is None or isinstance(sha, str)
    return isinstance(sha, str)


def get_name_holds(manifest: dict[str, Any]) -> list[str]:
    """Paths held back by their name (a `.env`): in ``skipped`` with reason ``secret`` and no manifest entry, so
    no size or sha256 was recorded. A `probe run allow-file` row lets one through after the run (D14 c rev)."""
    has_entry = {e.get("path") for e in manifest.get("entries") or [] if isinstance(e, dict)}
    return sorted({
        s["path"] for s in manifest.get("skipped") or []
        if isinstance(s, dict) and s.get("reason") == "secret" and isinstance(s.get("path"), str)
        and s["path"] not in has_entry and is_inside_tree(s["path"])
    })


def restore_snapshot(
    manifest: dict[str, Any],
    dest: str,
    *,
    archive_path: str | None = None,
    blob_fetch: Callable[[list[dict[str, Any]]], dict[str, bytes | None]] | None = None,
    verify_only: bool = False,
    can_replace: bool = False,
) -> dict[str, Any]:
    """Rebuild the tree described by ``manifest`` into ``dest``: a new or empty folder, unless ``can_replace``.

    ``archive_path`` is the downloaded ``code-bytes`` tarball, or None when the
    snapshot had nothing pending (or when the caller could not fetch it -- in
    which case those files are reported unavailable rather than silently absent).

    ``blob_fetch`` is the per-file source (0193, the default): given the ``source="blob"``
    entries, it returns a mapping ``{path: bytes}`` for the ones it could fetch
    (a missing key, or ``None``, means "no captured bytes for this file"; a
    mapping with a ``reasons`` attribute names WHY per path). It is consulted
    before the archive, so a run whose files were captured as artifact rows
    restores without any tarball, and a run that holds both takes each file
    from whichever has it; every byte is still verified against the manifest's
    sha256 here, exactly like the archive path. ``capture_blob_fetch`` is the
    SDK's implementation over a run's capture rows.

    ``verify_only`` resolves and hashes everything without writing, which is how
    a fleet gets swept for "which of these can actually be rebuilt?".

    A ``withheld`` entry (held back as a possible key) that ``blob_fetch`` has
    bytes for was let through after the run (`probe run allow-file`, D14 c rev):
    verified against the manifest's sha256 when it has one (1 MiB and up), else
    written as ``restored_after_run`` with ``tree_matches`` False (the bytes
    that ran are unproven). A withheld entry whose fetch failed (not "no row")
    is ``unavailable``. A file held by its name (`get_name_holds`) is asked of
    ``blob_fetch`` too, flagged ``is_name_hold``; one it has bytes for is
    written ``restored_after_run``, one it has none for is left out as before.

    Returns ``{"files": [...], "n_restored", "n_unavailable", "tree_sha256",
    "tree_matches"}``. Each file carries ``path``, ``source``, ``status``
    (``restored`` | ``verified`` | ``restored_after_run`` | ``unavailable``) and,
    when unavailable, a ``reason``.
    """
    entries = manifest.get("entries") or []
    if not entries:
        raise RestoreError("manifest carries no entries; nothing to restore")
    for entry in entries:
        if not _is_valid_manifest_entry(entry):
            # Checked BEFORE any file is written: a KeyError halfway through a
            # restore would leave a half-built tree with no report.
            raise RestoreError(f"manifest entry is malformed: {entry!r}"[:300])

    # source="blob" members, keyed by path.
    archived: dict[str, tarfile.TarInfo] = {}
    tar: tarfile.TarFile | None = None
    gz = None
    if archive_path and os.path.isfile(archive_path):
        gz = gzip.open(archive_path, "rb")
        tar = tarfile.open(fileobj=gz, mode="r")
        archived = {m.name: m for m in tar.getmembers()}

    fetched: Any = None
    name_holds: list[dict[str, Any]] = []
    if blob_fetch is not None:
        wanted = [e for e in entries if e.get("source") in ("blob", "withheld") and e.get("mode") != "120000"]
        name_holds = [
            {"path": p, "mode": "100644", "source": "withheld", "is_name_hold": True} for p in get_name_holds(manifest)
        ]
        try:
            fetched = blob_fetch([*wanted, *name_holds])
        except RosError as exc:
            # The store said no for the whole batch (retention lock, storage
            # down). Every captured file reads as unavailable with that reason
            # instead of the restore dying with a traceback. A name hold may
            # have no row at all, so it is left out as before.
            fetched = _Unavailable(f"download refused: {exc}", [e["path"] for e in wanted])
    tmp_repo: tempfile.TemporaryDirectory[str] | None = None
    have_git = False
    needs_git = any(e.get("source") == "git" for e in entries)
    remote = manifest.get("remote")
    base = manifest.get("base_commit")
    if needs_git and remote and base:
        tmp_repo = tempfile.TemporaryDirectory(prefix="probe-restore-", ignore_cleanup_errors=True)
        have_git = _fetch_base(str(remote), str(base), tmp_repo.name)

    results: list[dict[str, Any]] = []
    held_folder = contextlib.ExitStack()
    try:
        if not verify_only:
            dest = held_folder.enter_context(open_restore_folder(dest, can_replace=can_replace))
        for entry in sorted([*entries, *name_holds], key=lambda e: str(e.get("path"))):
            path, source = entry.get("path"), entry.get("source")
            if not isinstance(path, str) or not is_inside_tree(path) or is_git_folder_path(path):
                # A manifest is data from the server; a path that would land
                # outside `dest` is refused before any branch touches disk.
                results.append(
                    {
                        "path": str(path),
                        "source": source,
                        "status": "unavailable",
                        "reason": "path is not a relative path inside the tree, or is in a git folder",
                    }
                )
                continue
            data: bytes | None = None
            link: str | None = None
            reason: str | None = None

            if entry.get("mode") == "120000":
                link = entry.get("symlink_target")
                if link is None and source == "blob" and path in archived:
                    link = archived[path].linkname
                if link is None:
                    reason = "symlink target not recorded"
            elif source == "git":
                blob = entry.get("blob")
                if have_git and not is_commit_id(blob):
                    reason = "its git object is not recorded"
                elif not have_git:
                    reason = (
                        f"cannot fetch {str(base)[:12] if base else 'base'} from "
                        f"{remote or 'no recorded remote'}"
                    )
                else:
                    proc = subprocess.run(
                        ["git", "cat-file", "blob", blob],
                        cwd=tmp_repo.name,
                        capture_output=True,
                    )
                    if proc.returncode == 0:
                        data = proc.stdout
                    else:
                        reason = f"blob {blob[:12]} not in the fetched commit"
            elif source == "reference":
                # Deliberately off-platform: too large to copy per run, so the
                # record identifies it rather than storing it. Not a failure and
                # not a restore -- reported as its own outcome so a reader knows
                # the file exists somewhere specific and is not here.
                results.append(
                    {
                        "path": path,
                        "source": source,
                        "status": "referenced",
                        "uri": entry.get("uri"),
                        "host": entry.get("host"),
                        "sha256": entry.get("sha256"),
                    }
                )
                continue
            elif source == "withheld" and fetched is not None and fetched.get(path) is not None:
                data = fetched[path]  # let through after the run: verified below when the record has a sha256
            elif source == "withheld" and _get_fetch_reason(fetched, path) not in (None, NO_CAPTURED_BYTES):
                # It has a row but the download failed: a failure, never "held back".
                reason = _get_fetch_reason(fetched, path)
            elif source == "withheld" and entry.get("is_name_hold"):
                continue  # held by its name and never let through: not part of the tree, as before
            elif source == "withheld":
                # Left out at capture because its content held a credential
                # (a possible key): never uploaded, so nothing to fetch.
                # Its own outcome, like a reference: not a failure of restore.
                results.append(
                    {
                        "path": path,
                        "source": source,
                        "status": "withheld",
                        "reason": entry.get("reason") or "secret",
                    }
                )
                continue
            elif source == "blob":
                if fetched is not None and fetched.get(path) is not None:
                    data = fetched[path]
                elif tar is None or path not in archived:
                    # Read AFTER the get above: a lazy fetch records its reasons
                    # as it loads. Never truth-test the mapping -- an empty one
                    # is still an answer. The rows were asked first, so their
                    # reason beats "not in the archive either".
                    fetch_reason = _get_fetch_reason(fetched, path)
                    if fetched is None:
                        reason = (
                            "code-bytes archive unavailable"
                            if tar is None
                            else "not present in the code-bytes archive"
                        )
                    elif tar is None:
                        reason = fetch_reason or NO_CAPTURED_BYTES
                    else:
                        reason = fetch_reason or "not present in the code-bytes archive"
                else:
                    # Bounded by the recorded size: a hostile archive can declare
                    # a member far larger than the manifest says, and the sha
                    # check only runs after the read. A short or long member is a
                    # mismatch, reported exactly like wrong bytes.
                    expected = int(entry.get("size") or 0)
                    member = archived[path]
                    if member.size != expected:
                        reason = (
                            f"sha256 mismatch (archive member size {member.size} != recorded "
                            f"{expected})"
                        )
                    else:
                        stream = tar.extractfile(member)
                        data = stream.read(expected + 1) if stream is not None else b""
            else:
                reason = f"unknown source {source!r}"

            is_after_run = source == "withheld" and not entry.get("sha256")
            if reason is None and link is None and not is_after_run:
                got = hashlib.sha256(data or b"").hexdigest()
                if got != entry.get("sha256"):
                    # Never write a file whose bytes disagree with the record.
                    reason = f"sha256 mismatch (recorded {str(entry.get('sha256'))[:12]})"

            if reason is not None:
                results.append(
                    {"path": path, "source": source, "status": "unavailable", "reason": reason}
                )
                continue

            if not verify_only:
                try:
                    _write(dest, entry, data, link, can_replace=can_replace)
                except (RestoreError, OSError) as exc:
                    results.append(
                        {"path": path, "source": source, "status": "unavailable", "reason": str(exc)}
                    )
                    continue
            results.append(
                {
                    "path": path,
                    "source": source,
                    "status": "restored_after_run" if is_after_run else ("verified" if verify_only else "restored"),
                }
            )
    finally:
        held_folder.close()
        if tar is not None:
            tar.close()
        if gz is not None:
            gz.close()
        if tmp_repo:
            tmp_repo.cleanup()

    unavailable = [r for r in results if r["status"] == "unavailable"]
    referenced = [r for r in results if r["status"] == "referenced"]
    withheld = [r for r in results if r["status"] == "withheld"]
    after_run = [r["path"] for r in results if r["status"] == "restored_after_run"]
    # Recompute the tree identity over what we actually produced. It can only
    # match when every file resolved, which is precisely the claim being made.
    tree = tree_digest(entries)

    return {
        "files": results,
        "n_restored": len(results) - len(unavailable) - len(referenced) - len(withheld),
        "n_unavailable": len(unavailable),
        # Held a credential at capture and was never uploaded.
        "n_withheld": len(withheld),
        "withheld": [r["path"] for r in withheld],
        # Held back at capture, uploaded after the run with no record of the bytes that ran: counted restored.
        **({"restored_after_run": after_run} if after_run else {}),
        # Off-platform by design, so NOT counted as a failure -- but the tree on
        # disk is still incomplete, so `tree_matches` stays False. A reader has to
        # be able to tell "rebuilt" from "rebuilt except the 40GB checkpoint".
        "n_referenced": len(referenced),
        "referenced": [
            {"path": r["path"], "uri": r.get("uri"), "host": r.get("host")}
            for r in referenced
        ],
        "tree_sha256": tree,
        "tree_matches": (
            tree == manifest.get("tree_sha256")
            and not unavailable
            and not referenced
            and not withheld
            and not after_run
        ),
    }


def _get_fetch_reason(fetched: Any, path: str) -> str | None:
    """Why ``blob_fetch`` has no bytes for ``path``, or None. Read AFTER a ``get``: a lazy fetch records as it loads."""
    reasons = getattr(fetched, "reasons", None) if fetched is not None else None
    return reasons.get(path) if reasons is not None else None


def verify_restored_tree(manifest: dict[str, Any], root: str) -> list[str]:
    """Paths under ``root`` whose bytes disagree with the manifest, or are absent.

    Used after a restore to prove the tree on disk is the tree that was recorded,
    rather than trusting that the writes went where they were told.
    """
    bad: list[str] = []
    for entry in manifest.get("entries") or []:
        target = os.path.join(root, entry["path"])
        if entry.get("mode") == "120000":
            if not os.path.islink(target) or os.readlink(target) != entry.get(
                "symlink_target"
            ):
                bad.append(entry["path"])
            continue
        if not os.path.isfile(target):
            bad.append(entry["path"])
            continue
        if hash_file(target)[0] != entry.get("sha256"):
            bad.append(entry["path"])
    return bad


# --- per-file capture rows (0193) --------------------------------------------

#: One `download/batch` call per this many ids (the server's cap).
CAPTURE_DOWNLOAD_BATCH = 1000
#: Files fetched per lazy batch, and how many of them at once. A batch is held
#: in memory only until the restore loop walks past it, so a 4,600-file tree
#: costs one batch of bytes at a time, not the whole tree.
CAPTURE_FETCH_BATCH = 256
CAPTURE_GET_WORKERS = 16


class _Unavailable(dict):
    """A fetch that could not even ask: every path it was asked for carries the
    batch's reason. A real dict of reasons, not a "same answer for any key"
    subclass -- an empty dict subclass is falsy and `or {}` swaps it out."""

    def __init__(self, reason: str, paths: list[str]) -> None:
        super().__init__()
        self.reasons: dict[str, str] = {p: reason for p in paths}


class _LazyBlobs(dict):
    """``{path: bytes}`` that fetches on demand in batches of
    ``CAPTURE_FETCH_BATCH`` (each batch ``CAPTURE_GET_WORKERS`` wide) and keeps
    only the batch being restored. The restore loop walks entries in manifest
    order, so the batch containing the requested path is loaded and the one
    before it is dropped. ``reasons`` names why a path has no bytes."""

    def __init__(self, order: list[str], load) -> None:
        super().__init__()
        self._order = order
        self._index = {p: i for i, p in enumerate(order)}
        self._load = load
        self._loaded: set[str] = set()
        self.reasons: dict[str, str] = {}

    def _ensure(self, path: str) -> None:
        if path in self._loaded or path not in self._index:
            return
        i = self._index[path]
        batch = self._order[i : i + CAPTURE_FETCH_BATCH]
        self.clear()
        loaded = self._load(batch)
        self.update(loaded)
        # Everything the loader returned counts as loaded -- a twin path served
        # by a row in this batch must not be presigned and fetched again later.
        self._loaded.update(loaded)
        for p in batch:
            self.setdefault(p, None)
            self._loaded.add(p)

    def get(self, path, default=None):  # noqa: D102 -- dict protocol
        self._ensure(path)
        return super().get(path, default)

    def __getitem__(self, path):
        self._ensure(path)
        return super().__getitem__(path)


def capture_blob_fetch(client: Any, files: list[dict[str, Any]], *, warn=None):
    """A ``restore_snapshot`` blob_fetch over a run's old copy (`old_copy.OldCopy.files`).

    Each manifest entry is matched to its file by ``(path, sha256)`` -- the
    identity the server keys on, with the path NFC-normalised the way the server
    stores it -- never by env_ref: a run can hold several snapshots and the same
    bytes under the same path serve all of them. Downloads are presigned in
    chunks of ``CAPTURE_DOWNLOAD_BATCH`` and fetched lazily, ``CAPTURE_FETCH_BATCH``
    files at a time; a file with no row, a ``refused``/``unknown`` verdict, or a
    failed GET is absent from the result WITH its reason, and restore reports it
    by path. ``warn`` (optional) receives one line per problem."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    by_identity: dict[tuple[str, str], str] = {}
    by_name: dict[str, list[dict[str, Any]]] = {}  # path -> its files, oldest first
    for file in sorted(files, key=lambda f: str(f.get("created_at") or "")):
        by_identity.setdefault((file["path"], file.get("content_hash")), file["artifact_id"])
        by_name.setdefault(file["path"], []).append(file)

    def _find_released(name: str, entry: dict[str, Any]) -> str | None:
        """The newest row at ``name`` with the entry's recorded size: a withheld entry under 1 MiB has no sha256
        (D14 c rev), and an earlier snapshot's row there may hold other bytes. A name hold records no size: any."""
        for file in reversed(by_name.get(name, ())):
            if entry.get("is_name_hold") or (
                isinstance(entry.get("size"), int) and file.get("size_bytes") == entry["size"]
            ):
                return file["artifact_id"]
        return None

    def _say(message: str) -> None:
        if warn is not None:
            warn(message)

    def fetch(entries: list[dict[str, Any]]):
        wanted: dict[str, list[str]] = {}  # artifact id -> every manifest path it serves
        blobs = _LazyBlobs([e["path"] for e in entries], lambda batch: _load(batch))
        for entry in entries:
            name = wire_name(entry.get("path") or "")
            if entry.get("source") == "withheld" and not entry.get("sha256"):
                aid = _find_released(name, entry)
            else:
                aid = by_identity.get((name, entry.get("sha256")))
            if aid is None:
                blobs.reasons[entry["path"]] = NO_CAPTURED_BYTES
            else:
                # An NFC and an NFD spelling of one file with the same bytes share
                # one row; both paths are restored from it.
                wanted.setdefault(aid, []).append(entry["path"])
        path_to_aid = {p: a for a, paths in wanted.items() for p in paths}

        def _load(batch: list[str]) -> dict[str, bytes | None]:
            out: dict[str, bytes | None] = {}
            ids = list(dict.fromkeys(path_to_aid[p] for p in batch if p in path_to_aid))
            urls: dict[str, tuple[str, LinkLife]] = {}
            for start in range(0, len(ids), CAPTURE_DOWNLOAD_BATCH):
                chunk = ids[start : start + CAPTURE_DOWNLOAD_BATCH]
                try:
                    presigned = client.presign_download_batch(chunk)
                except RosError as exc:
                    for aid in chunk:
                        for p in wanted[aid]:
                            blobs.reasons[p] = f"download refused: {exc}"
                    _say(f"warning: could not presign {len(chunk)} downloads: {exc}")
                    continue
                life = LinkLife.start(presigned.get("expires_in"))
                for aid, item in (presigned.get("items") or {}).items():
                    url = (item or {}).get("download_url")
                    if url and aid in wanted:
                        urls[aid] = (url, life)
                for aid, reason in (presigned.get("refused") or {}).items():
                    if aid in wanted:
                        for p in wanted[aid]:
                            blobs.reasons[p] = f"download refused: {reason}"
                for aid in presigned.get("unknown") or []:
                    if aid in wanted:
                        for p in wanted[aid]:
                            blobs.reasons[p] = "no live artifact row for this file"

            def _get(aid: str) -> bytes:
                url, life = urls[aid]
                return client.transport.get_url(client.presign_download(aid) if life.is_old() else url)

            with ThreadPoolExecutor(max_workers=CAPTURE_GET_WORKERS) as pool:
                futures = {pool.submit(_get, aid): aid for aid in urls}
                for fut in as_completed(futures):
                    aid = futures[fut]
                    try:
                        data = fut.result()
                        for p in wanted[aid]:
                            out[p] = data
                    except Exception as exc:  # noqa: BLE001 -- reported per file by restore
                        for p in wanted[aid]:
                            blobs.reasons[p] = "download failed"
                            out[p] = None
                        _say(f"warning: could not download {', '.join(wanted[aid])}: {exc}")
            return out

        return blobs

    return fetch
