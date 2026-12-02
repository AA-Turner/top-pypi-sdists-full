"""Story-completion sidecar (METH-77).

The sidecar makes a story's *process* provenance machine-readable:
``<slug>.sidecar.json`` beside ``<slug>.md``, written by the populator's ACU
writeback, carrying the two version stamps (``templated_under`` from authoring,
``executed_under`` from completion) plus executor + session ref and ``agent_acus``.
The behavioral contract under test:

* payload shape — both stamps present and distinct, jira_key + slug derived;
* write, then update in place — a re-run never loses an authoring stamp;
* discovery ignores sidecars, so the sync can never treat one as a story;
* the retire move carries the sidecar into ``done/stories/`` beside its story;
* a story without a sidecar retires exactly as before — presence gates nothing;
* the spec-version stamp is tied to the format doc and the story template;
* the executing playbook stamp is read from the scoping notes, or is null (METH-101);
* the flow ``outcomes`` block is carried through nullable, per field (METH-105).
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
from pathlib import Path

import pytest

from methodology_framework.done_moves import sweep_story_done_moves
from methodology_framework.story_discovery import get_all_story_files
from methodology_framework.story_model import (
    SIDECAR_SCHEMA_VERSION,
    STORY_FORMAT_SPEC_VERSION,
    build_sidecar_payload,
    is_sidecar,
    playbook_version_from_content,
    read_flywheel_version,
    read_story_sidecar,
    sidecar_path_for,
    write_story_sidecar,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FORMAT_DOC = REPO_ROOT / "methodology" / "devin-story-format.md"
STORY_TEMPLATE_DOC = REPO_ROOT / "methodology" / "templates" / "story.md"

STORIES_ROOT_REL = "docs/stories"

STORY_TEMPLATE = """---
title: {title}
type: task
labels: []
requirements: []
depends_on: []
parent: null
tasks: []
estimate: 4h
templated_under: {templated_under}
jira_key: {key}
---

# {title}

## Post-Execution Notes

