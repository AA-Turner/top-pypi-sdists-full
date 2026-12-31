"""Resolve model-provided file-tool paths against trusted host roots."""

import contextlib
import errno
import os
import re
import tempfile
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from os import PathLike
from pathlib import Path, PurePosixPath

from .results import SandboxToolError

_TEMPORARY_PATH = Path("/tmp")
_SYSTEM_WORKSPACE_ALIAS_ROOTS: tuple[Path, ...] = (Path("/var"),)
HOST_FILES_FOLDER_NAME = "mistral-vibe-harness-local-host-files"
"""The folder, under `/tmp` or the system temporary folder, where a host sandbox writes files."""
HELPER_FOLDER_NAME = "sandbox-helpers"
"""The folder, in the system temporary folder, that holds each installed helper version.

Its name ends with `-<uid>` where the system has user ids.
"""
_GIT_BASH_DRIVE_PATH = re.compile(r"/([A-Za-z])(?:[/\\](.*))?")


def native_path_spelling(path: str) -> str:
    """Spell a Git Bash drive path (`/c/Users`) as `C:/Users` on Windows.

    Git Bash Sessions write drives as `/c/...`. Windows would anchor that to the
    current drive (`C:\\c\\Users`), so it is rewritten before any resolution. Other
    paths, and every path on other systems, are returned unchanged.
    """
    if os.name != "nt":
        return path
    match = _GIT_BASH_DRIVE_PATH.fullmatch(path)
    if match is None:
        return path
    return f"{match.group(1).upper()}:/{match.group(2) or ''}"


def get_trusted_extra_roots(request: Mapping[str, object]) -> tuple[Path, ...]:
    """Read host-supplied extra roots from a sandbox helper request."""
    value = request.get("extra_roots")
    if value is None:
        return ()
    if isinstance(value, (str, bytes, PathLike)):
        raise TypeError("trusted extra_roots must be a list of absolute path strings")
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise RuntimeError("trusted extra_roots must be a list of strings")
    roots: list[Path] = []
    for item in value:
        if not item.strip():
            continue
        if "\x00" in item:
            raise RuntimeError("trusted extra_roots entries cannot contain NUL bytes")
        candidate = Path(native_path_spelling(item))
        if not candidate.is_absolute():
            raise RuntimeError(f"trusted extra_roots entry must be an absolute path: {item}")
        roots.append(candidate)
    return tuple(roots)


