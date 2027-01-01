"""Train-time check that ``@tool`` is only defined in a tool module."""

from __future__ import annotations

import ast
import os
from collections.abc import Iterator
from pathlib import Path

from rasa.mantle.tools.import_tool_guard import is_allowed_tool_definition_file
from rasa.mantle.validation_finding import ValidationFinding

_TOOL_DEFINITION_LOCATION_CODE = "mantle.validation.tools.tool_definition_location"
_SKIPPED_DIRECTORIES = frozenset(
    {"__pycache__", "builds", "node_modules", ".git", ".venv", "venv"}
)


def validate_tool_definition_locations(project_root: Path) -> list[ValidationFinding]:
    """Report every ``@tool`` defined outside a skill or project tool module.

    Args:
        project_root: Directory containing the project's ``skills/`` tree,
            optional ``lib/`` package, and optional shared ``tools/`` folder.

    Returns:
        One finding per ``@tool`` decorator in a Python file that is not
        ``skills/<id>/tools.py``, ``skills/<id>/tools/*.py``, or
        ``tools/*.py`` at *project_root*. A file that fails to parse yields
        no results; its import error is reported by the tool loader.
    """
    project_root = Path(project_root)
    findings: list[ValidationFinding] = []
    for tools_path in _python_files(project_root):
        if is_allowed_tool_definition_file(tools_path, project_root):
            continue
        relative_path = tools_path.relative_to(project_root).as_posix()
        for line_number in _tool_decorator_lines(tools_path):
            findings.append(
                ValidationFinding(
                    code=_TOOL_DEFINITION_LOCATION_CODE,
                    message=(
                        f"Tool defined in {relative_path} at line {line_number}. "
                        "Tools can only be defined in a skill's tools.py or "
                        "tools/*.py, or in the project-level tools/ directory. "
                        "Move shared Python helpers to lib/."
                    ),
                )
            )
    return findings


def _python_files(project_root: Path) -> Iterator[Path]:
    """Yield project ``*.py`` files, skipping hidden directories and build output."""
    for dirpath, dirnames, filenames in os.walk(project_root):
        dirnames[:] = [
            name
            for name in dirnames
            if name not in _SKIPPED_DIRECTORIES and not name.startswith(".")
        ]
        for filename in filenames:
            if filename.endswith(".py"):
                yield Path(dirpath) / filename


def _tool_decorator_lines(tools_path: Path) -> list[int]:
    """Return the line number of each ``@tool`` decorator in *tools_path*."""
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeError):
        return []
    lines: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            continue
        for decorator in node.decorator_list:
            if _is_tool_decorator(decorator):
                lines.append(decorator.lineno)
    return lines


def _is_tool_decorator(decorator: ast.expr) -> bool:
    """Return whether *decorator* is bare ``@tool`` or ``@tool(...)``.

    Qualified forms such as FastMCP ``@mcp.tool(...)`` are not Mantle tools.
    """
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    return isinstance(target, ast.Name) and target.id == "tool"
