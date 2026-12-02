"""Article identity enforcement at the filesystem mutation boundary.

The lock covers validation AND mutation across writer instances and processes.
Reads deliberately bypass the reader cache. A conflict preserves both the
existing article and the caller's input: callers must explicitly reconcile it.
"""
from __future__ import annotations

import os
import re
from contextlib import ExitStack, contextmanager, nullcontext
from functools import lru_cache
from pathlib import Path

from filelock import FileLock

from agntspace.automation.duplicate_article_detector import DuplicateTitleRules
from agntspace.vault.reader import load_frontmatter


class DuplicateArticleError(ValueError):
    def __init__(self, existing_path: str, proposed_path: str) -> None:
        self.existing_path = existing_path
        self.proposed_path = proposed_path
        super().__init__(f"Article subject already exists at {existing_path}; update that article instead")


class DuplicateSlugError(DuplicateArticleError):
    """A second article in one knowledge base would carry a slug another
    article already holds."""

    def __init__(self, slug: str, existing_path: str, proposed_path: str) -> None:
        ValueError.__init__(
            self,
            f"The slug '{slug}' already belongs to {existing_path}; update that article, "
            "or give the new one a slug of its own",
        )
        self.slug = slug
        self.existing_path = existing_path
        self.proposed_path = proposed_path


_STEM_SLUG_RE = re.compile(r"[^a-z0-9]+")


def stem_slug(stem: str) -> str:
    """The slug of a file name with no ``slug:`` of its own."""
    return _STEM_SLUG_RE.sub("-", stem.lower()).strip("-")


def article_slug(meta_slug: object, stem: str) -> str:
    """An article's slug as every list and link knows it: the frontmatter
    ``slug:``, else the slug of its file name. ONE derivation, shared by the
    write guard, ingest and the routes, so "who holds this slug" has one
    answer (2026-11-23).

    ONE SLUG, ONE SUBJECT ARTICLE PER KNOWLEDGE BASE. A subject article (a
    person, an organization, a concept: whatever the duplicate-title rules
    call eligible) is linked and merged by its slug, so two of them under one
    slug are two pages for one thing. Measured on the owner's wiki: 124 slugs
    held by 272 articles inside one base, 151 of them pages that ingest
    created under a slug an existing article already held.

    A source page is NOT covered: its identity is the source file, and two
    different files may share a name (five notes named ``2023-12-15.md``).
    That is why a slug cannot be an article's address on its own; the address
    is the article's path, and the slug is its name.
    """
    return str(meta_slug or "").strip() or stem_slug(stem)


def load_rules(loader=None, *, path: Path | None = None) -> DuplicateTitleRules:
    import yaml

    from agntspace.setup.init import _find_defaults_dir

    cfg = None
    if loader is not None:
        cfg = loader.load_skill_config_file("duplicate-article-detect", "detect.yaml")
    if loader is None and path is not None and (root := wiki_root(path)) is not None:
        base = root.parent.parent.parent
        for candidate in (base / "agntspace/system/skills", base / "system/skills"):
            override = candidate / "_meta/duplicate-article-detect/config/detect.yaml"
            if override.is_file():
                cfg = yaml.safe_load(override.read_text(encoding="utf-8"))
                break
    if not isinstance(cfg, dict) or not cfg:
        cfg = yaml.safe_load((
            _find_defaults_dir() / "skills/_meta/duplicate-article-detect/config/detect.yaml"
        ).read_text(encoding="utf-8"))
    return DuplicateTitleRules.from_config(cfg)


def wiki_root(path: Path) -> Path | None:
    """Accept resolved paths, so aliases and separators cannot evade the guard."""
    if path.suffix.lower() != ".md":
        return None
    for parent in path.parents:
        if parent.name == "wiki" and parent.parent.parent.name in {"knowledge", "agntspace-knowledge", "projects", "agntspace-projects"}:
            if path.name.startswith("_") or any(p.startswith(".") for p in path.relative_to(parent).parts):
                return None
            return parent
    return None


@lru_cache(maxsize=1024)
def _lock(root: str) -> FileLock:
    # One lock per knowledge tree also serializes whole-KB/folder moves.
    return FileLock(str(Path(root) / ".article-write.lock"), timeout=60)


def article_lock(path: Path):
    root = wiki_root(path)
    if root is None:
        return nullcontext()
    tree = root.parent.parent
    tree.mkdir(parents=True, exist_ok=True)
    return _lock(str(tree.resolve()))


def _articles(root: Path):
    files = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        files.extend(Path(folder) / name for name in names
                     if not name.startswith((".", "_")) and Path(name).suffix.lower() == ".md")
    return sorted(files)


