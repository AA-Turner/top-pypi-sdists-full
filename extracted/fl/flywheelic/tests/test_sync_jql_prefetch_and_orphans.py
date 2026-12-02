"""Tests for the sync hardening batch (METH-83).

Three behaviors land here:

- **JQL status prefetch** — one paginated project-wide search replaces the per-story and
  per-dependency ``/issue/{key}?fields=status`` GETs, so an ``--all`` pass costs
  O(pages) reads instead of O(stories + deps). The parity tests pin that *which*
  transitions fire is unchanged; the call-count tests pin that the reads are gone.
- **Raw Jira keys in ``depends_on``** — a value shaped like a Jira key is the key, with
  no story-file lookup, so a story can depend on a ticket that has no file here.
- **Dual-ticket orphan retirement** — a ticket whose sync-written Story File link points
  at a story whose ``jira_key`` names a different ticket is a duplicate and is retired
  to Won't Do, judged only by that linkage (never by title similarity).
"""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_discovery import JiraShape
from methodology_framework.jira_fields import is_jira_key, resolve_slug_to_key
from methodology_framework.jira_sync import (
    ALREADY_IN_TARGET,
    IN_FLIGHT,
    OrphanTicket,
    StatusIndex,
    SyncAction,
    desired_dependency_links,
    detect_dual_ticket_orphans,
    determine_transition,
    retire_dual_ticket_orphans,
    run_sync_passes,
)
from methodology_framework.story_model import DEFAULT_PHASE_REGEX, StoryMeta

_SYNC_MOD = "methodology_framework.jira_sync"

_TEST_SHAPE = JiraShape(
    project_key="METH",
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

_REPO_URL = "https://github.com/invoice-cloud/Flywheel"
_REPO_ROOT = Path("/fake")
_STORIES_DIR = _REPO_ROOT / "docs" / "stories"


def _story(
    slug: str,
    *,
    jira_key: str | None = None,
    depends_on: list[str] | None = None,
    labels: list[str] | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=_STORIES_DIR / "stories" / f"{slug}.md",
        title=slug.replace("-", " ").title(),
        story_type="task",
        labels=labels or [],
        requirements=["REQ-1"],
        depends_on=depends_on or [],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="Body",
    )


def _story_url(story: StoryMeta) -> str:
    return f"{_REPO_URL}/blob/main/{story.path.relative_to(_REPO_ROOT).as_posix()}"


def _client(status_map: dict[str, str] | None = None, *, dry_run: bool = False) -> MagicMock:
    mc = MagicMock(spec=JiraClient)
    mc.dry_run = dry_run
    mc.project_key = "METH"
    mc.shape = _TEST_SHAPE
    mc.get_issue_status.side_effect = lambda key: (status_map or {}).get(
        key, _TEST_SHAPE.status_to_do
    )
    return mc


def _index(statuses: dict[str, str], *, client: MagicMock | None = None) -> StatusIndex:
    return StatusIndex(statuses=dict(statuses), client=client)


# ---------------------------------------------------------------------------
# Client-level bulk read
# ---------------------------------------------------------------------------


class TestSearchProjectIssueStates:
    """The one bulk read the whole prefetch is built on."""

    def _real_client(self, *, dry_run: bool = False) -> JiraClient:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="METH",
            oauth_access_token="fake-token",
            dry_run=dry_run,
        )
        client.shape = _TEST_SHAPE
        return client

    def test_queries_whole_project_for_status_and_story_file(self) -> None:
        client = self._real_client()
        with patch.object(client, "_post", return_value={"issues": [], "isLast": True}) as post:
            assert client.search_project_issue_states() == []

        path, body = post.call_args.args
        assert path == "/search/jql"
        # Project-wide and unfiltered by status: the transition rules key off protected
        # and in-flight statuses too, so a status-filtered index would change behavior.
        assert body["jql"] == "project = METH"
        assert body["fields"] == ["status", _TEST_SHAPE.cf_story_file]

    def test_returns_key_status_and_story_file_triples(self) -> None:
        client = self._real_client()
        cf = _TEST_SHAPE.cf_story_file
        page = {
            "issues": [
                {"key": "METH-1", "fields": {"status": {"id": "10003"}, cf: "https://x/a.md"}},
                {"key": "METH-2", "fields": {"status": {"id": "10070"}, cf: None}},
            ],
            "isLast": True,
        }
        with patch.object(client, "_post", return_value=page):
            assert client.search_project_issue_states() == [
                ("METH-1", "10003", "https://x/a.md"),
                ("METH-2", "10070", None),
            ]

    def test_paginates_until_is_last(self) -> None:
        client = self._real_client()
        page1 = {
            "issues": [{"key": "METH-1", "fields": {"status": {"id": "10000"}}}],
            "nextPageToken": "tok",
            "isLast": False,
        }
        page2 = {
            "issues": [{"key": "METH-2", "fields": {"status": {"id": "10003"}}}],
            "isLast": True,
        }
        with patch.object(client, "_post", side_effect=[page1, page2]) as post:
            result = client.search_project_issue_states(page_size=1)

        assert [key for key, _, _ in result] == ["METH-1", "METH-2"]
        assert post.call_count == 2
        assert post.call_args_list[0].args[1]["maxResults"] == 1
        assert "nextPageToken" not in post.call_args_list[0].args[1]
        assert post.call_args_list[1].args[1]["nextPageToken"] == "tok"

    def test_stops_when_token_absent_even_if_is_last_missing(self) -> None:
        client = self._real_client()
        page = {"issues": [{"key": "METH-1", "fields": {"status": {"id": "10000"}}}]}
        with patch.object(client, "_post", return_value=page) as post:
            assert len(client.search_project_issue_states()) == 1
        assert post.call_count == 1

    def test_issue_without_status_is_skipped(self) -> None:
        client = self._real_client()
        page = {
            "issues": [
                {"key": "METH-1", "fields": {}},
                {"key": "METH-2", "fields": {"status": {"id": "10000"}}},
            ],
            "isLast": True,
        }
        with patch.object(client, "_post", return_value=page):
            assert [key for key, _, _ in client.search_project_issue_states()] == ["METH-2"]

    def test_dry_run_issues_no_request(self) -> None:
        client = self._real_client(dry_run=True)
        with patch.object(client, "_post") as post:
            assert client.search_project_issue_states() == []
        post.assert_not_called()


