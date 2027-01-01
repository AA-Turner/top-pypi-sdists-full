"""Tests for agent/lib/scry_path.py — scry directory and path resolution.

Directive (2026-12-12): reflect-mcp must resolve the scry project.db at
.scry/data/project.db (where scry init puts it) with a fallback to
agent/drivers/@local/scry/data/project.db (legacy path).

Four cases:
  A. Only .scry/data/project.db exists        → preferred new location
  B. Only agent/drivers/@local/scry/data/project.db exists  → legacy fallback
  C. Both exist                               → prefer .scry/
  D. Neither exists                           → return preferred (.scry/) anyway

Also:
  - grep-enforcement: no source file outside scry_path.py itself builds
    the scry path by hand (no literal "drivers/@local" + "scry" + "db" combo
    in source).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from agent.lib.scry_path import (
    resolve_heartbeat_log,
    resolve_project_db,
    resolve_scry_data_dir,
    resolve_scry_dir,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def empty_root(tmp_path: Path) -> Path:
    """A project root with no scry directories at all."""
    return tmp_path


@pytest.fixture
def preferred_root(tmp_path: Path) -> Path:
    """A project root with only .scry/data/project.db."""
    db = tmp_path / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    db.write_bytes(b"SQLite format 3\x00")  # minimal SQLite magic
    return tmp_path


@pytest.fixture
def legacy_root(tmp_path: Path) -> Path:
    """A project root with only agent/drivers/@local/scry/data/project.db."""
    db = tmp_path / "agent" / "drivers" / "@local" / "scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    db.write_bytes(b"SQLite format 3\x00")
    return tmp_path


@pytest.fixture
def both_root(tmp_path: Path) -> Path:
    """A project root with both locations populated (preferred wins)."""
    for rel in (
        ".scry/data/project.db",
        "agent/drivers/@local/scry/data/project.db",
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True)
        p.write_bytes(b"SQLite format 3\x00")
    return tmp_path


# ---------------------------------------------------------------------------
# Case A — only .scry/ present
# ---------------------------------------------------------------------------

class TestPreferredOnly:
    def test_scry_dir(self, preferred_root: Path) -> None:
        assert resolve_scry_dir(preferred_root) == preferred_root / ".scry"

    def test_project_db(self, preferred_root: Path) -> None:
        assert resolve_project_db(preferred_root) == (
            preferred_root / ".scry" / "data" / "project.db"
        )

    def test_scry_data_dir(self, preferred_root: Path) -> None:
        assert resolve_scry_data_dir(preferred_root) == (
            preferred_root / ".scry" / "data"
        )

    def test_heartbeat_log(self, preferred_root: Path) -> None:
        assert resolve_heartbeat_log(preferred_root) == (
            preferred_root / ".scry" / "runtime" / "heartbeat.log"
        )


# ---------------------------------------------------------------------------
# Case B — only legacy path present
# ---------------------------------------------------------------------------

class TestLegacyOnly:
    def test_scry_dir(self, legacy_root: Path) -> None:
        assert resolve_scry_dir(legacy_root) == (
            legacy_root / "agent" / "drivers" / "@local" / "scry"
        )

    def test_project_db(self, legacy_root: Path) -> None:
        assert resolve_project_db(legacy_root) == (
            legacy_root / "agent" / "drivers" / "@local" / "scry" / "data" / "project.db"
        )

    def test_heartbeat_log(self, legacy_root: Path) -> None:
        assert resolve_heartbeat_log(legacy_root) == (
            legacy_root / "agent" / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log"
        )


# ---------------------------------------------------------------------------
# Case C — both present (preferred wins)
# ---------------------------------------------------------------------------

class TestBothPresent:
    def test_scry_dir_prefers_new(self, both_root: Path) -> None:
        assert resolve_scry_dir(both_root) == both_root / ".scry"

    def test_project_db_prefers_new(self, both_root: Path) -> None:
        assert resolve_project_db(both_root) == (
            both_root / ".scry" / "data" / "project.db"
        )

    def test_heartbeat_log_prefers_new(self, both_root: Path) -> None:
        assert resolve_heartbeat_log(both_root) == (
            both_root / ".scry" / "runtime" / "heartbeat.log"
        )


# ---------------------------------------------------------------------------
# Case D — neither present (falls back to preferred path)
# ---------------------------------------------------------------------------

class TestNeitherPresent:
    def test_scry_dir_returns_preferred(self, empty_root: Path) -> None:
        assert resolve_scry_dir(empty_root) == empty_root / ".scry"

    def test_project_db_returns_preferred(self, empty_root: Path) -> None:
        assert resolve_project_db(empty_root) == (
            empty_root / ".scry" / "data" / "project.db"
        )

    def test_heartbeat_log_returns_preferred(self, empty_root: Path) -> None:
        assert resolve_heartbeat_log(empty_root) == (
            empty_root / ".scry" / "runtime" / "heartbeat.log"
        )


# ---------------------------------------------------------------------------
# Grep-enforcement: no source file builds the scry path by hand
# ---------------------------------------------------------------------------

def _repo_root() -> Path:
    """Locate the repository root (parent of agent/)."""
    return Path(__file__).resolve().parents[3]


# The folders the scan does not read.  Their files reach main while a
# land runs (bin/reflect-land, RECORD_AND_CONTENT and BENCHMARK_RESULTS)
# and the land keeps its test result, so a commit to one must not be able
# to change this test.  They hold track files, research, mocks and the
# copies a benchmark box wrote; none of them ships to an install, which
# is what the scan protects.
_LEFT_OUT = re.compile(
    r"agent/(?:runtime/tracks|runtime/benchmark-runs|research|content/postcards"
    r"|runtime/state/ask-ledger-parts|runtime/state/benchmark-ledger"
    r"|postcards|design/mocks|screenshots|channels)/"
    r"|agent/benchmarks/[^/]+/runs/"
)


def _left_out(rel: str) -> bool:
    """Whether the scan skips the file at rel, a path from the repo root."""
    return bool(_LEFT_OUT.match(rel.replace(os.sep, "/")))


def _hand_built_scry_paths(repo: Path) -> list[str]:
    """The lines under repo/agent that spell out the scry path by hand,
    as 'path:line: text'."""
    # Walk all .py source files
    offenders: list[str] = []
    # Files that may mention the legacy path in documentation / templates,
    # or that use the path as a *remote* target (SSH/rsync to provisioned
    # benchmark boxes, which always have /reflect as their project root).
    _ALLOWLIST: set[str] = {
        "agent/cli/ops/init.py",  # _REFLECT_SETUP_MD template documents the old path
        # Remote paths for SSH/rsync to benchmark boxes (always /reflect root):
        "agent/runtime/benchmark/bmk6_run_controller.py",
    }

    for dirpath, dirnames, filenames in os.walk(repo / "agent"):
        # Skip generated/vendored directories
        for skip in ("__pycache__", ".venv", "node_modules", "dist", ".git"):
            if skip in dirnames:
                dirnames.remove(skip)
        for fname in filenames:
            if not fname.endswith(".py"):
                continue
            fpath = Path(dirpath) / fname
            # Allow the canonical module itself
            if fpath.name == "scry_path.py":
                continue
            # Allow test files (they construct fake paths in fixtures)
            if fpath.name == "test_scry_path.py":
                continue
            # Allow explicitly allowlisted files (documentation / templates)
            try:
                rel = str(fpath.relative_to(repo))
            except ValueError:
                rel = str(fpath)
            if rel in _ALLOWLIST:
                continue
            if _left_out(rel):
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            # Heuristic: the old path contains "drivers" + "@local" + "scry"
            # + "data" in a path expression, all within 120 chars.
            # We scan line by line and flag any line that has all four tokens.
            for lineno, line in enumerate(text.splitlines(), start=1):
                if (
                    "drivers" in line
                    and "@local" in line
                    and "scry" in line
                    and ("data" in line or "project.db" in line)
                    # Exclude comment lines that mention this as documentation
                    and not line.lstrip().startswith("#")
                    and not line.lstrip().startswith('"""')
                    and not line.lstrip().startswith("'")
                ):
                    offenders.append(f"{fpath.relative_to(repo)}:{lineno}: {line.strip()}")

    return offenders


