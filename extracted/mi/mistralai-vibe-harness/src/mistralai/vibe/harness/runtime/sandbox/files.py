"""Write files into a Workflow sandbox from a named source.

A write request carries a ``FileSource``: the name of a resolver registered in the worker's
memory and opaque references. The driver resolves the source inside its own activity, so the
file bytes never enter Workflow history. The built-in inline resolver is the exception: it
carries content the Workflow already holds. The resolver may report what it resolved, and the
driver returns that report unchanged; neither the Harness nor the driver reads it.
"""

import errno
import io
import os
import posixpath
import shutil
import stat
import tarfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Annotated, Protocol

from pydantic import Field, JsonValue, TypeAdapter, field_validator

from ...core import protocol as core_protocol
from ...sandbox_helpers import state_root
from ..errors import ApplicationFailure
from ..logging import get_logger
from ..model import RuntimeModel
from ..sandbox_loss import (
    SandboxLostError,
    is_sandbox_lost_error,
    sandbox_lost_message,
)
from .layout import (
    HARNESS_FILES_ROOT,
    PREVIOUS_SANDBOX_FILES_ROOT,
    SANDBOX_FILES_ROOT,
)

logger = get_logger(__name__)


class FileSource(RuntimeModel):
    resolver: Annotated[str, Field(min_length=1)]
    refs: JsonValue = None


class SandboxWriteFilesRequest(RuntimeModel):
    """Write the files of one source under an absolute sandbox root."""

    root: str
    """The absolute folder to write the files under."""
    source: FileSource
    """References to the files: ``resolve_file_source()`` in an activity reads the bytes."""
    replace: bool = False
    """Whether to delete what ``root`` holds before writing."""

    @field_validator("root")
    @classmethod
    def _validate_root(cls, value: str) -> str:
        return normalized_sandbox_root(value)


class SandboxWriteFilesResult(RuntimeModel):
    """Where one write put the files."""

    root: str
    """Where the files are. A driver may place them elsewhere than the requested root."""

    source_result: JsonValue = None
    """The ``result`` of ``resolve_file_source()``, unchanged."""


@dataclass(frozen=True, slots=True)
class ResolvedFile:
    path: str
    """POSIX path relative to the root."""

    content: bytes
    executable: bool = False
    read_only: bool = False
    """Write the file without write permission: ``0o444``, or ``0o555`` when also executable.

    Drivers write over an existing read-only file at the same path. A process in the sandbox that
    runs as the file owner or as root can still change the mode, so this marks content the agent
    should not edit; it does not protect it.
    """

    @property
    def mode(self) -> int:
        """The permission bits drivers give the written file."""

        mode = 0o755 if self.executable else 0o644
        return mode & ~0o222 if self.read_only else mode


@dataclass(frozen=True, slots=True)
class ResolvedFiles:
    files: tuple[ResolvedFile, ...]
    result: JsonValue = None


class FileResolver(Protocol):
    async def __call__(self, refs: JsonValue) -> ResolvedFiles: ...


_RESOLVERS: dict[str, FileResolver] = {}

INLINE_FILE_RESOLVER = "inline"
"""Resolve files whose content travels in the references themselves.

Use it only for content the Workflow already holds: the references enter Workflow history.
"""


class InlineFile(RuntimeModel):
    path: str
    content: str


_INLINE_FILES = TypeAdapter(list[InlineFile])


async def _resolve_inline_files(refs: JsonValue) -> ResolvedFiles:
    return ResolvedFiles(
        files=tuple(
            ResolvedFile(path=file.path, content=file.content.encode())
            for file in _INLINE_FILES.validate_python(refs)
        )
    )


_BUILTIN_RESOLVERS: dict[str, FileResolver] = {INLINE_FILE_RESOLVER: _resolve_inline_files}


def register_file_resolver(name: str, resolver: FileResolver) -> None:
    """Make ``resolver`` available to every sandbox driver that runs in this process.

    A name keeps one resolver for the life of the process, so a pending write never changes
    resolver. Registering the same resolver again does nothing.
    """

    if name in _BUILTIN_RESOLVERS:
        raise ValueError(f"{name!r} names a built-in file resolver")
    current = _RESOLVERS.get(name)
    if current is not None and current is not resolver:
        raise ValueError(f"another file resolver is already registered as {name!r}")
    _RESOLVERS[name] = resolver


