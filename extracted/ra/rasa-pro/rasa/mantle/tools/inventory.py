"""Per-file inventory of an agent project's ``@tool`` functions.

:func:`inspect_project_tools` imports every tool module the runtime would
import — ``skills/<id>/tools.py``, ``skills/<id>/tools/*.py`` and the shared
agent-root ``tools/*.py`` — the same way :mod:`rasa.mantle.tools.loader` does,
and reports the tools each file defines plus the files that would fail a model
load. Unlike the loader it does not stop at the first broken file, so an
editor can show every problem at once.
"""

from __future__ import annotations

import inspect
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, List, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field

from rasa.mantle.llm.tool_names import RESERVED_LOCAL_TOOL_NAMES
from rasa.mantle.snapshot_lib import (
    evict_snapshot_lib_modules,
    isolated_project_imports,
)
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.tools.loader import (
    TOOLS_DIR_NAME,
    TOOLS_FILE_NAME,
    ToolLoadingError,
    _load_tool_module,
    scoped_tool_modules,
)
from rasa.shared.project_structure import MANTLE_SKILL_FILE, MANTLE_SKILLS_DIR

# ``load_shared_tools`` drops shared tools with this prefix (with a warning)
# because it is reserved for a skill's auto-generated collect setter.
SHARED_RESERVED_TOOL_PREFIX = "set_"


class ToolEntry(BaseModel):
    """A ``@tool`` function and the file that defines it.

    ``path`` is the tool file the runtime registers the tool from; it sets
    the tool's skill and name. ``defined_in`` is the project-relative file
    holding the function's code. Usually it equals ``path`` (an alias such as
    ``b = a`` counts). It differs when ``path`` imports the tool from another
    tool file: if ``tools/shared.py`` does ``from tools.common import
    lookup``, the ``lookup`` entry with ``path`` ``tools/shared.py`` has
    ``defined_in`` ``tools/common.py``. The loader only accepts a
    ``@tool`` defined in a tool file of the same skill, or in ``tools/`` for a
    shared tool, so ``defined_in`` is never a ``lib/`` module. It is ``None``
    when the code lives outside the project or cannot be located.

    ``source`` is the function's code, decorators included, or ``None`` when
    Python cannot locate it (e.g. a callable instance rather than a ``def``).
    ``editable`` is true when the tool has ``source`` and a ``defined_in``, so
    editing that file edits the tool. ``start_line`` and ``end_line`` are the
    1-based, inclusive lines of ``source`` in ``defined_in``, set only when
    ``editable``.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    path: str
    skill_id: Optional[str]
    source: Optional[str]
    editable: bool
    defined_in: Optional[str]
    start_line: Optional[int]
    end_line: Optional[int]


@dataclass(frozen=True)
class _ToolModule:
    """A tool file being inventoried."""

    path: Path
    relative_path: str
    skill_id: Optional[str]


@dataclass(frozen=True)
class _FunctionBlock:
    """A function's source, decorators included, and its 1-based line range."""

    source: str
    start_line: int
    end_line: int


class ToolFileError(BaseModel):
    """A tool file that would fail an agent load."""

    model_config = ConfigDict(frozen=True)

    path: str
    message: str


class ToolInventory(BaseModel):
    """The tools found in a project and the files that could not be loaded."""

    model_config = ConfigDict(frozen=True)

    tools: List[ToolEntry]
    errors: List[ToolFileError]
    files: List[str] = Field(
        default_factory=list,
        description=(
            "Every tool file the loader imports, relative to the project root, "
            "including files that register no tool or fail to load."
        ),
    )


def _tool_files(project_root: Path) -> Iterator[Tuple[Path, Optional[str]]]:
    """Yield ``(module_path, skill_id)`` for every tool module the loader imports.

    ``skill_id`` is ``None`` for shared agent-root tools.
    """
    skills_root = project_root / MANTLE_SKILLS_DIR
    if skills_root.is_dir():
        for skill_dir in sorted(p for p in skills_root.iterdir() if _is_skill(p)):
            single_file = skill_dir / TOOLS_FILE_NAME
            if single_file.is_file():
                yield single_file, skill_dir.name
            yield from (
                (path, skill_dir.name)
                for path in _dir_modules(skill_dir / TOOLS_DIR_NAME)
            )
    yield from ((path, None) for path in _dir_modules(project_root / TOOLS_DIR_NAME))


def _is_skill(skill_dir: Path) -> bool:
    """Return whether the skill catalog loads *skill_dir* as a skill.

    ``_``-prefixed dirs are private/scratch and a dir without ``skill.md`` is
    not a skill, so the runtime never imports their tools.
    """
    return (
        skill_dir.is_dir()
        and not skill_dir.name.startswith("_")
        and (skill_dir / MANTLE_SKILL_FILE).is_file()
    )


def _dir_modules(tools_dir: Path) -> List[Path]:
    if not tools_dir.is_dir():
        return []
    return [p for p in sorted(tools_dir.glob("*.py")) if p.name != "__init__.py"]


def _import_error_message(exc: ToolLoadingError) -> str:
    # The ``ToolLoadingError`` text embeds the absolute module path; the
    # underlying exception is what the author needs to see.
    return str(exc.__cause__) if exc.__cause__ is not None else str(exc)


