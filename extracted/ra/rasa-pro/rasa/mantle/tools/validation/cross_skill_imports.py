"""Static check for undeclared cross-skill Python tool imports.

:func:`validate_cross_skill_imports` is the train-time counterpart of the load-time
guard in :mod:`rasa.mantle.tools.import_tool_guard`. It parses every skill-local
and shared tool module and reports each ``import`` or ``from ... import`` that
reaches another skill's ``skills/<id>/`` directory. The load-time guard stops
the import at runtime; this check reports every such line at once, with its
file and line number, before the project is packaged.
"""

from __future__ import annotations

import ast
from pathlib import Path

from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.tools.validation.files import shared_tool_files, skill_tool_files
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

_CROSS_SKILL_IMPORT_CODE = "mantle.validation.tools.cross_skill_import"
_PROJECT_TOOLS_IMPORT_CODE = "mantle.validation.tools.project_tools_import"
_SKILLS_PACKAGE = MANTLE_SKILLS_DIR
_TOOLS_PACKAGE = "tools"


def validate_cross_skill_imports(
    project_catalog: SkillCatalog,
    project_root: Path,
) -> list[ValidationFinding]:
    """Report every tool module import that reaches another skill's code.

    Args:
        project_catalog: Catalog of the project's own skills (defaults excluded).
        project_root: Directory containing the project's ``skills/`` tree and
            the shared ``tools/`` folder.

    Returns:
        One finding per import line in a skill-local tool module that names a
        different skill's ``skills.<id>`` package, and per import line in a
        shared ``tools/*.py`` module that names any skill package. A skill tool
        module that imports the project ``tools`` package adds one finding per
        such line (``mantle.validation.tools.project_tools_import``). Empty when
        no tool module crosses a skill boundary or imports project ``tools``.
        A file that fails to parse yields no results; its import error is
        reported by the tool loader.
    """
    project_root = Path(project_root)
    skills_root = project_root / MANTLE_SKILLS_DIR
    findings: list[ValidationFinding] = []
    for skill in project_catalog.skills.values():
        for tools_path in skill_tool_files(skills_root / skill.id):
            findings.extend(
                _tool_file_findings(
                    tools_path,
                    project_root,
                    skills_root,
                    owner_skill_id=skill.id,
                )
            )
    for tools_path in shared_tool_files(project_root):
        findings.extend(
            _tool_file_findings(
                tools_path,
                project_root,
                skills_root,
                owner_skill_id=None,
            )
        )
    return findings


def _tool_file_findings(
    tools_path: Path,
    project_root: Path,
    skills_root: Path,
    *,
    owner_skill_id: str | None,
) -> list[ValidationFinding]:
    """Return a finding per import in *tools_path* that crosses a skill boundary."""
    relative_path = tools_path.relative_to(project_root)
    findings: list[ValidationFinding] = []
    for target_skill_id, line_number in _imported_skill_ids(tools_path):
        if target_skill_id == owner_skill_id:
            continue
        if not (skills_root / target_skill_id).is_dir():
            continue
        findings.append(
            ValidationFinding(
                code=_CROSS_SKILL_IMPORT_CODE,
                message=_cross_skill_import_message(
                    relative_path,
                    line_number,
                    target_skill_id,
                    owner_skill_id,
                ),
            )
        )
    if owner_skill_id is not None and (project_root / _TOOLS_PACKAGE).is_dir():
        for line_number in _project_tools_import_lines(tools_path):
            findings.append(
                ValidationFinding(
                    code=_PROJECT_TOOLS_IMPORT_CODE,
                    message=_project_tools_import_message(
                        relative_path,
                        line_number,
                        owner_skill_id,
                    ),
                )
            )
    return findings


def _cross_skill_import_message(
    relative_path: Path,
    line_number: int,
    target_skill_id: str,
    owner_skill_id: str | None,
) -> str:
    """Return the authoring message for one cross-skill import."""
    if owner_skill_id is None:
        source = "A shared tools/ module"
    else:
        source = f"Skill {owner_skill_id!r}"
    return (
        f"{source} imports from skill {target_skill_id!r} in {relative_path} "
        f"at line {line_number}. Cross-skill tool import not allowed: move "
        "shared tools to the project-level tools/ directory and declare them "
        "via import_tools in skill.md, or move shared Python helpers to lib/."
    )


def _project_tools_import_message(
    relative_path: Path,
    line_number: int,
    owner_skill_id: str,
) -> str:
    """Return the authoring message for a skill importing project ``tools``."""
    return (
        f"Skill {owner_skill_id!r} imports the project-level tools package in "
        f"{relative_path} at line {line_number}. Declare shared tools via "
        "import_tools in skill.md. Move shared Python helpers to lib/."
    )


def _project_tools_import_lines(tools_path: Path) -> list[int]:
    """Return the line number of each import of the project ``tools`` package."""
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(_names_project_tools(alias.name) for alias in node.names):
                lines.append(node.lineno)
        elif (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and node.module
            and _names_project_tools(node.module)
        ):
            lines.append(node.lineno)
    return sorted(lines)


def _names_project_tools(module_name: str) -> bool:
    """Return whether *module_name* is ``tools`` or ``tools.*``."""
    return module_name == _TOOLS_PACKAGE or module_name.startswith(f"{_TOOLS_PACKAGE}.")


def _imported_skill_ids(tools_path: Path) -> list[tuple[str, int]]:
    """Return ``(skill_id, line_number)`` for each import of a ``skills`` package.

    Covers ``import skills.<id>[.x]``, ``from skills.<id>[.x] import ...``, and
    ``from skills import <id>``. Relative imports are not skill references and
    are skipped.
    """
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []

    references: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                skill_id = _skill_id_from_module(alias.name)
                if skill_id is not None:
                    references.append((skill_id, node.lineno))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module == _SKILLS_PACKAGE:
                references.extend((alias.name, node.lineno) for alias in node.names)
            else:
                skill_id = _skill_id_from_module(node.module)
                if skill_id is not None:
                    references.append((skill_id, node.lineno))
    references.sort(key=lambda item: item[1])
    return references


def _skill_id_from_module(module_name: str) -> str | None:
    """Return the skill ID named by ``skills.<id>[.…]``, or ``None``."""
    parts = module_name.split(".")
    if len(parts) < 2 or parts[0] != _SKILLS_PACKAGE:
        return None
    return parts[1]
