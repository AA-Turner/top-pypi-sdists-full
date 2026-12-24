"""The copy of its code a run of an older Probe holds: one row per file, or a `code-bytes` archive. Read through the
server's one route for it (`GET /v1/runs/{run}/code/old-copy`); nothing writes one any more."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

#: Paths asked for in one request (the server's cap); more read every file of the run instead.
MAX_NAMED_PATHS = 100


@dataclass(frozen=True)
class OldCopy:
    """``archives``: `{artifact_id, name, size_bytes, content_hash, paths}` each, newest first. ``files``: one
    `{artifact_id, path, content_hash, mode, size_bytes, created_at}` per stored file."""

    archives: list[dict[str, Any]]
    files: list[dict[str, Any]]


def load_old_copy(client: Any, run_id: str, paths: Sequence[str] | None = None) -> OldCopy:
    """Every page of it; only the files at ``paths`` when given and few enough."""
    named = list(paths) if paths and len(paths) <= MAX_NAMED_PATHS else None
    page = client.get_old_code_copy(run_id, paths=named)
    archives, files = list(page.get("archives") or []), list(page.get("files") or [])
    while page.get("next_cursor"):
        page = client.get_old_code_copy(run_id, paths=named, cursor=page["next_cursor"])
        files += page.get("files") or []
    return OldCopy(archives, files)
