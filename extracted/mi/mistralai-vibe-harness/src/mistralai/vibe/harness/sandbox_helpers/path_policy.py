"""Resolve model-provided file-tool paths against trusted host roots."""

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .results import SandboxToolError

_TEMPORARY_PATH = Path("/tmp")
HOST_FILES_FOLDER_NAME = "mistral-vibe-harness-local-host-files"
"""The folder, under `/tmp` or the system temporary folder, where a host sandbox writes files."""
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


@dataclass(frozen=True, slots=True)
class ResolvedFileToolPath:
    """One validated path and the trusted root that contains it."""

    path: Path
    root: Path

    def reject_symbolic_links(self) -> None:
        current = self.root
        for part in self.path.relative_to(self.root).parts:
            current /= part
            if current.is_symlink():
                raise SandboxToolError(
                    "invalid_path",
                    f"Path contains a symbolic link: {current}",
                    details={"path": str(current)},
                )


def resolve_file_tool_path(workspace: Path, requested: str) -> ResolvedFileToolPath:
    """Resolve a relative workspace path or an absolute workspace/`/tmp` path."""
    if not requested.strip():
        raise SandboxToolError(
            "invalid_path",
            "Path cannot be empty",
            details={"path": requested},
        )

    workspace_root = workspace.resolve(strict=True)
    supplied = Path(native_path_spelling(requested))
    if not supplied.is_absolute():
        lexical = Path(os.path.abspath(workspace_root / supplied))
        resolved = _resolve_under_root(lexical, workspace_root)
        if resolved is None:
            raise SandboxToolError(
                "invalid_path",
                f"Path is outside the Session workspace: {requested}",
                details={"path": requested},
            )
        resolved.reject_symbolic_links()
        return resolved

    lexical = Path(os.path.abspath(supplied))
    temporary_root = _resolved_temporary_root()
    if temporary_root is not None:
        temporary_relative = _relative_to(lexical, _TEMPORARY_PATH)
        if temporary_relative is not None:
            lexical = temporary_root / temporary_relative

    host_files_root = _resolved_host_files_root(temporary_root)
    if host_files_root is not None:
        # The host sandbox spells the folder as the temporary folder variable does, which can
        # hold a short name (`RUNNER~1`) that resolving expands.
        host_files_relative = _relative_to(lexical, system_temporary_host_files_parent())
        if host_files_relative is not None:
            lexical = host_files_root / host_files_relative
    for root in (workspace_root, temporary_root, host_files_root):
        if root is None:
            continue
        resolved = _resolve_under_root(lexical, root)
        if resolved is not None:
            resolved.reject_symbolic_links()
            return resolved

    allowed = "/tmp" if host_files_root is None else str(host_files_root)
    raise SandboxToolError(
        "invalid_path",
        f"Path is outside the Session workspace and {allowed}: {requested}",
        details={"path": requested},
    )


def system_temporary_host_files_parent() -> Path:
    """Where a host sandbox writes the files it holds, such as skills, on a host without `/tmp`.

    Windows has no `/tmp`. The file tools then reach this folder, and not the rest of the
    system temporary folder, which holds other applications' files.
    """
    return Path(tempfile.gettempdir()) / HOST_FILES_FOLDER_NAME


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


def _resolve_under_root(path: Path, root: Path) -> ResolvedFileToolPath | None:
    if _relative_to(path, root) is None:
        return None
    return ResolvedFileToolPath(path=path, root=root)


def _relative_to(path: Path, root: Path) -> Path | None:
    try:
        return path.relative_to(root)
    except ValueError:
        return None
