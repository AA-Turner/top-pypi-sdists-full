"""Unit tests for pre-create duplicate detection against existing Jira issues.

Covers the pure matching layer (normalization, similarity, allow-list), the
client-side JQL scoping of the non-terminal summary read, the CREATE-path
integration in both postures (warn-only default, strict fail-closed), and the
frontmatter parsing of ``dedupe_allow``. Every Jira interaction is mocked —
no test here issues a live call.
"""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from methodology_framework.ci_annotations import emit_annotation
from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_dedupe import (
    DEDUPE_SIMILARITY_THRESHOLD,
    DedupeFinding,
    DedupeIndex,
    DuplicateCandidate,
    format_candidate_warning,
    log_dedupe_skips,
    normalize_title,
    title_similarity,
)
from methodology_framework.jira_discovery import JiraShape
from methodology_framework.jira_sync import (
    ACTION_SKIPPED,
    SKIP_REASON_DEDUPE,
    SyncAction,
    run_sync_passes,
)
from methodology_framework.story_model import StoryMeta
from methodology_framework.story_parser import parse_story_file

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

_TEST_REPO_URL = "https://github.com/invoice-cloud/Flywheel"
_SYNC_MOD = "methodology_framework.jira_sync"


def _annotation(capsys: pytest.CaptureFixture[str]) -> str:
    """The single ``::`` annotation line written during the call under test."""
    lines = [line for line in capsys.readouterr().err.splitlines() if line.startswith("::")]
    assert len(lines) == 1, lines
    return lines[0]


def _story(
    slug: str,
    title: str,
    *,
    jira_key: str | None = None,
    dedupe_allow: list[str] | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=Path(f"/fake/docs/stories/{slug}/{slug}.md"),
        title=title,
        story_type="task",
        labels=[],
        requirements=[],
        depends_on=[],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="Body",
        dedupe_allow=dedupe_allow or [],
    )


def _client(summaries: list[tuple[str, str]]) -> MagicMock:
    client = MagicMock(spec=JiraClient)
    client.dry_run = False
    client.shape = _TEST_SHAPE
    client.project_key = "METH"
    client.search_by_story_file_url.return_value = None
    client.create_issue.return_value = {"key": "METH-900"}
    client.search_nonterminal_summaries.return_value = summaries
    return client


def _run(
    stories: list[StoryMeta],
    client: MagicMock,
    *,
    strict: bool = False,
    findings: list[DedupeFinding] | None = None,
) -> list[SyncAction]:
    actions: list[SyncAction] = []
    with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
        run_sync_passes(
            stories,
            {story.slug: story for story in stories},
            client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            "",
            dedupe_index=DedupeIndex(client),
            dedupe_strict=strict,
            dedupe_findings=findings if findings is not None else [],
        )
    return actions


# ---------------------------------------------------------------------------
# Pure matching layer
# ---------------------------------------------------------------------------


class TestNormalization:
    def test_casefold_punctuation_and_whitespace_are_all_normalized_away(self) -> None:
        assert normalize_title("  Pre-Sync   Duplicate: Detection! ") == (
            "pre sync duplicate detection"
        )

    def test_titles_differing_only_in_case_and_punctuation_match_exactly(self) -> None:
        assert title_similarity("Add Rate-Limit Guard", "add rate limit guard!") == 1.0

    def test_unrelated_titles_fall_below_the_threshold(self) -> None:
        assert title_similarity("Add rate-limit guard", "Retire the legacy populator") < (
            DEDUPE_SIMILARITY_THRESHOLD
        )

    def test_shared_topic_word_is_not_enough_to_match(self) -> None:
        """The threshold is false-red-averse: a common subject does not match."""
        assert title_similarity("Jira sync: dedupe on create", "Jira sync: retry on 429") < (
            DEDUPE_SIMILARITY_THRESHOLD
        )

    def test_empty_title_scores_zero_rather_than_matching_everything(self) -> None:
        assert title_similarity("", "Anything at all") == 0.0