async def resolve_file_source(source: FileSource) -> ResolvedFiles:
    """Read the files that ``source`` references. Call it in an activity: it reads the bytes.

    Args:
        source: The ``source`` of a ``SandboxWriteFilesRequest``.
    """
    resolver = _BUILTIN_RESOLVERS.get(source.resolver) or _RESOLVERS.get(source.resolver)
    if resolver is None:
        raise RuntimeError(
            f"no file resolver named {source.resolver!r} is registered on this worker"
        )
    resolved = await resolver(source.refs)
    files: dict[str, ResolvedFile] = {}
    for file in resolved.files:
        path = normalized_relative_path(file.path)
        if path in files:
            raise ValueError(f"file source {source.resolver!r} returned {path!r} twice")
        files[path] = ResolvedFile(
            path=path, content=file.content, executable=file.executable, read_only=file.read_only
        )
    return ResolvedFiles(files=tuple(files.values()), result=resolved.result)


MAX_INLINE_FILE_BYTES = 1024 * 1024
"""Inline files enter an activity input, which must stay under Temporal's payload limit.

The limit applies to the encoded references: JSON content is escaped again there.
"""


def inline_file_source(path: str, content: str) -> FileSource:
    """Carry one text file in the write request itself.

    ``path`` must come from ``normalized_relative_path``. Raise ``ValueError`` before any write
    when the encoded request exceeds ``MAX_INLINE_FILE_BYTES``.
    """

    files = [InlineFile(path=path, content=content)]
    size = len(_INLINE_FILES.dump_json(files))
    if size > MAX_INLINE_FILE_BYTES:
        raise ValueError(
            f"{size} encoded bytes exceed the {MAX_INLINE_FILE_BYTES}-byte limit "
            "for a file carried in the write request"
        )
    return FileSource(
        resolver=INLINE_FILE_RESOLVER, refs=_INLINE_FILES.dump_python(files, mode="json")
    )


class SandboxFileWriter(Protocol):
    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult: ...


class LossAwareSandboxFileWriter(SandboxFileWriter, Protocol):
    """A file writer that also says whether it replaces its sandbox after a confirmed loss."""

    @property
    def replaces_on_loss(self) -> bool: ...


class SandboxFilesFilesystemHandler:
    """Write Core filesystem Actions as sandbox files under a root outside the workspace.

    The driver chooses where the root lives, so the returned path is the one the model can read.
    """

    def __init__(
        self, sandbox: LossAwareSandboxFileWriter, *, root: str = HARNESS_FILES_ROOT
    ) -> None:
        self._sandbox = sandbox
        self._root = normalized_sandbox_root(root)

    async def execute(self, action: core_protocol.FilesystemAction) -> str:
        path = normalized_relative_path(action.operation.workspace_path)
        try:
            written = await self._sandbox.write_files(
                SandboxWriteFilesRequest(
                    root=self._root,
                    source=inline_file_source(path, action.operation.content),
                )
            )
        except BaseException as error:
            # The driver re-raises its own loss error; give the caller the host-neutral
            # `SandboxLostError` with the shared loss text, as `SandboxFilesystemHandler` does.
            if is_sandbox_lost_error(error):
                replaces_on_loss = self._sandbox.replaces_on_loss
                raise SandboxLostError(
                    sandbox_lost_message(replaces_on_loss=replaces_on_loss),
                    retryable=replaces_on_loss,
                ) from error
            raise
        return posixpath.join(written.root, path)


def normalized_relative_path(path: str) -> str:
    if not path or "\0" in path or "\\" in path or path.startswith("/"):
        raise ValueError(f"file path must be relative to the root: {path!r}")
    if ".." in path.split("/"):
        raise ValueError(f"file path must stay under the root: {path!r}")
    normalized = posixpath.normpath(path)
    if normalized in {"", "."}:
        raise ValueError(f"file path must name a file: {path!r}")
    return normalized


def normalized_sandbox_root(root: str) -> str:
    if "\0" in root or not root.startswith("/") or ".." in root.split("/"):
        raise ValueError(f"sandbox root must be an absolute path without '..': {root!r}")
    normalized = "/" + posixpath.normpath(root).lstrip("/")
    if normalized == "/":
        raise ValueError("sandbox root must not be '/'")
    return normalized


