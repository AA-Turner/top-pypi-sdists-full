# @scry.entry id: code.linked-projects-helper~b5e7a4c2 kind: code status: active weight: 0.85 tags: ["topic:multi-project", "multi-project", "scope:substrate", "substrate", "topic:project-root", "project-root", "topic:cross-project", "cross-project", "topic:aggregation", "aggregation", "phase-2", "linked-projects"] summary: "Phase 2 cross-project aggregation helper. Exports each_linked_project_root() which yields the orchestrator (reflection) root plus every linked-project root reachable through agent/projects/<name> symlinks. Consumed by read-mirror writer, dashboard Wakes section, and dispatcher per design.per-project-agent-ownership §4.3. Broken symlinks are logged and skipped, never raised — aggregation surfaces must not crash on a stale link. Also: each_linked_project_root, linked-projects, cross-project aggregation, agent/projects symlinks, read-mirror cross-project, dashboard Wakes cross-project, phase-2." rationale: "Aggregation surfaces (read-mirror, dashboard, dispatcher) re-derived the linked-project list ad hoc — each one a chance to drift. Centralizing in one helper closes the drift hole and gives Phase 2 a single line to refactor." applies: "iterating every linked project root for aggregation, refactoring an ad-hoc agent/projects/* walk, adding a new cross-project read surface, including reflection's own root in cross-project iteration" seeded_questions: ["How do I iterate every linked project?", "each_linked_project_root signature", "Why does the dashboard miss cross-project tracks?", "How does read-mirror aggregate across linked projects?", "agent/projects/ symlink walker", "Is reflection's own root included in linked-projects iteration?"]
"""Cross-project aggregation helper (Phase 2 of per-project agent ownership).

A linked project lives as a standalone repo at some path on disk and is
exposed inside reflection via a symlink at
``<reflection_root>/agent/projects/<name>``. Aggregation surfaces — the
read-mirror writer, the dashboard's Wakes section, the dispatcher's
recent-reports feed — need to walk every linked project's
``agent/runtime/tracks/`` (and reports, decisions, …) uniformly, not
just reflection's own.

This module exposes a single function — :func:`each_linked_project_root`
— that yields each project root once, in deterministic order, starting
with the orchestrator (reflection) root. Callers compose the
substructure they need on top (e.g. ``root / "agent" / "runtime" /
"tracks"``).

Spec: ``design.per-project-agent-ownership~e130546a`` §4.3.

Invariant: reflection is a project under the per-project ownership
frame (§4.4 Q3=``l``), so reflection's own root is included in the
iterator. There is no asymmetric "orchestrator tier" callers must
special-case.

Broken symlinks under ``agent/projects/`` are skipped with a stderr
warning. Aggregation surfaces must not crash on a stale link —
dashboard rendering, read-mirror ticks, and dispatcher decisions all
keep running.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Iterable, Iterator, Optional
from agent.lib.roots import instance_root

_PYTEST_RUN_DIR = re.compile(r"pytest-\d+")


def _in_pytest_temp(path: Path) -> bool:
    """True for a path inside pytest's temp tree
    (``.../pytest-of-<user>/pytest-<N>/...``)."""
    parts = Path(path).parts
    for i in range(len(parts) - 1):
        if parts[i].startswith("pytest-of-") and \
                _PYTEST_RUN_DIR.fullmatch(parts[i + 1]):
            return True
    return False


def is_leaked_test_project(project_path: Path, reflection_root: Path) -> bool:
    """True when ``project_path`` is a project a test run left behind.

    That is: it is inside pytest's temp tree and ``reflection_root`` is
    not.  A test's own reflection root is in the temp tree too, so the
    projects a test links into it are not "leaked" and still count.
    The live dispatcher and the dashboard ignore a leaked one: it is
    not checked for a second dispatcher and its tracks are not fired.
    """
    return _in_pytest_temp(project_path) and not _in_pytest_temp(
        reflection_root
    )


def _reflection_root_default() -> Path:
    """Resolve reflection's own root from this file's location.

    This module lives at ``<reflection_root>/agent/runtime/lib/linked_projects.py``,
    so ``parents[3]`` is reflection's root. We avoid importing
    :func:`agent.lib.root.resolve_project_root` because that resolver
    may return a sibling-project root when ``REFLECT_PROJECT_ROOT`` is
    set by the dispatcher for a cross-project track — and the linked-
    projects walk MUST anchor on reflection (the orchestrator) to find
    ``agent/projects/``.

    A ``REFLECT_REFLECTION_ROOT`` env-var override is honored when set,
    mirroring the escape-hatch pattern of :mod:`agent.runtime.lib.project_root`.
    """
    env_val = os.environ.get("REFLECT_REFLECTION_ROOT", "").strip()
    if env_val:
        p = Path(env_val).resolve()
        if p.is_dir():
            return p
    return instance_root()


def each_linked_project_root(
    reflection_root: Optional[Path] = None,
    *,
    include_orchestrator: bool = True,
) -> Iterator[Path]:
    """Yield each project root reachable from reflection's ``agent/projects/``.

    Order:
      1. The orchestrator (reflection) root itself, when
         ``include_orchestrator`` is True.
      2. Each ``agent/projects/<name>`` symlink target, in sorted name
         order, resolved to its absolute real path.

    Args:
        reflection_root: Optional explicit reflection root. Defaults to
            the resolver in :func:`_reflection_root_default`.
        include_orchestrator: When True (default) yields the reflection
            root before any linked project. Set False when a caller
            specifically wants only linked projects (rare; most
            aggregation surfaces want the orchestrator too because
            reflection itself owns substrate tracks).

    Yields:
        Absolute :class:`pathlib.Path` objects, one per project root.
        De-duplicated by resolved path — a symlink that resolves back
        to the orchestrator root will only be yielded once.

    Side effects:
        Writes a one-line warning to stderr for each broken symlink
        under ``agent/projects/``. Never raises on a broken link.
    """
    root = (reflection_root or _reflection_root_default()).resolve()

    yielded: set[Path] = set()

    if include_orchestrator and root.is_dir():
        yielded.add(root)
        yield root

    projects_dir = root / "agent" / "projects"
    if not projects_dir.is_dir():
        return

    for entry in sorted(projects_dir.iterdir(), key=lambda p: p.name):
        if entry.name.startswith("."):
            continue
        try:
            real = entry.resolve(strict=True)
        except (FileNotFoundError, RuntimeError, OSError) as exc:
            sys.stderr.write(
                f"[linked-projects] skipping broken symlink "
                f"{entry.name!s}: {type(exc).__name__}\n"
            )
            continue
        if not real.is_dir():
            sys.stderr.write(
                f"[linked-projects] skipping non-directory {entry.name!s} "
                f"-> {real!s}\n"
            )
            continue
        if is_leaked_test_project(real, root):
            sys.stderr.write(
                f"[linked-projects] skipping test project {entry.name!s} "
                f"-> {real!s}: inside a pytest temp folder\n"
            )
            continue
        if real in yielded:
            continue
        yielded.add(real)
        yield real


def linked_project_roots(
    reflection_root: Optional[Path] = None,
    *,
    include_orchestrator: bool = True,
) -> list[Path]:
    """List form of :func:`each_linked_project_root`.

    Some callers prefer a list (random access, len()). Same contract,
    same ordering, same dedup, same broken-link warnings.
    """
    return list(
        each_linked_project_root(
            reflection_root=reflection_root,
            include_orchestrator=include_orchestrator,
        )
    )


__all__ = ["each_linked_project_root", "linked_project_roots"]
