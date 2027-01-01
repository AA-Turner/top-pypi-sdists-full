"""Load-time and call-time guard against cross-skill Python tool imports."""

from __future__ import annotations

import builtins
import importlib
import importlib.abc
import inspect
import sys
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from importlib.machinery import ModuleSpec
from pathlib import Path
from types import ModuleType

from rasa.shared.project_structure import MANTLE_SKILLS_DIR


class CrossSkillToolImportError(ImportError):
    """A tool module attempted an import from another skill's code."""


class ToolDefinitionLocationError(ImportError):
    """A discovered ``@tool`` is defined outside a tool module."""


class ProjectToolsImportError(ImportError):
    """A skill tool module imported the project-level ``tools`` package."""


# Must match the tool files :func:`rasa.mantle.tools.loader.load_tools_for_target`
# and :func:`rasa.mantle.tools.loader.load_shared_tools` discover.
_TOOLS_DIR_NAME = "tools"
_TOOLS_FILE_NAME = "tools.py"


@dataclass(frozen=True)
class _ImportGuard:
    """The skill whose tool code is importing, and the snapshot it belongs to."""

    skills_root: Path
    project_tools_dir: Path
    owner_skill_id: str | None


_active_guard: ContextVar[_ImportGuard | None] = ContextVar(
    "mantle_tool_import_guard",
    default=None,
)
_guard_install_lock = threading.Lock()


class _CrossSkillImportFinder(importlib.abc.MetaPathFinder):
    """Reject an import the active task's guard forbids.

    One finder stays on ``sys.meta_path``. A call leaves its guard installed
    across ``await``, so the rules have to come from the task that is
    importing rather than from every finder currently on the path.
    """

    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None,
        target: ModuleType | None = None,
    ) -> ModuleSpec | None:
        """Raise ``ImportError`` when *fullname* targets a blocked tool import."""
        state = _active_guard.get()
        if state is None:
            return None
        blocked = _blocked_import_error(
            fullname,
            skills_root=state.skills_root,
            project_tools_dir=state.project_tools_dir,
            owner_skill_id=state.owner_skill_id,
        )
        if blocked is not None:
            raise blocked
        return None


_import_finder = _CrossSkillImportFinder()
_original_import = builtins.__import__
_original_import_module = importlib.import_module
_import_hooks_installed = False


def _install_import_guard() -> None:
    """Install the finder and import hooks once. Later calls only set the task guard."""
    if _import_finder in sys.meta_path and _import_hooks_installed:
        return
    with _guard_install_lock:
        if _import_finder not in sys.meta_path:
            sys.meta_path.insert(0, _import_finder)
        if not _import_hooks_installed:
            _install_import_hooks()


def _install_import_hooks() -> None:
    """Check cache hits without replacing ``sys.modules``.

    CPython's C import code keeps the interpreter's module dict. Replacing
    ``sys.modules`` makes a later extension import fail. A cache hit never
    calls ``find_spec``, and ``importlib.import_module`` does not call
    ``builtins.__import__``, so both entry points are wrapped.
    """
    global _import_hooks_installed
    builtins.__import__ = _guarded_import
    importlib.__import__ = _guarded_import
    importlib.import_module = _guarded_import_module
    _import_hooks_installed = True


def _guarded_import(
    name: str,
    globals: Mapping[str, object] | None = None,
    locals: Mapping[str, object] | None = None,
    fromlist: Sequence[str] | None = (),
    level: int = 0,
) -> ModuleType:
    """Reject a blocked import, including one already in ``sys.modules``.

    ``from package import name`` only names ``package``. When ``name`` is
    already an attribute, CPython returns it and does not import
    ``package.name``.
    """
    if _active_guard.get() is not None:
        absolute_name = _absolute_import_name(name, globals, level)
        _reject_blocked_import(absolute_name)
        for fullname in _fromlist_module_names(absolute_name, fromlist):
            _reject_blocked_import(fullname)
    return _original_import(name, globals, locals, fromlist, level)


def _guarded_import_module(name: str, package: str | None = None) -> ModuleType:
    """Reject a blocked ``importlib.import_module``, including a cache hit."""
    if _active_guard.get() is not None:
        _reject_blocked_import(_absolute_import_module_name(name, package))
    return _original_import_module(name, package)