```yaml
estimated_hours: 4
actual_hours: 3.5
variance_pct: -12
drift_events: []
surprises: []
recommended_runbook_updates: []
agent_session_url: "https://app.devin.ai/sessions/abc123def456"
agent_acus: 12.4
```
"""


def _write_story(
    directory: Path,
    name: str,
    *,
    key: str = "METH-1",
    templated_under: str = "0.9.0",
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        STORY_TEMPLATE.format(
            title=name.removesuffix(".md"),
            key=key,
            templated_under=templated_under,
        ),
        encoding="utf-8",
    )
    return path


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


def _terminal(*keys: str):
    return lambda key: key in keys


# ---------------------------------------------------------------------------
# Paths and payload
# ---------------------------------------------------------------------------


class TestSidecarPathsAndPayload:
    def test_sidecar_path_sits_beside_the_story(self, tmp_path: Path) -> None:
        story = tmp_path / "stories" / "a-story.md"
        sidecar = sidecar_path_for(story)

        assert sidecar == story.parent / "a-story.sidecar.json"
        assert is_sidecar(sidecar)
        assert not is_sidecar(story)

    def test_payload_carries_both_stamps_distinctly(self, tmp_path: Path) -> None:
        """The two stamps diverge for a story that sat across a version bump."""
        story = _write_story(tmp_path, "old-story.md", key="METH-9", templated_under="0.9.0")

        payload = build_sidecar_payload(
            story,
            story.read_text(encoding="utf-8"),
            agent_acus=12.4,
            session_url="https://app.devin.ai/sessions/abc123def456",
            session_id="abc123def456",
            session_status="finished",
            flywheel_version="v0.11.0",
            written_at="2026-08-18T12:00:00+00:00",
        )

        assert payload == {
            "schema_version": SIDECAR_SCHEMA_VERSION,
            "slug": "old-story",
            "jira_key": "METH-9",
            "templated_under": {"story_format_spec": "0.9.0"},
            "executed_under": {
                "flywheel_version": "v0.11.0",
                "story_format_spec": STORY_FORMAT_SPEC_VERSION,
                "playbook": None,
            },
            "executor": {
                "session_url": "https://app.devin.ai/sessions/abc123def456",
                "session_id": "abc123def456",
                "session_status": "finished",
            },
            "agent_acus": 12.4,
            "authoring_acus": None,
            "authoring_sessions": None,
            "outcomes": None,
            "written_at": "2026-08-18T12:00:00+00:00",
        }

    def test_outcomes_are_carried_through_per_field(self, tmp_path: Path) -> None:
        """METH-105: the block is the populator's, passed through field for field.

        A partially derivable PR is the normal case, so a null field beside a
        derived one has to survive into the sidecar rather than collapsing the
        block or reading as a zero.
        """
        story = _write_story(tmp_path, "flowed.md", key="METH-105")
        outcomes = {
            "pr_number": 385,
            "opened_at": "2026-09-02T15:41:23Z",
            "merged_at": None,
            "open_to_merge_hours": None,
            "first_pass_ci": False,
            "fix_commits_after_first_red": 10,
            "review_cycles": 6,
        }

        payload = build_sidecar_payload(
            story,
            story.read_text(encoding="utf-8"),
            agent_acus=1.0,
            outcomes=outcomes,
        )
        sidecar = json.loads(
            write_story_sidecar(story, payload).read_text(encoding="utf-8"),
        )

        assert sidecar["outcomes"] == outcomes

    def test_outcomes_are_null_when_nothing_was_derived(self, tmp_path: Path) -> None:
        """A story with no linkable PR keeps a null block — the pre-METH-105 shape."""
        story = _write_story(tmp_path, "unlinkable.md", key="METH-105")

        payload = build_sidecar_payload(story, story.read_text(encoding="utf-8"))

        assert payload["outcomes"] is None

    def test_authoring_stamp_is_null_on_a_pre_stamp_story(self, tmp_path: Path) -> None:
        """Stories drafted before the stamp existed carry none, and nothing backfills."""
        story = tmp_path / "legacy.md"
        story.write_text("---\ntitle: Legacy\njira_key: METH-2\n---\n", encoding="utf-8")

        payload = build_sidecar_payload(story, story.read_text(encoding="utf-8"))

        assert payload["templated_under"] == {"story_format_spec": None}
        assert payload["executed_under"] == {
            "flywheel_version": None,
            "story_format_spec": STORY_FORMAT_SPEC_VERSION,
            "playbook": None,
        }

    def test_flywheel_version_is_read_from_the_adopter_file(self, tmp_path: Path) -> None:
        assert read_flywheel_version(tmp_path) is None

        (tmp_path / ".flywheel").mkdir()
        (tmp_path / ".flywheel" / "version").write_text("v0.11.0\n", encoding="utf-8")

        assert read_flywheel_version(tmp_path) == "v0.11.0"


# ---------------------------------------------------------------------------
# Executing playbook stamp (METH-101)
# ---------------------------------------------------------------------------


SCOPING_NOTES = """## Scoping notes (pre-execution)

```yaml
understanding_of_goal: "Ship the thing."
confidence: "HIGH"
{extra}```