def test_no_hand_built_scry_path() -> None:
    """No source file outside scry_path.py should spell out the scry path
    by hand (i.e. contain 'drivers' + '@local' next to 'scry' next to 'db'
    or 'project.db').

    The canonical way to get the path is resolve_project_db() /
    resolve_scry_dir() / resolve_heartbeat_log() from agent/lib/scry_path.py.
    """
    offenders = _hand_built_scry_paths(_repo_root())
    assert not offenders, (
        "Found hand-built scry paths outside agent/lib/scry_path.py.\n"
        "Use resolve_project_db() / resolve_scry_dir() / resolve_heartbeat_log() "
        "from agent.lib.scry_path instead:\n"
        + "\n".join(offenders)
    )


# ---------------------------------------------------------------------------
# What the scan leaves out
# ---------------------------------------------------------------------------

_HAND_BUILT = 'DB = Path("agent") / "drivers" / "@local" / "scry" / "data" / "project.db"\n'

# The folders whose files reach main while a land runs (bin/reflect-land,
# RECORD_AND_CONTENT and BENCHMARK_RESULTS), one path under each.
_LEFT_OUT_PLACES = (
    "agent/runtime/tracks/t/tool.py",
    "agent/research/x/tool.py",
    "agent/content/postcards/x/tool.py",
    "agent/postcards/x/tool.py",
    "agent/design/mocks/x/tool.py",
    "agent/screenshots/x/tool.py",
    "agent/channels/x/tool.py",
    "agent/runtime/benchmark-runs/x/tool.py",
    "agent/runtime/state/benchmark-ledger/tool.py",
    "agent/benchmarks/x/runs/r/tool.py",
)
_SCANNED_PLACES = (
    "agent/lib/tool.py",
    "agent/runtime/tool.py",
    "agent/runtime/benchmark-items/x/tool.py",
    "agent/benchmarks/x/tool.py",
)


