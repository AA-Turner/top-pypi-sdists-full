"""The workspace map in the agent's prompt (ARMS plan, Phase 5).

Every area of the vault with how many documents it holds and the tools that
reach it: the part RUBRIC's router files play (``MEMORY.md`` → ``CLAUDE.md`` →
one file per department). The counts are the search index's documents per
area (``VaultSearch.count_by_area``), so they describe what ``search_vault``
can find. Labels, tools, exclusions and the instruction line come from
``_meta/workspace-map/config/map.yaml``. This module only groups and renders.
"""

from __future__ import annotations

from typing import Any


def area_of(path: str) -> str:
    """The area a logical vault path belongs to: each knowledge base on its own
    (``knowledge/<name>``), every other top-level folder as one, "" for a
    path with no folder. The globe and the timeline group by the same rule."""
    parts = (path or "").replace("\\", "/").split("/")
    if len(parts) < 2 or not parts[0]:
        return ""
    if parts[0] == "knowledge" and parts[1]:
        return f"knowledge/{parts[1]}"
    return parts[0]


def build_workspace_map(counts: dict[str, int] | None, config: dict[str, Any] | None, as_of: str) -> dict[str, Any]:
    """``{available, as_of, areas: [{key, label, documents, tools}], total}``,
    largest area first. ``available`` is False when the index could not be
    counted or the config is missing: the block then renders nothing."""
    cfg = config or {}
    areas_cfg = cfg.get("areas") if isinstance(cfg.get("areas"), dict) else {}
    if counts is None or not areas_cfg:
        return {"available": False, "as_of": as_of, "areas": [], "total": 0}
    exclude = {str(e) for e in (cfg.get("exclude") or [])}
    default_tools = [str(t) for t in (cfg.get("default_tools") or [])]
    areas = []
    for key, documents in counts.items():
        top = key.split("/", 1)[0]
        if not key or top in exclude or key in exclude or documents <= 0:
            continue
        # A hidden folder (.pytest_cache, .obsidian) is not an area of the
        # vault, even when something indexed it.
        if any(part.startswith(".") for part in key.split("/")):
            continue
        spec = areas_cfg.get(top) or {}
        label = str(spec.get("label") or top.replace("-", " ").capitalize())
        if top == "knowledge" and "/" in key:
            label = f"{label}: {key.split('/', 1)[1]}"
        tools = [str(t) for t in (spec.get("tools") or default_tools)]
        areas.append({"key": key, "label": label, "documents": int(documents), "tools": tools})
    areas.sort(key=lambda a: (-a["documents"], a["key"]))
    return {"available": True, "as_of": as_of, "areas": areas, "total": sum(a["documents"] for a in areas),
            "instruction": str(cfg.get("instruction") or "")}


def render_workspace_map_block(snapshot: dict[str, Any] | None) -> str:
    """The ``# Workspace Map`` prompt block, or "" when there is nothing true to say."""
    if not isinstance(snapshot, dict) or not snapshot.get("available") or not snapshot.get("areas"):
        return ""
    lines = ["# Workspace Map", ""]
    instruction = str(snapshot.get("instruction") or "").replace("{as_of}", str(snapshot.get("as_of") or ""))
    if instruction:
        lines += [instruction.strip(), ""]
    for area in snapshot["areas"]:
        tools = ", ".join(area["tools"])
        noun = "document" if area["documents"] == 1 else "documents"
        lines.append(f"- {area['label']} (`{area['key']}/`): {area['documents']:,} {noun} · {tools}")
    return "\n".join(lines)
