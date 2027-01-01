"""Pure docs operations — no CLI formatting, no sys.exit, no stdout.

All functions return structured data. Callers (CLI, MCP) format as needed.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import agent

# The docs bundled with the package. The wheel installs `docs/` beside
# the `agent` package (site-packages/docs); a source checkout has it at
# the repo root, the same place. This is the package's folder, not the
# project root: an installed project's root holds no reflect docs, so
# `reflect docs` read from there found nothing.
DOCS_DIR = Path(agent.__file__).resolve().parent.parent / "docs"


def list_docs() -> list[str]:
    """Return a sorted list of available doc topics (relative paths without .md)."""
    if not DOCS_DIR.exists():
        return []
    return sorted(
        str(md.relative_to(DOCS_DIR).with_suffix(""))
        for md in DOCS_DIR.rglob("*.md")
    )


def find_doc(topic: str) -> Path | None:
    """Find a doc by topic. Tries exact match, then substring match."""
    if not DOCS_DIR.exists():
        return None

    # Exact match: topic.md or topic as relative path
    exact = DOCS_DIR / f"{topic}.md"
    if exact.is_file():
        return exact

    # Try with .md already
    exact2 = DOCS_DIR / topic
    if exact2.is_file():
        return exact2

    # Substring/glob match
    candidates = list(DOCS_DIR.rglob(f"*{topic}*.md"))
    if candidates:
        return candidates[0]

    return None


def read_doc(topic: str) -> dict[str, Any]:
    """Read a doc's content. Returns {path, content} or {error}."""
    doc = find_doc(topic)
    if doc is None:
        return {"error": f"No docs found for '{topic}'", "available": list_docs()}
    return {
        "path": str(doc.relative_to(DOCS_DIR)),
        "content": doc.read_text(),
    }


def where_doc(instance_root: Path, path: str) -> dict[str, Any]:
    """Where the file an old path names is now (`reflect docs where`).

    `path` is relative to the instance root; an absolute path under it or
    under the code root, and a dashboard /fs/ address, are taken too.
    Returns {asked, at, file, moved}: `at` is the path to open from the
    instance, `file` the absolute path (both None when nothing is there)
    and `moved` the map's row or None.
    """
    from agent.lib import doc_locate

    asked = path.strip().split("#")[0].split("?")[0]
    if "/fs/agent/" in asked:
        asked = asked[asked.index("/fs/agent/") + len("/fs/"):]
    elif Path(asked).is_absolute():
        for root in (instance_root, *doc_locate.other_roots(instance_root)):
            if Path(asked).is_relative_to(root):
                asked = str(Path(asked).relative_to(root))
                break
    asked = asked.removeprefix("./").strip("/")
    found = doc_locate.locate(instance_root, asked)
    row = doc_locate.moved_to(instance_root, asked)
    if found is not None and found.moved is None:
        row = None   # the file at the asked path answers, not the map
    return {"asked": asked,
            "at": found.rel if found else None,
            "file": str(found.path) if found else None,
            "moved": None if row is None else {
                "old": row.old, "new": row.new, "id": row.scry_id, "date": row.date}}
