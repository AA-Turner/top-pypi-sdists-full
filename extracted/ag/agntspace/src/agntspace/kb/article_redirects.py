"""Keep old article addresses usable after an explicit, archived merge.

The maintenance manifest maps retired slugs/paths directly to surviving files.
It is a fallback only: an existing article always wins over a retired address.
Targets must remain readable wiki articles inside this vault; no redirect chains
or remote URLs are followed.
"""
from __future__ import annotations

import json

from agntspace.infra.path_security import confine
from agntspace.vault.article_guard import wiki_root


def redirect_target(vault, key: str, *, kind: str = "slugs") -> str:
    paths = getattr(vault, "paths", None)
    if paths is None or kind not in {"slugs", "paths"}:
        return ""
    try:
        manifest = confine(paths.resolve("system/article-redirects.json"), paths.root_dir)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1:
            return ""
        entries = data.get(kind, {})
        if not isinstance(entries, dict):
            return ""
        target = entries.get(key, "")
        if not isinstance(target, str) or not target.startswith(("knowledge/", "projects/")):
            return ""
        physical = confine(paths.resolve(target), paths.root_dir)
        if wiki_root(physical) is None or not physical.is_file():
            return ""
        return paths.to_logical(physical)
    except (OSError, ValueError):
        return ""


def redirect_aliases(vault, target: str) -> list[str]:
    """Addresses pointing to this article also count as incoming links."""
    paths = getattr(vault, "paths", None)
    if paths is None or not target:
        return []
    try:
        physical = confine(paths.resolve(target), paths.root_dir)
        if wiki_root(physical) is None or not physical.is_file():
            return []
        manifest = confine(paths.resolve("system/article-redirects.json"), paths.root_dir)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1:
            return []
        entries = data.get("slugs", {})
        if not isinstance(entries, dict):
            return []
        logical = paths.to_logical(physical)
        return [key for key, value in entries.items() if value == logical]
    except (OSError, ValueError):
        return []