def is_normalized_absolute_posix_path(path: str) -> bool:
    """Whether ``path`` is an absolute, normalized POSIX path other than ``/``."""
    return (
        path.startswith("/")
        and not path.startswith("//")
        and posixpath.normpath(path) == path
        and path != "/"
    )


def sandbox_paths_overlap(first: str, second: str) -> bool:
    return first == second or first.startswith(f"{second}/") or second.startswith(f"{first}/")


# TODO(previous-files-root): remove once no Session from before the files root moved can run.
def previous_sandbox_files_path(path: str) -> str:
    """Where ``path``, under ``SANDBOX_FILES_ROOT``, was before that root moved.

    Any other path is returned unchanged.
    """

    if not path.startswith(f"{SANDBOX_FILES_ROOT}/"):
        return path
    return PREVIOUS_SANDBOX_FILES_ROOT + path.removeprefix(SANDBOX_FILES_ROOT)


# TODO(previous-files-root): remove once no Session from before the files root moved can run.
def previous_sandbox_files_folder(path: str) -> str | None:
    """The folder directly under the root ``SANDBOX_FILES_ROOT`` moved from that holds ``path``.

    A skill catalog saved before the move names such a folder. None for any other path.
    """

    if not path.startswith(f"{PREVIOUS_SANDBOX_FILES_ROOT}/"):
        return None
    name = path.removeprefix(f"{PREVIOUS_SANDBOX_FILES_ROOT}/").split("/", 1)[0]
    if name in {"", ".", ".."}:
        return None
    return f"{PREVIOUS_SANDBOX_FILES_ROOT}/{name}"


def write_files_to_folder(folder: Path, files: Sequence[ResolvedFile]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for file in files:
        target = folder / file.path
        target.parent.mkdir(parents=True, exist_ok=True)
        # An earlier write may have left a read-only file here, which cannot be opened for writing.
        # Windows also refuses to delete it, so make it writable first; POSIX needs only the unlink.
        if target.is_file() and not target.is_symlink():
            target.chmod(0o600)
        target.unlink(missing_ok=True)
        target.write_bytes(file.content)
        target.chmod(file.mode)


# Windows refuses to delete a read-only file or folder. On POSIX the mode of the folder that holds
# an entry decides its delete, never the entry's own, so there a changed mode cannot help, and a
# link the sandbox swaps in at the name would pass that change to its target.
_READ_ONLY_REFUSES_DELETE = os.name == "nt"


def _make_writable_and_retry(
    function: Callable[..., object], failed_path: str, error: BaseException
) -> None:
    if isinstance(error, FileNotFoundError):
        return
    if (
        not _READ_ONLY_REFUSES_DELETE
        or not isinstance(error, PermissionError)
        or function not in (os.unlink, os.rmdir)
    ):
        raise error
    # A followed link would change the mode of whatever it points to, outside the tree, and the
    # sandbox may own this one. The check refuses a link already there; where Python can, the
    # change also does not follow one swapped in after the check.
    if os.path.islink(failed_path) or os.path.isjunction(failed_path):
        raise error
    mode = stat.S_IRWXU if function is os.rmdir else stat.S_IREAD | stat.S_IWRITE
    if os.chmod in os.supports_follow_symlinks:
        os.chmod(failed_path, mode, follow_symlinks=False)
    else:
        os.chmod(failed_path, mode)
    function(failed_path)


# The extended-length form of a Windows path is not limited to 260 characters. A workspace can
# hold deeper trees than that, `node_modules` for instance, and unless long paths are enabled
# machine-wide, Windows refuses to delete their entries by their ordinary path.
def _windows_long_path(absolute_path: str) -> str:
    if absolute_path.startswith("\\\\?\\"):
        return absolute_path
    if absolute_path.startswith("\\\\"):
        return "\\\\?\\UNC\\" + absolute_path.removeprefix("\\\\")
    return "\\\\?\\" + absolute_path


def _deletable(path: Path) -> str:
    if os.name != "nt":
        return os.fspath(path)
    return _windows_long_path(os.path.abspath(path))


def remove_file(path: Path) -> None:
    """Delete ``path``, a read-only file included. A missing path is fine.

    Windows refuses to delete a read-only file, so on such a refusal this makes the file writable
    and deletes it again. Any other error, or a second refusal, propagates: the caller decides
    whether a leftover is acceptable.
    """

    target = _deletable(path)
    try:
        os.unlink(target)
    except OSError as error:
        _make_writable_and_retry(os.unlink, target, error)


def remove_tree(path: Path) -> None:
    """Delete ``path`` and everything under it, read-only files included. A missing path is fine.

    Windows refuses to delete a read-only file or folder, and drivers write session files read-only,
    so on such a refusal this makes the entry writable and deletes it again. An entry it still
    cannot delete does not stop it: it deletes all it can, then raises the first error, so the
    caller decides whether a leftover is acceptable.
    """

    errors: list[OSError] = []

    def keep_going(function: Callable[..., object], failed_path: str, error: BaseException) -> None:
        try:
            _make_writable_and_retry(function, failed_path, error)
        except OSError as failure:
            errors.append(failure)

    shutil.rmtree(_deletable(path), onexc=keep_going)
    if errors:
        raise errors[0]


def remove_file_root(path: Path) -> None:
    """Delete a sandbox file root at teardown, best effort: a leftover is logged, not raised.

    Agent commands can leave entries there that the worker cannot delete, and a failed delete
    must not fail the Session it ends.
    """

    try:
        remove_tree(path)
    except OSError as error:
        logger.warning(
            "Sandbox file root was not removed", path=str(path), error_type=type(error).__name__
        )


class HostFolderRefusedError(ApplicationFailure):
    """A host folder a sandbox driver will not keep files in: one it did not make, or one it
    cannot make private to the user. Another attempt would find the same folder, so it is not
    retried."""

    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=False)


