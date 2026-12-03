"""Files attached to wiki articles, and the files of a wiki scope (2026-11-22,
wiki browse redesign step 5; tasks/plan-wiki-browse.md).

Owner decision: a file dropped on an article is stored with it AND read into
the wiki. So attaching does two things:

1. Stores the file at ``knowledge/<kb>/attachments/<article-slug>/<name>``,
   the article's own folder. It is deliberately NOT under ``library/``: the
   inbox watcher treats a same-named file in ``library/`` as already ingested,
   so an attachment kept there would stop its own ingest.
2. Copies it into ``knowledge/<kb>/inbox/``, where the watcher picks it up
   and runs the normal ingest (watcher -> ``invoke_skill("kb-ingest")``,
   Rule 17 Tier A). A type the pipeline cannot read is stored only, and the
   result says so with the reason; the list of readable types is the
   pipeline's own (``supported_extensions``), never a copy (Rule 26).

The files of a scope (a base, a taxonomy folder, a project's bases, or the
whole wiki) are the bases' ``library/`` sources plus their ``attachments/``.
For a taxonomy folder: the library files the folder's ARTICLES name as their
sources, the library files filed under that taxonomy path, and the
attachments of the folder's articles. The articles decide, because where a
file sits on disk is a filing layout, not what it is about: the type-date
layout puts every image in ``library/image/<month>/``, so a rule that read
only ``library/<taxonomy>/`` showed no image in any folder (2026-11-24, 484
images, 0 in every folder).

Deterministic file I/O and path mapping only (Rule 12). Every path that
leaves this module is LOGICAL (``knowledge/<kb>/...``, forward slashes):
``/api/wiki/file/`` resolves only that form, while the dock's file viewer
reads both. A root-relative ``agntspace-knowledge/...`` path rendered a
broken thumbnail (caught in the browser, 2026-11-22).
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from agntspace.infra.path_security import is_inside
from agntspace.vault import file_ops

ATTACHMENTS_DIR = "attachments"

# File-kind buckets for the Files tab's type filter (image / pdf / document /
# other): a presentation grouping of extensions like a MIME family, not a
# content decision. What the pipeline can READ is supported_extensions().
_IMAGE_EXTS = frozenset({  # arch:deterministic — display grouping of file extensions, mirrors MIME families
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif",
})
_PDF_EXTS = frozenset({".pdf"})
_DOCUMENT_EXTS = frozenset({  # arch:deterministic — display grouping of file extensions, mirrors MIME families
    ".md", ".txt", ".html", ".htm", ".rst", ".docx", ".doc", ".pptx", ".xlsx", ".xlsm",
    ".epub", ".csv", ".tsv", ".json", ".jsonl", ".yaml", ".yml", ".odt", ".rtf",
})
FILE_KINDS = ("image", "pdf", "document", "other")

# Sidecars and bookkeeping the ingest pipeline writes next to sources.
_SKIP_SUFFIXES = (".reason.txt",)


def file_kind(name: str) -> str:
    ext = os.path.splitext(name)[1].lower()
    if ext in _IMAGE_EXTS:
        return "image"
    if ext in _PDF_EXTS:
        return "pdf"
    if ext in _DOCUMENT_EXTS:
        return "document"
    return "other"


@dataclass(frozen=True)
class WikiFile:
    path: str
    """Root-relative, forward slashes."""
    name: str
    kind: str
    size: int
    mtime: float
    kb: str
    source: str
    """"attachment" or "library"."""
    article_slug: str = ""

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "name": self.name,
            "kind": self.kind,
            "size": self.size,
            "mtime": self.mtime,
            "kb": self.kb,
            "source": self.source,
            "article_slug": self.article_slug,
        }


def _rel(root: Path, absolute: Path) -> str:
    """Root-relative, for file_ops (which confines against the root)."""
    return absolute.relative_to(root).as_posix()


def _logical(paths, root: Path, root_relative: str) -> str:
    """The logical form of a root-relative path."""
    return str(paths.to_logical(root / root_relative)).replace("\\", "/")


def _physical(paths, root: Path, path: str) -> Path:
    """A path given in either form, resolved and confined to the vault root."""
    norm = (path or "").replace("\\", "/").strip("/")
    if norm.startswith("agntspace"):
        return file_ops.resolve_inside(root, norm)
    return file_ops.resolve_inside(root, _rel(root, Path(paths.resolve(norm)).resolve()))


def _kb_dir(paths, kb: str) -> Path:
    return Path(paths.resolve(f"knowledge/{kb}"))


def attachment_dir(paths, kb: str, slug: str) -> Path:
    """The article's attachment folder (not created)."""
    file_ops.validate_name(slug)
    return _kb_dir(paths, kb) / ATTACHMENTS_DIR / slug