def test_scan_leaves_out_the_folders_that_reach_main_without_a_land(tmp_path: Path) -> None:
    for rel in _LEFT_OUT_PLACES + _SCANNED_PLACES:
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_HAND_BUILT)
    reported = sorted(o.split(":")[0] for o in _hand_built_scry_paths(tmp_path))
    assert reported == sorted(_SCANNED_PLACES)


def _listed_folders_the_scan_reads(land_script: str) -> list[str]:
    """The folder patterns under agent/ in the land script's
    RECORD_AND_CONTENT ('^agent/.../', no file name) whose .py files the
    scan would read."""
    block = re.search(r"^RECORD_AND_CONTENT=\((.*?)^\)", land_script, re.M | re.S)
    assert block, "bin/reflect-land has no RECORD_AND_CONTENT list"
    folders = re.findall(r"^\s*-e '\^(agent/[^']*/)'", block.group(1), re.M)
    assert folders, "no folder pattern found in RECORD_AND_CONTENT"
    return [f for f in folders if not _left_out(f + "x/tool.py")]


def test_scan_leaves_out_every_folder_on_the_lands_list() -> None:
    path = _repo_root() / "bin" / "reflect-land"
    if not path.exists():
        # This folder ships in the wheel; bin/ does not.
        pytest.skip("bin/reflect-land not found")
    script = path.read_text(encoding="utf-8")
    assert _listed_folders_the_scan_reads(script) == [], (
        "bin/reflect-land lets main gain files in these folders during a "
        "land, but the scry path scan reads them: add them to _LEFT_OUT "
        "in this file"
    )
    added = script.replace("RECORD_AND_CONTENT=(\n",
                           "RECORD_AND_CONTENT=(\n  -e '^agent/new-content/'\n")
    assert _listed_folders_the_scan_reads(added) == ["agent/new-content/"]
