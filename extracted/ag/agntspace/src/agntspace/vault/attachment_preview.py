"""Confined preview resolution for channel-filed attachments.

A file a channel filed into the vault — a Telegram photo routed to a
project, a knowledge base, the buy/do list, or the general inbox — is
mirrored into the web conversation as a user message. The bubble renders
that message's provenance ``attachments``, and for a channel-filed file
the attachment is a same-origin URL served by
``GET /api/attachment/preview/{logical_path}``, whose only job is to hand
back the bytes of an image or PDF that a channel could have written there,
and nothing else.

Before 2026-09-07 the only file-serving endpoint the mirror could point at
was ``/api/finance/photo/{filename}``, which resolves inside ``finance/``
only — so a project-filed photo was mirrored as text naming the file, and
the web chat showed no image (tasks/todo.md, open since 2026-08-09).

Two properties are load-bearing (threat-model §9.9):

* **Allowlisted roots, matched lexically BEFORE anything touches the
  filesystem.** The logical path is split into segments and matched against
  ``ALLOWED_ROOTS``. An unknown root is a 404 — the endpoint does not
  confirm what exists elsewhere in the vault. A segment that is ``..``,
  ``.``, empty, or carries a backslash raises ``PathEscape`` (→ 400,
  mapped app-wide in ``create_app``) *before* resolution, so the refusal is
  identical on Windows and POSIX — on POSIX a backslash is an ordinary
  filename character and ``..\\x`` would otherwise read as a plain miss.
* **``confine()`` on every branch that reaches the sink**, including the
  post-ingest fallback walk. A symlink inside an allowed root that points
  outside it is refused by ``confine`` following it.

No LLM, no strategy: this module maps a logical path to a physical file or
refuses, deterministically.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from agntspace.infra.path_security import PathEscape, confine

if TYPE_CHECKING:
    from agntspace.vault.paths import VaultPaths

__all__ = [
    "ALLOWED_ROOTS",
    "FINANCE_PHOTO_URL_PREFIX",
    "PREVIEW_URL_PREFIX",
    "PreviewNotAllowed",
    "PreviewNotFound",
    "ResolvedPreview",
    "UnsupportedPreviewType",
    "attachment_preview_url",
    "mirrored_attachment",
    "preview_media_type",
    "resolve_attachment_preview",
]

# The route this module serves — one constant, so the URL builder below and
# the router in api/routes/attachment.py cannot drift apart.
PREVIEW_URL_PREFIX = "/api/attachment/preview/"

# The finance-only photo route (api/routes/finance.py) — untouched by this
# module; a receipt keeps loading through it because that resolver also
# knows the quarantine + library layout finance ingest moves files into.
FINANCE_PHOTO_URL_PREFIX = "/api/finance/photo/"

# Extensions the endpoint serves, and the media type each is served as.
#
# Explicit rather than ``mimetypes``: that table is platform-dependent
# (Windows reads the registry) and would admit ``image/svg+xml`` — an SVG
# opened from the lightbox's "Open in new tab" runs its scripts in the app
# origin. A closed set is the endpoint's capability surface, not content
# policy; the same suffix means the same thing in every language.
_PREVIEW_MEDIA_TYPES: dict[str, str] = {  # arch:deterministic — capability surface of the preview endpoint (IANA media types by suffix)
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
    ".bmp": "image/bmp",
    ".avif": "image/avif",
    ".pdf": "application/pdf",
}

# Segment patterns over a logical vault path. A literal segment matches
# itself, ``*`` matches exactly one segment, ``**`` (last position only)
# matches one or more. Everything before the trailing wildcard is the ROOT
# the served file is confined to.
#
# This is the inventory of places a channel files an attachment into
# (``channels/attachment_routing._FALLBACK_DESTINATIONS``: finance inbox,
# open-loop store, project / knowledge inbox, the general inbox) plus where
# ingest moves such a file afterwards (``library/``) and the project areas
# an agent writes files into (``projects/workspace.py``: workspace /
# downloads / output). Widening it means a new place attachments can land
# — ship that destination first.
ALLOWED_ROOTS: tuple[tuple[str, ...], ...] = (  # arch:deterministic — inventory of the vault roots channel attachments are filed into; not content policy
    ("finance", "inbox", "*"),
    ("finance", "inbox", "quarantine", "*"),
    ("finance", "library", "*", "*"),
    ("memory", "open-loop-attachments", "*"),
    ("inbox", "*"),
    ("projects", "*", "inbox", "*"),
    ("projects", "*", "library", "**"),
    ("projects", "*", "workspace", "**"),
    ("projects", "*", "downloads", "**"),
    ("projects", "*", "output", "**"),
    ("knowledge", "*", "inbox", "*"),
    ("knowledge", "*", "library", "**"),
)


class PreviewNotAllowed(LookupError):
    """The logical path is not under an allowlisted root (→ 404)."""


class PreviewNotFound(FileNotFoundError):
    """Allowlisted and well-formed, but no such file (→ 404)."""


class UnsupportedPreviewType(ValueError):
    """Allowlisted, but not an image / PDF suffix (→ 415)."""

    def __init__(self, name: str) -> None:
        self.suffix = Path(name).suffix.lower()
        super().__init__(self.suffix or "(no extension)")


@dataclass(frozen=True)
class ResolvedPreview:
    """A file the preview endpoint may serve."""

    path: Path
    """Resolved physical path — symlinks followed, confined to its root."""
    media_type: str
    logical_path: str
    """Where the file was actually found; differs from the request only when
    the post-ingest fallback located a moved file."""


def preview_media_type(name: str) -> str | None:
    """The media type the endpoint would serve ``name`` as, or ``None``."""
    return _PREVIEW_MEDIA_TYPES.get(Path(name).suffix.lower())


def attachment_preview_url(logical_path: str) -> str:
    """The same-origin URL that serves ``logical_path`` through the preview
    route. Segments are percent-encoded; ``/`` is kept as the separator."""
    return PREVIEW_URL_PREFIX + quote(logical_path, safe="/")


def mirrored_attachment(
    *, filename: str, logical_path: str, destination: str,
) -> dict | None:
    """The provenance ``attachments`` row for a channel-filed file, or
    ``None`` when the bubble could not render it.

    Same shape as a web-chat upload (``api/websocket/handler.py``) minus the
    inline ``data``: ``{id, kind, media_type, url, path}``. Only images are
    mirrored as attachments — the bubble's gallery renders ``<img>`` — so a
    PDF stays a text-only mirror. A receipt keeps the finance photo route
    (its resolver follows finance ingest's rename + move); everything else
    goes through the preview route by logical path.
    """
    media_type = preview_media_type(filename)
    if media_type is None or not media_type.startswith("image/"):
        return None
    if destination == "finance":
        url = FINANCE_PHOTO_URL_PREFIX + quote(filename, safe="")
    else:
        url = attachment_preview_url(logical_path)
    return {
        "id": uuid.uuid4().hex,
        "kind": "image",
        "media_type": media_type,
        "url": url,
        "path": logical_path,
    }


def resolve_attachment_preview(paths: VaultPaths, logical_path: str) -> ResolvedPreview:
    """Map a logical vault path to the file the preview endpoint may serve.

    Order of refusal is part of the contract (each is distinguishable to the
    route, Rule 26):

    1. lexical — ``..`` / ``.`` / empty segment / backslash → ``PathEscape``
    2. root — not under ``ALLOWED_ROOTS`` → ``PreviewNotAllowed``
    3. suffix — not in the served set → ``UnsupportedPreviewType``
    4. confinement — resolved path leaves its root → ``PathEscape``
    5. existence — no such file, and the post-ingest fallback found nothing
       → ``PreviewNotFound``

    The suffix check comes before existence so a ``.txt`` under an allowed
    root is refused as *unsupported*, not reported as missing.
    """
    parts = _segments(logical_path)
    pattern = _match_root(parts)
    if pattern is None:
        raise PreviewNotAllowed(logical_path)
    filename = parts[-1]
    media_type = preview_media_type(filename)
    if media_type is None:
        raise UnsupportedPreviewType(filename)

    root_len = len(pattern) - 1
    root_logical = "/".join(parts[:root_len])
    # ``VaultPaths.resolve`` confines to the vault; ``confine`` below
    # confines to the allowlisted ROOT, which is the boundary a symlink
    # inside it must not cross. Both run on every branch.
    root_dir = paths.resolve(root_logical)
    candidate = confine(root_dir.joinpath(*parts[root_len:]), root_dir)
    if candidate.is_file():
        return ResolvedPreview(path=candidate, media_type=media_type, logical_path=logical_path)

    # The inbox is where a channel writes; ingest then MOVES the file into
    # the base's library (finance: renamed under library/YYYY-MM/, or parked
    # in inbox/quarantine/). The mirrored URL was written before that move,
    # so an inbox miss walks the places the file goes next — the same
    # reasoning as the finance route's library scan.
    for fallback_dir in _fallback_dirs(pattern, parts):
        hit = _find_by_name(paths, fallback_dir, filename)
        if hit is not None:
            return ResolvedPreview(path=hit[0], media_type=media_type, logical_path=hit[1])
    raise PreviewNotFound(logical_path)


# ── internals ────────────────────────────────────────────────────────


def _segments(logical_path: str) -> list[str]:
    """Split a logical path, refusing anything that is not a plain
    descending path. Raises ``PathEscape`` — the same exception the
    filesystem check raises, so the route answers 400 either way."""
    if "\\" in logical_path or "\x00" in logical_path:
        raise PathEscape(f"refused separator or control byte in {logical_path!r}")
    parts = logical_path.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            raise PathEscape(f"refused segment {part!r} in {logical_path!r}")
    return parts


def _matches(pattern: tuple[str, ...], parts: list[str]) -> bool:
    if pattern[-1] == "**":
        head = pattern[:-1]
        if len(parts) <= len(head):
            return False
        return all(p == "*" or p == s for p, s in zip(head, parts, strict=False))
    if len(parts) != len(pattern):
        return False
    return all(p == "*" or p == s for p, s in zip(pattern, parts, strict=True))


def _match_root(parts: list[str]) -> tuple[str, ...] | None:
    for pattern in ALLOWED_ROOTS:
        if _matches(pattern, parts):
            return pattern
    return None


def _fallback_dirs(pattern: tuple[str, ...], parts: list[str]) -> list[str]:
    """Logical directories to walk by bare filename when an inbox hit
    misses — where ingest moves that inbox's files."""
    if pattern == ("finance", "inbox", "*"):
        return ["finance/inbox/quarantine", "finance/library"]
    if pattern == ("projects", "*", "inbox", "*"):
        return [f"projects/{parts[1]}/library"]
    if pattern == ("knowledge", "*", "inbox", "*"):
        return [f"knowledge/{parts[1]}/library"]
    return []


def _find_by_name(
    paths: VaultPaths, logical_dir: str, filename: str,
) -> tuple[Path, str] | None:
    """First file named ``filename`` under ``logical_dir``, confined to it.

    Name comparison, not ``glob`` — a filename holding ``[`` or ``*`` would
    otherwise be read as a pattern. Symlinked directories are not followed;
    a symlinked file is resolved and skipped when it points out of the root.
    """
    root = paths.resolve(logical_dir)
    if not root.is_dir():
        return None
    for dirpath, _dirs, files in os.walk(root):
        if filename not in files:
            continue
        try:
            resolved = confine(Path(dirpath) / filename, root)
        except PathEscape:
            continue
        if resolved.is_file():
            rel = str(resolved.relative_to(root)).replace("\\", "/")
            return resolved, f"{logical_dir}/{rel}"
    return None
