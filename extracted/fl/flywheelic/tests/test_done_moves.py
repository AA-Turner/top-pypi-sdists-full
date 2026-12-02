"""Automated done-tier moves (METH-68).

Covers the two owners of the ``done/`` tier: the populator retiring terminal,
fully-populated, epic-less stories to ``done/stories/``, and the sync renaming a
terminal epic's whole directory to ``done/<epic-slug>/`` behind the straggler
guard. The behavioral contract under test:

* happy path — terminal ticket + populated post-exec block moves, as a git rename;
* non-terminal refusal, unpopulated refusal, epic-member exclusion;
* epic rename on close, and refusal naming the stragglers;
* manual-gate (``not_applicable``) stories satisfy the populated precondition;
* re-running either sweep is a byte-level no-op.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from methodology_framework.done_moves import (
    DoneMoveRefused,
    enclosing_epic_dir,
    git_move,
    is_epic_member,
    move_epic_dir_to_done,
    post_exec_populated,
    sweep_story_done_moves,
)
from methodology_framework.jira_sync import sweep_epic_done_moves
from methodology_framework.story_discovery import discover_epics
from methodology_framework.story_model import POST_EXEC_HEADING, EpicMeta, StoryMeta

STORIES_ROOT_REL = "docs/stories"

EPIC_FRONTMATTER = "---\ntitle: {title}\njira_key: {key}\n---\n\n# {title}\n"

# The heading comes from the shared constant, not a hand-typed literal: this
# fixture spent METH-73 and METH-74 claiming "## Post-Execution Notes" while the
# shipped template renders "## Post-execution notes", so the suite exercised a
# casing the producer never emits (see test_story_model's template-tie test).
STORY_TEMPLATE = (
    """---
title: {title}
type: task
labels: []
requirements: []
depends_on: []
parent: null
tasks: []
estimate: 4h
jira_key: {key}
---

# {title}

"""
    + POST_EXEC_HEADING
    + """

```yaml
estimated_hours: 4
actual_hours: {actual_hours}
variance_pct: 0
drift_events: []
surprises: []
recommended_runbook_updates: []
agent_session_url: "{session_url}"
agent_acus: {acus}
```
"""
)

POPULATED = {
    "actual_hours": "3.5",
    "acus": "12.4",
    "session_url": "https://app.devin.ai/sessions/abc",
}
UNPOPULATED = {"actual_hours": "0", "acus": "pending", "session_url": ""}
MANUAL_GATE = {
    "actual_hours": "0",
    "acus": '"not_applicable"',
    "session_url": "not_applicable (manual-gate — operator-executed, no agent session)",
}


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=str(repo), capture_output=True, text=True, check=True
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A git work tree with a tiered story library, so moves are real renames."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    (tmp_path / STORIES_ROOT_REL / "stories").mkdir(parents=True)
    return tmp_path


def _stories_root(repo: Path) -> Path:
    return repo / STORIES_ROOT_REL


def _write_story(directory: Path, name: str, *, key: str, fields: dict[str, str]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        STORY_TEMPLATE.format(title=name.removesuffix(".md"), key=key, **fields),
        encoding="utf-8",
    )
    return path


def _write_marker(directory: Path, name: str, *, key: str) -> Path:
    """Write an epic marker. State is the directory's tier, not a frontmatter field."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        EPIC_FRONTMATTER.format(title=directory.name, key=key),
        encoding="utf-8",
    )
    return path


def _commit_all(repo: Path) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")


def _terminal(*keys: str):
    """Build an is_terminal reader treating *keys* as terminal, others as not."""
    terminal = set(keys)
    return lambda key: key in terminal