def _fromlist_module_names(
    absolute_name: str | None,
    fromlist: Sequence[str] | None,
) -> list[str]:
    """Return module names a ``from`` import can bind without importing them.

    A plain ``import`` passes no ``fromlist``. The import machinery uses
    ``None`` for that, not an empty tuple.
    """
    if absolute_name is None or not fromlist:
        return []
    names: list[str] = []
    include_star = False
    for item in fromlist:
        if not isinstance(item, str):
            continue
        if item == "*":
            include_star = True
            continue
        names.append(f"{absolute_name}.{item}")
    if include_star:
        names.extend(
            f"{absolute_name}.{item}" for item in _star_import_names(absolute_name)
        )
    return names


def _star_import_names(absolute_name: str) -> list[str]:
    """Return names ``from module import *`` binds when that module is cached.

    A module that is not loaded yet imports each missing name through
    ``__import__``. Names already bound on a cached module are not imported
    again.
    """
    module = sys.modules.get(absolute_name)
    if module is None:
        return []
    exported = getattr(module, "__all__", None)
    if isinstance(exported, list | tuple):
        return [item for item in exported if isinstance(item, str) and item != "*"]
    return [
        item
        for item in vars(module)
        if isinstance(item, str) and not item.startswith("_")
    ]


def _reject_blocked_import(fullname: str | None) -> None:
    """Raise when the active guard forbids *fullname*."""
    if fullname is None:
        return
    state = _active_guard.get()
    if state is None:
        return
    blocked = _blocked_import_error(
        fullname,
        skills_root=state.skills_root,
        project_tools_dir=state.project_tools_dir,
        owner_skill_id=state.owner_skill_id,
    )
    if blocked is not None:
        raise blocked


def _absolute_import_name(
    name: str,
    globals_: Mapping[str, object] | None,
    level: int,
) -> str | None:
    """Return the absolute name an ``__import__`` call will load."""
    if level == 0:
        return name
    if globals_ is None:
        return None
    package = _package_name(globals_)
    if not package:
        return None
    return _resolve_relative_name(name, package, level)


def _absolute_import_module_name(name: str, package: str | None) -> str | None:
    """Return the absolute name ``importlib.import_module`` will load."""
    if not name.startswith("."):
        return name
    if not package:
        return None
    level = 0
    for character in name:
        if character != ".":
            break
        level += 1
    return _resolve_relative_name(name[level:], package, level)


def _package_name(globals_: Mapping[str, object]) -> str | None:
    """Return the package a relative import is resolved against."""
    package = globals_.get("__package__")
    if isinstance(package, str):
        return package or None
    spec = globals_.get("__spec__")
    parent = getattr(spec, "parent", None)
    if isinstance(parent, str):
        return parent or None
    module_name = globals_.get("__name__")
    if not isinstance(module_name, str) or not module_name:
        return None
    if "__path__" in globals_:
        return module_name
    parent_name, separator, _ = module_name.rpartition(".")
    if not separator:
        return None
    return parent_name


def _resolve_relative_name(name: str, package: str, level: int) -> str | None:
    """Resolve a relative module name, or return ``None`` when it is invalid."""
    bits = package.rsplit(".", level - 1)
    if len(bits) < level:
        return None
    base = bits[0]
    return f"{base}.{name}" if name else base


def _blocked_import_error(
    fullname: str,
    *,
    skills_root: Path,
    project_tools_dir: Path,
    owner_skill_id: str | None,
) -> ImportError | None:
    """Return the error for a blocked tool import, or ``None`` when it is allowed."""
    parts = fullname.split(".")
    if _imports_project_tools(parts, project_tools_dir, owner_skill_id):
        return ProjectToolsImportError(
            _project_tools_import_error_message(
                fullname=fullname,
                owner_skill_id=owner_skill_id,
            )
        )
    if len(parts) < 2 or parts[0] != MANTLE_SKILLS_DIR:
        return None
    target_skill_id = parts[1]
    if owner_skill_id is not None and target_skill_id == owner_skill_id:
        return None
    if not (skills_root / target_skill_id).is_dir():
        return None
    return CrossSkillToolImportError(
        _cross_skill_import_error_message(
            fullname=fullname,
            target_skill_id=target_skill_id,
            owner_skill_id=owner_skill_id,
        )
    )


