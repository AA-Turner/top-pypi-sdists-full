# @scry.entry
# id: code.docs-index-ops~f1a52b8c
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:docs", "docs", "topic:bundled-docs", "bundled-docs", "topic:scry-index", "scry-index", "reflect-docs", "scope:cli", "cli"]
# summary: >
#   Pure operations behind `reflect docs index`: link the allowlisted
#   shipped docs into a project's agent/reflect-docs/ folder as symlinks
#   into the installed package's docs folder, then run `scry surface`
#   so a fresh install can query reflect's own docs through scry.
#   Reports linked, unchanged or scry missing. Also: reflect docs
#   index, agent/reflect-docs, docs symlink, link_state, stale link,
#   index_docs, DOCS_ALLOWLIST, scope.body hint, bundled docs U2.
# rationale: >
#   Scry indexes only the project folder, so the docs shipped in the
#   wheel are not searchable on a fresh install. Symlinks into the
#   project tree make them indexable with no scry change
#   (design.bundled-scryable-knowledge~aeeb65f2, Decisions 1, 2, 4).
# applies: changing the docs allowlist, repairing a stale docs link, calling the docs index from init, doctor or wake boot
# seeded_questions:
#   - "How do shipped reflect docs get into a project's scry index?"
#   - "What does reflect docs index do?"
#   - "reflect-docs link stale check"
# depends_on:
#   - "design.bundled-scryable-knowledge~aeeb65f2"
# @scry.entry.end
"""Link the shipped docs into a project and index them with scry.

Pure operations, no CLI formatting and no ``sys.exit``.  Everything
returns structured data; ``agent/cli/docs.py`` prints it.

The project gets a real folder ``agent/reflect-docs/`` holding one
symlink per allowlisted entry of the package's docs folder.  Scry
follows directory symlinks when it scans, so no scry change is needed.
"""
from __future__ import annotations

import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any

from agent.cli.ops import docs as _docs

LINK_DIR = Path("agent") / "reflect-docs"

# The user-facing entries of the package's docs folder.  The wheel
# ships exactly these (tests/test_wheel_contents.py); internal records
# are not linked.  An entry that does not exist is skipped.
DOCS_ALLOWLIST = (
    "primitives",
    "advanced",
    "help",
    "setup",
    "reference",
    "wake-lifecycle.md",
    "runtime-views.md",
    "architecture.md",
    "getting-started.md",
)

BODY_SCOPE_GLOB = "agent/reflect-docs/**"
SURFACE_TIMEOUT_S = 600


def wanted_links(docs_dir: Path | None = None) -> dict[str, Path]:
    """Return {entry name: target path} for each allowlisted entry
    that exists in the docs folder."""
    root = Path(docs_dir) if docs_dir is not None else _docs.DOCS_DIR
    return {n: root / n for n in DOCS_ALLOWLIST if (root / n).exists()}


def _points_to(link: Path, target: Path) -> bool:
    try:
        return link.is_symlink() and Path(
            link.readlink()) == target
    except OSError:
        return False


def link_state(project_root: Path,
               docs_dir: Path | None = None) -> dict[str, list[str]]:
    """Compare the project's links with the wanted ones, by readlink.

    Returns lists of entry names: ``ok`` (points at the current docs
    folder), ``stale`` (a symlink to somewhere else, or broken),
    ``missing`` (no link yet), ``blocked`` (a real file or folder sits
    where the link belongs), ``extra`` (a symlink no longer wanted).
    Makes no scry call and changes nothing.
    """
    link_dir = Path(project_root) / LINK_DIR
    wanted = wanted_links(docs_dir)
    state: dict[str, list[str]] = {
        "ok": [], "stale": [], "missing": [], "blocked": [], "extra": []}
    for name, target in wanted.items():
        link = link_dir / name
        if _points_to(link, target):
            state["ok"].append(name)
        elif link.is_symlink():
            state["stale"].append(name)
        elif link.exists():
            state["blocked"].append(name)
        else:
            state["missing"].append(name)
    if link_dir.is_dir():
        for child in sorted(link_dir.iterdir()):
            if child.is_symlink() and child.name not in wanted:
                state["extra"].append(child.name)
    return state


def is_stale(project_root: Path, docs_dir: Path | None = None) -> bool:
    """True when `reflect docs index` would change a link."""
    s = link_state(project_root, docs_dir)
    return bool(s["stale"] or s["missing"] or s["extra"])


