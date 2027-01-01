"""Shared import helpers for project Python (tools, hooks, custom stores).

Tool and hook loaders both put the snapshot root on ``sys.path`` so
``from lib.helpers import x`` works. They must share one eviction set:
otherwise ``load_hooks`` would drop ``lib`` modules that tools just imported
during the same agent load.
"""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Iterator, Set

import structlog

structlogger = structlog.get_logger(__name__)

_snapshot_lib_module_names: Set[str] = set()
_snapshot_skill_module_names: Set[str] = set()
_snapshot_tool_module_names: Set[str] = set()

# A project may keep its virtualenv inside the project directory. Those modules
# are dependencies, not project code: dropping them reloads C extensions and
# gives a second copy of every class the process already uses.
_DEPENDENCY_DIRECTORIES = frozenset({"site-packages", "dist-packages"})


@contextmanager
def snapshot_root_on_sys_path(snapshot_root: Path) -> Iterator[None]:
    """Put ``snapshot_root`` on ``sys.path`` for the duration of the block.

    An entry that is already present is left alone, so nested use does not
    remove the outer caller's entry.
    """
    path_entry = str(snapshot_root)
    already_present = path_entry in sys.path
    if not already_present:
        sys.path.insert(0, path_entry)
    try:
        yield
    finally:
        if not already_present:
            try:
                sys.path.remove(path_entry)
            except ValueError:
                structlogger.debug(
                    "mantle.snapshot_lib.sys_path_entry_already_removed",
                    path_entry=path_entry,
                )


@contextmanager
def importable_snapshot_root(snapshot_root: Path) -> Iterator[None]:
    """Put ``snapshot_root`` on ``sys.path`` so project modules can ``import lib``.

    This makes ``lib/`` imports depth-independent: the same ``from lib import
    x`` works for every tool or hook location. New top-level ``lib`` modules
    imported while the block runs are recorded for eviction on the next load.
    """
    try:
        with snapshot_root_on_sys_path(snapshot_root):
            yield
    finally:
        record_snapshot_lib_modules()
        record_snapshot_skill_modules(snapshot_root)
        record_snapshot_tool_modules(snapshot_root)


@contextmanager
def isolated_project_imports(project_root: Path) -> Iterator[None]:
    """Make ``project_root`` importable, then forget the project modules it loaded.

    ``rasa train`` only adds the working directory, so in-process validation
    needs the project on ``sys.path`` for a class under it (``addons.*``) to
    import. Processes such as the builder validate many projects, and a module
    left in ``sys.modules`` would be reused for the next project or the next
    edit, so validation would judge stale code.

    Only modules first imported inside the block are dropped, so a module the
    process already had is never replaced. Dependencies that live under the
    project, such as an in-project virtualenv, are kept.
    """
    root = project_root.resolve()
    already_imported = set(sys.modules)
    try:
        with snapshot_root_on_sys_path(root):
            yield
    finally:
        _evict_new_project_modules(root, already_imported)


def _evict_new_project_modules(root: Path, already_imported: Set[str]) -> None:
    """Drop modules not in ``already_imported`` whose source is project code."""
    prefix = f"{root}{os.sep}"
    # Decide before popping: a namespace package computes its ``__path__`` from
    # its parent in ``sys.modules``, so popping first breaks the next lookup.
    evicted = [
        name
        for name, module in list(sys.modules.items())
        if name not in already_imported and _is_project_module(module, prefix)
    ]
    for name in evicted:
        sys.modules.pop(name, None)


def _is_project_module(module: ModuleType, prefix: str) -> bool:
    """Return whether ``module`` was loaded from project code under ``prefix``.

    Reads ``__dict__`` rather than ``getattr``: a module's ``__getattr__`` can
    fabricate or raise for any name it does not define (``torch.classes`` returns
    a non-iterable for ``__path__``).
    """
    namespace = getattr(module, "__dict__", {})
    locations = [namespace.get("__file__")]
    locations.extend(namespace.get("__path__") or [])
    return any(
        isinstance(location, str)
        and location.startswith(prefix)
        and _DEPENDENCY_DIRECTORIES.isdisjoint(Path(location).parts)
        for location in locations
    )


def evict_snapshot_lib_modules() -> None:
    """Drop ``lib`` / ``lib.*`` modules recorded by a previous snapshot load."""
    _evict_recorded(_snapshot_lib_module_names)


def record_snapshot_lib_modules() -> None:
    """Remember top-level ``lib`` modules currently in ``sys.modules``."""
    _snapshot_lib_module_names.update(
        name for name in sys.modules if name == "lib" or name.startswith("lib.")
    )


def evict_snapshot_skill_modules() -> None:
    """Drop ``skills`` modules recorded by a previous tool-module load.

    A skill helper imported while loading that skill stays in ``sys.modules``.
    The next load that may import that name would bind the cached module
    instead of the file on disk. A cross-skill import is still rejected when
    the module is cached.
    """
    _evict_recorded(_snapshot_skill_module_names)


def record_snapshot_skill_modules(snapshot_root: Path) -> None:
    """Remember ``skills`` modules loaded from *snapshot_root*."""
    _record_under(
        snapshot_root / "skills",
        "skills",
        _snapshot_skill_module_names,
    )


def evict_snapshot_tool_modules() -> None:
    """Drop ``tools`` modules recorded by a previous tool-module load.

    A shared ``tools/*.py`` file may import another project ``tools`` module.
    That module stays in ``sys.modules``, so the next allowed import of that
    name would bind the cached module instead of the file on disk. A skill's
    import of project ``tools`` is still rejected when the module is cached.
    """
    _evict_recorded(_snapshot_tool_module_names)


def record_snapshot_tool_modules(snapshot_root: Path) -> None:
    """Remember ``tools`` modules loaded from *snapshot_root*."""
    _record_under(snapshot_root / "tools", "tools", _snapshot_tool_module_names)


def _record_under(root: Path, package: str, recorded: Set[str]) -> None:
    """Remember modules named *package* whose source is under *root*."""
    resolved_root = root.resolve()
    prefix = f"{package}."
    for name, module in list(sys.modules.items()):
        if name != package and not name.startswith(prefix):
            continue
        if _module_is_under(module, resolved_root):
            recorded.add(name)


def _evict_recorded(recorded: Set[str]) -> None:
    """Pop *recorded* module names and clear the set."""
    for module_name in recorded:
        sys.modules.pop(module_name, None)
    recorded.clear()


def _module_is_under(module: ModuleType, root: Path) -> bool:
    """Return whether *module* was loaded from *root* or a directory under it."""
    namespace = getattr(module, "__dict__", {})
    locations = [namespace.get("__file__")]
    locations.extend(namespace.get("__path__") or [])
    for location in locations:
        if not isinstance(location, str):
            continue
        if not _DEPENDENCY_DIRECTORIES.isdisjoint(Path(location).parts):
            continue
        try:
            resolved = Path(location).resolve()
        except OSError:
            continue
        if resolved == root or resolved.is_relative_to(root):
            return True
    return False