class TestPostExecPopulated:
    def test_default_block_is_not_populated(self) -> None:
        assert (
            post_exec_populated(STORY_TEMPLATE.format(title="t", key="X-1", **UNPOPULATED))
            is False
        )

    def test_backfilled_acus_and_actual_hours_is_populated(self) -> None:
        assert (
            post_exec_populated(STORY_TEMPLATE.format(title="t", key="X-1", **POPULATED)) is True
        )

    def test_manual_gate_not_applicable_is_populated(self) -> None:
        # Manual-gate stories have no agent session and consume no ACUs, so
        # zero actual_hours must not disqualify them.
        assert (
            post_exec_populated(STORY_TEMPLATE.format(title="t", key="X-1", **MANUAL_GATE)) is True
        )

    def test_stale_pseudo_block_above_the_heading_does_not_veto(self) -> None:
        """METH-73: the reads anchor to the LAST post-exec heading.

        The METH-18 shape: an old template flattened a heading-less pseudo-block
        into the scoping section, and its ``agent_acus: "pending"`` was the first
        match in the file — which vetoed the valid backfilled block below it and
        refused the retire on an otherwise-eligible story.
        """
        stale = (
            "Post-execution notes\n"
            "actual_hours: 0\n"
            'agent_session_url: ""\n'
            'agent_acus: "pending"\n\n'
        )
        content = STORY_TEMPLATE.format(title="t", key="X-1", **POPULATED)
        head, _, tail = content.partition(POST_EXEC_HEADING)
        assert tail, "fixture must carry a post-execution heading"

        assert post_exec_populated(f"{head}{stale}{POST_EXEC_HEADING}{tail}") is True

    def test_populated_pseudo_block_above_an_unpopulated_heading_does_not_qualify(self) -> None:
        """The mirror case: the maintained block still decides, populated or not."""
        stale = "Post-execution notes\nactual_hours: 9\nagent_acus: 12.4\n\n"
        content = STORY_TEMPLATE.format(title="t", key="X-1", **UNPOPULATED)
        head, _, tail = content.partition(POST_EXEC_HEADING)

        assert post_exec_populated(f"{head}{stale}{POST_EXEC_HEADING}{tail}") is False

    def test_comment_inside_the_fence_does_not_truncate_the_block(self) -> None:
        """METH-76 review: a column-0 YAML comment is heading-shaped, not a heading.

        The migrate-populator-to-v3-service-user story annotates its fenced block
        with ``# v3 migration evidence:``. Bounding the block there would hide the
        fields below it, so a pending value would read as populated -- the retire
        precondition would pass on a story the backfill can no longer see.
        """
        content = STORY_TEMPLATE.format(title="t", key="X-1", **UNPOPULATED)
        annotated = content.replace(
            'agent_session_url: ""', '# migration evidence:\nagent_session_url: ""'
        )
        assert post_exec_populated(annotated) is False

    @pytest.mark.parametrize(
        ("acus", "actual_hours"),
        [("unrecoverable # creator deleted", "3"), ("unrecoverable", "0")],
    )
    def test_unrecoverable_acus_is_settled(self, acus: str, actual_hours: str) -> None:
        """DFCT-20261025: the operator's write-off settles the block, like not_applicable."""
        content = STORY_TEMPLATE.format(
            title="t",
            key="X-1",
            actual_hours=actual_hours,
            acus=acus,
            session_url="https://app.devin.ai/sessions/abc",
        )
        assert post_exec_populated(content) is True

    def test_acus_still_pending_is_not_populated(self) -> None:
        content = STORY_TEMPLATE.format(
            title="t", key="X-1", actual_hours="3", acus="pending", session_url="u"
        )
        assert post_exec_populated(content) is False