def _row(path: Path, text: str) -> dict:
    meta, _ = load_frontmatter(text)
    return {"title": str(meta.get("title") or ""),
            "entity_type": str(meta.get("entity_type") or ""), "path": path.as_posix(),
            "slug": article_slug(meta.get("slug"), path.stem)}


def check_article(path: Path, text: str, rules: DuplicateTitleRules,
                  *, previous: Path | None = None, exclude: set[Path] | None = None) -> None:
    """Refuse a write that would give a knowledge base a second article for
    one subject: by title (the title rules) or by slug.

    Both checks cover the same articles, the ones the rules call eligible, so
    the rules' exemptions (source pages, date titles) hold for both.
    """
    root = wiki_root(path)
    if root is None or not rules.enabled:
        return
    proposed = _row(path, text)
    if not rules.eligible_title(proposed["title"], proposed["entity_type"]):
        return
    check_title = True
    check_slug = bool(proposed["slug"])
    # Existing historical duplicates can still be edited. Only a new identity
    # needs collision validation: a new file, a changed subject, a changed slug.
    if previous is None and path.is_file():
        old = _row(path, path.read_text(encoding="utf-8"))
        if check_title and rules.same_subject(proposed, old):
            check_title = False
        if old["slug"] == proposed["slug"]:
            check_slug = False
    elif previous is not None and _row(previous, text)["slug"] == proposed["slug"]:
        # A move keeps its slug unless the slug comes from the file name; an
        # article that keeps it is the same identity in a new place.
        check_slug = False
    if not check_title and not check_slug:
        return
    omitted = {path.resolve(), previous} | (exclude or set())
    for candidate in _articles(root):
        identity = candidate.resolve() if candidate.is_symlink() else candidate
        if wiki_root(candidate) != root or identity in omitted:
            continue
        row = _row(candidate, candidate.read_text(encoding="utf-8"))
        if check_title and rules.same_subject(proposed, row):
            raise DuplicateArticleError(str(candidate), str(path))
        if check_slug and rules.same_slug(proposed, row):
            raise DuplicateSlugError(proposed["slug"], str(candidate), str(path))


@contextmanager
def guard_move(source: Path, destination: Path, loader=None):
    """Validate a file or entire folder move before moving anything."""
    sources = _articles(source) if source.is_dir() else [source]
    pairs = [(p, destination / p.relative_to(source) if source.is_dir() else destination)
             for p in sources]
    roots = {r for pair in pairs for p in pair if (r := wiki_root(p)) is not None}
    if source.is_dir():
        for base in (source, destination):
            for probe in (base / "probe.md", base / "wiki/probe.md"):
                if (root := wiki_root(probe)) is not None:
                    roots.add(root)
    with ExitStack() as stack:
        for root in sorted(roots):
            stack.enter_context(article_lock(root / "move.md"))
        if destination.exists() and destination.resolve() != source.resolve():
            raise FileExistsError(str(destination))
        # Re-enumerate under the lock: a writer may have added a file while
        # the move waited. Its identity must be included in the validation.
        sources = _articles(source) if source.is_dir() else [source]
        pairs = [(p, destination / p.relative_to(source) if source.is_dir() else destination)
                 for p in sources]
        excluded = {p.resolve() for p in sources}
        proposed: list[tuple[Path, dict]] = []
        for src, dest in pairs:
            root = wiki_root(dest)
            if root is None:
                continue
            rules = load_rules(loader, path=dest)
            text = src.read_text(encoding="utf-8-sig")
            check_article(dest, text, rules, previous=src.resolve(), exclude=excluded)
            row = _row(dest, text)
            for prior_root, prior in proposed:
                if root == prior_root and rules.same_subject(row, prior):
                    raise DuplicateArticleError(prior["path"], row["path"])
            proposed.append((root, row))
        yield


def check_tree(root: Path, rules: DuplicateTitleRules) -> None:
    """Validate a staged restore/import before any live data is changed."""
    rows: dict[str, list[dict]] = {}
    for path in _articles(root):
        if path.name.startswith("_") or any(p.startswith(".") for p in path.relative_to(root).parts):
            continue
        row = _row(Path("knowledge/staged/wiki") / path.relative_to(root), path.read_text(encoding="utf-8"))
        key = rules.eligible_title(row["title"], row["entity_type"])
        if not key:
            continue
        for prior in rows.get(key, []):
            if rules.same_subject(row, prior):
                raise DuplicateArticleError(prior["path"], row["path"])
        rows.setdefault(key, []).append(row)