def _imports_project_tools(
    parts: list[str],
    project_tools_dir: Path,
    owner_skill_id: str | None,
) -> bool:
    """Return whether a skill tool module is importing project ``tools``."""
    return (
        owner_skill_id is not None
        and parts[0] == _TOOLS_DIR_NAME
        and project_tools_dir.is_dir()
    )


@contextmanager
def guard_cross_skill_imports(
    snapshot_root: Path,
    *,
    owner_skill_id: str | None,
) -> Iterator[None]:
    """Block cross-skill imports, and a skill's import of project ``tools``.

    Shared ``tools/*.py`` modules may still import the project ``tools`` package.
    Skill tool modules may not: a shared tool is attached with ``import_tools``.
    An import of a module already in ``sys.modules`` is rejected too. Import
    does not call the finder for a cache hit, so ``__import__`` and
    ``importlib.import_module`` are checked first. The guard follows the task
    that is importing, including while another call is suspended.
    ``asyncio.to_thread`` copies that context, so an import there is still
    checked. This is not a sandbox: a direct ``sys.modules`` read, ``exec``,
    a file-path load, and a raw ``threading.Thread`` are not checked.

    Args:
        snapshot_root: Project or extracted snapshot root directory.
        owner_skill_id: The skill ID currently being loaded, or ``None`` when
            loading shared agent-root ``tools/*.py`` modules.
    """
    _install_import_guard()
    state = _ImportGuard(
        skills_root=(snapshot_root / MANTLE_SKILLS_DIR).resolve(),
        project_tools_dir=(snapshot_root / _TOOLS_DIR_NAME).resolve(),
        owner_skill_id=owner_skill_id,
    )
    token = _active_guard.set(state)
    try:
        yield
    finally:
        _active_guard.reset(token)


def is_allowed_tool_definition_file(source_file: Path, snapshot_root: Path) -> bool:
    """Return whether *source_file* is a skill or project-level tool module.

    Allowed files are ``skills/<id>/tools.py``, ``skills/<id>/tools/*.py``
    (not ``__init__.py``), and ``tools/*.py`` at *snapshot_root*.
    """
    resolved = source_file.resolve()
    root = snapshot_root.resolve()
    if _is_direct_tool_module(resolved, root / _TOOLS_DIR_NAME):
        return True
    skills_root = root / MANTLE_SKILLS_DIR
    if not resolved.is_relative_to(skills_root):
        return False
    relative = resolved.relative_to(skills_root)
    if len(relative.parts) == 2 and relative.name == _TOOLS_FILE_NAME:
        return True
    return (
        len(relative.parts) == 3
        and relative.parts[1] == _TOOLS_DIR_NAME
        and _is_direct_tool_module(
            resolved, skills_root / relative.parts[0] / _TOOLS_DIR_NAME
        )
    )


def validate_tool_origins(
    tools: Mapping[str, Callable],
    snapshot_root: Path,
    *,
    owner_skill_id: str | None,
    skills_root: Path | None = None,
) -> None:
    """Reject a discovered ``@tool`` defined in another skill or outside a tool module.

    A tool defined in the project-level ``tools/`` directory is accepted. A plain
    helper imported from ``lib/`` or from the owning skill is left alone, because
    this check only sees callables marked with ``@tool``.

    Args:
        tools: Mapping of ``{tool_name: callable}`` discovered in a tool module.
        snapshot_root: Project or extracted snapshot root directory.
        owner_skill_id: The skill ID currently being loaded, or ``None`` when
            loading shared agent-root ``tools/*.py`` modules.
        skills_root: Directory whose children are skill folders. Defaults to
            ``<snapshot_root>/skills``. Bundled skills pass their own root,
            which is not named ``skills``.

    Raises:
        CrossSkillToolImportError: When a discovered ``@tool`` is defined under
            another skill's directory.
        ToolDefinitionLocationError: When a discovered ``@tool`` is defined in
            ``lib/`` or any other module that is not a tool file.
    """
    resolved_skills_root = (
        skills_root if skills_root is not None else snapshot_root / MANTLE_SKILLS_DIR
    ).resolve()
    for tool_name, func in tools.items():
        source = _defining_source(func)
        if source is None:
            continue
        defining_skill_id = _skill_id_for_source(source, resolved_skills_root)
        if defining_skill_id is not None and defining_skill_id != owner_skill_id:
            raise CrossSkillToolImportError(
                _cross_skill_origin_error_message(
                    tool_name=tool_name,
                    target_skill_id=defining_skill_id,
                    owner_skill_id=owner_skill_id,
                )
            )
        if is_allowed_tool_definition_file(source, snapshot_root):
            continue
        if owner_skill_id is not None and _is_owner_skill_tool_module(
            source, resolved_skills_root, owner_skill_id
        ):
            continue
        raise ToolDefinitionLocationError(
            _tool_definition_location_message(
                tool_name=tool_name,
                source=source,
                snapshot_root=snapshot_root,
            )
        )