def _is_link_or_junction(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


@dataclass(frozen=True, slots=True)
class ResolvedFileToolPath:
    """One validated path and the trusted root that contains it."""

    path: Path
    root: Path
    is_temporary: bool = False
    check_junctions: bool = False

    def reject_symbolic_links(self) -> None:
        current = self.root
        for part in self.path.relative_to(self.root).parts:
            current /= part
            is_link = (
                _is_link_or_junction(current) if self.check_junctions else current.is_symlink()
            )
            if is_link:
                raise SandboxToolError(
                    "invalid_path",
                    f"Path contains a symbolic link: {current}",
                    details={"path": str(current)},
                )


def _resolve_opt_in_home(requested: str) -> Path:
    """Resolve the current user's home directory fail-closed for an opted-in path."""
    if os.name == "nt":
        if "USERPROFILE" in os.environ:
            raw_home = os.environ["USERPROFILE"]
        elif "HOMEPATH" in os.environ:
            raw_home = os.environ.get("HOMEDRIVE", "") + os.environ["HOMEPATH"]
        else:
            raw_home = ""
        if not raw_home:
            raise SandboxToolError(
                "invalid_path",
                f"Cannot determine home directory for path: {requested}",
                details={"path": requested},
            )
        home = Path(raw_home)
    elif "HOME" in os.environ:
        raw_home = os.environ["HOME"]
        if not raw_home:
            raise SandboxToolError(
                "invalid_path",
                f"Cannot determine home directory for path: {requested}",
                details={"path": requested},
            )
        home = Path(raw_home)
    else:
        try:
            home = Path.home()
        except (RuntimeError, OSError) as error:
            raise SandboxToolError(
                "invalid_path",
                f"Cannot determine home directory for path: {requested}",
                details={"path": requested},
            ) from error
    if not home.is_absolute():
        raise SandboxToolError(
            "invalid_path",
            f"Home directory is not absolute for path: {requested}",
            details={"path": requested},
        )
    return home


def _expand_opt_in_user_home(requested: str) -> str:
    """Expand a raw ``~``, ``~/...``, or Windows ``~\\...`` prefix for an opted-in path.

    Explicit relative spellings such as ``./~/foo`` and other-user forms such as
    ``~other/foo`` do not match and remain literal workspace-relative paths.
    """
    if requested == "~":
        return str(_resolve_opt_in_home(requested))
    if requested.startswith("~/") or (os.name == "nt" and requested.startswith("~\\")):
        home = _resolve_opt_in_home(requested)
        trimmed = str(home).rstrip("/\\") if os.name == "nt" else str(home).rstrip("/")
        return f"{trimmed}{requested[1:]}"
    return requested


def optional_authorized_path(request: Mapping[str, object]) -> Path | None:
    """Read a host-bound canonical approval target, only when opt-in is also set."""
    if request.get("allow_outside_default_scope") is not True:
        return None
    raw = request.get("authorized_path")
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise SandboxToolError(
            "invalid_path",
            "Authorized path must be a non-empty string",
            details={"path": str(raw)},
        )
    return Path(raw)


_MAX_SYMLINK_EXPANSIONS = 40


def _resolve_canonical_allowing_missing(candidate: Path) -> Path:
    """Resolve ``candidate`` canonically, allowing missing leaf/parent paths for writes.

    Non-missing filesystem errors such as ``NotADirectoryError``, ``PermissionError``,
    or symlink loops fail closed instead of being silently suppressed by ``strict=False``.
    """
    if "\x00" in str(candidate):
        raise ValueError("Path contains embedded NUL byte")
    allow_missing = getattr(os.path, "ALLOW_MISSING", None)
    if os.name != "nt" and allow_missing is not None:
        return Path(os.path.realpath(candidate, strict=allow_missing))
    current = Path(candidate.anchor).resolve(strict=True)
    pending = list(reversed(candidate.parts[1:]))
    missing_parts: list[str] = []
    symlinks_followed = 0
    while pending:
        part = pending.pop()
        if part in {"", "."}:
            continue
        if missing_parts:
            if part == "..":
                missing_parts.pop()
            else:
                missing_parts.append(part)
            continue
        if part == "..":
            if not current.is_dir():
                raise NotADirectoryError(errno.ENOTDIR, "Not a directory", str(current))
            current = current.parent
            continue
        next_path = current / part
        try:
            current = next_path.resolve(strict=True)
        except FileNotFoundError:
            if not _is_link_or_junction(next_path):
                missing_parts.append(part)
                continue
            symlinks_followed += 1
            if symlinks_followed > _MAX_SYMLINK_EXPANSIONS:
                raise OSError(
                    errno.ELOOP, "Too many levels of symbolic links", str(next_path)
                ) from None
            link_target = Path(os.readlink(next_path))
            if link_target.is_absolute():
                current = Path(link_target.anchor).resolve(strict=True)
                pending.extend(reversed(link_target.parts[1:]))
            elif link_target.root:
                current = Path(current.drive + link_target.root).resolve(strict=True)
                pending.extend(reversed(link_target.parts[1:]))
            else:
                pending.extend(reversed(link_target.parts))
    return current.joinpath(*missing_parts)


def resolve_outside_default_scope_path(
    workspace: Path,
    requested: str,
) -> ResolvedFileToolPath:
    """Resolve one explicitly approved local file call against its canonical target.

    Expands raw current-user ``~`` / ``~/`` (and Windows ``~\\``) prefixes only here,
    leaving ordinary default-scope resolution unchanged.
    """
    if not requested.strip():
        raise SandboxToolError(
            "invalid_path",
            "Path cannot be empty",
            details={"path": requested},
        )
    try:
        workspace_root = workspace.resolve(strict=True)
    except OSError as error:
        raise SandboxToolError(
            "invalid_path",
            f"Workspace path cannot be resolved: {workspace}",
            details={"path": requested},
        ) from error
    spelled = _expand_opt_in_user_home(native_path_spelling(requested))
    supplied = Path(spelled)
    candidate = supplied if supplied.is_absolute() else workspace_root / supplied
    try:
        target = _resolve_canonical_allowing_missing(candidate)
    except (OSError, RuntimeError, ValueError) as error:
        raise SandboxToolError(
            "invalid_path",
            f"Path cannot be resolved: {requested}",
            details={"path": requested},
        ) from error
    return ResolvedFileToolPath(path=target, root=Path(target.anchor))


def trusted_runtime_folders(request: Mapping[str, object]) -> tuple[Path, ...]:
    """The folders the host names, besides the helper's own, that the sandbox runs from."""
    value = request.get("runtime_folders", [])
    if not isinstance(value, list) or not all(
        isinstance(folder, str) and PurePosixPath(folder).is_absolute() for folder in value
    ):
        raise RuntimeError("trusted runtime folders must be a list of absolute POSIX paths")
    return tuple(Path(folder) for folder in value)


def resolve_file_tool_path(
    workspace: Path,
    requested: str,
    *,
    runtime_folders: tuple[Path, ...] = (),
    extra_roots: Sequence[Path] = (),
    allow_outside_default_scope: bool = False,
    authorized_path: Path | None = None,
) -> ResolvedFileToolPath:
    """Resolve a path against the Session workspace, optional extra roots, or `/tmp`.

    When ``allow_outside_default_scope`` is true (only from one explicit local approval
    answer), require and use the approval-time canonical absolute ``authorized_path``
    against its filesystem anchor rather than re-resolving ``requested`` at execution time.

    A path in the helper folder or in one of `runtime_folders` is refused, approved or not: the
    sandbox runs code and reads settings from them. A file tool passes
    `trusted_runtime_folders(request)`; only a caller outside the helper, such as an approval
    check, leaves them out.
    """
    if not requested.strip():
        raise SandboxToolError(
            "invalid_path",
            "Path cannot be empty",
            details={"path": requested},
        )

    if allow_outside_default_scope:
        if authorized_path is None or not authorized_path.is_absolute():
            raise SandboxToolError(
                "invalid_path",
                f"Authorized path must be an absolute path: {authorized_path}",
                details={"path": requested},
            )
        resolved = ResolvedFileToolPath(
            path=authorized_path,
            root=Path(authorized_path.anchor),
            check_junctions=True,
        )
        return _reachable(resolved, requested, runtime_folders)

    workspace_root = workspace.resolve(strict=True)
    temporary_root = _resolved_temporary_root()
    host_files_root = _resolved_host_files_root(temporary_root)
    extra_aliases = _resolved_extra_roots(extra_roots, temporary_root, host_files_root)
    workspace_aliases = _workspace_system_aliases(workspace_root)
    allowed_roots = {**extra_aliases, **workspace_aliases, workspace_root: workspace_root}
    supplied = Path(native_path_spelling(requested))
    lexical = (
        _rewrite_temporary_prefix(Path(os.path.abspath(supplied)), temporary_root, host_files_root)
        if supplied.is_absolute()
        else Path(os.path.abspath(workspace_root / supplied))
    )
    resolved = _resolve_under_roots(lexical, allowed_roots)
    if resolved is None and supplied.is_absolute():
        for root in (temporary_root, host_files_root):
            if root is not None and _relative_to(lexical, root) is not None:
                resolved = ResolvedFileToolPath(path=lexical, root=root, is_temporary=True)
                break
    if resolved is not None:
        return _reachable(resolved, requested, runtime_folders)

    if supplied.is_absolute():
        allowed = "/tmp" if host_files_root is None else str(host_files_root)
        mid = ", extra roots," if extra_aliases else ""
        scope = f"the Session workspace{mid} and {allowed}"
    else:
        scope = (
            "the Session workspace and extra roots" if extra_aliases else "the Session workspace"
        )
    raise SandboxToolError(
        "invalid_path",
        f"Path is outside {scope}: {requested}",
        details={"path": requested},
    )


def helper_folder() -> Path:
    """The folder the sandbox runs the installed helper from, for every helper version."""
    uid = os.getuid() if hasattr(os, "getuid") else None
    name = HELPER_FOLDER_NAME if uid is None else f"{HELPER_FOLDER_NAME}-{uid}"
    return Path(tempfile.gettempdir()) / name


def system_temporary_host_files_parent() -> Path:
    """Where a host sandbox writes the files it holds, such as skills, on a host without `/tmp`.

    Windows has no `/tmp`. The file tools then reach this folder, and not the rest of the
    system temporary folder, which holds other applications' files.
    """
    return Path(tempfile.gettempdir()) / HOST_FILES_FOLDER_NAME


def _reachable(
    resolved: ResolvedFileToolPath, requested: str, runtime_folders: tuple[Path, ...]
) -> ResolvedFileToolPath:
    """The path, unless a symbolic link or a runtime folder stands in its way.

    The sandbox runs code and reads settings from its runtime folders, so the file tools never
    reach them.
    """
    resolved.reject_symbolic_links()
    for folder in (helper_folder(), *runtime_folders):
        if _is_within(resolved.path, folder):
            raise SandboxToolError(
                "invalid_path",
                f"Path is in a runtime folder of the sandbox: {requested}",
                details={"path": requested},
            )
    return resolved


def _is_within(path: Path, folder: Path) -> bool:
    """Whether `path` is `folder` or below it, by name or as the same folder on disk.

    While `folder` does not exist, `path` reaches it through the same existing folder on disk,
    then its missing names in any case or Unicode form: a file system that does not tell those
    apart would create it under the spelling `path` gives.
    """
    canonical = Path(os.path.realpath(folder))
    if _relative_to(path, canonical) is not None:
        return True
    try:
        folder_status = folder.stat()
    except OSError:
        return _reaches_missing_folder(path, canonical)
    for ancestor in (path, *path.parents):
        try:
            if os.path.samestat(ancestor.stat(), folder_status):
                return True
        except OSError:
            continue
    return False


def _reaches_missing_folder(path: Path, folder: Path) -> bool:
    existing = folder
    while True:
        try:
            existing_status = existing.stat()
            break
        except OSError:
            if existing.parent == existing:
                return False
            existing = existing.parent
    missing = [_folded_name(part) for part in folder.parts[len(existing.parts) :]]
    for ancestor in (path, *path.parents):
        try:
            same = os.path.samestat(ancestor.stat(), existing_status)
        except OSError:
            continue
        if same:
            below = path.parts[len(ancestor.parts) :][: len(missing)]
            return [_folded_name(part) for part in below] == missing
    return False


def _folded_name(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


def _rewrite_temporary_prefix(
    path: Path, temporary_root: Path | None, host_files_root: Path | None
) -> Path:
    if temporary_root is not None and (relative := _relative_to(path, _TEMPORARY_PATH)) is not None:
        return temporary_root / relative
    # The host sandbox spells the folder as the temporary folder variable does, which can
    # hold a short name (`RUNNER~1`) that resolving expands.
    if (
        host_files_root is not None
        and (relative := _relative_to(path, system_temporary_host_files_parent())) is not None
    ):
        return host_files_root / relative
    return path


def _resolved_extra_roots(
    extra_roots: Sequence[Path],
    temporary_root: Path | None,
    host_files_root: Path | None,
) -> dict[Path, Path]:
    if isinstance(extra_roots, (str, bytes, PathLike)):
        raise TypeError("extra_roots must be a sequence of absolute paths")
    aliases: dict[Path, Path] = {}
    for candidate in extra_roots:
        if not candidate.is_absolute():
            continue
        try:
            resolved = candidate.resolve(strict=True)
        except (OSError, ValueError):
            continue
        if not resolved.is_dir():
            continue
        prefixes = [resolved]
        if ".." not in candidate.parts:
            supplied = Path(os.path.abspath(candidate))
            prefixes.extend(
                (supplied, _rewrite_temporary_prefix(supplied, temporary_root, host_files_root))
            )
            if supplied.name:
                with contextlib.suppress(OSError, ValueError):
                    prefixes.append(supplied.parent.resolve(strict=True) / supplied.name)
        for prefix in prefixes:
            aliases.setdefault(prefix, resolved)
    return aliases


def _resolve_under_roots(path: Path, roots: Mapping[Path, Path]) -> ResolvedFileToolPath | None:
    best: ResolvedFileToolPath | None = None
    best_depth = -1
    for prefix, resolved_root in roots.items():
        relative = _relative_to(path, prefix)
        if relative is not None and len(prefix.parts) > best_depth:
            best_depth = len(prefix.parts)
            best = ResolvedFileToolPath(path=resolved_root / relative, root=resolved_root)
    return best


def _workspace_system_aliases(workspace_root: Path) -> dict[Path, Path]:
    aliases: dict[Path, Path] = {}
    for alias_root in _SYSTEM_WORKSPACE_ALIAS_ROOTS:
        try:
            if not alias_root.is_symlink():
                continue
            target = alias_root.resolve(strict=True)
        except OSError:
            continue
        if target == alias_root or not target.is_dir():
            continue
        relative = _relative_to(workspace_root, target)
        if relative is not None and relative != Path("."):
            aliases[alias_root / relative] = workspace_root
    return aliases


def _resolved_temporary_root() -> Path | None:
    try:
        root = _TEMPORARY_PATH.resolve(strict=True)
    except OSError:
        return None
    return root if root.is_dir() else None


def _resolved_host_files_root(temporary_root: Path | None) -> Path | None:
    if temporary_root is not None:
        return None
    try:
        root = system_temporary_host_files_parent().resolve(strict=True)
    except OSError:
        return None
    return root if root.is_dir() else None


def _relative_to(path: Path, root: Path) -> Path | None:
    try:
        return path.relative_to(root)
    except ValueError:
        return None
