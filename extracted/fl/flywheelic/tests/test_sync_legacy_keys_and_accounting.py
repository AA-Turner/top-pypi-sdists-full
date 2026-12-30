"""METH-91 — sync hardening: legacy/foreign keys, 404 tolerance, no silent skips.

Three defects, one story:

* ``mode=all`` crashed on a converted adopter (control-tower) because its retired
  stories still carry ``SCRUM-*`` frontmatter and the link prefetch read them
  from the bound project.
* A deleted bound-project ticket could 404 a whole run instead of one story.
* A valid ``jira_key: null`` story rode a green ``since-ref`` run unsynced and
  unmentioned, because the diff window missed it and an empty target set says
  nothing about the stories on disk (control-tower run 32728013014).

The since-ref window itself lives in the reusable workflow; its regression is in
``tests/test_workflows.py``. This module covers the discovery-level half of that
root cause plus the library behavior.
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import frontmatter as fm
import pytest
import requests

from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_discovery import JiraShape
from methodology_framework.jira_sync import (
    SKIP_REASON_CANCELED,
    SKIP_REASON_CLOSED_EPIC,
    SKIP_REASON_OUT_OF_WINDOW,
    ForeignKeyedStory,
    StoryOutcome,
    SyncAction,
    accounting_summary_line,
    build_story_accounting,
    clear_jira_key_in_frontmatter,
    exclude_foreign_keyed_stories,
    is_bound_project_key,
    jira_key_project,
    partition_bound_project_stories,
    prefetch_issue_links,
    rejected_update_failures,
    run_sync_passes,
    sync_story,
    uncreated_null_key_failures,
)
from methodology_framework.story_discovery import get_changed_story_files
from methodology_framework.story_model import DEFAULT_PHASE_REGEX, StoryMeta
from methodology_framework.story_parser import parse_story_file

_REPO_URL = "https://github.com/invoice-cloud/control-tower"
_BOUND_PROJECT = "CTWR"

_TEST_SHAPE = JiraShape(
    project_key=_BOUND_PROJECT,
    cf_story_file="customfield_10073",
    cf_requirement_ids="customfield_10141",
    cf_agent_estimate="customfield_10074",
    status_to_do="10000",
    status_ready_for_agent="10070",
    status_in_progress="10001",
    status_in_review="10002",
    status_waiting="10137",
    status_blocked="10103",
    status_done="10003",
    status_wont_do="10104",
    transition_to_do="11",
    transition_ready_for_agent="2",
    transition_in_progress="21",
    transition_in_review="31",
    transition_blocked="3",
    transition_wont_do="4",
    transition_waiting="5",
    transition_done="41",
    link_type_blocks="10000",
    issue_type_story="10004",
    issue_type_subtask="10002",
    issue_type_epic="10000",
    project_style="company-managed",
)


# ---------------------------------------------------------------------------
# Fixture corpus: the mixed-key set every AC below is asserted against
# ---------------------------------------------------------------------------


def write_story(
    stories_root: Path,
    slug: str,
    *,
    jira_key: str | None,
    subdir: str = "phase1",
    depends_on: list[str] | None = None,
) -> Path:
    """Write a minimal valid story file, keyed or null-keyed."""
    deps = "[" + ", ".join(depends_on or []) + "]"
    text = (
        "---\n"
        f"title: {slug.replace('-', ' ').title()}\n"
        "type: task\n"
        "labels: [phase1]\n"
        "requirements: [REQ-1]\n"
        f"depends_on: {deps}\n"
        "parent: null\n"
        "tasks: []\n"
        "estimate: 4h\n"
        f"jira_key: {'null' if jira_key is None else jira_key}\n"
        "---\n\n"
        f"# {slug}\n"
    )
    directory = stories_root / subdir
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slug}.md"
    path.write_text(text, encoding="utf-8")
    return path


def mixed_key_corpus(tmp_path: Path) -> dict[str, StoryMeta]:
    """The METH-91 fixture set: a legacy-keyed, a bound-keyed and a null-keyed story.

    Mirrors what a converted adopter actually looks like on disk — historical
    stories still bearing the project key they were filed under, alongside
    current work in the bound project and a freshly authored story with no
    ticket yet.
    """
    stories_root = tmp_path / "docs" / "stories"
    paths = {
        "legacy-scrum-story": write_story(
            stories_root, "legacy-scrum-story", jira_key="SCRUM-69", subdir="done"
        ),
        "bound-project-story": write_story(
            stories_root, "bound-project-story", jira_key=f"{_BOUND_PROJECT}-12"
        ),
        "brand-new-story": write_story(stories_root, "brand-new-story", jira_key=None),
    }
    return {slug: parse_story_file(path) for slug, path in paths.items()}


def make_client(*, dry_run: bool = False) -> MagicMock:
    client = MagicMock(spec=JiraClient)
    client.dry_run = dry_run
    client.project_key = _BOUND_PROJECT
    client.get_issue_links.return_value = []
    client.get_existing_links.return_value = []
    client.search_by_story_file_url.return_value = None
    client.create_issue.return_value = {"key": f"{_BOUND_PROJECT}-99"}
    client.get_issue_status.return_value = _TEST_SHAPE.status_to_do
    return client


def http_error(status: int) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(f"{status}", response=response)


# ---------------------------------------------------------------------------
# AC1 — foreign-key filtering
# ---------------------------------------------------------------------------


class TestForeignKeyFiltering:
    """Sync passes operate only on null or bound-project keys."""

    @pytest.mark.parametrize(
        ("jira_key", "expected"),
        [
            (None, True),
            ("", True),
            (f"{_BOUND_PROJECT}-1", True),
            (f"{_BOUND_PROJECT}-12345", True),
            ("SCRUM-69", False),
            ("METH-91", False),
            # A prefix match is not a project match: CTWRX is another project.
            ("CTWRX-4", False),
            # Not key-shaped at all — no project can be attributed, so no call.
            ("not-a-key", False),
            ("CTWR-", False),
        ],
    )
    def test_bound_project_key_predicate(self, jira_key: str | None, expected: bool) -> None:
        assert is_bound_project_key(jira_key, _BOUND_PROJECT) is expected

    def test_jira_key_project_extracts_prefix(self) -> None:
        assert jira_key_project("SCRUM-69") == "SCRUM"
        assert jira_key_project("  CTWR-12 ") == "CTWR"
        assert jira_key_project("garbage") is None

    def test_partition_splits_the_mixed_fixture_set(self, tmp_path: Path) -> None:
        corpus = mixed_key_corpus(tmp_path)

        bound, foreign = partition_bound_project_stories(list(corpus.values()), _BOUND_PROJECT)

        assert {s.slug for s in bound} == {"bound-project-story", "brand-new-story"}
        assert [f.slug for f in foreign] == ["legacy-scrum-story"]
        assert foreign[0].reason == "foreign project key SCRUM-69, bound project CTWR"
        assert foreign[0].path == corpus["legacy-scrum-story"].path

    def test_foreign_story_is_logged_once_with_its_reason(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        corpus = mixed_key_corpus(tmp_path)
        actions: list[SyncAction] = []

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_sync"):
            exclude_foreign_keyed_stories(list(corpus.values()), _BOUND_PROJECT, actions)

        skip_lines = [
            record.getMessage()
            for record in caplog.records
            if "foreign project key" in record.getMessage()
        ]
        assert len(skip_lines) == 1
        assert "skipped: foreign project key SCRUM-69, bound project CTWR" in skip_lines[0]
        assert str(corpus["legacy-scrum-story"].path) in skip_lines[0]
        assert [(a.action, a.jira_key) for a in actions] == [("skipped", "SCRUM-69")]

    def test_no_remote_call_is_issued_for_a_foreign_key(self, tmp_path: Path) -> None:
        """The regression: link prefetch used to read SCRUM-69 from CTWR and 404."""
        corpus = mixed_key_corpus(tmp_path)
        client = make_client()
        actions: list[SyncAction] = []

        run_sync_passes(
            list(corpus.values()),
            dict(corpus),
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            tmp_path,
            tmp_path / "docs" / "stories",
            DEFAULT_PHASE_REGEX,
            project_key=_BOUND_PROJECT,
        )

        called_keys = [
            str(call.args[0])
            for method in (
                client.get_issue_links,
                client.update_issue,
                client.get_issue_status,
                client.transition_issue,
                client.set_issue_parent,
                client.add_comment,
            )
            for call in method.call_args_list
        ]
        assert called_keys, "sanity: the bound-project story must still be synced"
        assert not [key for key in called_keys if key.startswith("SCRUM-")]
        assert any(key == f"{_BOUND_PROJECT}-12" for key in called_keys)

    def test_malformed_key_is_reported_as_such(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "typo-key", jira_key="CTWR-")
        )

        _bound, foreign = partition_bound_project_stories([story], _BOUND_PROJECT)

        assert foreign[0].reason == "malformed jira key 'CTWR-', bound project CTWR"


# ---------------------------------------------------------------------------
# AC2 — 404 tolerance on bound-project keys
# ---------------------------------------------------------------------------


class Test404ToleranceOnBoundKeys:
    """A deleted bound-project ticket costs one story, never the run."""

    def test_prefetch_404_warns_with_the_story_path_and_continues(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        deleted = parse_story_file(
            write_story(stories_root, "deleted-ticket-story", jira_key=f"{_BOUND_PROJECT}-7")
        )
        alive = parse_story_file(
            write_story(stories_root, "live-story", jira_key=f"{_BOUND_PROJECT}-8")
        )
        client = make_client()
        client.get_issue_links.side_effect = lambda key: (
            _raise(http_error(404)) if key == f"{_BOUND_PROJECT}-7" else []
        )
        actions: list[SyncAction] = []

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_sync"):
            prefetch = prefetch_issue_links(client, [deleted, alive], actions)

        assert prefetch == {f"{_BOUND_PROJECT}-7": [], f"{_BOUND_PROJECT}-8": []}
        warning = next(r.getMessage() for r in caplog.records if "404" in r.getMessage())
        assert str(deleted.path) in warning
        assert "--null-stale-keys" in warning
        # Default is warn-only: the frontmatter key is untouched.
        assert fm.load(str(deleted.path)).metadata["jira_key"] == f"{_BOUND_PROJECT}-7"
        assert [a.action for a in actions] == []

    def test_non_404_http_error_still_raises(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "boom", jira_key=f"{_BOUND_PROJECT}-9")
        )
        client = make_client()
        client.get_issue_links.side_effect = http_error(500)

        with pytest.raises(requests.HTTPError):
            prefetch_issue_links(client, [story])

    def test_null_stale_keys_flag_clears_the_key(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "stale", jira_key=f"{_BOUND_PROJECT}-7")
        )
        client = make_client()
        client.get_issue_links.side_effect = http_error(404)
        actions: list[SyncAction] = []

        prefetch_issue_links(client, [story], actions, null_stale_keys=True)

        assert fm.load(str(story.path)).metadata["jira_key"] is None
        assert [a.action for a in actions] == ["stale_key_nulled"]

    def test_clear_jira_key_preserves_the_rest_of_the_frontmatter(self, tmp_path: Path) -> None:
        path = write_story(
            tmp_path / "docs" / "stories", "keeps-fields", jira_key=f"{_BOUND_PROJECT}-7"
        )

        clear_jira_key_in_frontmatter(path)

        metadata = fm.load(str(path)).metadata
        assert metadata["jira_key"] is None
        assert metadata["estimate"] == "4h"
        assert metadata["title"] == "Keeps Fields"


def _raise(exc: Exception) -> None:
    raise exc


# ---------------------------------------------------------------------------
# AC3 — no silent skips: per-story accounting, summary line, mode=all failure
# ---------------------------------------------------------------------------


class TestStoryAccounting:
    """Every discovered story carries exactly one category and reason."""

    def _corpus(self, tmp_path: Path) -> dict[str, StoryMeta]:
        return mixed_key_corpus(tmp_path)

    def test_every_discovered_story_is_accounted_for(self, tmp_path: Path) -> None:
        corpus = self._corpus(tmp_path)
        actions = [
            SyncAction(action="create", slug="brand-new-story", details={}),
            SyncAction(
                action="update", slug="bound-project-story", jira_key=f"{_BOUND_PROJECT}-12"
            ),
        ]
        foreign = [
            ForeignKeyedStory(
                slug="legacy-scrum-story",
                jira_key="SCRUM-69",
                path=corpus["legacy-scrum-story"].path,
                reason="foreign project key SCRUM-69, bound project CTWR",
            )
        ]

        outcomes = build_story_accounting(
            corpus,
            {"bound-project-story", "brand-new-story"},
            actions,
            foreign,
            all_mode=True,
        )

        assert {o.slug for o in outcomes} == set(corpus)
        by_slug = {o.slug: o for o in outcomes}
        assert by_slug["brand-new-story"].category == "created"
        assert by_slug["bound-project-story"].category == "updated"
        assert by_slug["legacy-scrum-story"].category == "skipped"
        assert by_slug["legacy-scrum-story"].reason.startswith("foreign project key SCRUM-69")

    def test_unchanged_and_explicit_skip_categories(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        untouched = parse_story_file(
            write_story(stories_root, "untouched", jira_key=f"{_BOUND_PROJECT}-3")
        )
        closed_epic_member = parse_story_file(
            write_story(stories_root, "in-closed-epic", jira_key=f"{_BOUND_PROJECT}-4")
        )
        corpus = {untouched.slug: untouched, closed_epic_member.slug: closed_epic_member}

        outcomes = build_story_accounting(corpus, {"untouched"}, [], [], all_mode=True)

        by_slug = {o.slug: o for o in outcomes}
        assert by_slug["untouched"].category == "unchanged"
        assert by_slug["in-closed-epic"].category == "skipped"
        assert by_slug["in-closed-epic"].reason == SKIP_REASON_CLOSED_EPIC

    def test_since_ref_mode_states_the_window_as_the_skip_reason(self, tmp_path: Path) -> None:
        """The control-tower silence, made explicit: out-of-window is a stated reason."""
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "missed-by-window", jira_key=None)
        )

        outcomes = build_story_accounting({story.slug: story}, set(), [], [], all_mode=False)

        assert outcomes[0].category == "skipped"
        assert outcomes[0].reason == SKIP_REASON_OUT_OF_WINDOW
        assert "skipped: not in the since-ref diff window" in outcomes[0].line

    def test_canceled_story_carries_the_canceled_reason(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        path = write_story(stories_root, "canceled-one", jira_key=None)
        canceled = path.rename(path.with_name(f"_{path.name}"))
        story = parse_story_file(canceled)

        outcomes = build_story_accounting({story.slug: story}, {story.slug}, [], [], all_mode=True)

        assert outcomes[0].reason == SKIP_REASON_CANCELED
        # An explicit skip reason, so it is NOT a mode=all failure.
        assert uncreated_null_key_failures(outcomes) == []

    def test_update_skipped_action_surfaces_its_reason(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "stale-key", jira_key=f"{_BOUND_PROJECT}-7")
        )
        actions = [
            SyncAction(
                action="update_skipped",
                slug="stale-key",
                jira_key=f"{_BOUND_PROJECT}-7",
                details={"reason": "http_404_not_accessible"},
            )
        ]

        outcomes = build_story_accounting(
            {story.slug: story}, {story.slug}, actions, [], all_mode=True
        )

        assert outcomes[0].category == "skipped"
        assert outcomes[0].reason == "http_404_not_accessible"

    def test_summary_line_totals_every_category(self) -> None:
        outcomes = [
            StoryOutcome(slug="a", path=Path("a.md"), category="created"),
            StoryOutcome(slug="b", path=Path("b.md"), category="updated"),
            StoryOutcome(slug="c", path=Path("c.md"), category="updated"),
            StoryOutcome(slug="d", path=Path("d.md"), category="unchanged"),
            StoryOutcome(slug="e", path=Path("e.md"), category="skipped", reason="why"),
        ]

        assert accounting_summary_line(outcomes) == (
            "Story accounting: 5 discovered — 1 created, 2 updated, 1 unchanged, 1 skipped"
        )

    def test_uncreated_null_keyed_story_is_a_failure(self, tmp_path: Path) -> None:
        """A null-keyed story that was neither created nor explicitly skipped."""
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "should-have-been-created", jira_key=None)
        )

        outcomes = build_story_accounting({story.slug: story}, {story.slug}, [], [], all_mode=True)

        failures = uncreated_null_key_failures(outcomes)
        assert [f.slug for f in failures] == ["should-have-been-created"]
        assert failures[0].category == "unchanged"

    def test_created_and_keyed_stories_are_not_failures(self, tmp_path: Path) -> None:
        corpus = self._corpus(tmp_path)
        actions = [SyncAction(action="create", slug="brand-new-story", details={})]

        outcomes = build_story_accounting(
            corpus,
            {"bound-project-story", "brand-new-story"},
            actions,
            [
                ForeignKeyedStory(
                    slug="legacy-scrum-story",
                    jira_key="SCRUM-69",
                    path=corpus["legacy-scrum-story"].path,
                    reason="foreign project key SCRUM-69, bound project CTWR",
                )
            ],
            all_mode=True,
        )

        assert uncreated_null_key_failures(outcomes) == []


# ---------------------------------------------------------------------------
# AC4 — since-ref root cause, at the discovery level
# ---------------------------------------------------------------------------


class TestSinceRefMultiCommitWindow:
    """control-tower run 32728013014: the story was added in a non-tip commit."""

    @staticmethod
    def _commit(repo: Path, message: str) -> str:
        subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=str(repo), check=True)
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _push_of_three_commits(self, tmp_path: Path) -> tuple[Path, str]:
        """Rebuild the push: docs commit, story commit, then a docs-only tip.

        Returns ``(repo, before_sha)`` where ``before_sha`` is the pre-push tip
        the pushed range starts from.
        """
        repo = tmp_path
        subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"], cwd=str(repo), check=True
        )
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo), check=True)
        (repo / "README.md").write_text("seed\n", encoding="utf-8")
        before_sha = self._commit(repo, "seed")

        (repo / "docs").mkdir(exist_ok=True)
        (repo / "docs" / "design.md").write_text("design\n", encoding="utf-8")
        self._commit(repo, "docs: design notes")

        write_story(
            repo / "docs" / "stories",
            "rollback-policy-vocabulary-set-rename",
            jira_key=None,
            subdir="release-composition-round-3",
        )
        self._commit(repo, "docs(stories): add rollback policy story")

        (repo / "docs" / "backstage.md").write_text("backstage\n", encoding="utf-8")
        self._commit(repo, "docs: backstage")
        return repo, before_sha

    def test_head_tilde_1_window_misses_the_story(self, tmp_path: Path) -> None:
        """The defect, pinned: the tip-commit window sees no story files at all."""
        repo, _before = self._push_of_three_commits(tmp_path)

        assert get_changed_story_files("HEAD~1", repo, "docs/stories") == []

    def test_pushed_range_window_finds_the_story(self, tmp_path: Path) -> None:
        repo, before = self._push_of_three_commits(tmp_path)

        changed = get_changed_story_files(before, repo, "docs/stories")

        assert [p.name for p in changed] == ["rollback-policy-vocabulary-set-rename.md"]


# ---------------------------------------------------------------------------
# AC5 — smoke coverage over a mixed-key corpus, end to end through main()
# ---------------------------------------------------------------------------


class TestMixedKeyCorpusSmoke:
    """``mode=all`` over legacy-keyed + bound-keyed + null-keyed stories.

    Driven through the real ``main()`` in dry-run, so the whole orchestration
    runs (discovery, filtering, both sync passes, reconcile, accounting) with no
    Jira traffic. The fixtures live here rather than in ``docs/stories/`` because
    the smoke lane syncs this repo's live corpus against the real METH project —
    a legacy-keyed fixture story there would file or mutate real tickets.
    """

    def _run_all(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        extra_argv: list[str] | None = None,
    ) -> int:
        from methodology_framework.sync_stories_to_jira import main

        monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
        monkeypatch.chdir(tmp_path)
        argv = ["--project-key", _BOUND_PROJECT, "--all", "--dry-run", *(extra_argv or [])]

        with (
            patch(
                "methodology_framework.jira_auth._exchange_jira_oauth_client_credentials",
                return_value="fake-token",
            ),
            patch("methodology_framework.sync_stories_to_jira.execute_writeback"),
            patch(
                "methodology_framework.sync_stories_to_jira._resolve_repo_url",
                return_value=_REPO_URL,
            ),
        ):
            return main(argv)

    def test_mode_all_completes_and_prints_the_accounting_line(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The control-tower crash-then-silence, in one run: completes, accounts."""
        mixed_key_corpus(tmp_path)

        result = self._run_all(tmp_path, monkeypatch)

        out = capsys.readouterr().out
        assert result == 0
        assert "Story accounting: 3 discovered" in out
        assert "1 skipped" in out
        # Every fixture story names itself and its outcome.
        assert "legacy-scrum-story [SCRUM-69] — skipped: foreign project key SCRUM-69" in out
        assert "brand-new-story" in out
        assert "bound-project-story" in out

    def test_mode_all_fails_when_a_null_keyed_story_is_not_created(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The exact control-tower outcome, now a failure instead of a green run."""
        mixed_key_corpus(tmp_path)

        with patch("methodology_framework.sync_stories_to_jira.run_sync_passes", return_value=[]):
            result = self._run_all(tmp_path, monkeypatch)

        out = capsys.readouterr().out
        assert result == 1
        assert "brand-new-story" in out
        assert "Story accounting: 3 discovered" in out


class TestUnparseableStoryInTargetSet:
    """METH-135 — one unparseable story file costs itself, not the run.

    The corpus pass already skips a file whose frontmatter does not parse; the
    target-set loop used to hit the same file and ``return 1`` before any other
    story synced. Driven through the same ``main()`` harness as the smoke class.
    """

    _run_all = TestMixedKeyCorpusSmoke._run_all

    @staticmethod
    def _write_broken_title(tmp_path: Path) -> Path:
        # The control-tower shape: an unquoted title whose ``: `` YAML reads as a
        # nested mapping, raising ScannerError.
        path = tmp_path / "docs" / "stories" / "broken-title.md"
        path.write_text(
            "---\n"
            "title: Publish the API image via `environment: build`\n"
            "type: task\n"
            "labels: [phase1]\n"
            "requirements: [REQ-1]\n"
            "depends_on: []\n"
            "parent: null\n"
            "tasks: []\n"
            "estimate: 4h\n"
            "jira_key: null\n"
            "---\n\n"
            "# broken-title\n",
            encoding="utf-8",
        )
        return path

    def test_unparseable_story_is_skipped_and_the_run_accounts_then_fails(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        mixed_key_corpus(tmp_path)
        self._write_broken_title(tmp_path)

        with caplog.at_level(logging.INFO):
            result = self._run_all(tmp_path, monkeypatch)

        captured = capsys.readouterr()
        output = captured.out + captured.err + caplog.text
        assert result == 1
        # The broken file never became a StoryMeta, so it is not a discovered story.
        assert "Story accounting: 3 discovered" in output
        assert "brand-new-story" in output
        assert "bound-project-story" in output
        assert "1 story file(s) could not be parsed and were skipped — failing the run:" in output
        assert "broken-title.md: mapping values are not allowed here" in output
        assert "story file could not be parsed (skipped, run fails)" in output

    def test_a_fully_parseable_corpus_reports_no_parse_failures(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        mixed_key_corpus(tmp_path)

        with caplog.at_level(logging.INFO):
            result = self._run_all(tmp_path, monkeypatch)

        captured = capsys.readouterr()
        output = captured.out + captured.err + caplog.text
        assert result == 0
        assert "Story accounting: 3 discovered" in output
        assert "could not be parsed" not in output


class TestOutlineStoryAccounting:
    @staticmethod
    def _run_all(
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        client: MagicMock,
        writeback: MagicMock,
    ) -> int:
        from methodology_framework import sync_stories_to_jira as sync

        monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
        monkeypatch.chdir(tmp_path)
        client.session = MagicMock()
        client.base_url = "https://example.atlassian.net"
        with (
            patch(
                "methodology_framework.jira_auth._exchange_jira_oauth_client_credentials",
                return_value="fake-token",
            ),
            patch.object(sync, "JiraClient", return_value=client),
            patch.object(sync, "discover_jira_shape", return_value=_TEST_SHAPE),
            patch.object(sync, "execute_writeback", writeback),
        ):
            return sync.main(["--project-key", _BOUND_PROJECT, "--all", "--repo-url", _REPO_URL])

    def test_mixed_run_writes_back_finished_story_before_reporting_all_outlines(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        finished = write_story(stories_root, "finished", jira_key=None)
        outlines = []
        for stage in ("outline", "null", "invalid"):
            path = write_story(stories_root, f"draft-{stage}", jira_key=None)
            original = path.read_text(encoding="utf-8")
            path.write_text(
                original.replace("---\n", f"---\nauthoring_stage: {stage}\n", 1),
                encoding="utf-8",
            )
            outlines.append(path)

        def check_writeback(**_: object) -> None:
            assert parse_story_file(finished).jira_key == f"{_BOUND_PROJECT}-99"
            assert "authoring_stage" not in caplog.text

        client = make_client()
        writeback = MagicMock(side_effect=check_writeback)
        assert self._run_all(tmp_path, monkeypatch, client, writeback) == 1

        client.create_issue.assert_called_once()
        assert client.create_issue.call_args.args[0]["summary"] == "Finished"
        writeback.assert_called_once()
        for path in outlines:
            assert parse_story_file(path).jira_key is None
            assert path.relative_to(tmp_path).as_posix() in caplog.text
        assert "3 outline story file(s)" in caplog.text

    def test_first_run_after_field_removal_files_story(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        path = write_story(tmp_path / "docs" / "stories", "now-finished", jira_key=None)
        finished = path.read_text(encoding="utf-8")
        path.write_text(
            finished.replace("---\n", "---\nauthoring_stage: outline\n", 1), encoding="utf-8"
        )
        client = make_client()
        writeback = MagicMock()

        assert self._run_all(tmp_path, monkeypatch, client, writeback) == 1
        client.create_issue.assert_not_called()
        assert parse_story_file(path).jira_key is None

        path.write_text(finished, encoding="utf-8")
        caplog.clear()
        assert self._run_all(tmp_path, monkeypatch, client, writeback) == 0
        client.create_issue.assert_called_once()
        assert parse_story_file(path).jira_key == f"{_BOUND_PROJECT}-99"
        assert "outline story file(s)" not in caplog.text


# ---------------------------------------------------------------------------
# METH-129 — a rejected UPDATE skips one story, fails the run
# ---------------------------------------------------------------------------


class TestUpdateRejectedWith4xx:
    """A non-404 4xx on UPDATE costs one story and a non-zero exit, not the run.

    Jira rejects an oversize description with a 400; that used to propagate out
    of ``sync_story`` and abort every story left in the window.
    """

    def _sync(
        self,
        story: StoryMeta,
        client: MagicMock,
        actions: list[SyncAction],
        tmp_path: Path,
    ) -> str | None:
        return sync_story(
            story,
            {story.slug: story},
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            tmp_path,
            tmp_path / "docs" / "stories",
            DEFAULT_PHASE_REGEX,
            deferred_transitions=[],
        )

    def test_400_keeps_the_key_records_the_reason_and_continues(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "rejected", jira_key=f"{_BOUND_PROJECT}-7")
        )
        client = make_client()
        client.update_issue.side_effect = http_error(400)
        actions: list[SyncAction] = []

        with caplog.at_level(logging.ERROR, logger="methodology_framework.jira_sync"):
            key = self._sync(story, client, actions, tmp_path)

        assert key == f"{_BOUND_PROJECT}-7"
        skipped = next(a for a in actions if a.action == "update_skipped")
        assert skipped.jira_key == f"{_BOUND_PROJECT}-7"
        assert skipped.details["reason"] == "http_400_rejected"
        assert skipped.details["remediation"] == (
            "see the logged Jira error body; the story file is unchanged"
        )
        # The rejection is isolated: no transition, no link reconcile, no rewrite.
        client.transition_issue.assert_not_called()
        client.create_issue_link.assert_not_called()
        assert fm.load(str(story.path)).metadata["jira_key"] == f"{_BOUND_PROJECT}-7"
        error = next(r.getMessage() for r in caplog.records if "400" in r.getMessage())
        assert "rejected" in error
        assert f"{_BOUND_PROJECT}-7" in error
        assert "rejected" in error

    def test_500_on_update_still_raises(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(
                tmp_path / "docs" / "stories", "server-boom", jira_key=f"{_BOUND_PROJECT}-8"
            )
        )
        client = make_client()
        client.update_issue.side_effect = http_error(500)

        with pytest.raises(requests.HTTPError):
            self._sync(story, client, [], tmp_path)

    def test_rejected_update_is_a_skipped_outcome_with_its_reason(self, tmp_path: Path) -> None:
        story = parse_story_file(
            write_story(tmp_path / "docs" / "stories", "rejected", jira_key=f"{_BOUND_PROJECT}-7")
        )
        actions = [
            SyncAction(
                action="update_skipped",
                slug="rejected",
                jira_key=f"{_BOUND_PROJECT}-7",
                details={"reason": "http_400_rejected"},
            )
        ]

        outcomes = build_story_accounting(
            {story.slug: story}, {story.slug}, actions, [], all_mode=True
        )

        assert outcomes[0].category == "skipped"
        assert outcomes[0].reason == "http_400_rejected"

    def test_one_rejected_story_does_not_stop_the_others_and_fails_the_run(
        self, tmp_path: Path
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        rejected = parse_story_file(
            write_story(stories_root, "rejected", jira_key=f"{_BOUND_PROJECT}-7")
        )
        clean = parse_story_file(
            write_story(stories_root, "clean", jira_key=f"{_BOUND_PROJECT}-8")
        )
        client = make_client()
        client.update_issue.side_effect = lambda key, _fields: (
            _raise(http_error(400)) if key == f"{_BOUND_PROJECT}-7" else None
        )
        actions: list[SyncAction] = []

        run_sync_passes(
            [rejected, clean],
            {rejected.slug: rejected, clean.slug: clean},
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            tmp_path,
            stories_root,
            DEFAULT_PHASE_REGEX,
            project_key=_BOUND_PROJECT,
        )

        updated_keys = [call.args[0] for call in client.update_issue.call_args_list]
        assert updated_keys == [f"{_BOUND_PROJECT}-7", f"{_BOUND_PROJECT}-8"]
        failures = rejected_update_failures(actions)
        assert [f.jira_key for f in failures] == [f"{_BOUND_PROJECT}-7"]

    def test_404_run_keeps_todays_behavior(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        stale = parse_story_file(
            write_story(stories_root, "stale", jira_key=f"{_BOUND_PROJECT}-7")
        )
        clean = parse_story_file(
            write_story(stories_root, "clean", jira_key=f"{_BOUND_PROJECT}-8")
        )
        client = make_client()
        client.update_issue.side_effect = lambda key, _fields: (
            _raise(http_error(404)) if key == f"{_BOUND_PROJECT}-7" else None
        )
        actions: list[SyncAction] = []

        run_sync_passes(
            [stale, clean],
            {stale.slug: stale, clean.slug: clean},
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            tmp_path,
            stories_root,
            DEFAULT_PHASE_REGEX,
            project_key=_BOUND_PROJECT,
        )

        reasons = [a.details.get("reason") for a in actions if a.action == "update_skipped"]
        assert reasons == ["http_404_not_accessible"]
        # The 404 reason is not a rejected update, so it does not fail the run.
        assert rejected_update_failures(actions) == []