def is_source_checkout(project_root: Path,
                       docs_dir: Path | None = None) -> bool:
    """True when the project is the folder that holds the docs itself
    (a reflect source checkout): its docs are indexed in place and need
    no link."""
    root = Path(docs_dir) if docs_dir is not None else _docs.DOCS_DIR
    try:
        return Path(project_root).resolve() == root.resolve().parent
    except OSError:
        return False


def boot_repair(project_root: Path, *, docs_dir: Path | None = None
                ) -> dict[str, Any] | None:
    """The wake-boot check: repair a stale docs link, cheaply.

    Compares each link's target with the current docs folder by
    readlink, with no scry call.  Calls ``index_docs`` only when a link
    differs.  Does nothing for a project that has no ``agent/reflect-docs``
    folder (it never ran ``reflect docs index``) and for a source
    checkout.  Returns the ``index_docs`` result, or None when nothing
    was stale.  Never raises.
    """
    try:
        root = Path(project_root)
        if is_source_checkout(root, docs_dir):
            return None
        if not (root / LINK_DIR).is_dir():
            return None
        if not is_stale(root, docs_dir):
            return None
        return index_docs(root, docs_dir=docs_dir)
    except Exception:  # noqa: BLE001 - boot must not fail on docs links
        return None


def body_scope_hint(project_root: Path) -> str | None:
    """Return the config line to add, or None when the project's scry
    config does not need it.

    A project with ``body_mode = "scoped"`` indexes bodies only under
    ``[scope.body] include``; without the docs glob, ``scry_grep``
    cannot find words in the linked docs.  Never edits the config.
    """
    cfg = Path(project_root) / ".scry" / "config.toml"
    if not cfg.is_file():
        return None
    try:
        data = tomllib.loads(cfg.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return None
    if data.get("body_mode") != "scoped":
        return None
    include = (data.get("scope", {}).get("body", {}) or {}).get("include", [])
    if any(p in include for p in (BODY_SCOPE_GLOB, "agent/**", "**")):
        return None
    return (f'Add "{BODY_SCOPE_GLOB}" to the include list under '
            f"[scope.body] in .scry/config.toml")


def _relink(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if link.is_symlink():
        link.unlink()
    link.symlink_to(target)


def _run_scry(project_root: Path, scry: str) -> dict[str, Any]:
    """Init scry in the project if needed, then surface.  Scry offers
    no folder scope, so the surface is the project's incremental one."""
    root = Path(project_root)
    try:
        if not (root / ".scry").exists():
            r = subprocess.run([scry, "init"], cwd=root, capture_output=True,
                               text=True, timeout=SURFACE_TIMEOUT_S)
            if r.returncode != 0:
                return {"ok": False,
                        "error": f"scry init failed: {r.stderr.strip()[:300]}"}
        r = subprocess.run([scry, "surface"], cwd=root, capture_output=True,
                           text=True, timeout=SURFACE_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": f"scry surface failed: {exc}"}
    if r.returncode != 0:
        return {"ok": False,
                "error": f"scry surface failed: {r.stderr.strip()[:300]}"}
    return {"ok": True}


def index_docs(project_root: Path, *, docs_dir: Path | None = None,
               run_scry: bool = True) -> dict[str, Any]:
    """Create or repair the project's docs links, then surface.

    Returns ``{status, links, changed, blocked, removed, hint,
    surfaced, error}``.  ``status`` is ``scry missing`` when scry is
    not on PATH (the links are still made), else ``linked`` when a link
    was created or repaired, else ``unchanged``.  Idempotent.
    """
    root = Path(project_root)
    wanted = wanted_links(docs_dir)
    before = link_state(root, docs_dir)
    link_dir = root / LINK_DIR
    changed: list[str] = []
    for name in before["missing"] + before["stale"]:
        _relink(link_dir / name, wanted[name])
        changed.append(name)
    removed: list[str] = []
    for name in before["extra"]:
        (link_dir / name).unlink()
        removed.append(name)
    links_changed = bool(changed or removed)

    scry = shutil.which("scry") if run_scry else None
    out: dict[str, Any] = {
        "links": sorted(wanted),
        "changed": changed,
        "removed": removed,
        "blocked": before["blocked"],
        "hint": body_scope_hint(root),
        "surfaced": False,
        "error": None,
    }
    if not scry:
        out["status"] = "scry missing" if run_scry else (
            "linked" if links_changed else "unchanged")
        return out
    res = _run_scry(root, scry)
    out["surfaced"] = res["ok"]
    out["error"] = res.get("error")
    out["hint"] = body_scope_hint(root)
    out["status"] = "linked" if links_changed else "unchanged"
    return out
