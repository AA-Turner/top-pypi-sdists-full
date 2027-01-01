"""Static AST validation for tool code bypassing scoped memory access."""

from __future__ import annotations

import ast
from pathlib import Path

from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.tools.validation.files import shared_tool_files, skill_tool_files
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

_MEMORY_BYPASS_CODE = "mantle.validation.tools.memory_manager_bypass"


def validate_tool_memory_bypass(
    project_catalog: SkillCatalog,
    project_root: Path,
) -> list[ValidationFinding]:
    """Flag tool code that reaches the conversation-wide memory manager.

    Matches ``<name>.memory._memory``, ``getattr(..., "_memory")``,
    ``attrgetter("_memory")``, and ``<name>.clear_entries(...)`` in skill-local
    and shared tool modules. Those are the copied bypass around scoped
    ``context.memory.set``. Imported helpers in non-tool modules are not
    scanned. This is authoring lint, not a runtime sandbox.

    Args:
        project_catalog: Catalog of the project's own skills (defaults excluded).
        project_root: Directory containing the project's ``skills/`` tree and
            the shared ``tools/`` folder.

    Returns:
        One finding per matching access. Empty when no tool module uses the
        bypass. A file that fails to parse yields no results; its import error
        is surfaced separately by :func:`validate_tool_references`.
    """
    project_root = Path(project_root)
    skills_root = project_root / MANTLE_SKILLS_DIR
    findings: list[ValidationFinding] = []
    for skill in project_catalog.skills.values():
        for tools_path in skill_tool_files(skills_root / skill.id):
            findings.extend(_memory_bypass_findings(tools_path, project_root))
    for tools_path in shared_tool_files(project_root):
        findings.extend(_memory_bypass_findings(tools_path, project_root))
    return findings


def _memory_bypass_findings(
    tools_path: Path, project_root: Path
) -> list[ValidationFinding]:
    """Return a finding per internal-manager access in *tools_path*."""
    relative_path = tools_path.relative_to(project_root)
    return [
        ValidationFinding(
            code=_MEMORY_BYPASS_CODE,
            message=_memory_bypass_message(relative_path, kind, line_number),
        )
        for kind, line_number in _memory_bypass_accesses(tools_path)
    ]


def _memory_bypass_message(relative_path: Path, kind: str, line_number: int) -> str:
    """Return the authoring message for one bypass finding."""
    if kind == "_memory":
        return (
            f"A tool in {relative_path} reaches the internal memory manager "
            f"via memory._memory at line {line_number}. Write only this "
            "skill's or project fields with context.memory.set. To clear "
            "fields that belong to another skill, do that from the skill "
            "that owns them."
        )
    if kind == "getattr_memory":
        return (
            f"A tool in {relative_path} reaches the internal memory manager "
            f'via getattr(..., "_memory") at line {line_number}. Write only '
            "this skill's or project fields with context.memory.set. To "
            "clear fields that belong to another skill, do that from the "
            "skill that owns them."
        )
    if kind == "attrgetter_memory":
        return (
            f"A tool in {relative_path} reaches the internal memory manager "
            f'via attrgetter("_memory") at line {line_number}. Write only '
            "this skill's or project fields with context.memory.set. To "
            "clear fields that belong to another skill, do that from the "
            "skill that owns them."
        )
    return (
        f"A tool in {relative_path} calls clear_entries(...) at line "
        f"{line_number}. That is the internal memory manager, not the tool "
        "memory interface. Use context.memory.set(field, None) on this "
        "skill's fields instead."
    )


def _constant_str(node: ast.AST | None) -> str | None:
    """Return the string value of a Constant node, else ``None``."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _is_attrgetter_call(func: ast.AST) -> bool:
    """Return whether *func* is ``attrgetter`` or ``operator.attrgetter``."""
    if isinstance(func, ast.Name) and func.id == "attrgetter":
        return True
    return isinstance(func, ast.Attribute) and func.attr == "attrgetter"


def _memory_bypass_accesses(tools_path: Path) -> list[tuple[str, int]]:
    """Return ``(kind, line_number)`` for manager bypasses in *tools_path*.

    *kind* is ``"_memory"`` for ``<name>.memory._memory``,
    ``"getattr_memory"`` for ``getattr(..., "_memory")``,
    ``"attrgetter_memory"`` for ``attrgetter("_memory")``, and
    ``"clear_entries"`` for ``<name>.clear_entries(...)``. A bare
    ``clear_entries(...)`` function call is not a match. A file that fails to
    parse yields no results.
    """
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []

    accesses: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "_memory":
            owner = node.value
            if isinstance(owner, ast.Attribute) and owner.attr == "memory":
                accesses.append(("_memory", node.lineno))
            continue
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "clear_entries":
            accesses.append(("clear_entries", func.lineno))
            continue
        if (
            isinstance(func, ast.Name)
            and func.id == "getattr"
            and len(node.args) >= 2
            and _constant_str(node.args[1]) == "_memory"
        ):
            accesses.append(("getattr_memory", node.lineno))
            continue
        if (
            _is_attrgetter_call(func)
            and node.args
            and _constant_str(node.args[0]) == "_memory"
        ):
            accesses.append(("attrgetter_memory", node.lineno))
    accesses.sort(key=lambda item: (item[1], item[0]))
    return accesses
