"""Load builder-defined LLM tools for skills.

:func:`load_tools_for_skill_catalog`
    Loads tools for every skill in a :class:`~rasa.mantle.skills.catalog.SkillCatalog`
    from a directory on disk. Tools are discovered from, in resolution order:

    1. **Skill-local** — ``skills/<skill_id>/tools.py`` and every
       ``skills/<skill_id>/tools/*.py`` (auto-discovered, no declaration).
    2. **Shared** — ``@tool`` funcs from ``tools/*.py`` at the agent (snapshot)
       root, but **only those the skill declares** (its ``logic.tools`` / target
       tools — the current stand-in for ``import_tools``). A shared tool is
       never added to a skill that does not reference it, so it cannot be
       dispatched from an unrelated skill. Within a skill, a ``tools/*.py``
       definition shadows a same-named ``tools.py`` one (logged).

    Skill-local tools take precedence over declared shared tools on a name
    collision. The MCP tier (external servers) is handled separately.

    While a tool module is imported the snapshot root is on ``sys.path``, so
    shared project code is importable depth-independently from any tool
    location: ``from lib.helpers import x`` works the same in
    ``skills/<id>/tools.py``, ``skills/<id>/tools/*.py``, and a shared
    ``tools/*.py``. Do such imports at module top level — the snapshot root is
    only importable during tool loading, not later at dispatch time. ``lib``
    modules imported this way are re-imported on the next load, so a
    hot-swapped model picks up changed ``lib/`` code.

    A tool module that fails to import raises :class:`ToolLoadingError` — a
    broken file must fail the agent load loudly instead of silently dropping
    every tool it defines.

The returned dict is keyed by **skill ID**, with each value being a nested
dict of ``{tool_name: func}``. This scoped structure avoids name collisions
when two skills happen to define tools with the same function name.
"""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Dict, Set

import structlog

from rasa.mantle.llm.custom_tool_schemas import agent_tool_schema_from_custom_tool
from rasa.mantle.llm.tool_names import RESERVED_LOCAL_TOOL_NAMES
from rasa.mantle.memory.validation_tools import is_memory_validation_tool
from rasa.mantle.skills.catalog import (
    load_builtin_skill_catalog,
    project_supplies_builtin_skills,
)
from rasa.mantle.snapshot_lib import (
    evict_snapshot_lib_modules,
    evict_snapshot_skill_modules,
    evict_snapshot_tool_modules,
    importable_snapshot_root,
    record_snapshot_skill_modules,
    record_snapshot_tool_modules,
)
from rasa.mantle.tools.argument_conversion import prepare_argument_conversion
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.tools.import_tool_guard import (
    CrossSkillToolImportError,
    ProjectToolsImportError,
    ToolDefinitionLocationError,
    guard_cross_skill_imports,
    validate_tool_origins,
)
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger(__name__)

TOOLS_FILE_NAME = "tools.py"
TOOLS_DIR_NAME = "tools"
_SKILLS_SNAPSHOT_PATH = "mantle_snapshot/skills"


class ToolLoadingError(RasaException):
    """A tool module in the agent build could not be imported."""


_registered_tool_module_names: Set[str] = set()
_previous_load_tool_module_names: Set[str] = set()


def evict_registered_tool_modules() -> None:
    """Drop the tool modules registered two loads ago, and keep the last load's.

    Every agent load extracts to a new directory, so the registered names never
    repeat and would pile up in a process that reloads models. During a hot swap
    the previous model still serves conversations, and a tool of it that nothing
    has called yet resolves its string annotations on first use, which needs its
    module. So the previous model's modules stay until the load after the next.
    """
    stale_names = _previous_load_tool_module_names - _registered_tool_module_names
    for stale_name in stale_names:
        sys.modules.pop(stale_name, None)
    _previous_load_tool_module_names.clear()
    _previous_load_tool_module_names.update(_registered_tool_module_names)
    _registered_tool_module_names.clear()