def _is_owner_skill_tool_module(
    source: Path, skills_root: Path, owner_skill_id: str
) -> bool:
    """Return whether *source* is a tool module of *owner_skill_id*."""
    skill_dir = skills_root / owner_skill_id
    if source == (skill_dir / _TOOLS_FILE_NAME).resolve():
        return True
    return _is_direct_tool_module(source, skill_dir / _TOOLS_DIR_NAME)


def _is_direct_tool_module(source: Path, tools_dir: Path) -> bool:
    """Return whether *source* is a ``*.py`` file directly inside *tools_dir*."""
    return (
        source.parent == tools_dir.resolve()
        and source.suffix == ".py"
        and source.name != "__init__.py"
    )


def _defining_source(func: Callable) -> Path | None:
    """Return the resolved file that defines *func*, or ``None`` when unknown."""
    try:
        source_file = inspect.getsourcefile(inspect.unwrap(func))
    except (TypeError, ValueError):
        return None
    if not source_file:
        return None
    return Path(source_file).resolve()


def _skill_id_for_source(source: Path, skills_root: Path) -> str | None:
    """Return the skill ID whose directory contains *source*, or ``None``."""
    if not source.is_relative_to(skills_root):
        return None
    relative = source.relative_to(skills_root)
    return relative.parts[0] if relative.parts else None


def _tool_definition_location_message(
    *,
    tool_name: str,
    source: Path,
    snapshot_root: Path,
) -> str:
    """Return an actionable error for a ``@tool`` defined outside a tool module."""
    try:
        shown = source.relative_to(snapshot_root.resolve()).as_posix()
    except ValueError:
        shown = source.name
    return (
        f"Tool {tool_name!r} is defined in {shown}. Tools can only be defined "
        "in a skill's tools.py or tools/*.py, or in the project-level tools/ "
        "directory."
    )


def _project_tools_import_error_message(
    *,
    fullname: str,
    owner_skill_id: str | None,
) -> str:
    """Return an actionable error for a skill importing project ``tools``."""
    source = f"Skill {owner_skill_id!r}" if owner_skill_id is not None else "A skill"
    return (
        f"{source} cannot import {fullname!r} from the project-level tools/ "
        "directory. Declare shared tools via import_tools in skill.md. "
        "Move shared Python helpers to lib/."
    )


def _cross_skill_import_error_message(
    *,
    fullname: str,
    target_skill_id: str,
    owner_skill_id: str | None,
) -> str:
    """Return an actionable error message for a blocked cross-skill import."""
    if owner_skill_id is None:
        source = "Shared tools/ module"
    else:
        source = f"Skill {owner_skill_id!r}"
    return (
        f"{source} cannot import {fullname!r} from skill {target_skill_id!r}. "
        "Move shared tools to the project-level tools/ directory and declare "
        "them via import_tools in skill.md, or move shared Python helpers to lib/."
    )


def _cross_skill_origin_error_message(
    *,
    tool_name: str,
    target_skill_id: str,
    owner_skill_id: str | None,
) -> str:
    """Return an actionable error message for a re-exported cross-skill tool."""
    if owner_skill_id is None:
        source = "Shared tools/ module"
    else:
        source = f"Skill {owner_skill_id!r}"
    return (
        f"{source} cannot expose tool {tool_name!r} defined in skill "
        f"{target_skill_id!r}. Move shared tools to the project-level tools/ "
        "directory and declare them via import_tools in skill.md."
    )
