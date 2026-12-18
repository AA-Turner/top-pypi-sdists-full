"""Which project is a sub-project of which, as finance reads it.

Projects nest one level deep (``ProjectService.validate_parent``). Finance
keeps attributing every line to the project it was assigned to; this module
only tells a report which projects roll up into which parent, so a parent's
total can include its sub-projects without anything being re-attributed.

Pure apart from :func:`load_project_tree`, which reads the project list off
the event loop and degrades to an empty tree (every project its own root)
when the project service is absent or fails. Never raises.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProjectTree:
    """Parent links and titles for the vault's projects."""

    parent_of: Mapping[str, str] = field(default_factory=dict)
    children_of: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    title_of: Mapping[str, str] = field(default_factory=dict)

    def root(self, slug: str) -> str:
        """The project a slug's spending rolls up into: its parent, or itself."""
        return self.parent_of.get(slug) or slug

    def scope(self, slug: str) -> tuple[str, ...]:
        """The slug followed by its sub-projects (just the slug when it has none)."""
        return (slug, *self.children_of.get(slug, ()))

    def title(self, slug: str) -> str:
        return self.title_of.get(slug) or slug


def build_project_tree(rows: Iterable[Mapping[str, Any]]) -> ProjectTree:
    """Build the tree from ``ProjectService.list_projects()`` rows.

    A parent link is kept only when the parent exists, is not the project
    itself, and has no parent of its own (one level, as the project service
    enforces on write — a hand-edited PROJECT.md is not trusted to).
    """
    rows = list(rows)
    slugs = {str(r.get("slug") or "").strip() for r in rows} - {""}
    raw_parent: dict[str, str] = {}
    titles: dict[str, str] = {}
    for r in rows:
        slug = str(r.get("slug") or "").strip()
        if not slug:
            continue
        titles[slug] = str(r.get("title") or "").strip() or slug
        parent = str(r.get("parent") or "").strip()
        if parent and parent != slug and parent in slugs:
            raw_parent[slug] = parent
    parent_of = {s: p for s, p in raw_parent.items() if p not in raw_parent}
    children: dict[str, list[str]] = {}
    for slug, parent in sorted(parent_of.items()):
        children.setdefault(parent, []).append(slug)
    return ProjectTree(
        parent_of=parent_of,
        children_of={p: tuple(c) for p, c in children.items()},
        title_of=titles,
    )


async def project_filter(
    project_service: Any, project_slug: str, *, include_sub_projects: bool = True,
) -> str | tuple[str, ...]:
    """The ledger project filter for one project, as every caller should build it.

    A parent with sub-projects becomes the tuple of the parent and its
    sub-projects (``FinanceLedger`` matches any of them); anything else, or
    ``include_sub_projects=False``, stays the single slug. Sentinels such as
    ``__none__`` and the empty filter pass through unchanged. Shared by the
    HTTP routes and the agent tools so they always answer the same question.
    """
    slug = (project_slug or "").strip()
    if not slug or not include_sub_projects or slug.startswith("__"):
        return slug
    tree = await load_project_tree(project_service)
    scope = tree.scope(slug)
    return scope if len(scope) > 1 else slug


async def load_project_tree(project_service: Any) -> ProjectTree:
    """Read the project list and build the tree; an empty tree on any failure."""
    if project_service is None or not hasattr(project_service, "list_projects"):
        return ProjectTree()
    try:
        rows = await asyncio.to_thread(project_service.list_projects)
    except Exception:
        log.warning("finance: could not read the project list for sub-project totals", exc_info=True)
        return ProjectTree()
    return build_project_tree(r for r in rows or () if isinstance(r, Mapping))