@contextmanager
def scoped_tool_modules() -> Iterator[None]:
    """Load tools inside the block without affecting the loaded agent's modules.

    Eviction counts loads, so a validation that loads tools several times would
    evict the model that is serving. Inside the block the bookkeeping starts
    empty, the modules loaded there are removed on exit, and the model's
    bookkeeping is put back as it was. Like the rest of the loader, it assumes
    one load at a time.
    """
    kept_registered = set(_registered_tool_module_names)
    kept_previous = set(_previous_load_tool_module_names)
    _registered_tool_module_names.clear()
    _previous_load_tool_module_names.clear()
    try:
        yield
    finally:
        scoped_names = _registered_tool_module_names | _previous_load_tool_module_names
        for name in scoped_names - kept_registered - kept_previous:
            sys.modules.pop(name, None)
        _registered_tool_module_names.clear()
        _registered_tool_module_names.update(kept_registered)
        _previous_load_tool_module_names.clear()
        _previous_load_tool_module_names.update(kept_previous)


def _registered_module_name(module_name: str, module_path: Path) -> str:
    """Return a ``sys.modules`` name for the file that no other project reuses.

    The prefixed names repeat across projects loaded in one process. Registering
    them as they are would make one project resolve its deferred annotations in
    another project's module.
    """
    digest = hashlib.sha256(str(module_path.resolve()).encode()).hexdigest()
    return f"{module_name}_{digest[:8]}"


def _load_tool_module(
    module_path: Path,
    module_name: str,
    snapshot_root: Path,
    *,
    owner_skill_id: str | None = None,
    skills_root: Path | None = None,
) -> Dict[str, Callable]:
    """Import a single ``.py`` file and return its ``@tool``-decorated callables.

    Raises:
        ToolLoadingError: When the module cannot be imported. A broken tool
            file fails the load loudly — silently dropping its tools would
            surface much later as confusing "Unknown tool" dispatch errors.
    """
    # A helper imported for the previous file stays in ``sys.modules``. The
    # next file's allowed import of that name would bind the cached module
    # instead of this snapshot's file. Drop the cache first.
    evict_snapshot_lib_modules()
    evict_snapshot_skill_modules()
    evict_snapshot_tool_modules()
    registered_name = _registered_module_name(module_name, module_path)
    spec = importlib.util.spec_from_file_location(registered_name, module_path)
    if spec is None or spec.loader is None:
        raise ToolLoadingError(f"Unable to create an import spec for {module_path}.")

    module = importlib.util.module_from_spec(spec)
    # ``dataclasses`` and Pydantic resolve string annotations through
    # ``sys.modules[cls.__module__]``, so a module that defines a dataclass under
    # ``from __future__ import annotations`` must stay registered after import.
    sys.modules[registered_name] = module
    _registered_tool_module_names.add(registered_name)
    try:
        # TODO(security): exec_module runs arbitrary Python from the agent build
        # without sandboxing.  This is safe when archives are produced by trusted
        # CI pipelines, but provides no protection against tampered archives.
        # Tracked in ENG-2931: subprocess isolation or archive signing.
        with (
            importable_snapshot_root(snapshot_root),
            guard_cross_skill_imports(snapshot_root, owner_skill_id=owner_skill_id),
        ):
            spec.loader.exec_module(module)
    except CrossSkillToolImportError as exc:
        sys.modules.pop(registered_name, None)
        _registered_tool_module_names.discard(registered_name)
        raise ToolLoadingError(
            f"Cross-skill tool import not allowed in {module_path}: {exc}"
        ) from exc
    except ProjectToolsImportError as exc:
        sys.modules.pop(registered_name, None)
        _registered_tool_module_names.discard(registered_name)
        raise ToolLoadingError(str(exc)) from exc
    except Exception as exc:
        sys.modules.pop(registered_name, None)
        _registered_tool_module_names.discard(registered_name)
        raise ToolLoadingError(
            f"Failed to import tool module {module_path}: {exc}"
        ) from exc

    tools = {
        name: obj
        for name, obj in vars(module).items()
        if callable(obj) and hasattr(obj, "_tool_description")
    }
    try:
        validate_tool_origins(
            tools,
            snapshot_root,
            owner_skill_id=owner_skill_id,
            skills_root=skills_root,
        )
    except CrossSkillToolImportError as exc:
        sys.modules.pop(registered_name, None)
        _registered_tool_module_names.discard(registered_name)
        raise ToolLoadingError(
            f"Cross-skill tool import not allowed in {module_path}: {exc}"
        ) from exc
    except ToolDefinitionLocationError as exc:
        sys.modules.pop(registered_name, None)
        _registered_tool_module_names.discard(registered_name)
        raise ToolLoadingError(str(exc)) from exc
    guarded = {
        name: _call_under_import_guard(func, snapshot_root, owner_skill_id)
        for name, func in tools.items()
    }
    # Resolve each tool's types while the module is registered. Two later loads
    # drop it, and a conversation still on this model would otherwise resolve its
    # string annotations too late and hand the tool raw JSON.
    for name, func in guarded.items():
        agent_tool_schema_from_custom_tool(name, func)
        prepare_argument_conversion(func)
    return guarded