"""


def _story_with_scoping_notes(tmp_path: Path, extra: str, name: str = "scoped.md") -> Path:
    """A story whose scoping-notes block carries *extra* lines of YAML."""
    story = _write_story(tmp_path, name, key="METH-101")
    content = story.read_text(encoding="utf-8")
    heading = "## Post-Execution Notes"
    story.write_text(
        content.replace(heading, SCOPING_NOTES.format(extra=extra) + heading), encoding="utf-8"
    )
    return story


class TestPlaybookStamp:
    def test_present_stamp_is_read_into_executed_under(self, tmp_path: Path) -> None:
        story = _story_with_scoping_notes(tmp_path, 'playbook_version: "meth-router@1.11.0"\n')
        content = story.read_text(encoding="utf-8")

        assert playbook_version_from_content(content) == "meth-router@1.11.0"
        payload = build_sidecar_payload(story, content)
        executed_under = payload["executed_under"]
        assert isinstance(executed_under, dict)
        assert executed_under["playbook"] == "meth-router@1.11.0"

    def test_absent_key_and_absent_block_are_null(self, tmp_path: Path) -> None:
        """The normal case while no writer ships: no key, no block, no stamp."""
        scoped = _story_with_scoping_notes(tmp_path, "")
        unscoped = _write_story(tmp_path, "unscoped.md", key="METH-102")

        for story in (scoped, unscoped):
            content = story.read_text(encoding="utf-8")
            assert playbook_version_from_content(content) is None
            executed_under = build_sidecar_payload(story, content)["executed_under"]
            assert isinstance(executed_under, dict)
            assert executed_under["playbook"] is None

    @pytest.mark.parametrize(
        "extra",
        [
            "playbook_version:\n",
            "playbook_version: []\n",
            "playbook_version: 1.11\n",
            'playbook_version: "  "\n',
            'playbook_version: "unclosed\n',
            "  playbook_version: bad-indent\n",
        ],
    )
    def test_malformed_stamp_is_null_and_logged(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture, extra: str
    ) -> None:
        story = _story_with_scoping_notes(tmp_path, extra)
        content = story.read_text(encoding="utf-8")

        with caplog.at_level(logging.INFO, logger="methodology_framework.story_model"):
            assert playbook_version_from_content(content) is None

        assert caplog.records, "a malformed playbook stamp is logged, never silently dropped"

    def test_the_stamp_is_read_from_the_scoping_block_only(self, tmp_path: Path) -> None:
        """A story with a real scoping block still ignores playbook_version prose.

        The reader's substring check is a fast path; the gate is key membership in
        the parsed block. A story that names the key in its out-of-scope prose —
        as this story's own file does — must still stamp null.
        """
        story = _story_with_scoping_notes(tmp_path, "", name="prose.md")
        content = story.read_text(encoding="utf-8").replace(
            "## Scoping notes",
            'Out of scope: writing `playbook_version: "meth-router@1.0.0"` into the block.\n\n'
            "## Scoping notes",
        )
        content += '\nAlso out of scope: playbook_version: "meth-router@2.0.0" in the template.\n'
        story.write_text(content, encoding="utf-8")

        assert "playbook_version" in content
        assert playbook_version_from_content(content) is None


# ---------------------------------------------------------------------------
# Write and update
# ---------------------------------------------------------------------------


class TestSidecarWriteAndUpdate:
    def test_write_creates_valid_json_beside_the_story(self, tmp_path: Path) -> None:
        story = _write_story(tmp_path, "a-story.md", key="METH-3")

        written = write_story_sidecar(
            story,
            build_sidecar_payload(story, story.read_text(encoding="utf-8"), agent_acus=4.0),
        )

        assert written == tmp_path / "a-story.sidecar.json"
        loaded = json.loads(written.read_text(encoding="utf-8"))
        assert loaded["slug"] == "a-story"
        assert loaded["agent_acus"] == 4.0
        assert read_story_sidecar(story) == loaded

    def test_rewrite_updates_in_place_and_keeps_an_authoring_stamp(self, tmp_path: Path) -> None:
        """A re-run whose story lost its stamp must not erase the recorded one."""
        story = _write_story(tmp_path, "a-story.md", key="METH-4", templated_under="0.9.0")
        content = story.read_text(encoding="utf-8")
        write_story_sidecar(story, build_sidecar_payload(story, content, agent_acus=4.0))

        stampless = content.replace("templated_under: 0.9.0\n", "")
        write_story_sidecar(story, build_sidecar_payload(story, stampless, agent_acus=9.5))

        updated = read_story_sidecar(story)
        assert updated is not None
        assert updated["agent_acus"] == 9.5
        assert updated["templated_under"] == {"story_format_spec": "0.9.0"}

    def test_a_rerun_without_outcomes_keeps_the_recorded_block(self, tmp_path: Path) -> None:
        """A later re-run that derived nothing must not erase what was derived."""
        story = _write_story(tmp_path, "a-story.md", key="METH-105")
        content = story.read_text(encoding="utf-8")
        outcomes = {"pr_number": 385, "first_pass_ci": True}
        write_story_sidecar(
            story,
            build_sidecar_payload(story, content, agent_acus=4.0, outcomes=outcomes),
        )

        write_story_sidecar(story, build_sidecar_payload(story, content, agent_acus=9.5))

        updated = read_story_sidecar(story)
        assert updated is not None
        assert updated["agent_acus"] == 9.5
        assert updated["outcomes"] == outcomes

    def test_read_returns_none_when_absent_or_unparseable(self, tmp_path: Path) -> None:
        story = _write_story(tmp_path, "a-story.md")
        assert read_story_sidecar(story) is None

        sidecar_path_for(story).write_text("{not json", encoding="utf-8")
        assert read_story_sidecar(story) is None


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------


class TestDiscoveryExcludesSidecars:
    def test_discovery_never_yields_a_sidecar_as_a_story(self, tmp_path: Path) -> None:
        root = tmp_path / STORIES_ROOT_REL
        story = _write_story(root / "stories", "a-story.md", key="METH-5")
        write_story_sidecar(
            story,
            build_sidecar_payload(story, story.read_text(encoding="utf-8"), agent_acus=1.0),
        )

        found = get_all_story_files(root)

        assert found == [story]
        assert all(not is_sidecar(path) for path in found)

    def test_is_story_file_rejects_a_sidecar(self) -> None:
        """Guards a caller that widens the walk past ``*.md``."""
        from methodology_framework.story_discovery import _is_story_file

        assert _is_story_file(Path("docs/stories/stories/a-story.md"))
        assert not _is_story_file(Path("docs/stories/stories/a-story.sidecar.json"))


# ---------------------------------------------------------------------------
# Retire move
# ---------------------------------------------------------------------------


class TestRetireMoveCarriesTheSidecar:
    def test_sidecar_lands_in_done_beside_its_story(self, repo: Path) -> None:
        root = repo / STORIES_ROOT_REL
        story = _write_story(root / "stories", "finished-story.md", key="METH-6")
        sidecar = write_story_sidecar(
            story,
            build_sidecar_payload(story, story.read_text(encoding="utf-8"), agent_acus=12.4),
        )
        before = sidecar.read_bytes()
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "seed")

        moved = sweep_story_done_moves([story], root, _terminal("METH-6"), repo_root=repo)

        target = root / "done" / "stories" / "finished-story.md"
        target_sidecar = root / "done" / "stories" / "finished-story.sidecar.json"
        assert moved == [(story, target)]
        assert target.exists() and not story.exists()
        assert target_sidecar.is_file() and not sidecar.exists()
        assert target_sidecar.read_bytes() == before
        assert sidecar_path_for(target) == target_sidecar
        status = _git(repo, "status", "--porcelain").stdout
        assert status.count("R ") == 2, f"expected two staged renames, got: {status!r}"

    def test_story_without_a_sidecar_retires_unchanged(self, repo: Path) -> None:
        """Absence is normal and silent — presence gates nothing."""
        root = repo / STORIES_ROOT_REL
        story = _write_story(root / "stories", "no-sidecar.md", key="METH-7")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "seed")

        moved = sweep_story_done_moves([story], root, _terminal("METH-7"), repo_root=repo)

        target = root / "done" / "stories" / "no-sidecar.md"
        assert moved == [(story, target)]
        assert not sidecar_path_for(target).exists()

    def test_dry_run_moves_nothing(self, repo: Path) -> None:
        root = repo / STORIES_ROOT_REL
        story = _write_story(root / "stories", "finished-story.md", key="METH-8")
        sidecar = write_story_sidecar(
            story,
            build_sidecar_payload(story, story.read_text(encoding="utf-8"), agent_acus=2.0),
        )

        sweep_story_done_moves([story], root, _terminal("METH-8"), repo_root=repo, dry_run=True)

        assert story.exists() and sidecar.exists()
        assert not (root / "done").exists()

    def test_rerunning_the_sweep_is_a_no_op(self, repo: Path) -> None:
        root = repo / STORIES_ROOT_REL
        story = _write_story(root / "stories", "finished-story.md", key="METH-6")
        write_story_sidecar(
            story,
            build_sidecar_payload(story, story.read_text(encoding="utf-8"), agent_acus=12.4),
        )
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "seed")
        moved = sweep_story_done_moves([story], root, _terminal("METH-6"), repo_root=repo)
        target = moved[0][1]
        before = sidecar_path_for(target).read_bytes()

        assert sweep_story_done_moves([target], root, _terminal("METH-6"), repo_root=repo) == []
        assert sidecar_path_for(target).read_bytes() == before


# ---------------------------------------------------------------------------
# Spec-version ties
# ---------------------------------------------------------------------------


class TestSpecVersionTies:
    def test_stamped_spec_version_matches_the_format_doc(self) -> None:
        """A stale stamp silently corrupts cohorts, so the two are tied."""
        doc_version = _frontmatter_value(FORMAT_DOC, "version")

        assert doc_version == STORY_FORMAT_SPEC_VERSION

    def test_story_template_ships_the_current_spec_version(self) -> None:
        """Copying the template must stamp the spec version live at authoring time."""
        template_stamp = _frontmatter_value(STORY_TEMPLATE_DOC, "templated_under")

        assert template_stamp == STORY_FORMAT_SPEC_VERSION

    def test_every_story_template_copy_carries_the_spec_version(self) -> None:
        """Every shipped story-template copy stamps the live spec version (glob-derived)."""
        copies = sorted(
            path.relative_to(REPO_ROOT).as_posix()
            for root in (REPO_ROOT / "methodology", REPO_ROOT / "src")
            for path in root.rglob("*.md")
            if "templates" in path.relative_to(REPO_ROOT).parts
            and re.search(r"^templated_under:", path.read_text(encoding="utf-8"), re.MULTILINE)
        )

        assert copies == [
            "methodology/templates/story.md",
            "src/methodology_framework/templates/seed/loop-smoke.template.md",
            "src/methodology_framework/templates/stories/_template.md",
        ]
        for copy in copies:
            stamp = _frontmatter_value(REPO_ROOT / copy, "templated_under")
            assert stamp == STORY_FORMAT_SPEC_VERSION, copy

    def test_format_doc_changelog_mentions_the_current_version(self) -> None:
        changelog = FORMAT_DOC.read_text(encoding="utf-8").split("---", 2)[1]

        assert f'"{STORY_FORMAT_SPEC_VERSION} (' in changelog

    def test_no_packaged_copy_of_the_format_doc(self) -> None:
        """The packaged copy was retired: a second, untied copy only drifts."""
        copies = sorted((REPO_ROOT / "src").rglob("devin-story-format.md"))

        assert copies == []


def _frontmatter_value(path: Path, field: str) -> str:
    """Return a top-level scalar frontmatter value, unquoted."""
    frontmatter = path.read_text(encoding="utf-8").split("---", 2)[1]
    for line in frontmatter.splitlines():
        if line.startswith(f"{field}:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    raise AssertionError(f"no {field!r} in {path}'s frontmatter")


def test_sidecar_carries_authoring_cost_after_agent_acus(tmp_path: Path) -> None:
    """METH-213: the authoring share sits directly after the implementation cost."""
    story_path = tmp_path / "docs" / "stories" / "stories" / "a-story.md"
    content = STORY_TEMPLATE.format(title="A story", templated_under="1.0.0", key="METH-1")
    payload = build_sidecar_payload(
        story_path, content, agent_acus=10.92, authoring_acus=3.0, authoring_sessions=2
    )
    keys = list(payload)
    at = keys.index("agent_acus")
    assert keys[at : at + 3] == ["agent_acus", "authoring_acus", "authoring_sessions"]
    assert (payload["authoring_acus"], payload["authoring_sessions"]) == (3.0, 2)
    assert payload["schema_version"] == SIDECAR_SCHEMA_VERSION == 1


def test_authoring_cost_defaults_to_null(tmp_path: Path) -> None:
    story_path = tmp_path / "docs" / "stories" / "stories" / "a-story.md"
    content = STORY_TEMPLATE.format(title="A story", templated_under="1.0.0", key="METH-1")
    payload = build_sidecar_payload(story_path, content, agent_acus=1.0)
    assert payload["authoring_acus"] is None
    assert payload["authoring_sessions"] is None