def _host_folder_refused(
    folder: Path, error: state_root.PrivateDirectoryError
) -> HostFolderRefusedError:
    return HostFolderRefusedError(
        f"Sandbox host folder {folder} {error.strerror}. Run chmod go-w on it, remove it, or "
        "ask its owner to."
    )


def _make_existing_private_directory(folder: Path) -> None:
    """Make an existing host folder private to the effective user without creating it.

    Raises ``FileNotFoundError`` when ``folder`` is missing and ``state_root.PrivateDirectoryError``
    when it is a link, a non-directory, or cannot be made private.
    """

    if state_root.os.name == "nt":
        try:
            status = state_root.os.lstat(folder)
            is_reparse = stat.S_ISLNK(status.st_mode) or state_root.os.path.isjunction(folder)
        except PermissionError as error:
            raise state_root.PrivateDirectoryError(
                folder, "cannot be opened by this user"
            ) from error
        if is_reparse:
            raise state_root.PrivateDirectoryError(folder, "is a reparse point, not a folder")
        if not stat.S_ISDIR(status.st_mode):
            raise state_root.PrivateDirectoryError(folder, "is not a folder")
        from ...sandbox_helpers.processes.windows import protect_state_directory  # noqa: PLC0415

        try:
            protect_state_directory(folder)
        except PermissionError as error:
            raise state_root.PrivateDirectoryError(
                folder, "cannot be made private by this user"
            ) from error
        except OSError as error:
            if error.errno != errno.ELOOP:
                raise
            raise state_root.PrivateDirectoryError(
                folder, "is a reparse point, not a folder"
            ) from error
        return

    try:
        descriptor = os.open(
            folder,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
    except PermissionError as error:
        raise state_root.PrivateDirectoryError(folder, "cannot be opened by this user") from error
    except OSError as error:
        if error.errno not in (errno.ELOOP, errno.ENOTDIR):
            raise
        raise state_root.PrivateDirectoryError(folder, "is not a folder") from error
    try:
        state_root.secure_posix_directory(descriptor, folder)
    finally:
        os.close(descriptor)


def make_private_host_folder(folder: Path) -> None:
    """Make the host folder ``folder`` private to the user (``state_root.open_private_directory``),
    or refuse it with a ``HostFolderRefusedError`` that names it, says what is wrong with it, and
    how to fix it.

    The fix is on the folder itself: a restored state names the folders it uses, so a session
    cannot move to other ones.
    """

    try:
        state_root.make_private_directory(folder)
    except state_root.PrivateDirectoryError as error:
        raise _host_folder_refused(folder, error) from error


def make_existing_private_host_folder(folder: Path) -> None:
    """Make the existing host folder ``folder`` private to the user without creating it, or refuse
    it with a ``HostFolderRefusedError``. Raises ``FileNotFoundError`` when ``folder`` is missing.
    """

    try:
        _make_existing_private_directory(folder)
    except state_root.PrivateDirectoryError as error:
        raise _host_folder_refused(folder, error) from error


def make_private_host_folder_or_warn(folder: Path) -> bool:
    """Make the host folder ``folder`` private to the user, as ``make_private_host_folder``
    does, and say whether it did, so that a delete removes what the folder holds only then.

    A missing folder is not made again. A refused folder is named in a warning and left as it
    is, with what it holds: a removal in it could reach files that are not the sandbox's.
    """

    try:
        _make_existing_private_directory(folder)
    except FileNotFoundError:
        return False
    except state_root.PrivateDirectoryError as error:
        logger.warning(
            "Sandbox host folder was left as it is", folder=str(folder), problem=error.strerror
        )
        return False
    return True


def private_host_folders(folders: Sequence[Path], refused: set[Path]) -> bool:
    """Make each host folder of ``folders``, outermost first, private to the user, as
    ``make_private_host_folder_or_warn`` does, and say whether all of them are.

    It stops at the first one that is missing or refused, and adds it to ``refused``. A folder
    already in ``refused`` stops it too, without another warning, so a delete that meets one
    refused folder above several of its folders names it once.
    """

    for folder in folders:
        if folder in refused or not make_private_host_folder_or_warn(folder):
            refused.add(folder)
            return False
    return True


def looks_like_a_private_host_folder(folder: Path) -> bool:
    """Whether ``folder`` already looks private to the effective user, without changing it.

    For a read-only check, such as a diagnostic count over folders a caller is not otherwise
    touching: unlike ``private_host_folders``, this never creates, chmods, or otherwise mutates
    the folder, so it is safe to call over folders unrelated to the current operation.
    """

    if os.name == "nt":
        return False
    try:
        status = os.stat(folder)
    except OSError:
        return False
    return (
        stat.S_ISDIR(status.st_mode)
        and status.st_uid == os.geteuid()
        and not stat.S_IMODE(status.st_mode) & 0o022
    )


def files_to_tar(files: Sequence[ResolvedFile], *, owner: tuple[int, int] | None = None) -> bytes:
    """Archive ``files`` for a driver to extract, dated now: an undated entry reads as 1970.

    With ``owner``, a ``(uid, gid)``, every file and every folder above it belongs to those ids.
    The folders are then written too: an extractor makes a folder the archive leaves out root's.
    """
    buffer = io.BytesIO()
    written_at = int(time.time())
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        if owner is not None:
            folders = {
                parent
                for file in files
                for parent in PurePosixPath(file.path).parents
                if parent != PurePosixPath(".")
            }
            for folder in sorted(folders, key=lambda path: len(path.parts)):
                info = tarfile.TarInfo(str(folder))
                info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, written_at
                info.uid, info.gid = owner
                archive.addfile(info)
        for file in files:
            info = tarfile.TarInfo(file.path)
            info.size = len(file.content)
            info.mode = file.mode
            info.mtime = written_at
            if owner is not None:
                info.uid, info.gid = owner
            archive.addfile(info, io.BytesIO(file.content))
    return buffer.getvalue()


__all__ = [
    "HARNESS_FILES_ROOT",
    "INLINE_FILE_RESOLVER",
    "MAX_INLINE_FILE_BYTES",
    "PREVIOUS_SANDBOX_FILES_ROOT",
    "SANDBOX_FILES_ROOT",
    "FileResolver",
    "FileSource",
    "HostFolderRefusedError",
    "InlineFile",
    "LossAwareSandboxFileWriter",
    "ResolvedFile",
    "ResolvedFiles",
    "SandboxFileWriter",
    "SandboxFilesFilesystemHandler",
    "SandboxWriteFilesRequest",
    "SandboxWriteFilesResult",
    "files_to_tar",
    "inline_file_source",
    "is_normalized_absolute_posix_path",
    "make_existing_private_host_folder",
    "make_private_host_folder",
    "make_private_host_folder_or_warn",
    "normalized_relative_path",
    "normalized_sandbox_root",
    "previous_sandbox_files_folder",
    "previous_sandbox_files_path",
    "register_file_resolver",
    "remove_file",
    "remove_file_root",
    "remove_tree",
    "resolve_file_source",
    "sandbox_paths_overlap",
    "write_files_to_folder",
]