def _call_under_import_guard(
    func: Callable,
    snapshot_root: Path,
    owner_skill_id: str | None,
) -> Callable:
    """Return *func* wrapped so a deferred import hits the same guard.

    An ``import`` inside the tool body does not run during ``exec_module``, and
    the train-time check does not see ``importlib.import_module``. The guard
    has to be active again for the call. A module left in ``sys.modules`` by
    an earlier skill is still checked: a cache hit does not reach the finder.
    """

    @functools.wraps(func)
    async def guarded(*args: Any, **kwargs: Any) -> Any:
        try:
            with guard_cross_skill_imports(
                snapshot_root, owner_skill_id=owner_skill_id
            ):
                return await func(*args, **kwargs)
        finally:
            # The call is not inside importable_snapshot_root, so a deferred
            # import would otherwise stay cached for the next project load.
            record_snapshot_skill_modules(snapshot_root)
            record_snapshot_tool_modules(snapshot_root)

    return guarded


def _reject_execute_only_names(funcs: Dict[str, Callable], location: str) -> None:
    """Reject project tools that reuse a bundled execute-only name."""
    reserved = sorted(name for name in funcs if name in EXECUTE_ONLY_TOOL_NAMES)
    if not reserved:
        return
    raise ValueError(
        f"{location} {reserved} reuse reserved execute-only tool names. "
        f"Rename them — reserved names are: {sorted(EXECUTE_ONLY_TOOL_NAMES)}."
    )


def _merge_tools(
    into: Dict[str, Callable],
    new: Dict[str, Callable],
    source: str,
) -> None:
    """Merge *new* tool funcs into *into*, logging a warning on name collision.

    Later sources overwrite earlier ones; callers order calls so the intended
    precedence wins (e.g. skill-local merged after shared).
    """
    for name, func in new.items():
        if name in into:
            structlogger.warning(
                "mantle.tool_loader.duplicate_tool_name",
                tool_name=name,
                source=source,
            )
        into[name] = func


def _load_tools_from_dir(
    tools_dir: Path,
    module_prefix: str,
    snapshot_root: Path,
    *,
    owner_skill_id: str | None = None,
    skills_root: Path | None = None,
) -> Dict[str, Callable]:
    """Import every ``*.py`` under *tools_dir* and merge their ``@tool`` funcs.

    Files are imported in sorted order; ``__init__.py`` is skipped. A tool name
    defined in two files within the same directory is a name collision (logged).
    """
    funcs: Dict[str, Callable] = {}
    for module_path in sorted(tools_dir.glob("*.py")):
        if module_path.name == "__init__.py":
            continue
        module_name = f"{module_prefix}_{module_path.stem}"
        _merge_tools(
            funcs,
            _load_tool_module(
                module_path,
                module_name,
                snapshot_root,
                owner_skill_id=owner_skill_id,
                skills_root=skills_root,
            ),
            str(module_path),
        )
    return funcs


def _skill_directory(skills_root: Path, skill_id: str) -> Path:
    """Return the directory that holds *skill_id* under *skills_root*."""
    return skills_root / skill_id


