"""Trusted workspace path handling shared by all sandbox helper operations."""

import os
from collections.abc import Mapping
from pathlib import Path

from .results import SandboxToolError


def get_trusted_workspace(request: Mapping[str, object]) -> Path:
    """Resolve the host-supplied workspace or raise an infrastructure error."""

    value = request.get("workspace")
    if not isinstance(value, str):
        raise RuntimeError("trusted workspace must be a string")
    try:
        workspace = Path(value).resolve(strict=True)
    except OSError as error:
        raise RuntimeError(f"trusted workspace is unavailable: {value}") from error
    if not workspace.is_dir():
        raise RuntimeError(f"trusted workspace is not a directory: {workspace}")
    return workspace


def resolve_workspace_path(workspace: Path, requested: str) -> Path:
    """Resolve one lexical path and reject escape or symbolic-link traversal."""

    if not requested.strip():
        raise SandboxToolError(
            "invalid_path",
            "Path cannot be empty",
            details={"path": requested},
        )
    supplied = Path(requested)
    candidate = supplied if supplied.is_absolute() else workspace / supplied
    lexical = Path(os.path.abspath(candidate))
    try:
        lexical.relative_to(workspace)
    except ValueError as error:
        raise SandboxToolError(
            "invalid_path",
            f"Path is outside the Session workspace: {requested}",
            details={"path": requested},
        ) from error
    reject_workspace_symlinks(workspace, lexical)
    return lexical


def reject_workspace_symlinks(workspace: Path, target: Path) -> None:
    """Reject every existing symbolic-link component below the workspace."""

    current = workspace
    for part in target.relative_to(workspace).parts:
        current /= part
        if current.is_symlink():
            raise SandboxToolError(
                "invalid_path",
                f"Path contains a symbolic link: {current}",
                details={"path": str(current)},
            )


__all__ = [
    "get_trusted_workspace",
    "reject_workspace_symlinks",
    "resolve_workspace_path",
]
