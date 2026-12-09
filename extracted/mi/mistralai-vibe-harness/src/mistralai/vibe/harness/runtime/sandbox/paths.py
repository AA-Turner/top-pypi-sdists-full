"""Name host-backed sandboxes and resolve their paths without escaping the mounted workspace."""

import uuid
from pathlib import Path


def new_local_sandbox_id(
    prefix: str, execution_id: str | None, stable_id: str | None = None
) -> str:
    """Name a new local sandbox after the run that owns it, else its stable ID, else randomly.

    The ID names the sandbox's host workspace, so two live sandboxes must never share one. Sessions
    started together, in one process or several, can read the same clock value, so the ID with no
    run and no stable ID is random rather than time-based.
    """

    if execution_id is not None:
        return f"{prefix}{execution_id}"
    if stable_id is not None:
        return f"{prefix}{stable_id}"
    return f"{prefix}{uuid.uuid4().hex[:20]}"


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