def load_tools_for_target(
    target_id: str,
    snapshot_skills_root: Path,
) -> Dict[str, Callable]:
    """Return the skill-local ``@tool`` funcs for *target_id*.

    Discovers tools from both ``<root>/<target_id>/tools.py`` (single file) and
    ``<root>/<target_id>/tools/*.py`` (folder); the folder may split tools across
    files. Only functions decorated with
    :func:`~rasa.mantle.tools.decorator.tool` are included. Tools whose names
    collide with reserved local tool names (see
    :data:`~rasa.mantle.llm.tool_names.RESERVED_LOCAL_TOOL_NAMES`) raise
    :class:`ValueError` so they cannot shadow runtime dispatch or the legacy
    rename alias. Returns an empty dict when the skill declares no tools.

    Raises:
        ValueError: When a decorated tool reuses a reserved local tool name.

    Args:
        target_id: The skill's ID string, used as the subdirectory name under
            *snapshot_skills_root*.
        snapshot_skills_root: Path to the ``skills/`` directory extracted from
            the agent build.

    Returns:
        Mapping of ``{function_name: function}`` for all tool-decorated
        callables found for the skill, or ``{}`` when none exist.
    """
    # Guard against path traversal: IDs must not contain path separators.
    if ".." in target_id or "/" in target_id or "\\" in target_id:
        structlogger.warning(
            "mantle.tool_loader.load_tools_for_target.unsafe_target_id",
            target_id=target_id,
        )
        return {}

    snapshot_root = snapshot_skills_root.parent
    skill_dir = _skill_directory(snapshot_skills_root, target_id)
    funcs: Dict[str, Callable] = {}

    single_file = skill_dir / TOOLS_FILE_NAME
    if single_file.is_file():
        _merge_tools(
            funcs,
            _load_tool_module(
                single_file,
                f"_mantle_tools_{target_id}",
                snapshot_root,
                owner_skill_id=target_id,
                skills_root=snapshot_skills_root,
            ),
            str(single_file),
        )

    tools_dir = skill_dir / TOOLS_DIR_NAME
    if tools_dir.is_dir():
        _merge_tools(
            funcs,
            _load_tools_from_dir(
                tools_dir,
                f"_mantle_tools_{target_id}",
                snapshot_root,
                owner_skill_id=target_id,
                skills_root=snapshot_skills_root,
            ),
            str(tools_dir),
        )

    reserved = sorted(name for name in funcs if name in RESERVED_LOCAL_TOOL_NAMES)
    if reserved:
        raise ValueError(
            f"Skill {target_id!r} defines builder tool(s) {reserved} that reuse "
            "reserved framework tool names. Rename them — reserved names are: "
            f"{sorted(RESERVED_LOCAL_TOOL_NAMES)}."
        )
    _reject_execute_only_names(
        funcs,
        f"Skill {target_id!r} defines builder tool(s)",
    )

    structlogger.debug(
        "mantle.tool_loader.load_tools_for_target.loaded",
        target_id=target_id,
        tool_names=list(funcs.keys()),
    )
    return funcs


def load_shared_tools(snapshot_root: Path) -> Dict[str, Callable]:
    """Return the shared ``@tool`` funcs from the agent-root ``tools/`` folder.

    Args:
        snapshot_root: The snapshot root (``mantle_snapshot/``), i.e. the
            parent of the ``skills/`` directory. Shared tools live under
            ``<snapshot_root>/tools/*.py``.

    Returns:
        Mapping of ``{function_name: function}`` for all shared tool-decorated
        callables, or ``{}`` when there is no shared ``tools/`` folder.

    Raises:
        ValueError: When a shared tool reuses a reserved local or
            execute-only tool name.
    """
    tools_dir = snapshot_root / TOOLS_DIR_NAME
    if not tools_dir.is_dir():
        return {}
    funcs = _load_tools_from_dir(tools_dir, "_mantle_shared_tools", snapshot_root)
    reserved = sorted(name for name in funcs if name in RESERVED_LOCAL_TOOL_NAMES)
    if reserved:
        raise ValueError(
            f"The shared tools/ folder defines builder tool(s) {reserved} that "
            "reuse reserved framework tool names. Rename them — reserved names "
            f"are: {sorted(RESERVED_LOCAL_TOOL_NAMES)}."
        )
    _reject_execute_only_names(
        funcs,
        "The shared tools/ folder defines builder tool(s)",
    )
    # ``set_<field>`` is reserved for a skill's auto-generated collect setter,
    # which dispatch routes *before* a registered tool of the same name. A
    # cross-skill shared tool must not claim that prefix and shadow collection
    # in every skill that declares it — drop it at load with a warning.
    for name in [name for name in funcs if name.startswith("set_")]:
        structlogger.warning(
            "mantle.tool_loader.shared_tool.reserved_prefix",
            tool_name=name,
        )
        del funcs[name]
    structlogger.debug(
        "mantle.tool_loader.load_shared_tools.loaded",
        tool_names=list(funcs.keys()),
    )
    return funcs