def inspect_project_tools(project_root: Path) -> ToolInventory:
    """Import every tool module in *project_root* and report tools and failures.

    Each file is imported on its own, with the project root on ``sys.path``
    exactly as at train time, so one broken file does not hide the others.
    A file that defines a reserved framework tool name is reported as an
    error, since it fails an agent load the same way an import error does.

    Imports run arbitrary project code and touch process-wide import state
    (``sys.path`` and the ``lib`` modules); callers that inspect projects
    concurrently must serialize calls.

    Args:
        project_root: The agent project directory (parent of ``skills/``).

    Returns:
        The tools sorted by name, one error per failing file, and every tool
        file imported.
    """
    project_root = Path(project_root)
    module_prefix = f"_mantle_tool_inventory_{uuid.uuid4().hex}"
    tools: List[ToolEntry] = []
    errors: List[ToolFileError] = []
    files: List[str] = []

    evict_snapshot_lib_modules()
    try:
        # Fresh project modules per run, e.g. a skill's tools.py another
        # tool file imports, so another checkout's code is never reused.
        with isolated_project_imports(project_root), scoped_tool_modules():
            for index, (module_path, skill_id) in enumerate(_tool_files(project_root)):
                relative_path = module_path.relative_to(project_root).as_posix()
                files.append(relative_path)
                try:
                    funcs = _load_tool_module(
                        module_path,
                        f"{module_prefix}_{index}",
                        project_root,
                        owner_skill_id=skill_id,
                    )
                except ToolLoadingError as exc:
                    errors.append(
                        ToolFileError(
                            path=relative_path, message=_import_error_message(exc)
                        )
                    )
                    continue
                except SystemExit as exc:
                    errors.append(
                        ToolFileError(
                            path=relative_path,
                            message=f"Module called sys.exit({exc.code!r}) on import.",
                        )
                    )
                    continue

                reserved = sorted(
                    name for name in funcs if name in RESERVED_LOCAL_TOOL_NAMES
                )
                if reserved:
                    errors.append(
                        ToolFileError(
                            path=relative_path,
                            message=(
                                f"Defines tool(s) {reserved} that reuse reserved "
                                "framework tool names. Rename them — reserved names "
                                f"are: {sorted(RESERVED_LOCAL_TOOL_NAMES)}."
                            ),
                        )
                    )
                execute_only = sorted(
                    name for name in funcs if name in EXECUTE_ONLY_TOOL_NAMES
                )
                if execute_only:
                    errors.append(
                        ToolFileError(
                            path=relative_path,
                            message=(
                                f"Defines tool(s) {execute_only} that reuse reserved "
                                "execute-only tool names. Rename them — reserved "
                                f"names are: {sorted(EXECUTE_ONLY_TOOL_NAMES)}."
                            ),
                        )
                    )
                tool_module = _ToolModule(
                    path=module_path.resolve(),
                    relative_path=relative_path,
                    skill_id=skill_id,
                )
                tools.extend(
                    _entry(name, func, tool_module, project_root)
                    for name, func in funcs.items()
                    if name not in RESERVED_LOCAL_TOOL_NAMES
                    and name not in EXECUTE_ONLY_TOOL_NAMES
                    and not (
                        skill_id is None
                        and name.startswith(SHARED_RESERVED_TOOL_PREFIX)
                    )
                )
    finally:
        # Do not leave this project's ``lib`` modules behind for the next load.
        evict_snapshot_lib_modules()

    tools.sort(key=lambda entry: (entry.name, entry.path))
    return ToolInventory(tools=tools, errors=errors, files=files)


def _entry(
    name: str, func: Callable, tool_module: _ToolModule, project_root: Path
) -> ToolEntry:
    block = _function_block(func)
    defined_in = _project_relative(_defining_file(func), project_root)
    editable = block is not None and defined_in is not None
    return ToolEntry(
        name=name,
        description=str(getattr(func, "_tool_description")),
        path=tool_module.relative_path,
        skill_id=tool_module.skill_id,
        source=block.source if block else None,
        editable=editable,
        defined_in=defined_in,
        start_line=block.start_line if block and editable else None,
        end_line=block.end_line if block and editable else None,
    )


def _function_block(func: Callable) -> Optional[_FunctionBlock]:
    """Return *func*'s source and line range, or ``None`` if unavailable."""
    try:
        lines, start_line = inspect.getsourcelines(func)
    except (OSError, TypeError, ValueError):
        return None
    return _FunctionBlock(
        source="".join(lines),
        start_line=start_line,
        end_line=start_line + len(lines) - 1,
    )


def _defining_file(func: Callable) -> Optional[Path]:
    """Return the resolved file holding *func*'s code, or ``None`` if unknown."""
    try:
        source_file = inspect.getsourcefile(inspect.unwrap(func))
    except (TypeError, ValueError):
        return None
    return Path(source_file).resolve() if source_file else None


def _project_relative(file: Optional[Path], project_root: Path) -> Optional[str]:
    """Return *file* relative to *project_root*, or ``None`` if outside it."""
    if file is None:
        return None
    root = project_root.resolve()
    if not file.is_relative_to(root):
        return None
    return file.relative_to(root).as_posix()
