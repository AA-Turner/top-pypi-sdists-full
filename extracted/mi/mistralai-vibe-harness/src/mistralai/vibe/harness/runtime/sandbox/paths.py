"""Resolve host-backed sandbox paths without escaping the mounted workspace."""

from pathlib import Path


def resolve_host_workspace_path(
    host_workspace: str | Path,
    sandbox_workspace: str,
    requested_path: str,
) -> Path:
    """Resolve one sandbox path beneath its trusted host workspace."""

    try:
        relative = Path(requested_path).relative_to(sandbox_workspace)
    except ValueError as error:
        raise ValueError(
            f"sandbox path {requested_path!r} escapes workspace {sandbox_workspace!r}"
        ) from error

    root = Path(host_workspace).resolve(strict=True)
    target = (root / relative).resolve(strict=False)
    try:
        target.relative_to(root)
    except ValueError as error:
        raise ValueError(
            f"sandbox path {requested_path!r} escapes host workspace {sandbox_workspace!r}"
        ) from error
    return target
