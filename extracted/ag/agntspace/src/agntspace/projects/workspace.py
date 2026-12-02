"""Per-project workspaces — a bot's durable working directory (bots B1, 2026-09-03).

``agntspace-projects/{slug}/workspace/`` (durable: clones, builds, drafts) and
``{slug}/downloads/`` sit beside the existing ``output/`` (typed deliverables);
``agntspace/.scratch/`` is the disposable fallback for a command with no
project. Every path goes through ``VaultPaths.resolve`` → ``confine()``, so a
tool argument can never name a directory outside the vault; delete is a MOVE
into the vault trash (``file_ops.trash_path``), never ``unlink`` — the contract
blocks ``delete_vault_file`` and this substrate honours that structurally.

The user's own files are untouched by construction: the three areas are
agent-managed subtrees of an agent-created project. Reads and listings are
plain filesystem; writes go through ``VaultWriter`` so the runtime guard,
the provenance join and Rule-13 events all see them.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.infra.path_security import PathEscape, confine
from agntspace.text.slug import ascii_slug
from agntspace.vault import file_ops

log = logging.getLogger(__name__)

AREAS: tuple[str, ...] = ("workspace", "downloads", "output")
DEFAULT_AREA = "workspace"
SCRATCH_LOGICAL = "agntspace/.scratch"

# Reads are text; a file above this is described, not returned (Rule 20: the
# result says it is a slice, and how big the whole is).
MAX_READ_BYTES = 256 * 1024  # arch:deterministic — engine cap, not content policy
MAX_WRITE_BYTES = 4 * 1024 * 1024  # arch:deterministic — engine cap
MAX_LIST_ENTRIES = 500  # arch:deterministic — one listing page; total is reported

CONTRACT_ACTION_WRITE = "write_workspace"


def resolve_logical(paths: Any, logical: str) -> Path:
    """Logical vault path → confined physical path. ``VaultPaths.resolve``
    maps the ``projects/`` family; the internals tree (``agntspace/.scratch``,
    ``agntspace/.trash``) has no logical prefix and is root-relative — the
    same convention ``vault/file_ops`` uses for the trash. Both branches end
    in ``confine()`` (threat-model §9.9.1: every branch that reaches the
    sink)."""
    logical = (logical or "").replace("\\", "/").strip("/")
    root = Path(paths.root_dir)
    if logical == "agntspace" or logical.startswith("agntspace/"):
        physical = root / logical
    else:
        physical = paths.resolve(logical)
    return confine(physical, root)


class WorkspaceError(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class WorkspaceEntry:
    name: str
    path: str  # logical vault path
    kind: str  # "dir" | "file"
    size: int
    modified: str

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "path": self.path, "kind": self.kind, "size": self.size, "modified": self.modified}


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


class WorkspaceService:
    """Filesystem engine over a project's three areas. No policy of its own."""

    def __init__(self, paths: Any, writer: Any = None, activity: Any = None) -> None:
        self._paths = paths
        self._writer = writer
        self._activity = activity

    # ── addressing ────────────────────────────────────────────────────

    @staticmethod
    def normalize_area(area: str | None) -> str:
        a = (area or DEFAULT_AREA).strip().lower()
        if a not in AREAS:
            raise WorkspaceError("unknown_area", f"area must be one of {', '.join(AREAS)}; got {area!r}.")
        return a

    @staticmethod
    def normalize_slug(project: str | None) -> str:
        raw = (project or "").strip()
        if not raw:
            raise WorkspaceError("project_required", "a project slug is required.")
        slug = ascii_slug(raw)
        if not slug or slug in (".", ".."):
            raise WorkspaceError("project_invalid", f"{project!r} is not a valid project slug.")
        return slug

    def project_exists(self, slug: str) -> bool:
        try:
            return self._paths.resolve(f"projects/{slug}/PROJECT.md").is_file()
        except Exception:
            return False

    def area_logical(self, project: str, area: str | None = None) -> str:
        return f"projects/{self.normalize_slug(project)}/{self.normalize_area(area)}"

    def area_root(self, project: str, area: str | None = None, *, create: bool = True) -> Path:
        """Physical root of one area; created on first use so an older
        project (created before B1) gets its workspace the moment a bot
        needs it rather than failing the first command."""
        logical = self.area_logical(project, area)
        root = self._resolve(logical)
        if create:
            root.mkdir(parents=True, exist_ok=True)
        return root

    def scratch_root(self, *, create: bool = True) -> Path:
        root = self._resolve(SCRATCH_LOGICAL)
        if create:
            root.mkdir(parents=True, exist_ok=True)
        return root

    def _resolve(self, logical: str) -> Path:
        try:
            return resolve_logical(self._paths, logical)
        except PathEscape as exc:
            raise WorkspaceError("path_escape", f"{logical!r} is outside the vault.") from exc

    def _target(self, project: str, rel: str | None, area: str | None) -> tuple[str, Path]:
        """(logical, physical) for ``rel`` inside one area; refuses escapes."""
        rel_clean = (rel or "").replace("\\", "/").strip("/")
        if any(seg in ("..",) for seg in rel_clean.split("/")):
            raise WorkspaceError("path_escape", f"{rel!r} escapes the area.")
        base_logical = self.area_logical(project, area)
        logical = f"{base_logical}/{rel_clean}" if rel_clean else base_logical
        base = self._resolve(base_logical)
        physical = self._resolve(logical)
        try:
            physical.relative_to(base)
        except ValueError as exc:
            raise WorkspaceError("path_escape", f"{rel!r} escapes the area.") from exc
        return logical, physical

    # ── operations ────────────────────────────────────────────────────

    def list(self, project: str, rel: str = "", area: str | None = None) -> dict[str, Any]:
        logical, physical = self._target(project, rel, area)
        self.area_root(project, area)  # ensure the area exists
        if not physical.exists():
            return {"path": logical, "entries": [], "total": 0, "has_more": False}
        if physical.is_file():
            raise WorkspaceError("not_a_directory", f"{logical} is a file — use workspace_read.")
        entries: list[WorkspaceEntry] = []
        children = sorted(physical.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        total = 0
        for child in children:
            if child.name == ".gitkeep":
                continue
            total += 1
            if len(entries) >= MAX_LIST_ENTRIES:
                continue
            try:
                st = child.stat()
            except OSError:
                continue
            entries.append(WorkspaceEntry(
                name=child.name,
                path=f"{logical}/{child.name}",
                kind="dir" if child.is_dir() else "file",
                size=0 if child.is_dir() else st.st_size,
                modified=_iso(st.st_mtime),
            ))
        return {
            "path": logical,
            "entries": [e.as_dict() for e in entries],
            "total": total,
            "has_more": total > len(entries),
        }

    def read(self, project: str, rel: str, area: str | None = None, *, max_bytes: int = MAX_READ_BYTES) -> dict[str, Any]:
        logical, physical = self._target(project, rel, area)
        if not physical.exists():
            raise WorkspaceError("not_found", f"{logical} does not exist.")
        if physical.is_dir():
            raise WorkspaceError("is_a_directory", f"{logical} is a directory — use workspace_list.")
        size = physical.stat().st_size
        with physical.open("rb") as fh:
            raw = fh.read(max_bytes + 1)
        truncated = len(raw) > max_bytes
        raw = raw[:max_bytes]
        binary = b"\x00" in raw[:8192]
        text = "" if binary else raw.decode("utf-8", errors="replace")
        return {
            "path": logical,
            "size": size,
            "binary": binary,
            "truncated": truncated,
            "content": text,
        }

    def read_bytes(self, project: str, rel: str, area: str | None = None, *, max_bytes: int) -> tuple[str, bytes, int]:
        """``(logical, data, size)`` for a file inside the project's area —
        the confined read an email attachment rides on (bots B4). Refuses
        BEFORE reading when the file is over ``max_bytes`` (``too_large``)."""
        logical, physical = self._target(project, rel, area)
        if not physical.exists():
            raise WorkspaceError("not_found", f"{logical} does not exist.")
        if physical.is_dir():
            raise WorkspaceError("is_a_directory", f"{logical} is a directory.")
        size = physical.stat().st_size
        if size > max_bytes:
            raise WorkspaceError("too_large", f"{logical} is {size} bytes; the limit is {max_bytes}.")
        return logical, physical.read_bytes(), size

    def write(self, project: str, rel: str, content: str, area: str | None = None) -> dict[str, Any]:
        if not isinstance(content, str):
            raise WorkspaceError("content_not_text", "content must be text.")
        if len(content.encode("utf-8", errors="replace")) > MAX_WRITE_BYTES:
            raise WorkspaceError("content_too_large", f"content exceeds {MAX_WRITE_BYTES} bytes.")
        if not (rel or "").strip("/ "):
            raise WorkspaceError("path_required", "a file path inside the area is required.")
        logical, physical = self._target(project, rel, area)
        if physical.is_dir():
            raise WorkspaceError("is_a_directory", f"{logical} is a directory.")
        self.area_root(project, area)
        if self._writer is not None:
            self._writer.write(logical, content, versioned=False, contract_action=CONTRACT_ACTION_WRITE)
        else:
            physical.parent.mkdir(parents=True, exist_ok=True)
            physical.write_text(content, encoding="utf-8", newline="")
        self._emit("workspace_file_written", f"Wrote {logical}", {"path": logical, "bytes": len(content)})
        return {"ok": True, "path": logical, "bytes": len(content.encode("utf-8", errors="replace"))}

    def delete(self, project: str, rel: str, area: str | None = None) -> dict[str, Any]:
        """Move into the vault trash (restorable from /files). Never unlink."""
        if not (rel or "").strip("/ "):
            raise WorkspaceError("path_required", "a path inside the area is required — the area itself cannot be deleted.")
        logical, physical = self._target(project, rel, area)
        if not physical.exists():
            raise WorkspaceError("not_found", f"{logical} does not exist.")
        root = Path(self._paths.root_dir).resolve()
        try:
            entry = file_ops.trash_path(root, file_ops.to_logical(root, physical))
        except file_ops.FileOpError as exc:
            raise WorkspaceError(exc.code, exc.detail) from exc
        self._emit("workspace_file_trashed", f"Trashed {logical}", {"path": logical, "trash_id": entry.trash_id})
        return {"ok": True, "path": logical, "trash_id": entry.trash_id, "restorable": True}

    def _emit(self, action: str, summary: str, details: dict[str, Any]) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(category="workspace", action=action, summary=summary, details=details, importance="low")
        except Exception:
            log.debug("workspace activity emit failed", exc_info=True)