class TestStatusIndex:
    """The in-memory status map every status decision now reads from."""

    def test_prefetch_fills_statuses_and_story_file_urls(self) -> None:
        client = _client()
        client.search_project_issue_states.return_value = [
            ("METH-1", "10003", "https://x/a.md"),
            ("METH-2", "10070", None),
        ]
        index = StatusIndex.prefetch(client)

        assert index.statuses == {"METH-1": "10003", "METH-2": "10070"}
        assert index.story_file_urls == {"METH-1": "https://x/a.md", "METH-2": None}
        client.search_project_issue_states.assert_called_once()

    def test_prefetched_lookup_issues_no_per_key_get(self) -> None:
        client = _client()
        client.search_project_issue_states.return_value = [("METH-1", "10003", None)]
        index = StatusIndex.prefetch(client)

        assert index.status_of("METH-1") == "10003"
        client.get_issue_status.assert_not_called()
        assert index.fallback_reads == 0

    def test_unknown_key_falls_back_to_one_memoized_get(self) -> None:
        """A raw-key dependency in another project is not in the prefetch."""
        client = _client({"OTHER-9": _TEST_SHAPE.status_done})
        index = _index({"METH-1": "10000"}, client=client)

        assert index.status_of("OTHER-9") == _TEST_SHAPE.status_done
        assert index.status_of("OTHER-9") == _TEST_SHAPE.status_done
        assert client.get_issue_status.call_count == 1
        assert index.fallback_reads == 1

    def test_unreadable_key_degrades_to_unknown(self, caplog: pytest.LogCaptureFixture) -> None:
        client = _client()
        client.get_issue_status.side_effect = requests.HTTPError("404")
        index = _index({}, client=client)

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            assert index.status_of("OTHER-9") is None
        assert "Treating it as unknown" in caplog.text
        assert index.fallback_reads == 0

    def test_dry_run_and_clientless_lookups_read_nothing(self) -> None:
        dry_client = _client(dry_run=True)
        assert _index({}, client=dry_client).status_of("METH-9") is None
        dry_client.get_issue_status.assert_not_called()
        assert _index({}).status_of("METH-9") is None


# ---------------------------------------------------------------------------
# Transition parity + read-cost
# ---------------------------------------------------------------------------


