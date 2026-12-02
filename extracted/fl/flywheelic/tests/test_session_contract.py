"""Tests for the interactive-session contract skeleton file (``.flywheel/session-contract.md``)."""

from __future__ import annotations

import tomllib
from fnmatch import fnmatch
from pathlib import Path

from methodology_framework.flywheel_skeleton import SKELETON_INVENTORY, TEMPLATE_MAP

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = REPO_ROOT / "src" / "methodology_framework"
CONTRACT_DEST = ".flywheel/session-contract.md"
CONTRACT_TEMPLATE = PACKAGE_DIR / "templates" / ".flywheel" / "session-contract.md"
IMPORT_LINE = "@.flywheel/session-contract.md"


def _package_data_patterns() -> list[str]:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns: list[str] = pyproject["tool"]["setuptools"]["package-data"]["methodology_framework"]
    return patterns


def test_claude_md_imports_session_contract() -> None:
    lines = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert lines.count(IMPORT_LINE) == 1, f"CLAUDE.md must carry the line {IMPORT_LINE!r} once"


def test_session_contract_template_has_required_headings() -> None:
    lines = CONTRACT_TEMPLATE.read_text(encoding="utf-8").splitlines()
    for heading in ("## Authority", "## Stop lines", "## When the contract is unclear"):
        assert heading in lines, f"session-contract template missing heading: {heading}"


def test_session_contract_is_in_skeleton_inventory() -> None:
    assert CONTRACT_DEST in SKELETON_INVENTORY
    assert (("templates", ".flywheel", "session-contract.md"), CONTRACT_DEST) in TEMPLATE_MAP


def test_session_contract_template_is_package_data() -> None:
    patterns = _package_data_patterns()
    template_dirs = ("templates/.flywheel", "templates/claude_settings", "templates/claude_hooks")
    rel_paths = sorted(
        p.relative_to(PACKAGE_DIR).as_posix()
        for d in template_dirs
        for p in (PACKAGE_DIR / d).iterdir()
        if p.is_file()
    )
    for expected in (
        "templates/.flywheel/session-contract.md",
        "templates/claude_settings/settings.json",
        "templates/claude_hooks/session-guard.mjs",
    ):
        assert expected in rel_paths
    for rel_path in rel_paths:
        assert any(fnmatch(rel_path, pattern) for pattern in patterns), (
            f"{rel_path} is not matched by any [tool.setuptools.package-data] pattern"
        )