class TestStoryMove:
    def test_terminal_and_populated_story_moves_as_a_git_rename(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "finished-story.md", key="METH-1", fields=POPULATED)
        _commit_all(repo)

        moved = sweep_story_done_moves([story], root, _terminal("METH-1"), repo_root=repo)

        target = root / "done" / "stories" / "finished-story.md"
        assert moved == [(story, target)]
        assert target.exists() and not story.exists()
        status = _git(repo, "status", "--porcelain").stdout
        assert status.startswith("R "), f"expected a staged git rename, got: {status!r}"

    def test_manual_gate_story_moves_on_ticket_closure(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "manual-story.md", key="METH-2", fields=MANUAL_GATE)
        _commit_all(repo)

        moved = sweep_story_done_moves([story], root, _terminal("METH-2"), repo_root=repo)

        assert moved == [(story, root / "done" / "stories" / "manual-story.md")]

    def test_before_move_runs_ahead_of_the_move_so_its_sidecar_travels(self, repo: Path) -> None:
        root = _stories_root(repo)
        fields = {**POPULATED, "acus": "unrecoverable # creator deleted"}
        story = _write_story(root / "stories", "orphaned.md", key="METH-7", fields=fields)
        _commit_all(repo)
        calls: list[Path] = []

        def before_move(path: Path, content: str) -> None:
            calls.append(path)
            assert path.exists()
            assert "unrecoverable" in content
            path.with_name("orphaned.sidecar.json").write_text("{}", encoding="utf-8")

        moved = sweep_story_done_moves(
            [story], root, _terminal("METH-7"), repo_root=repo, before_move=before_move
        )

        done = root / "done" / "stories"
        assert moved == [(story, done / "orphaned.md")]
        assert calls == [story]
        assert (done / "orphaned.sidecar.json").exists()
        assert not story.with_name("orphaned.sidecar.json").exists()

    def test_non_terminal_story_does_not_move(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "in-flight.md", key="METH-3", fields=POPULATED)
        before = story.read_bytes()

        assert sweep_story_done_moves([story], root, _terminal(), repo_root=repo) == []
        assert story.read_bytes() == before
        assert not (root / "done").exists()

    def test_unpopulated_story_does_not_move(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "unaudited.md", key="METH-4", fields=UNPOPULATED)

        assert sweep_story_done_moves([story], root, _terminal("METH-4"), repo_root=repo) == []
        assert story.exists()

    def test_epic_member_story_is_never_moved_individually(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        _write_marker(epic_dir, "epic.md", key="METH-66")
        member = _write_story(epic_dir, "member.md", key="METH-5", fields=POPULATED)
        nested = _write_story(epic_dir / "sub", "nested.md", key="METH-6", fields=POPULATED)
        _commit_all(repo)

        moved = sweep_story_done_moves(
            [member, nested], root, _terminal("METH-5", "METH-6"), repo_root=repo
        )

        assert moved == []
        assert member.exists() and nested.exists()
        assert is_epic_member(member, root) and is_epic_member(nested, root)
        assert enclosing_epic_dir(nested, root) == epic_dir

    def test_keyed_marker_also_marks_membership(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "keyed-epic"
        _write_marker(epic_dir, "METH-66.md", key="METH-66")
        member = _write_story(epic_dir, "member.md", key="METH-7", fields=POPULATED)

        assert sweep_story_done_moves([member], root, _terminal("METH-7"), repo_root=repo) == []

    def test_rerun_over_moved_story_is_a_byte_level_no_op(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "finished-story.md", key="METH-8", fields=POPULATED)
        _commit_all(repo)
        sweep_story_done_moves([story], root, _terminal("METH-8"), repo_root=repo)
        _commit_all(repo)
        target = root / "done" / "stories" / "finished-story.md"
        before = target.read_bytes()

        assert sweep_story_done_moves([target], root, _terminal("METH-8"), repo_root=repo) == []
        assert target.read_bytes() == before
        assert _git(repo, "status", "--porcelain").stdout == ""

    def test_unreadable_status_never_moves(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "unknown-status.md", key="METH-9", fields=POPULATED)

        assert sweep_story_done_moves([story], root, lambda key: None, repo_root=repo) == []
        assert story.exists()

    def test_move_outside_the_stories_root_is_refused(self, repo: Path) -> None:
        root = _stories_root(repo)
        story = _write_story(root / "stories", "escapee.md", key="METH-10", fields=POPULATED)

        with pytest.raises(ValueError, match="refusing to move outside"):
            git_move(story, root / "done" / "stories" / ".." / ".." / ".." / "escapee.md", root)
        assert story.exists()


class TestEpicMove:
    def test_epic_dir_moves_as_one_rename_when_every_member_is_terminal(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        _write_marker(epic_dir, "METH-66.md", key="METH-66")
        _write_story(epic_dir, "a.md", key="METH-10", fields=POPULATED)
        _write_story(epic_dir, "b.md", key="METH-11", fields=POPULATED)
        _commit_all(repo)

        target = move_epic_dir_to_done(
            epic_dir,
            root,
            [("a", "METH-10"), ("b", "METH-11")],
            _terminal("METH-10", "METH-11"),
            repo_root=repo,
        )

        assert target == root / "done" / "story-library-layout"
        assert (target / "METH-66.md").exists() and (target / "a.md").exists()
        assert not epic_dir.exists()
        renames = [
            line
            for line in _git(repo, "status", "--porcelain").stdout.splitlines()
            if line[:1] == "R"
        ]
        assert len(renames) == 3, _git(repo, "status", "--porcelain").stdout

    def test_straggler_refuses_the_rename_and_names_the_stragglers(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        _write_marker(epic_dir, "METH-66.md", key="METH-66")
        _write_story(epic_dir, "a.md", key="METH-12", fields=POPULATED)
        _write_story(epic_dir, "straggler.md", key="METH-13", fields=UNPOPULATED)
        _commit_all(repo)

        with pytest.raises(DoneMoveRefused) as excinfo:
            move_epic_dir_to_done(
                epic_dir,
                root,
                [("a", "METH-12"), ("straggler", "METH-13")],
                _terminal("METH-12"),
                repo_root=repo,
            )

        message = str(excinfo.value)
        assert "straggler" in message and "METH-13" in message
        assert "METH-12" not in message
        assert epic_dir.exists()
        assert not (root / "done").exists()
        assert _git(repo, "status", "--porcelain").stdout == ""

    def test_already_retired_epic_is_a_no_op(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "done" / "story-library-layout"
        _write_marker(epic_dir, "METH-66.md", key="METH-66")
        _commit_all(repo)

        assert move_epic_dir_to_done(epic_dir, root, [], _terminal(), repo_root=repo) is None
        assert _git(repo, "status", "--porcelain").stdout == ""


class _FakeShape:
    status_done = "10001"
    status_wont_do = "10002"


class _FakeClient:
    """Minimal JiraClient stand-in: only get_issue_status is exercised."""

    def __init__(self, statuses: dict[str, str]) -> None:
        self.statuses = statuses
        self.reads: list[str] = []

    def get_issue_status(self, key: str) -> str:
        self.reads.append(key)
        return self.statuses[key]


def _story(slug: str, path: Path, key: str, *, epic_slug: str, waived: bool = False) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=path,
        title=slug,
        story_type="task",
        labels=[],
        requirements=[],
        depends_on=[],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=key,
        body="",
        epic_slug=epic_slug,
        epic_closed=True,
        waived=waived,
    )


class TestSyncEpicSweep:
    def test_sweep_retires_a_closed_terminal_epic(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        marker = _write_marker(epic_dir, "METH-66.md", key="METH-66")
        story_path = _write_story(epic_dir, "a.md", key="METH-14", fields=POPULATED)
        _commit_all(repo)
        epic = EpicMeta(
            slug="story-library-layout",
            path=marker,
            title="Story Library Layout",
            # Position-derived: still in the active tier until this sweep moves it.
            status="open",
            jira_key="METH-66",
        )
        client = _FakeClient({"METH-66": "10001", "METH-14": "10001"})

        refusals = sweep_epic_done_moves(
            {epic_dir: epic},
            {"a": _story("a", story_path, "METH-14", epic_slug="story-library-layout")},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert refusals == []
        assert (root / "done" / "story-library-layout" / "a.md").exists()

    def test_sweep_refuses_and_reports_stragglers(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        marker = _write_marker(epic_dir, "METH-66.md", key="METH-66")
        story_path = _write_story(epic_dir, "a.md", key="METH-15", fields=POPULATED)
        _commit_all(repo)
        epic = EpicMeta(
            slug="story-library-layout",
            path=marker,
            title="Story Library Layout",
            # Position-derived: still in the active tier until this sweep moves it.
            status="open",
            jira_key="METH-66",
        )
        # Epic terminal, member still In Progress.
        client = _FakeClient({"METH-66": "10001", "METH-15": "3"})

        refusals = sweep_epic_done_moves(
            {epic_dir: epic},
            {"a": _story("a", story_path, "METH-15", epic_slug="story-library-layout")},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert len(refusals) == 1
        assert "METH-15" in refusals[0]
        assert epic_dir.exists()

    def test_sweep_skips_a_non_terminal_jira_epic_and_an_unsynced_one(self, repo: Path) -> None:
        """METH-71 — Jira status is the only closure signal the sweep consults."""
        root = _stories_root(repo)
        wip_dir = root / "wip-epic"
        wip_marker = _write_marker(wip_dir, "METH-67.md", key="METH-67")
        unsynced_dir = root / "unsynced-epic"
        unsynced_marker = _write_marker(unsynced_dir, "epic.md", key="null")
        _commit_all(repo)
        index = {
            wip_dir: EpicMeta("wip-epic", wip_marker, "WIP", "open", "METH-67"),
            unsynced_dir: EpicMeta("unsynced-epic", unsynced_marker, "Unsynced", "open", None),
        }
        client = _FakeClient({"METH-67": "3"})

        refusals = sweep_epic_done_moves(
            index,
            {},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert refusals == []
        assert wip_dir.exists() and unsynced_dir.exists()
        assert not (root / "done").exists()
        assert client.reads == ["METH-67"]  # an unsynced epic is never status-read

    def test_sweep_retires_a_marker_carrying_a_stale_open_status_field(self, repo: Path) -> None:
        """METH-71 — a leftover ``status: open`` does not veto a Jira-declared close."""
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        marker = epic_dir / "METH-66.md"
        epic_dir.mkdir(parents=True)
        marker.write_text(
            "---\ntitle: Story Library Layout\nstatus: open\njira_key: METH-66\n---\n",
            encoding="utf-8",
        )
        _commit_all(repo)
        epic = EpicMeta("story-library-layout", marker, "Story Library Layout", "open", "METH-66")
        client = _FakeClient({"METH-66": "10001"})

        refusals = sweep_epic_done_moves(
            {epic_dir: epic},
            {},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert refusals == []
        assert (root / "done" / "story-library-layout" / "METH-66.md").exists()

    def test_waived_member_does_not_hold_the_epic_open(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "story-library-layout"
        marker = _write_marker(epic_dir, "METH-66.md", key="METH-66")
        story_path = _write_story(epic_dir, "waived.md", key="METH-16", fields=UNPOPULATED)
        _commit_all(repo)
        epic = EpicMeta("story-library-layout", marker, "Story Library Layout", "open", "METH-66")
        client = _FakeClient({"METH-66": "10002", "METH-16": "3"})

        refusals = sweep_epic_done_moves(
            {epic_dir: epic},
            {
                "waived": _story(
                    "waived",
                    story_path,
                    "METH-16",
                    epic_slug="story-library-layout",
                    waived=True,
                )
            },
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert refusals == []
        assert (root / "done" / "story-library-layout" / "waived.md").exists()

    def test_sweep_is_idempotent(self, repo: Path) -> None:
        root = _stories_root(repo)
        epic_dir = root / "done" / "story-library-layout"
        marker = _write_marker(epic_dir, "METH-66.md", key="METH-66")
        _commit_all(repo)
        epic = EpicMeta(
            "story-library-layout", marker, "Story Library Layout", "closed", "METH-66"
        )
        client = _FakeClient({"METH-66": "10001"})

        refusals = sweep_epic_done_moves(
            {epic_dir: epic},
            {},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert refusals == []
        assert _git(repo, "status", "--porcelain").stdout == ""
        assert client.reads == []  # nothing to do -> no Jira reads


class TestEpicDirInvariant:
    """METH-72 — the move source is always an epic directory of its own."""

    def test_stories_root_is_never_a_move_source(self, repo: Path) -> None:
        root = _stories_root(repo)
        _write_marker(root / "story-library-layout", "METH-66.md", key="METH-66")
        _commit_all(repo)

        with pytest.raises(DoneMoveRefused) as excinfo:
            move_epic_dir_to_done(root, root, [], _terminal(), repo_root=repo)

        assert str(root.resolve()) in str(excinfo.value)
        assert not (root / "done").exists()
        assert _git(repo, "status", "--porcelain").stdout == ""

    def test_directory_without_its_own_marker_is_never_a_move_source(self, repo: Path) -> None:
        root = _stories_root(repo)
        # A tier directory: story files, but no epic marker of its own.
        _write_story(root / "stories", "flat.md", key="METH-20", fields=POPULATED)
        _commit_all(repo)

        with pytest.raises(DoneMoveRefused) as excinfo:
            move_epic_dir_to_done(root / "stories", root, [], _terminal(), repo_root=repo)

        message = str(excinfo.value)
        assert "stories" in message and "no epic marker" in message
        assert (root / "stories" / "flat.md").exists()
        assert _git(repo, "status", "--porcelain").stdout == ""


class TestSweepAgainstRealShapedTree:
    """METH-72 — the sweep derives the epic directory from the index key.

    The regression METH-68 lacked: its fixtures keyed the index by the marker
    file, so ``epic_dir = epic_path.parent`` looked right. Against a real tree
    (populated ``done/stories/``, populated ``stories/``, one active epic dir)
    that derivation resolved every epic to the stories root.
    """

    def test_sweep_retires_only_the_epic_dir_and_leaves_the_tiers_untouched(
        self, repo: Path
    ) -> None:
        root = _stories_root(repo)
        retired = _write_story(
            root / "done" / "stories", "already-done.md", key="METH-30", fields=POPULATED
        )
        active = _write_story(root / "stories", "in-flight.md", key="METH-31", fields=UNPOPULATED)
        epic_dir = root / "story-library-layout"
        marker = _write_marker(epic_dir, "METH-66.md", key="METH-66")
        member_keys = {
            "layout": "METH-40",
            "populator": "METH-41",
            "sweep": "METH-42",
            "docs": "METH-43",
        }
        members = {
            slug: _write_story(epic_dir, f"{slug}.md", key=key, fields=POPULATED)
            for slug, key in member_keys.items()
        }
        _commit_all(repo)
        epic_index = discover_epics(root)
        assert set(epic_index) == {epic_dir.resolve()}, "index is keyed by the epic directory"
        client = _FakeClient(
            {
                "METH-66": "10001",
                "METH-40": "10001",
                "METH-41": "10001",
                "METH-42": "10001",
                "METH-43": "10001",
            }
        )

        refusals = sweep_epic_done_moves(
            epic_index,
            {
                slug: _story(slug, path, member_keys[slug], epic_slug="story-library-layout")
                for slug, path in members.items()
            },
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        target = root / "done" / "story-library-layout"
        assert refusals == []
        assert (target / marker.name).exists()
        assert sorted(path.name for path in target.glob("*.md")) == [
            "METH-66.md",
            "docs.md",
            "layout.md",
            "populator.md",
            "sweep.md",
        ]
        assert not epic_dir.exists()
        # Neither the root nor any tier directory was a move source.
        assert root.is_dir() and (root / "stories").is_dir() and (root / "done").is_dir()
        assert retired.exists() and active.exists()
        assert not (root / "done" / "stories" / "stories").exists()
        renames = [
            line.split(" -> ")[-1]
            for line in _git(repo, "status", "--porcelain").stdout.splitlines()
        ]
        assert all("done/story-library-layout/" in line for line in renames), renames

    def test_sweep_refuses_when_an_index_key_is_the_stories_root(self, repo: Path) -> None:
        """The off-by-one shape itself: a root-keyed entry is refused, not moved."""
        root = _stories_root(repo)
        marker = _write_marker(root / "story-library-layout", "METH-66.md", key="METH-66")
        _write_story(root / "done" / "stories", "already-done.md", key="METH-30", fields=POPULATED)
        _commit_all(repo)
        epic = EpicMeta("story-library-layout", marker, "Story Library Layout", "open", "METH-66")
        client = _FakeClient({"METH-66": "10001"})

        refusals = sweep_epic_done_moves(
            {root: epic},
            {},
            client,  # type: ignore[arg-type]
            _FakeShape(),  # type: ignore[arg-type]
            root,
            repo,
        )

        assert len(refusals) == 1
        assert "stories root" in refusals[0]
        assert (root / "story-library-layout" / "METH-66.md").exists()
        assert not (root / "done" / "stories" / "stories").exists()
        assert _git(repo, "status", "--porcelain").stdout == ""