def _walk_files(base: Path) -> Iterable[Path]:
    if not base.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.startswith(".") or name.endswith(_SKIP_SUFFIXES):
                continue
            yield Path(dirpath) / name


def _describe(paths, root: Path, path: Path, *, kb: str, source: str, article_slug: str = "") -> WikiFile | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return WikiFile(
        path=_logical(paths, root, _rel(root, path)),
        name=path.name,
        kind=file_kind(path.name),
        size=st.st_size,
        mtime=st.st_mtime,
        kb=kb,
        source=source,
        article_slug=article_slug,
    )


def list_article_attachments(paths, kb: str, slug: str) -> list[WikiFile]:
    """The files attached to one article, newest first."""
    root = Path(paths.root_dir).resolve()
    folder = attachment_dir(paths, kb, slug)
    out = [
        f
        for p in _walk_files(folder)
        if (f := _describe(paths, root, p, kb=kb, source="attachment", article_slug=slug)) is not None
    ]
    return sorted(out, key=lambda f: f.mtime, reverse=True)


def list_scope_files(
    paths,
    *,
    kbs: Iterable[str],
    taxonomy_path: str | None = None,
    article_slugs: Iterable[str] | None = None,
    source_names: Mapping[str, Iterable[str]] | None = None,
) -> list[WikiFile]:
    """The files of a wiki scope, newest first.

    ``kbs``: the bases to read. ``taxonomy_path``: narrow the library to a
    folder: a file is kept when it is filed under that path (and below) OR
    its name is in ``source_names[kb]``, the source file names of the
    folder's articles in that base (an article's ``sources:`` holds file
    names, and a name is matched inside its own base only).
    ``article_slugs``: keep only those articles' attachments (None keeps
    every attachment).
    """
    root = Path(paths.root_dir).resolve()
    keep_slugs = set(article_slugs) if article_slugs is not None else None
    tax = (taxonomy_path or "").strip("/")
    out: list[WikiFile] = []
    for kb in kbs:
        kb_dir = _kb_dir(paths, kb)
        library = kb_dir / "library"
        names = {str(n).lower() for n in (source_names or {}).get(kb, ())} if tax else set()
        filed_under = library / tax if tax else None
        # With source names to match, every library file is a candidate;
        # without them only the folder's own directory can hold a match.
        walk_base = library if (not tax or names) else library / tax
        for p in _walk_files(walk_base):
            if tax and p.name.lower() not in names and not is_inside(p, filed_under):
                continue
            if (f := _describe(paths, root, p, kb=kb, source="library")) is not None:
                out.append(f)
        attach_root = kb_dir / ATTACHMENTS_DIR
        if attach_root.is_dir():
            for article_dir in attach_root.iterdir():
                if not article_dir.is_dir():
                    continue
                if keep_slugs is not None and article_dir.name not in keep_slugs:
                    continue
                for p in _walk_files(article_dir):
                    f = _describe(paths, root, p, kb=kb, source="attachment", article_slug=article_dir.name)
                    if f is not None:
                        out.append(f)
    return sorted(out, key=lambda f: f.mtime, reverse=True)


@dataclass(frozen=True)
class AttachResult:
    path: str
    """The stored attachment, root-relative."""
    ingest_queued: bool
    ingest_reason: str
    """"queued", "not_requested" or "unsupported_type"."""
    inbox_path: str = ""


def attach_file(
    paths,
    *,
    kb: str,
    slug: str,
    filename: str,
    data: bytes,
    ingest: bool,
    supported: Iterable[str],
) -> AttachResult:
    """Store ``data`` as an attachment of ``slug``; copy it to the base's inbox
    for ingest when asked and the type is readable."""
    root = Path(paths.root_dir).resolve()
    folder = attachment_dir(paths, kb, slug)
    folder.mkdir(parents=True, exist_ok=True)
    stored = _logical(paths, root, file_ops.save_upload(root, _rel(root, folder), filename, data))
    if not ingest:
        return AttachResult(stored, False, "not_requested")
    ext = os.path.splitext(stored)[1].lower()
    if ext not in set(supported):
        return AttachResult(stored, False, "unsupported_type")
    inbox = _kb_dir(paths, kb) / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    queued = _logical(paths, root, file_ops.save_upload(root, _rel(root, inbox), Path(stored).name, data))
    return AttachResult(stored, True, "queued", queued)


def remove_attachment(paths, *, kb: str, slug: str, path: str) -> file_ops.TrashEntry:
    """Move one of the article's attachments to the vault trash (restorable)."""
    root = Path(paths.root_dir).resolve()
    folder = attachment_dir(paths, kb, slug).resolve()
    target = _physical(paths, root, path)
    try:
        target.relative_to(folder)
    except ValueError as exc:
        raise file_ops.FileOpError(400, "not_an_attachment", "That file is not attached to this article") from exc
    return file_ops.trash_path(root, _rel(root, target))