class TestFindCandidates:
    def test_no_similar_summary_yields_no_candidates(self) -> None:
        client = _client([("METH-1", "Retire the legacy populator")])
        assert DedupeIndex(client).find_candidates(_story("s", "Add rate-limit guard")) == []

    def test_matching_summary_is_returned_with_key_summary_and_score(self) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        candidates = DedupeIndex(client).find_candidates(_story("s", "Add Rate-Limit Guard!"))
        assert [(c.key, c.summary) for c in candidates] == [("METH-1", "Add rate limit guard")]
        assert candidates[0].score >= DEDUPE_SIMILARITY_THRESHOLD

    def test_candidates_are_ordered_by_descending_score(self) -> None:
        client = _client(
            [
                ("METH-2", "Add rate-limit guards"),
                ("METH-1", "Add rate-limit guard"),
            ]
        )
        candidates = DedupeIndex(client).find_candidates(_story("s", "Add rate-limit guard"))
        assert [c.key for c in candidates] == ["METH-1", "METH-2"]

    def test_dedupe_allow_excludes_the_named_key(self) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        story = _story("s", "Add rate-limit guard", dedupe_allow=["METH-1"])
        assert DedupeIndex(client).find_candidates(story) == []

    def test_allow_key_matching_no_non_terminal_issue_warns(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        story = _story("s", "Add rate-limit guard", dedupe_allow=["METH-1", "METH-999"])
        assert DedupeIndex(client).find_candidates(story) == []
        annotation = _annotation(capsys)
        assert "METH-999" in annotation
        # The key that did exempt something is not reported as unknown.
        assert "METH-1" not in annotation.split("METH-999")[0].split("key(s)")[-1]

    def test_the_project_is_searched_once_per_run_however_many_stories(self) -> None:
        client = _client([("METH-1", "Retire the legacy populator")])
        index = DedupeIndex(client)
        index.find_candidates(_story("a", "One"))
        index.find_candidates(_story("b", "Two"))
        client.search_nonterminal_summaries.assert_called_once()

    def test_no_search_is_issued_until_a_candidate_lookup_needs_it(self) -> None:
        client = _client([])
        DedupeIndex(client)
        client.search_nonterminal_summaries.assert_not_called()


class TestWarningRendering:
    def test_annotation_names_the_story_and_every_candidate(self) -> None:
        message = format_candidate_warning(
            "jira-dedupe-check",
            [
                DuplicateCandidate(key="METH-1", summary="First existing", score=0.99),
                DuplicateCandidate(key="METH-2", summary="Second existing", score=0.95),
            ],
        )
        assert message.startswith("::warning::")
        assert "jira-dedupe-check" in message
        for fragment in ("METH-1", "First existing", "METH-2", "Second existing"):
            assert fragment in message
        assert "dedupe_allow" in message

    def test_strict_skip_log_names_every_withheld_story_and_candidate(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        findings = [
            DedupeFinding(
                slug="alpha",
                title="Alpha story",
                candidates=(DuplicateCandidate("METH-1", "Alpha story", 1.0),),
            ),
            DedupeFinding(
                slug="beta",
                title="Beta story",
                candidates=(DuplicateCandidate("METH-2", "Beta story", 1.0),),
            ),
        ]
        with caplog.at_level(logging.ERROR):
            log_dedupe_skips(findings)
        for fragment in ("alpha", "METH-1", "beta", "METH-2"):
            assert fragment in caplog.text

    def test_emission_never_writes_more_than_the_one_line(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Defence in depth behind the read-side flattening of untrusted text."""
        emit_annotation("::warning::before\n::error::forged\u2028also-forged")
        written = capsys.readouterr().err.splitlines()
        assert written == ["::warning::before ::error::forged also-forged"]


# ---------------------------------------------------------------------------
# Client-side read
# ---------------------------------------------------------------------------


class TestNonTerminalSummarySearch:
    def _client(self, responses: list[dict[str, object]]) -> JiraClient:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="METH",
            oauth_access_token="test-token",
        )
        client._post = MagicMock(side_effect=responses)  # type: ignore[method-assign]
        return client

    def test_jql_scopes_to_the_bound_project_and_excludes_terminal_issues(self) -> None:
        client = self._client([{"issues": [], "isLast": True}])
        client.search_nonterminal_summaries()
        _path, body = client._post.call_args[0]  # type: ignore[attr-defined]
        assert body["jql"] == "project = METH AND statusCategory != Done"
        assert body["fields"] == ["summary"]

    def test_returns_key_summary_pairs(self) -> None:
        client = self._client(
            [
                {
                    "issues": [{"key": "METH-1", "fields": {"summary": "One"}}],
                    "isLast": True,
                }
            ]
        )
        assert client.search_nonterminal_summaries() == [("METH-1", "One")]

    def test_pagination_follows_next_page_token_until_the_last_page(self) -> None:
        client = self._client(
            [
                {
                    "issues": [{"key": "METH-1", "fields": {"summary": "One"}}],
                    "nextPageToken": "tok",
                    "isLast": False,
                },
                {
                    "issues": [{"key": "METH-2", "fields": {"summary": "Two"}}],
                    "isLast": True,
                },
            ]
        )
        assert client.search_nonterminal_summaries() == [("METH-1", "One"), ("METH-2", "Two")]
        assert client._post.call_count == 2  # type: ignore[attr-defined]
        assert client._post.call_args[0][1]["nextPageToken"] == "tok"  # type: ignore[attr-defined]

    def test_summaries_are_flattened_so_they_cannot_forge_a_command_line(self) -> None:
        """A summary is attacker-controlled text under a line-start command syntax.

        Anyone able to name an issue in the bound project could otherwise end the
        annotation line and start their own ``::error::``, spoofing a failure into
        an unrelated run. Flattening at the read covers every consumer.
        """
        client = self._client(
            [
                {
                    "issues": [
                        {
                            "key": "METH-1",
                            "fields": {"summary": "Innocent\n::error::Injected failure"},
                        }
                    ],
                    "isLast": True,
                }
            ]
        )
        (_key, summary) = client.search_nonterminal_summaries()[0]
        assert "\n" not in summary
        assert summary == "Innocent ::error::Injected failure"

    def test_dry_run_issues_no_read(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="METH",
            oauth_access_token="test-token",
            dry_run=True,
        )
        client._post = MagicMock()  # type: ignore[method-assign]
        assert client.search_nonterminal_summaries() == []
        client._post.assert_not_called()


# ---------------------------------------------------------------------------
# CREATE-path integration
# ---------------------------------------------------------------------------


class TestCreatePathWarnOnly:
    def test_no_candidates_means_no_warning_and_a_normal_create(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = _client([("METH-1", "Retire the legacy populator")])
        actions = _run([_story("guard", "Add rate-limit guard")], client)
        assert "Possible duplicate" not in capsys.readouterr().err
        client.create_issue.assert_called_once()
        assert "create" in [a.action for a in actions]

    def test_candidate_warns_loudly_and_still_creates(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        actions = _run([_story("guard", "Add Rate-Limit Guard!")], client)
        annotation = _annotation(capsys)
        for fragment in ("guard", "METH-1", "Add rate limit guard"):
            assert fragment in annotation
        client.create_issue.assert_called_once()
        assert "create" in [a.action for a in actions]

    def test_the_annotation_survives_the_cli_logging_format(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A workflow command only counts when the line starts with ``::``.

        The CLI configures ``"%(levelname)s: %(message)s"``, so an annotation routed
        through ``logging`` reaches GitHub as ``WARNING: ::warning::...`` — plain log
        text that never renders in the Checks UI.
        """
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
        client = _client([("METH-1", "Add rate limit guard")])
        _run([_story("guard", "Add rate-limit guard")], client)
        assert _annotation(capsys).startswith("::warning::")

    def test_allow_listed_key_neither_warns_nor_blocks(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        story = _story("guard", "Add rate-limit guard", dedupe_allow=["METH-1"])
        _run([story], client)
        assert "Possible duplicate" not in capsys.readouterr().err
        client.create_issue.assert_called_once()

    def test_a_story_created_earlier_in_the_same_run_is_a_candidate(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The searched set is a pre-run snapshot; this run's own creates join it.

        Parallel authoring arrives in one push as readily as two, and both
        stories would otherwise be matched against a Jira that contains neither.
        """
        client = _client([])
        actions = _run(
            [
                _story("alpha", "Add rate-limit guard"),
                _story("beta", "Add rate limit guard!"),
            ],
            client,
        )
        annotation = _annotation(capsys)
        assert "beta" in annotation
        assert "METH-900" in annotation
        assert client.search_nonterminal_summaries.call_count == 1
        assert [a.slug for a in actions if a.action == "create"] == ["alpha", "beta"]

    def test_the_update_path_issues_no_duplicate_search(self) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        _run([_story("guard", "Add rate-limit guard", jira_key="METH-500")], client)
        client.search_nonterminal_summaries.assert_not_called()
        client.update_issue.assert_called_once()
        client.create_issue.assert_not_called()


class TestCreatePathStrict:
    def test_strict_withholds_the_create_and_records_a_skip(self) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        findings: list[DedupeFinding] = []
        actions = _run(
            [_story("guard", "Add rate-limit guard")], client, strict=True, findings=findings
        )
        client.create_issue.assert_not_called()
        skips = [a for a in actions if a.action == ACTION_SKIPPED]
        assert len(skips) == 1
        assert skips[0].slug == "guard"
        assert skips[0].details["reason"] == SKIP_REASON_DEDUPE
        assert any("METH-1" in entry for entry in skips[0].details["candidates"])
        assert [f.slug for f in findings] == ["guard"]
        assert findings[0].candidates[0].key == "METH-1"

    def test_strict_lets_the_rest_of_the_run_finish(self) -> None:
        client = _client([("METH-1", "Add rate limit guard")])
        findings: list[DedupeFinding] = []
        actions = _run(
            [
                _story("guard", "Add rate-limit guard"),
                _story("other", "Retire the legacy populator"),
            ],
            client,
            strict=True,
            findings=findings,
        )
        client.create_issue.assert_called_once()
        created = [a for a in actions if a.action == "create"]
        assert [a.slug for a in created] == ["other"]
        assert [f.slug for f in findings] == ["guard"]

    def test_strict_withholds_only_the_second_of_two_same_run_duplicates(self) -> None:
        client = _client([])
        findings: list[DedupeFinding] = []
        actions = _run(
            [
                _story("alpha", "Add rate-limit guard"),
                _story("beta", "Add rate limit guard!"),
            ],
            client,
            strict=True,
            findings=findings,
        )
        assert [a.slug for a in actions if a.action == "create"] == ["alpha"]
        assert [f.slug for f in findings] == ["beta"]
        client.create_issue.assert_called_once()

    def test_strict_without_candidates_creates_normally(self) -> None:
        client = _client([("METH-1", "Retire the legacy populator")])
        findings: list[DedupeFinding] = []
        _run([_story("guard", "Add rate-limit guard")], client, strict=True, findings=findings)
        client.create_issue.assert_called_once()
        assert findings == []


# ---------------------------------------------------------------------------
# Frontmatter
# ---------------------------------------------------------------------------


class TestDedupeAllowFrontmatter:
    def _write(self, tmp_path: Path, value: str) -> Path:
        path = tmp_path / "story.md"
        path.write_text(
            f"---\ntitle: A story\ntype: task\nestimate: 4h\n{value}---\n\nBody\n",
            encoding="utf-8",
        )
        return path

    def test_absent_field_defaults_to_empty(self, tmp_path: Path) -> None:
        assert parse_story_file(self._write(tmp_path, "")).dedupe_allow == []

    def test_list_of_keys_is_parsed(self, tmp_path: Path) -> None:
        story = parse_story_file(
            self._write(tmp_path, "dedupe_allow:\n  - METH-123\n  - METH-456\n")
        )
        assert story.dedupe_allow == ["METH-123", "METH-456"]

    def test_scalar_is_accepted_as_a_one_element_list(self, tmp_path: Path) -> None:
        story = parse_story_file(self._write(tmp_path, "dedupe_allow: METH-123\n"))
        assert story.dedupe_allow == ["METH-123"]

    def test_malformed_entry_warns_and_is_kept(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        story = parse_story_file(
            self._write(tmp_path, "dedupe_allow:\n  - not-a-key\n  - METH-123\n")
        )
        assert "not-a-key" in _annotation(capsys)
        # Kept so the unknown-key report names it rather than losing it silently.
        assert story.dedupe_allow == ["not-a-key", "METH-123"]