class TestTransitionParity:
    """The prefetch is a read-path change only: the same transitions still fire."""

    @pytest.mark.parametrize(
        "current_status",
        [
            _TEST_SHAPE.status_to_do,
            _TEST_SHAPE.status_ready_for_agent,
            _TEST_SHAPE.status_waiting,
            _TEST_SHAPE.status_in_progress,
            _TEST_SHAPE.status_in_review,
            _TEST_SHAPE.status_done,
            _TEST_SHAPE.status_wont_do,
            _TEST_SHAPE.status_blocked,
        ],
    )
    @pytest.mark.parametrize("dep_status", [_TEST_SHAPE.status_done, _TEST_SHAPE.status_to_do])
    @pytest.mark.parametrize("labels", [[], ["manual-gate"]])
    @pytest.mark.parametrize("depends_on", [[], ["blocker"], ["missing-story"]])
    def test_index_path_matches_client_read_path(
        self,
        current_status: str,
        dep_status: str,
        labels: list[str],
        depends_on: list[str],
    ) -> None:
        story = _story("subject", jira_key="METH-1", depends_on=depends_on, labels=labels)
        all_stories = {
            "subject": story,
            "blocker": _story("blocker", jira_key="METH-2"),
        }
        statuses = {"METH-1": current_status, "METH-2": dep_status}

        legacy = determine_transition(story, all_stories, _client(statuses), _TEST_SHAPE)
        prefetched = determine_transition(
            story,
            all_stories,
            _client(statuses),
            _TEST_SHAPE,
            _index(statuses),
        )
        assert prefetched == legacy

    def test_sentinels_and_targets_are_unchanged_on_the_prefetch_path(self) -> None:
        """Spot-pin the actual values so parity cannot pass by both paths breaking."""
        blocker = _story("blocker", jira_key="METH-2")
        cases = [
            (
                _TEST_SHAPE.status_to_do,
                [],
                _TEST_SHAPE.status_done,
                None,
                _TEST_SHAPE.transition_ready_for_agent,
            ),
            (
                _TEST_SHAPE.status_ready_for_agent,
                [],
                _TEST_SHAPE.status_done,
                None,
                ALREADY_IN_TARGET,
            ),
            (_TEST_SHAPE.status_in_progress, [], _TEST_SHAPE.status_done, None, IN_FLIGHT),
            (_TEST_SHAPE.status_done, [], _TEST_SHAPE.status_done, None, None),
            (
                _TEST_SHAPE.status_to_do,
                ["blocker"],
                _TEST_SHAPE.status_to_do,
                None,
                _TEST_SHAPE.transition_waiting,
            ),
            (
                _TEST_SHAPE.status_to_do,
                ["blocker"],
                _TEST_SHAPE.status_done,
                None,
                _TEST_SHAPE.transition_ready_for_agent,
            ),
            (
                _TEST_SHAPE.status_ready_for_agent,
                [],
                _TEST_SHAPE.status_done,
                ["manual-gate"],
                _TEST_SHAPE.transition_to_do,
            ),
        ]
        for current, deps, dep_status, labels, expected in cases:
            story = _story("subject", jira_key="METH-1", depends_on=deps, labels=labels)
            statuses = {"METH-1": current, "METH-2": dep_status}
            assert (
                determine_transition(
                    story,
                    {"subject": story, "blocker": blocker},
                    _client(statuses),
                    _TEST_SHAPE,
                    _index(statuses),
                )
                == expected
            )

    def test_determine_transition_reads_no_status_when_indexed(self) -> None:
        story = _story("subject", jira_key="METH-1", depends_on=["blocker"])
        all_stories = {"subject": story, "blocker": _story("blocker", jira_key="METH-2")}
        client = _client()
        statuses = {"METH-1": _TEST_SHAPE.status_to_do, "METH-2": _TEST_SHAPE.status_done}

        determine_transition(story, all_stories, client, _TEST_SHAPE, _index(statuses))

        client.get_issue_status.assert_not_called()


class TestPrefetchReadCost:
    """O(pages) reads for the whole run, not O(stories + dependencies)."""

    def test_sync_passes_issue_no_per_story_or_per_dependency_status_get(self) -> None:
        stories = [_story(f"story-{i}", jira_key=f"METH-{i}") for i in range(10)]
        # Chain every story onto its predecessor so the legacy path would also pay one
        # dependency read per story.
        for i, story in enumerate(stories[1:], start=1):
            story.depends_on.append(f"story-{i - 1}")
        all_stories = {story.slug: story for story in stories}

        client = _client()
        statuses = {f"METH-{i}": _TEST_SHAPE.status_to_do for i in range(10)}
        client.search_project_issue_states.return_value = [
            (key, status, None) for key, status in statuses.items()
        ]
        index = StatusIndex.prefetch(client)

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.prefetch_issue_links", return_value={}):
            run_sync_passes(
                stories,
                all_stories,
                client,
                actions,
                _TEST_SHAPE,
                _REPO_URL,
                _REPO_ROOT,
                _STORIES_DIR,
                DEFAULT_PHASE_REGEX,
                status_index=index,
            )

        client.get_issue_status.assert_not_called()
        assert client.search_project_issue_states.call_count == 1
        # The reads that remain are writes: one transition per story that needs one.
        assert client.transition_issue.call_count == len(
            [a for a in actions if a.action == "transition"]
        )


