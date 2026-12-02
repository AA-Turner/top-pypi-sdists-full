"""Tiered story-library layout support (METH-69).

Covers the discovery half of the tiered layout: keyed epic markers
(``<JIRA-KEY>.md``) are recognized as markers, never parsed as stories, a
directory with two markers fails loud, and a story moved between tiers with a
``git mv`` is surfaced by the since-ref diff (new path processed, vacated old
path not an error).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from methodology_framework.story_discovery import (
    discover_epics,
    get_all_story_files,
    get_changed_story_files,
    is_epic_marker,
)

EPIC_FRONTMATTER = "---\ntitle: {title}\nstatus: open\njira_key: {key}\n---\n\n# {title}\n"
STORY_FRONTMATTER = (
    "---\n"
    "title: {title}\n"
    "type: task\n"
    "labels: []\n"
    "requirements: []\n"
    "depends_on: []\n"
    "parent: null\n"
    "tasks: []\n"
    "estimate: 4h\n"
    "jira_key: {key}\n"
    "---\n"
    "\n"
    "# {title}\n"
)


def _write_marker(directory: Path, name: str, *, key: str = "null") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        EPIC_FRONTMATTER.format(title="Story Library Layout", key=key), encoding="utf-8"
    )
    return path


def _write_story(directory: Path, name: str, *, key: str = "null") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        STORY_FRONTMATTER.format(title=name.removesuffix(".md"), key=key), encoding="utf-8"
    )
    return path


class TestIsEpicMarker:
    @pytest.mark.parametrize("name", ["epic.md", "METH-66.md", "SCRUM-1.md", "AB2C-1234.md"])
    def test_marker_forms(self, name: str) -> None:
        assert is_epic_marker(Path(name)) is True

    @pytest.mark.parametrize(
        "name",
        [
            "sync-tiered-layout-support.md",
            "README.md",
            "meth-66.md",  # lowercase project key is not a Jira key
            "METH-66-notes.md",
            "METH-.md",
            "-66.md",
        ],
    )
    def test_non_marker_forms(self, name: str) -> None:
        assert is_epic_marker(Path(name)) is False


class TestKeyedMarkerDiscovery:
    def test_keyed_marker_is_discovered_as_epic(self, tmp_path: Path) -> None:
        stories = tmp_path / "docs" / "stories"
        marker = _write_marker(stories / "story-library-layout", "METH-66.md", key="METH-66")

        index = discover_epics(stories)

        assert list(index) == [marker.parent.resolve()]
        epic = index[marker.parent.resolve()]
        assert epic.slug == "story-library-layout"
        assert epic.jira_key == "METH-66"
        assert epic.path == marker.resolve()

    def test_keyed_marker_is_never_parsed_as_a_story(self, tmp_path: Path) -> None:
        """The duplicate-ticket hazard: a keyed marker must not look like a story."""
        stories = tmp_path / "docs" / "stories"
        _write_marker(stories / "story-library-layout", "METH-66.md", key="METH-66")
        flat = _write_story(stories, "flat-story.md")
        nested = _write_story(stories / "story-library-layout", "sync-support.md")

        assert set(get_all_story_files(stories)) == {flat, nested}

    def test_two_markers_in_one_directory_fail_loud(self, tmp_path: Path) -> None:
        stories = tmp_path / "docs" / "stories"
        _write_marker(stories / "billing", "epic.md")
        _write_marker(stories / "billing", "METH-66.md", key="METH-66")

        with pytest.raises(ValueError) as excinfo:
            discover_epics(stories)

        message = str(excinfo.value)
        assert "epic.md" in message
        assert "METH-66.md" in message
        assert "billing" in message

    def test_mixed_tiers_are_all_discovered(self, tmp_path: Path) -> None:
        stories = tmp_path / "docs" / "stories"
        active = _write_marker(stories / "billing", "METH-66.md", key="METH-66")
        done = _write_marker(stories / "done" / "shipped", "epic.md")
        _write_story(stories / "stories", "epic-less-active.md")
        _write_story(stories / "done" / "stories", "epic-less-done.md")

        index = discover_epics(stories)

        assert set(index) == {active.parent.resolve(), done.parent.resolve()}
        assert {p.name for p in get_all_story_files(stories)} == {
            "epic-less-active.md",
            "epic-less-done.md",
        }


class TestSinceRefRenameHandling:
    """A tier move is a ``git mv``: the new path is processed, the old one is not."""

    @staticmethod
    def _git(repo: Path, *args: str) -> None:
        subprocess.run(["git", *args], cwd=str(repo), check=True, capture_output=True)

    @pytest.fixture
    def repo(self, tmp_path: Path) -> Path:
        repo = tmp_path / "repo"
        (repo / "docs" / "stories" / "stories").mkdir(parents=True)
        self._git(repo, "init", "-q")
        self._git(repo, "config", "user.email", "test@example.com")
        self._git(repo, "config", "user.name", "Test")
        _write_story(repo / "docs" / "stories" / "stories", "tier-move.md", key="SCRUM-1")
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-qm", "seed")
        return repo

    def test_git_mv_surfaces_new_path_only(self, repo: Path) -> None:
        base = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        (repo / "docs" / "stories" / "done" / "stories").mkdir(parents=True)
        self._git(
            repo,
            "mv",
            "docs/stories/stories/tier-move.md",
            "docs/stories/done/stories/tier-move.md",
        )
        self._git(repo, "commit", "-qm", "move story to done tier")

        changed = get_changed_story_files(base, repo, "docs/stories")

        assert changed == [repo / "docs" / "stories" / "done" / "stories" / "tier-move.md"]

    def test_renamed_epic_marker_is_not_returned_as_a_story(self, repo: Path) -> None:
        _write_marker(repo / "docs" / "stories" / "billing", "epic.md")
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-qm", "add epic")
        base = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self._git(repo, "mv", "docs/stories/billing/epic.md", "docs/stories/billing/METH-66.md")
        self._git(repo, "commit", "-qm", "rename marker")

        assert get_changed_story_files(base, repo, "docs/stories") == []