def load_tools_for_skill_catalog(
    skill_catalog: Any,
    snapshot_skills_root: Path,
    *,
    defaults_skills_root: Path | None = None,
) -> Dict[str, Dict[str, Callable]]:
    """Load tool functions for all skills in a :class:`SkillCatalog`.

    Each skill's registry is the subset of shared agent-root tools it
    **declares** (``logic.tools`` / target tools), overlaid with bundled default
    tools (when ``skill.is_default`` is true or the skill ID is a known bundled
    default) and skill-local snapshot tools.  Later sources shadow earlier ones
    on a name collision (logged).  Bundled default tools load from
    *defaults_skills_root* when a project skill reuses a bundled default skill
    ID without shipping ``tools.py`` — snapshot tools are merged on top and
    override bundled tools with the same name.

    Args:
        skill_catalog: A :class:`~rasa.mantle.skills.catalog.SkillCatalog`
            instance.  Typed as ``Any`` to avoid a hard circular import at the
            module level; callers always pass a ``SkillCatalog``.
        snapshot_skills_root: Path to the extracted ``skills/`` directory.
        defaults_skills_root: Optional path to bundled default skills (e.g.
            ``rasa/mantle/builtin_skills``).  Omitted when no defaults apply.

    Returns:
        Mapping ``{skill_id: {tool_name: func}}``.  Skills with no tools map to
        an empty inner dict.
    """
    # A fresh load must not reuse ``lib`` modules cached from a previously
    # loaded agent (hot swap) — evict them so tool imports re-read this
    # snapshot's ``lib/``.
    evict_snapshot_lib_modules()
    evict_registered_tool_modules()

    shared_tools = load_shared_tools(snapshot_skills_root.parent)

    # Shared memory validation tools from the agent root are merged onto every
    # skill, not only skills that declare them. They are engine-invoked and never
    # exposed to the LLM (see ``visible_custom_tool_names``), so making them
    # ubiquitous is safe.
    shared_memory_validation_tools = {
        name: func
        for name, func in shared_tools.items()
        if is_memory_validation_tool(name)
    }

    result: Dict[str, Dict[str, Callable]] = {}
    # A project that has every built-in loads tools from skills/<id>/.
    # Packaged tools would put back files the project does not have.
    packaged_tools_root = (
        None
        if project_supplies_builtin_skills(snapshot_skills_root.parent)
        else defaults_skills_root
    )
    bundled_default_skill_ids: frozenset[str] = frozenset()
    if packaged_tools_root is not None:
        bundled_default_skill_ids = frozenset(load_builtin_skill_catalog().skills)

    for skill_id, skill in skill_catalog.skills.items():
        # TODO: Validate ``routing.is_default`` at train/validate time — only
        # bundled default skills may set it; project skills cannot set
        # ``is_default`` to true.
        declared = skill_catalog.declared_tool_names(skill_id)
        funcs: Dict[str, Callable] = {
            name: func for name, func in shared_tools.items() if name in declared
        }
        # A skill-local tool of the same name (merged below) still wins.
        _merge_tools(
            funcs, shared_memory_validation_tools, "shared:memory_validation_tools"
        )
        if packaged_tools_root is not None and (
            skill.is_default or skill_id in bundled_default_skill_ids
        ):
            _merge_tools(
                funcs,
                load_tools_for_target(skill_id, packaged_tools_root),
                f"bundled:{skill_id}",
            )
        _merge_tools(
            funcs,
            load_tools_for_target(skill_id, snapshot_skills_root),
            f"skill:{skill_id}",
        )
        result[skill_id] = funcs

    structlogger.info(
        "mantle.tool_loader.load_tools_for_skill_catalog.finished",
        skill_count=len(result),
        shared_tool_count=len(shared_tools),
        skills_with_tools=[sid for sid, funcs in result.items() if funcs],
    )
    return result