class TestCorpusGuardRemoved:
    """The 250-story hard fail existed only to force this refactor; it is gone."""

    def test_constant_is_gone(self) -> None:
        from methodology_framework import sync_stories_to_jira

        assert not hasattr(sync_stories_to_jira, "MAX_STORY_CORPUS")

    def test_corpus_above_the_old_threshold_syncs_clean(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from methodology_framework.sync_stories_to_jira import main

        stories_root = tmp_path / "docs" / "stories" / "stories"
        stories_root.mkdir(parents=True)
        count = 300
        for i in range(count):
            (stories_root / f"story-{i:03d}.md").write_text(
                "---\n"
                f"title: Story {i}\n"
                "type: task\n"
                "labels: [framework]\n"
                "requirements: [REQ-1]\n"
                "depends_on: []\n"
                "parent: null\n"
                "tasks: []\n"
                "estimate: 4h\n"
                f"jira_key: METH-{i}\n"
                "---\n\n"
                f"# Story {i}\n",
                encoding="utf-8",
            )

        client = _client()
        client.session = MagicMock()
        client.base_url = "https://example.atlassian.net"
        client.search_by_story_file_url.return_value = None
        client.get_existing_links.return_value = []
        client.search_waiting_issues_with_story_file.return_value = []
        client.search_project_issue_states.return_value = [
            (f"METH-{i}", _TEST_SHAPE.status_ready_for_agent, None) for i in range(count)
        ]

        monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
        monkeypatch.chdir(tmp_path)

        mod = "methodology_framework.sync_stories_to_jira"
        with (
            patch(
                "methodology_framework.jira_auth._exchange_jira_oauth_client_credentials",
                return_value="fake-token",
            ),
            patch(f"{mod}.JiraClient", return_value=client),
            patch(f"{mod}.discover_jira_shape", return_value=_TEST_SHAPE),
            patch(f"{mod}.execute_writeback"),
            patch(f"{mod}._resolve_repo_url", return_value=_REPO_URL),
            patch(f"{mod}.get_renamed_files", return_value={}),
        ):
            result = main(["--project-key", "METH", "--all"])

        assert result == 0
        # One bulk read for the whole corpus, and not one per-key status GET.
        assert client.search_project_issue_states.call_count == 1
        client.get_issue_status.assert_not_called()
        # Every ticket already sits in its target status, so no transition is issued.
        client.transition_issue.assert_not_called()


# ---------------------------------------------------------------------------
# Raw Jira keys in depends_on
# ---------------------------------------------------------------------------


class TestRawJiraKeyDependencies:
    @pytest.mark.parametrize(
        "value",
        ["METH-83", "A-1", "AB12-9", "PROJ2-1234"],
    )
    def test_recognized_keys(self, value: str) -> None:
        assert is_jira_key(value)

    @pytest.mark.parametrize(
        "value",
        [
            "meth-83",  # story slugs are lowercase
            "sync-hardening-batch",
            "METH-",
            "-83",
            "83-METH",
            "METH-83-extra",
            "1METH-83",
            "METH 83",
            "",
        ],
    )
    def test_rejected_values(self, value: str) -> None:
        assert not is_jira_key(value)

    def test_raw_key_resolves_without_a_story_lookup(self) -> None:
        assert resolve_slug_to_key("METH-83", {}) == "METH-83"

    def test_slug_resolution_is_unchanged(self) -> None:
        stories = {"blocker": _story("blocker", jira_key="METH-2")}
        assert resolve_slug_to_key("blocker", stories) == "METH-2"

    def test_unresolvable_slug_still_returns_none(self) -> None:
        """Callers key their add-only degradation off this None."""
        assert resolve_slug_to_key("missing-story", {}) is None
        assert resolve_slug_to_key("keyless", {"keyless": _story("keyless")}) is None

    def test_mixed_dependency_list_links_both_kinds(self) -> None:
        story = _story("subject", jira_key="METH-1", depends_on=["blocker", "OTHER-9"])
        all_stories = {"subject": story, "blocker": _story("blocker", jira_key="METH-2")}
        assert desired_dependency_links(story, all_stories) == {"METH-2", "OTHER-9"}

    def test_raw_key_gates_on_prefetched_status(self) -> None:
        story = _story("subject", jira_key="METH-1", depends_on=["OTHER-9"])
        all_stories = {"subject": story}
        base = {"METH-1": _TEST_SHAPE.status_to_do}

        waiting = determine_transition(
            story,
            all_stories,
            _client(),
            _TEST_SHAPE,
            _index({**base, "OTHER-9": _TEST_SHAPE.status_in_progress}),
        )
        ready = determine_transition(
            story,
            all_stories,
            _client(),
            _TEST_SHAPE,
            _index({**base, "OTHER-9": _TEST_SHAPE.status_done}),
        )

        assert waiting == _TEST_SHAPE.transition_waiting
        assert ready == _TEST_SHAPE.transition_ready_for_agent

    def test_cross_project_raw_key_gate_uses_the_memoized_fallback(self) -> None:
        story = _story("subject", jira_key="METH-1", depends_on=["OTHER-9"])
        client = _client({"OTHER-9": _TEST_SHAPE.status_done})
        index = _index({"METH-1": _TEST_SHAPE.status_to_do}, client=client)

        assert (
            determine_transition(story, {"subject": story}, client, _TEST_SHAPE, index)
            == _TEST_SHAPE.transition_ready_for_agent
        )
        assert client.get_issue_status.call_count == 1


# ---------------------------------------------------------------------------
# Dual-ticket orphan retirement
# ---------------------------------------------------------------------------


def _orphan_index(
    urls: dict[str, str | None],
    statuses: dict[str, str] | None = None,
) -> StatusIndex:
    return StatusIndex(
        statuses=statuses or dict.fromkeys(urls, _TEST_SHAPE.status_in_progress),
        story_file_urls=dict(urls),
    )


def _detect(
    stories: list[StoryMeta],
    urls: dict[str, str | None],
    statuses: dict[str, str] | None = None,
    *,
    shape: JiraShape = _TEST_SHAPE,
) -> list[OrphanTicket]:
    return detect_dual_ticket_orphans(
        {story.slug: story for story in stories},
        shape,
        _REPO_URL,
        _REPO_ROOT,
        _orphan_index(urls, statuses),
        "METH",
    )


class TestOrphanDetection:
    def test_duplicate_linked_to_a_keyed_story_is_an_orphan(self) -> None:
        story = _story("subject", jira_key="METH-1")
        orphans = _detect([story], {"METH-1": _story_url(story), "METH-7": _story_url(story)})

        assert [(o.duplicate_key, o.canonical_key) for o in orphans] == [("METH-7", "METH-1")]
        assert orphans[0].slug == "subject"

    def test_canonical_ticket_is_never_an_orphan(self) -> None:
        story = _story("subject", jira_key="METH-1")
        assert _detect([story], {"METH-1": _story_url(story)}) == []

    def test_ticket_without_story_file_linkage_is_never_an_orphan(self) -> None:
        """The shape a hand-filed human ticket has."""
        story = _story("subject", jira_key="METH-1")
        assert _detect([story], {"METH-1": _story_url(story), "METH-7": None}) == []
        assert _detect([story], {"METH-1": _story_url(story), "METH-7": ""}) == []

    def test_foreign_repo_linkage_is_never_an_orphan(self) -> None:
        story = _story("subject", jira_key="METH-1")
        foreign = "https://github.com/whiteout59/centralized-pipeline-ui/blob/main/x.md"
        assert _detect([story], {"METH-1": _story_url(story), "METH-7": foreign}) == []

    def test_unrecognized_in_repo_url_is_never_an_orphan(self) -> None:
        story = _story("subject", jira_key="METH-1")
        gone = f"{_REPO_URL}/blob/main/docs/stories/stories/deleted-story.md"
        assert _detect([story], {"METH-1": _story_url(story), "METH-7": gone}) == []

    def test_keyless_story_proves_nothing(self) -> None:
        """Without a jira_key there is no evidence which ticket is canonical."""
        story = _story("subject")
        assert _detect([story], {"METH-7": _story_url(story)}) == []

    def test_ticket_canonical_for_another_story_is_left_alone(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        subject = _story("subject", jira_key="METH-1")
        other = _story("other", jira_key="METH-7")
        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            orphans = _detect(
                [subject, other],
                {"METH-1": _story_url(subject), "METH-7": _story_url(subject)},
            )
        assert orphans == []
        assert "leaving it alone" in caplog.text

    def test_already_terminal_duplicate_is_skipped(self) -> None:
        story = _story("subject", jira_key="METH-1")
        urls = {"METH-1": _story_url(story), "METH-7": _story_url(story)}
        for terminal in (_TEST_SHAPE.status_done, _TEST_SHAPE.status_wont_do):
            statuses = {"METH-1": _TEST_SHAPE.status_in_progress, "METH-7": terminal}
            assert _detect([story], urls, statuses) == []

    def test_duplicate_in_another_project_is_skipped(self) -> None:
        story = _story("subject", jira_key="METH-1")
        assert _detect([story], {"METH-1": _story_url(story), "OTHER-7": _story_url(story)}) == []

    def test_no_story_file_field_disables_detection(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = _story("subject", jira_key="METH-1")
        shape = JiraShape(**{**vars(_TEST_SHAPE), "cf_story_file": None})
        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            assert _detect([story], {"METH-7": _story_url(story)}, shape=shape) == []
        assert "no Story File field" in caplog.text


class TestOrphanRetirement:
    def _retire(
        self,
        stories: list[StoryMeta],
        urls: dict[str, str | None],
        *,
        dry_run: bool = False,
        client: MagicMock | None = None,
    ) -> tuple[MagicMock, list[SyncAction]]:
        client = client or _client(dry_run=dry_run)
        actions: list[SyncAction] = []
        retire_dual_ticket_orphans(
            {story.slug: story for story in stories},
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            _REPO_ROOT,
            _orphan_index(urls),
        )
        return client, actions

    def test_live_run_transitions_the_duplicate_to_wont_do(self) -> None:
        story = _story("subject", jira_key="METH-1")
        client, actions = self._retire(
            [story], {"METH-1": _story_url(story), "METH-7": _story_url(story)}
        )

        client.transition_issue.assert_called_once_with("METH-7", _TEST_SHAPE.transition_wont_do)
        retired = [a for a in actions if a.action == "orphan_retired"]
        assert len(retired) == 1
        assert retired[0].jira_key == "METH-7"
        assert retired[0].details["canonical_key"] == "METH-1"

    def test_comment_names_the_canonical_ticket(self) -> None:
        story = _story("subject", jira_key="METH-1")
        client, _ = self._retire(
            [story], {"METH-1": _story_url(story), "METH-7": _story_url(story)}
        )

        client.add_comment.assert_called_once()
        key, body = client.add_comment.call_args.args
        assert key == "METH-7"
        assert "METH-1" in body

    def test_canonical_ticket_is_never_transitioned(self) -> None:
        story = _story("subject", jira_key="METH-1")
        client, _ = self._retire(
            [story], {"METH-1": _story_url(story), "METH-7": _story_url(story)}
        )

        transitioned = {call.args[0] for call in client.transition_issue.call_args_list}
        assert "METH-1" not in transitioned

    def test_unlinked_ticket_is_never_transitioned(self) -> None:
        story = _story("subject", jira_key="METH-1")
        client, actions = self._retire([story], {"METH-1": _story_url(story), "METH-7": None})

        client.transition_issue.assert_not_called()
        client.add_comment.assert_not_called()
        assert actions == []

    def test_dry_run_records_the_orphan_without_writing(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = _story("subject", jira_key="METH-1")
        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            client, actions = self._retire(
                [story],
                {"METH-1": _story_url(story), "METH-7": _story_url(story)},
                dry_run=True,
            )

        client.transition_issue.assert_not_called()
        client.add_comment.assert_not_called()
        detected = [a for a in actions if a.action == "orphan_detected"]
        assert len(detected) == 1
        assert detected[0].jira_key == "METH-7"
        assert detected[0].details["canonical_key"] == "METH-1"
        assert detected[0].details["reason"] == "dry_run"
        assert "[DRY RUN] Orphan sweep" in caplog.text

    def test_a_failed_retirement_is_recorded_not_raised(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = _story("subject", jira_key="METH-1")
        client = _client()
        client.transition_issue.side_effect = requests.HTTPError("403")

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            _, actions = self._retire(
                [story],
                {"METH-1": _story_url(story), "METH-7": _story_url(story)},
                client=client,
            )

        failed = [a for a in actions if a.action == "orphan_retire_failed"]
        assert len(failed) == 1
        assert failed[0].jira_key == "METH-7"
        assert "could not retire METH-7" in caplog.text
        client.add_comment.assert_not_called()
