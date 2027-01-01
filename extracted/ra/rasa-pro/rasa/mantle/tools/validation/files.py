"""Shared file discovery and loading helpers for tool validation."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Mapping, Optional

from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.tools.loader import (
    TOOLS_DIR_NAME,
    TOOLS_FILE_NAME,
    ToolLoadingError,
    load_tools_for_skill_catalog,
)
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

ToolFuncs = Mapping[str, Mapping[str, Callable[..., Any]]]


def load_validation_tool_funcs(
    catalog: SkillCatalog, project_root: Path
) -> Optional[ToolFuncs]:
    """Return the skill tool functions, or ``None`` when a tool file fails to load.

    A tool that fails to import is reported by the other tool validators.
    """
    try:
        return load_tools_for_skill_catalog(
            catalog,
            Path(project_root) / MANTLE_SKILLS_DIR,
            defaults_skills_root=Path(__file__).resolve().parents[2] / "builtin_skills",
        )
    except (ToolLoadingError, ValueError):
        return None


def skill_tool_files(skill_dir: Path) -> list[Path]:
    """Return a skill's tool modules: ``tools.py`` plus ``tools/*.py``."""
    files: list[Path] = []
    single_file = skill_dir / TOOLS_FILE_NAME
    if single_file.is_file():
        files.append(single_file)
    tools_dir = skill_dir / TOOLS_DIR_NAME
    if tools_dir.is_dir():
        files.extend(
            path
            for path in sorted(tools_dir.glob("*.py"))
            if path.name != "__init__.py"
        )
    return files


def shared_tool_files(project_root: Path) -> list[Path]:
    """Return the shared agent-root tool modules (``tools/*.py``)."""
    tools_dir = project_root / TOOLS_DIR_NAME
    if not tools_dir.is_dir():
        return []
    return [
        path for path in sorted(tools_dir.glob("*.py")) if path.name != "__init__.py"
    ]
