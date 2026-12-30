"""Tests for methodology_framework.populate_acus."""

from __future__ import annotations

import json
import logging
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import quote_plus

import pytest
import requests
import requests_mock

from methodology_framework.populate_acus import (
    OUTCOME_FIELDS,
    AuthoringRead,
    AuthoringSessionUnreadableError,
    AuthoringSessionZeroConsumptionError,
    DailyConsumption,
    DevinAuthError,
    Filing,
    JsonFetcher,
    ReviewCost,
    SessionData,
    SessionUnreadableError,
    _authoring_outcomes_for_pr,
    billing_day,
    build_outcomes_deriver,
    build_ready_entered_reader,
    build_terminal_status_reader,
    count_drift_events,
    derive_authoring_cost,
    derive_outcomes_for_pr,
    derive_pr_number,
    derive_story_outcomes,
    divide_session_days,
    extract_session_id,
    fetch_acus_from_devin,
    fetch_pr_session_acus,
    fetch_session_data_from_devin,
    find_notes_commit,
    implementation_pr_from_content,
    needs_population,
    notes_written,
    parse_refutation_marker,
    parse_review_marker,
    publish_metrics_pages,
    read_named_session_acus,
    read_session_consumption_days,
    ready_entered_reader,
    resolve_devin_session_api_root,
    rewrite_acus,
    rewrite_status,
    run_done_move_sweep,
    scan_and_populate,
    session_ids_in_pr_body,
)
from methodology_framework.story_model import STORY_FORMAT_SPEC_VERSION, JsonValue

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

STORY_WITH_PENDING = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123def456"
agent_acus: "pending"
```
"""

STORY_WITH_MISSING_FIELD = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/xyz789"
```
"""

STORY_WITH_ENTERPRISE_URL = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://invoicecloud.devinenterprise.com/sessions/85e711c1749d4152848cfecde3e1eab3"
agent_acus: "pending"
```
"""

STORY_WITH_UNQUOTED_URL = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: https://invoicecloud.devinenterprise.com/sessions/abc123_def-456
agent_acus: "pending"
```
"""

STORY_WITH_POPULATED = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: 42
```
"""

STORY_WITHOUT_SESSION_URL = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: ""
agent_acus: "pending"
```
"""

# Operators sometimes annotate the pending line with a YAML comment explaining
# why the value is pending or how/when it gets filled (task #82). The regex
# must tolerate either trailing-comment shape.
STORY_WITH_PENDING_AND_TRAILING_COMMENT = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: pending  # filled by populate-story-acus workflow
```
"""

STORY_WITH_PENDING_AND_NOSPACE_COMMENT = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: pending# nospace before comment
```
"""

# Negative case: a populated numeric value with a trailing comment must NOT
# trigger re-population. The populator should treat this as "already done."
STORY_WITH_POPULATED_AND_COMMENT = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: 42  # populated 2026-06-05
```
"""


# ---------------------------------------------------------------------------
# test_extracts_session_id_from_url
# ---------------------------------------------------------------------------


def test_extracts_session_id_from_url() -> None:
    """Given a typical session URL, the session ID is parsed correctly."""
    result = extract_session_id(STORY_WITH_PENDING)
    assert result == "abc123def456"

    result2 = extract_session_id(STORY_WITH_MISSING_FIELD)
    assert result2 == "xyz789"

    # No URL → None
    no_url = 'agent_session_url: ""\n'
    assert extract_session_id(no_url) is None


def test_extracts_session_id_from_dedicated_enterprise_url() -> None:
    """Dedicated Devin Enterprise UI session URLs are supported."""
    assert extract_session_id(STORY_WITH_ENTERPRISE_URL) == "85e711c1749d4152848cfecde3e1eab3"


def test_extracts_session_id_from_unquoted_url() -> None:
    """Unquoted agent_session_url values are supported."""
    assert extract_session_id(STORY_WITH_UNQUOTED_URL) == "abc123_def-456"


# ---------------------------------------------------------------------------
# test_replaces_pending_with_numeric
# ---------------------------------------------------------------------------


def test_replaces_pending_with_numeric() -> None:
    """Given a story file with agent_acus: 'pending', the rewriter produces agent_acus: 42."""
    new_content, action = rewrite_acus(STORY_WITH_PENDING, 42.0)
    assert action == "replaced"
    assert "agent_acus: 42.0" in new_content
    assert '"pending"' not in new_content


# ---------------------------------------------------------------------------
# test_inserts_missing_field
# ---------------------------------------------------------------------------


def test_inserts_missing_field() -> None:
    """Given a story file with agent_session_url but no agent_acus, the field is inserted."""
    new_content, action = rewrite_acus(STORY_WITH_MISSING_FIELD, 15.5)
    assert action == "inserted"
    assert "agent_acus: 15.5" in new_content
    # Verify it appears after agent_session_url
    url_pos = new_content.index("agent_session_url:")
    acus_pos = new_content.index("agent_acus: 15.5")
    assert acus_pos > url_pos


# ---------------------------------------------------------------------------
# test_idempotent_on_populated_file
# ---------------------------------------------------------------------------


def test_idempotent_on_populated_file() -> None:
    """Given a story file with agent_acus: 42, the rewriter is a no-op."""
    assert not needs_population(STORY_WITH_POPULATED)

    # rewrite_acus should return empty action (no match)
    new_content, action = rewrite_acus(STORY_WITH_POPULATED, 99.0)
    assert action == ""
    assert new_content == STORY_WITH_POPULATED


# ---------------------------------------------------------------------------
# Writeback anchoring: the maintained block, not the whole file (METH-76)
# ---------------------------------------------------------------------------

# The METH-18 shape: a heading-less pseudo-block flattened out of an old template
# sits above the maintained block, carrying its own stale agent fields.
STORY_WITH_FOSSIL_ABOVE = (
    """\
## Scoping notes (pre-execution)

Post-execution notes
agent_session_url: ""
agent_acus: "pending"

"""
    + STORY_WITH_PENDING
)


def test_reads_the_session_url_from_the_maintained_block() -> None:
    """A fossil empty URL above the block must not shadow the real one."""
    assert extract_session_id(STORY_WITH_FOSSIL_ABOVE) == "abc123def456"


def test_fossil_pending_above_the_block_is_not_stamped() -> None:
    """Only the real field inside the block is written; the fossil stays pending."""
    new_content, action = rewrite_acus(STORY_WITH_FOSSIL_ABOVE, 42.0)
    assert action == "replaced"
    fossil, _, block = new_content.partition("## Post-execution notes")
    assert 'agent_acus: "pending"' in fossil, "the fossil field must be left untouched"
    assert "agent_acus: 42.0" in block
    assert new_content.count("agent_acus: 42.0") == 1


def test_status_writeback_is_anchored_to_the_block() -> None:
    new_content, action = rewrite_status(STORY_WITH_FOSSIL_ABOVE, "finished")
    assert action == "inserted"
    fossil, _, block = new_content.partition("## Post-execution notes")
    assert "agent_session_status" not in fossil
    assert "agent_session_status: finished" in block


# The migrate-populator-to-v3-service-user shape: the block's fenced YAML carries
# full-line comments at column 0, which are heading-shaped but not headings.
STORY_WITH_COLUMN_ZERO_COMMENT = """\
## Post-execution notes

```yaml
actual_hours: 6
agent_session_url: "https://app.devin.ai/sessions/abc123def456"
# v3 migration evidence:
devin_v3_acu_field_name_used: "acus_consumed"
agent_acus: "pending"
```
"""


def test_comment_inside_the_fence_does_not_hide_fields_below_it() -> None:
    """A column-0 YAML comment must not truncate the block (silent-squat guard)."""
    assert extract_session_id(STORY_WITH_COLUMN_ZERO_COMMENT) == "abc123def456"
    assert needs_population(STORY_WITH_COLUMN_ZERO_COMMENT) is True

    new_content, action = rewrite_acus(STORY_WITH_COLUMN_ZERO_COMMENT, 6.0)
    assert action == "replaced"
    assert "agent_acus: 6.0" in new_content
    assert "# v3 migration evidence:" in new_content


def test_a_file_without_a_heading_still_gets_written() -> None:
    """The no-heading degrade: the writeback keeps its pre-anchoring behavior."""
    headingless = 'agent_session_url: "https://app.devin.ai/sessions/abc"\nagent_acus: "pending"\n'
    new_content, action = rewrite_acus(headingless, 7.0)
    assert action == "replaced"
    assert "agent_acus: 7.0" in new_content


# ---------------------------------------------------------------------------
# YAML inline comment tolerance on the pending line (task #82)
# ---------------------------------------------------------------------------


def test_pending_with_trailing_comment_is_detected() -> None:
    """needs_population returns True when `pending` is annotated with a comment.

    Same fail-silent class as the v2/v3 URL bug — operator annotations on the
    pending line previously caused the regex to miss the file, silently
    skipping ACU backfill.
    """
    assert needs_population(STORY_WITH_PENDING_AND_TRAILING_COMMENT) is True


def test_pending_with_trailing_comment_is_replaced_and_comment_dropped() -> None:
    """Rewriter replaces `pending  # filled by ...` with the numeric value.

    The `pending` annotation is no longer truthful once the field has a value;
    the comment is dropped on replacement.
    """
    new_content, action = rewrite_acus(STORY_WITH_PENDING_AND_TRAILING_COMMENT, 1.5)
    assert action == "replaced"
    assert "agent_acus: 1.5" in new_content
    assert "pending" not in new_content
    assert "filled by populate-story-acus workflow" not in new_content


def test_pending_with_nospace_comment_is_detected_and_replaced() -> None:
    """`agent_acus: pending# nospace` is degenerate but still valid YAML.

    The regex must tolerate the no-space-before-hash variant too.
    """
    assert needs_population(STORY_WITH_PENDING_AND_NOSPACE_COMMENT) is True
    new_content, action = rewrite_acus(STORY_WITH_PENDING_AND_NOSPACE_COMMENT, 2.0)
    assert action == "replaced"
    assert "agent_acus: 2.0" in new_content
    assert "pending" not in new_content
    assert "nospace before comment" not in new_content


def test_populated_with_comment_is_idempotent() -> None:
    """A numeric value annotated with a trailing comment is NOT re-populated.

    Negative case for the comment-tolerance change: the populated-line
    detector must continue to recognize `agent_acus: 42  # populated 2026-06-05`
    as "done" and skip the file. If the pending regex over-broadened to also
    match populated-with-comment lines, the populator would re-fetch ACUs on
    every run and overwrite valid values.
    """
    assert not needs_population(STORY_WITH_POPULATED_AND_COMMENT)
    new_content, action = rewrite_acus(STORY_WITH_POPULATED_AND_COMMENT, 99.0)
    assert action == ""
    assert new_content == STORY_WITH_POPULATED_AND_COMMENT


# ---------------------------------------------------------------------------
# test_devin_api_error_skips_file
# ---------------------------------------------------------------------------


def test_devin_api_error_skips_file() -> None:
    """Given a mocked 404 from Devin API, the file is skipped without erroring."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.status_code = 404
        mock_resp.raise_for_status.side_effect = requests.HTTPError(response=mock_resp)

        result = fetch_acus_from_devin("nonexistent-session", "fake-token", "org-test")
        assert result is None


@pytest.mark.parametrize("status_code", [401])
def test_devin_auth_error_raises(status_code: int) -> None:
    """METH-136: a rejected credential raises instead of skipping the session."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.status_code = status_code
        mock_resp.raise_for_status.side_effect = requests.HTTPError(response=mock_resp)

        with pytest.raises(DevinAuthError) as excinfo:
            fetch_acus_from_devin("bad-auth-session", "fake-token", "org-test")

    assert excinfo.value.status_code == status_code
    assert excinfo.value.url == (
        "https://api.devin.ai/v3/organizations/org-test/sessions/devin-bad-auth-session"
    )


def test_403_raises_session_unreadable() -> None:
    """DFCT-20261025: a 403 is one session the token cannot see, not a dead credential."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.status_code = 403
        mock_resp.raise_for_status.side_effect = requests.HTTPError(response=mock_resp)

        with pytest.raises(SessionUnreadableError) as excinfo:
            fetch_acus_from_devin("orphaned-session", "fake-token", "org-test")

    assert not isinstance(excinfo.value, DevinAuthError)
    assert isinstance(excinfo.value, RuntimeError)
    assert excinfo.value.session_id == "orphaned-session"
    assert excinfo.value.status_code == 403
    assert excinfo.value.url == (
        "https://api.devin.ai/v3/organizations/org-test/sessions/devin-orphaned-session"
    )


_SECOND_PENDING_STORY = STORY_WITH_PENDING.replace("abc123def456", "fed654cba321")


def _forbid_first_session(url: str, **_kwargs: object) -> MagicMock:
    """requests.get stand-in: 403 for session abc123def456, 7.5 ACUs for the rest."""
    resp = MagicMock()
    if url.endswith("abc123def456"):
        resp.status_code = 403
        resp.raise_for_status.side_effect = requests.HTTPError(
            "403 Client Error: Forbidden", response=resp
        )
    else:
        resp.status_code = 200
        resp.raise_for_status.return_value = None
        resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}
    return resp


def test_scan_continues_past_an_unreadable_session(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The first story 403s and stays pending; the second still populates."""
    first = tmp_path / "a-orphaned.md"
    second = tmp_path / "b-readable.md"
    first.write_text(STORY_WITH_PENDING, encoding="utf-8")
    second.write_text(_SECOND_PENDING_STORY, encoding="utf-8")

    with patch(
        "methodology_framework.populate_acus.requests.get", side_effect=_forbid_first_session
    ) as mock_get:
        results = scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-test")

    assert mock_get.call_count == 2
    assert [r.path for r in results] == [str(second)]
    assert results.unreadable == [(first, "abc123def456")]
    assert 'agent_acus: "pending"' in first.read_text(encoding="utf-8")
    assert "agent_acus: 7.5" in second.read_text(encoding="utf-8")
    warning = capsys.readouterr().out
    assert "::warning::" in warning
    assert str(first) in warning
    assert "abc123def456" in warning
    assert "403" in warning
    assert "DFCT-20261025" in warning
    assert "agent_acus: unrecoverable" in warning


def test_unrecoverable_is_not_pending() -> None:
    """The operator's write-off is terminal: the populator never fetches for it again."""
    content = STORY_WITH_PENDING.replace(
        'agent_acus: "pending"', "agent_acus: unrecoverable # creator deleted"
    )
    assert needs_population(content) is False


def test_main_goes_red_on_an_unreadable_session_after_sweep_and_pages(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """One 403: the other story populates, the sweep and pages still run, exit 1."""
    import sys

    from methodology_framework.populate_acus import main

    (tmp_path / "a-orphaned.md").write_text(STORY_WITH_PENDING, encoding="utf-8")
    (tmp_path / "b-readable.md").write_text(_SECOND_PENDING_STORY, encoding="utf-8")
    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-test")
    for name in ("GITHUB_TOKEN", "JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    argv = [
        "populate_acus",
        "--story-path-pattern",
        str(tmp_path / "*.md"),
        "--stories-dir",
        str(tmp_path),
    ]
    with (
        patch.object(sys, "argv", argv),
        patch(
            "methodology_framework.populate_acus.requests.get",
            side_effect=_forbid_first_session,
        ),
        patch("methodology_framework.populate_acus.run_done_move_sweep") as sweep,
        patch("methodology_framework.populate_acus.publish_metrics_pages") as pages,
    ):
        sweep.return_value = []
        pages.return_value = []
        result = main()

    out = capsys.readouterr().out
    assert result == 1
    sweep.assert_called_once()
    pages.assert_called_once()
    assert (
        "::error::1 session(s) unreadable \u2014 see warnings; "
        "the run populated 1 and retired 0 regardless"
    ) in out
    assert "a-orphaned.md: session abc123def456" in out


def test_http_error_without_response_takes_the_warning_path() -> None:
    """A synthetic HTTPError with no response is not an auth signal."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_get.return_value.raise_for_status.side_effect = requests.HTTPError("synthetic")

        assert fetch_acus_from_devin("abc123", "fake-token", "org-test") is None


def test_main_fails_on_auth_error_naming_the_secret(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """METH-136: a rejected credential fails the run once, naming the secret."""
    import sys

    from methodology_framework.populate_acus import main

    for name in ("a-story.md", "b-story.md"):
        (tmp_path / name).write_text(STORY_WITH_PENDING, encoding="utf-8")
    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "expired-token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-test")
    monkeypatch.setenv("DEVIN_SESSION_API_ROOT", "https://session.example.com/api")
    for name in ("GITHUB_TOKEN", "JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")

    argv = [
        "populate_acus",
        "--story-path-pattern",
        str(tmp_path / "*.md"),
        "--stories-dir",
        str(tmp_path),
    ]
    with (
        patch.object(sys, "argv", argv),
        patch("methodology_framework.populate_acus.requests.get") as mock_get,
        patch("methodology_framework.populate_acus.run_done_move_sweep") as sweep,
    ):
        mock_resp = mock_get.return_value
        mock_resp.status_code = 401
        mock_resp.raise_for_status.side_effect = requests.HTTPError(
            "401 Client Error: Unauthorized", response=mock_resp
        )
        sweep.return_value = []
        result = main()

    captured = capsys.readouterr()
    output = caplog.text + captured.out + captured.err
    assert result == 1
    assert "DEVIN_ENTERPRISE_ACU_TOKEN" in output
    assert "401" in output
    assert "::error::" in output
    assert "https://session.example.com" in output
    assert mock_get.call_count == 1
    sweep.assert_not_called()


# ---------------------------------------------------------------------------
# test_v3_url_pattern
# ---------------------------------------------------------------------------


def test_v3_url_pattern() -> None:
    """fetch_acus_from_devin constructs the v3 org-scoped URL with devin- prefix."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5}

        result = fetch_acus_from_devin("abc123", "fake-token", "org-myorg")
        assert result == 3.5

        # Verify the URL used
        call_url = mock_get.call_args[0][0]
        assert call_url == "https://api.devin.ai/v3/organizations/org-myorg/sessions/devin-abc123"


def test_fetch_session_data_custom_api_root() -> None:
    """fetch_session_data_from_devin honors dedicated Enterprise API roots."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5, "status": "completed"}

        result = fetch_session_data_from_devin(
            "85e711c1749d4152848cfecde3e1eab3",
            "fake-token",
            "org-myorg",
            api_root="https://invoicecloud.devinenterprise.com/api",
        )
        assert result == SessionData(acus=3.5, status="completed")

        call_url = mock_get.call_args[0][0]
        assert (
            call_url == "https://invoicecloud.devinenterprise.com/api/v3/organizations/"
            "org-myorg/sessions/devin-85e711c1749d4152848cfecde3e1eab3"
        )


def test_devin_session_api_root_prefers_session_specific_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEVIN_SESSION_API_ROOT takes precedence for ACU/session lookup only."""
    monkeypatch.setenv("DEVIN_SESSION_API_ROOT", "https://session.example.com/api/")
    monkeypatch.setenv("DEVIN_API_ROOT", "https://general.example.com/")

    assert resolve_devin_session_api_root() == "https://session.example.com/api"


def test_devin_session_api_root_falls_back_to_devin_api_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEVIN_API_ROOT remains the fallback when no session-specific root is set."""
    monkeypatch.setenv("DEVIN_SESSION_API_ROOT", "")
    monkeypatch.setenv("DEVIN_API_ROOT", "https://api.invoicecloud.devinenterprise.com/")

    assert resolve_devin_session_api_root() == "https://api.invoicecloud.devinenterprise.com"


def test_devin_session_api_root_defaults_public(monkeypatch: pytest.MonkeyPatch) -> None:
    """Session API root defaults to public Devin when no override is configured."""
    monkeypatch.delenv("DEVIN_SESSION_API_ROOT", raising=False)
    monkeypatch.delenv("DEVIN_API_ROOT", raising=False)

    assert resolve_devin_session_api_root() == "https://api.devin.ai"


def test_main_logs_effective_devin_session_api_root(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """main() logs the session API root without logging credentials."""
    import sys

    from methodology_framework.populate_acus import main

    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "fake-token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-test")
    monkeypatch.setenv("DEVIN_SESSION_API_ROOT", "https://session.example.com/api/")
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")

    with (
        patch.object(sys, "argv", ["populate_acus", "--dry-run"]),
        patch("methodology_framework.populate_acus.scan_and_populate", return_value=[]),
    ):
        result = main()

    assert result == 0
    assert "Devin session API root: https://session.example.com/api" in caplog.text


def test_v3_url_pattern_already_prefixed() -> None:
    """Session IDs already prefixed with devin- are not double-prefixed."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.0}

        result = fetch_acus_from_devin("devin-abc123", "fake-token", "org-myorg")
        assert result == 7.0

        call_url = mock_get.call_args[0][0]
        assert call_url == "https://api.devin.ai/v3/organizations/org-myorg/sessions/devin-abc123"


def test_acus_consumed_field_preferred() -> None:
    """v3 field acus_consumed is preferred over legacy total_acus/acus."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "acus_consumed": 5.0,
            "total_acus": 10.0,
            "acus": 15.0,
        }

        result = fetch_acus_from_devin("sess1", "fake-token", "org-test")
        assert result == 5.0


def test_legacy_total_acus_fallback() -> None:
    """Falls back to total_acus when acus_consumed is absent."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"total_acus": 10.0}

        result = fetch_acus_from_devin("sess1", "fake-token", "org-test")
        assert result == 10.0


def test_no_acu_field_returns_none() -> None:
    """Returns None and logs warning when no ACU field is present."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"session_id": "sess1", "status": "exit"}

        result = fetch_acus_from_devin("sess1", "fake-token", "org-test")
        assert result is None


def test_main_fails_without_devin_org_id() -> None:
    """main() exits 1 with clear error when DEVIN_ORG_ID is missing."""
    import os
    import sys

    from methodology_framework.populate_acus import main

    env = {"DEVIN_ENTERPRISE_ACU_TOKEN": "fake-token"}
    with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["populate_acus"]):
        result = main()
        assert result == 1


def test_main_fails_without_any_acu_token() -> None:
    """main() exits 1 when DEVIN_ENTERPRISE_ACU_TOKEN is not set."""
    import os
    import sys

    from methodology_framework.populate_acus import main

    env = {"DEVIN_ORG_ID": "org-test"}
    with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["populate_acus"]):
        result = main()
        assert result == 1


def test_main_uses_enterprise_acu_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """main() reads the ACU token from DEVIN_ENTERPRISE_ACU_TOKEN."""
    import sys

    from methodology_framework.populate_acus import main

    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "enterprise-token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-test")

    captured_token: list[str] = []

    def fake_scan(pattern: str, api_token: str, org_id: str, **kwargs: object) -> list[object]:
        captured_token.append(api_token)
        return []

    with (
        patch.object(sys, "argv", ["populate_acus", "--dry-run"]),
        patch("methodology_framework.populate_acus.scan_and_populate", side_effect=fake_scan),
    ):
        result = main()

    assert result == 0
    assert captured_token == ["enterprise-token"]


def test_main_rejects_retired_legacy_token(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """METH-61: DEVIN_API_TOKEN is no longer an ACU credential; main() fails fast."""
    import sys

    from methodology_framework.populate_acus import main

    monkeypatch.delenv("DEVIN_ENTERPRISE_ACU_TOKEN", raising=False)
    monkeypatch.setenv("DEVIN_API_TOKEN", "legacy-token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-test")

    with (
        patch.object(sys, "argv", ["populate_acus", "--dry-run"]),
        patch(
            "methodology_framework.populate_acus.scan_and_populate",
            side_effect=AssertionError("should not scan"),
        ),
    ):
        result = main()

    assert result == 1
    assert "DEVIN_ENTERPRISE_ACU_TOKEN" in caplog.text


# ---------------------------------------------------------------------------
# Session status capture alongside agent_acus (task #87)
# ---------------------------------------------------------------------------


STORY_PRE_POPULATION = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: 1.5
```
"""

STORY_WITH_EXISTING_STATUS = """\
## Post-execution notes

```yaml
actual_hours: 2
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123"
agent_acus: 1.5
agent_session_status: running
```
"""


def test_session_data_dataclass_carries_status() -> None:
    """SessionData carries acus + optional status; status may be None."""
    sd = SessionData(acus=1.5, status="finished")
    assert sd.acus == 1.5
    assert sd.status == "finished"
    sd_no_status = SessionData(acus=1.5, status=None)
    assert sd_no_status.status is None


def test_fetch_session_data_captures_status() -> None:
    """fetch_session_data_from_devin captures Devin v3's `status` field."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5, "status": "finished"}

        result = fetch_session_data_from_devin("abc123", "fake-token", "org-myorg")
        assert result is not None
        assert result.acus == 3.5
        assert result.status == "finished"


def test_fetch_session_data_status_absent_yields_none() -> None:
    """When v3 response omits `status`, SessionData.status is None.

    Legacy or partial responses don't break the populator — ACU still
    populates and the status field is simply skipped on the write side.
    """
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5}

        result = fetch_session_data_from_devin("abc123", "fake-token", "org-myorg")
        assert result is not None
        assert result.acus == 3.5
        assert result.status is None


def test_fetch_acus_shim_still_returns_float() -> None:
    """fetch_acus_from_devin shim returns just the ACU value (backward compat).

    Contract-level integration test (test_populate_acus_integration.py)
    asserts return type is float — the shim must preserve that.
    """
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5, "status": "finished"}

        result = fetch_acus_from_devin("abc123", "fake-token", "org-myorg")
        assert result == 3.5
        assert isinstance(result, float)


def test_rewrite_status_inserts_after_agent_acus() -> None:
    """rewrite_status inserts agent_session_status after agent_acus when absent.

    Anchors on agent_acus preferentially since acus is the primary
    populator field — status is supplementary metadata that belongs
    immediately after.
    """
    new_content, action = rewrite_status(STORY_PRE_POPULATION, "finished")
    assert action == "inserted"
    assert "agent_session_status: finished" in new_content
    # Status must follow agent_acus, not precede it
    acus_pos = new_content.index("agent_acus: 1.5")
    status_pos = new_content.index("agent_session_status: finished")
    assert status_pos > acus_pos


def test_rewrite_status_replaces_existing_status() -> None:
    """rewrite_status overwrites an existing agent_session_status line."""
    new_content, action = rewrite_status(STORY_WITH_EXISTING_STATUS, "finished")
    assert action == "replaced"
    assert "agent_session_status: finished" in new_content
    assert "agent_session_status: running" not in new_content


def test_rewrite_status_idempotent_on_same_value() -> None:
    """rewrite_status with the same value returns action=replaced but content
    unchanged byte-for-byte.

    Replaced is the correct action label (the regex DID match and re-sub),
    but the substitution is a no-op for callers comparing content.
    """
    new_content, action = rewrite_status(STORY_WITH_EXISTING_STATUS, "running")
    assert action == "replaced"
    assert new_content == STORY_WITH_EXISTING_STATUS


def test_rewrite_status_falls_back_to_session_url_anchor() -> None:
    """When agent_acus is absent, rewrite_status anchors on agent_session_url.

    This covers the rare case where the file has a session URL but the acus
    field was never inserted (e.g., manual edit removed it) — status capture
    should still succeed against the URL anchor.
    """
    story_no_acus = """\
## Post-execution notes

```yaml
actual_hours: 2
agent_session_url: "https://app.devin.ai/sessions/abc"
```
"""
    new_content, action = rewrite_status(story_no_acus, "finished")
    assert action == "inserted"
    assert "agent_session_status: finished" in new_content
    url_pos = new_content.index("agent_session_url:")
    status_pos = new_content.index("agent_session_status:")
    assert status_pos > url_pos


def test_rewrite_status_no_anchor_is_noop() -> None:
    """With neither agent_acus nor agent_session_url present, rewrite_status
    returns content unchanged with empty action.

    Should never happen in practice (scan_and_populate gates on
    extract_session_id), but defensive coding documents the contract.
    """
    no_anchor = "## Post-execution notes\n\n```yaml\nactual_hours: 2\n```\n"
    new_content, action = rewrite_status(no_anchor, "finished")
    assert action == ""
    assert new_content == no_anchor


def test_scan_and_populate_supports_dedicated_enterprise_session_url(
    tmp_path: Path,
) -> None:
    """scan_and_populate can backfill stories with dedicated Enterprise session URLs."""
    story_path = tmp_path / "story.md"
    story_path.write_text(STORY_WITH_ENTERPRISE_URL, encoding="utf-8")

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 2.25, "status": "completed"}

        results = scan_and_populate(
            str(tmp_path / "*.md"),
            "fake-token",
            "org-myorg",
            api_root="https://api.invoicecloud.devinenterprise.com",
        )

    assert len(results) == 1
    assert results[0].session_id == "85e711c1749d4152848cfecde3e1eab3"
    assert results[0].acus == 2.25
    assert results[0].status == "completed"
    assert (
        mock_get.call_args[0][0]
        == "https://api.invoicecloud.devinenterprise.com/v3/organizations/"
        "org-myorg/sessions/devin-85e711c1749d4152848cfecde3e1eab3"
    )

    content = story_path.read_text(encoding="utf-8")
    assert "agent_acus: 2.25" in content
    assert "agent_session_status: completed" in content


def test_scan_writes_the_completion_sidecar_on_writeback(tmp_path: Path) -> None:
    """METH-77: the ACU writeback is where the sidecar's process stamps land."""
    story_path = tmp_path / "story.md"
    story_path.write_text(
        "---\ntitle: A story\ntemplated_under: 0.9.0\njira_key: METH-42\n---\n\n"
        + STORY_WITH_PENDING,
        encoding="utf-8",
    )

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        results = scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

    sidecar_path = tmp_path / "story.sidecar.json"
    assert results[0].sidecar_path == str(sidecar_path)
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar["jira_key"] == "METH-42"
    assert sidecar["agent_acus"] == 7.5
    assert sidecar["templated_under"] == {"story_format_spec": "0.9.0"}
    assert sidecar["executed_under"]["story_format_spec"] == STORY_FORMAT_SPEC_VERSION
    assert sidecar["executor"] == {
        "session_url": "https://app.devin.ai/sessions/abc123def456",
        "session_id": "abc123def456",
        "session_status": "finished",
    }


def test_sidecar_executor_ignores_a_fossil_session_url_outside_the_block(
    tmp_path: Path,
) -> None:
    """The sidecar's executor comes from the maintained block, not a fossil above it.

    METH-18's shape: a heading-less pseudo-block flattened out of an old template
    sits above the real post-execution notes. Its stale `agent_session_url` must
    not become the sidecar's record of who executed the story (METH-76 anchoring).
    """
    story_path = tmp_path / "story.md"
    story_path.write_text(
        "---\ntitle: A story\njira_key: METH-42\n---\n\n"
        'agent_session_url: "https://app.devin.ai/sessions/fossil000000"\n'
        'agent_acus: "pending"\n\n' + STORY_WITH_PENDING,
        encoding="utf-8",
    )

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["executor"]["session_url"] == ("https://app.devin.ai/sessions/abc123def456")
    assert sidecar["executor"]["session_id"] == "abc123def456"


def test_scan_dry_run_writes_no_sidecar(tmp_path: Path) -> None:
    """A dry run leaves the story and its sidecar untouched."""
    story_path = tmp_path / "story.md"
    story_path.write_text(STORY_WITH_PENDING, encoding="utf-8")

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        results = scan_and_populate(
            str(tmp_path / "*.md"), "fake-token", "org-myorg", dry_run=True
        )

    assert results[0].sidecar_path == ""
    assert not (tmp_path / "story.sidecar.json").exists()


def test_scan_logs_supported_format_message_for_unmatched_session_url(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Malformed session URL values get a precise skip message."""
    story_path = tmp_path / "story.md"
    story_path.write_text(
        """\
## Post-execution notes

```yaml
agent_session_url: "not-a-url"
agent_acus: "pending"
```
""",
        encoding="utf-8",
    )
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")

    with patch(
        "methodology_framework.populate_acus.fetch_session_data_from_devin",
        side_effect=AssertionError("should not fetch without a matching session URL"),
    ):
        results = scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

    assert results == []
    assert (
        "agent_session_url field present but URL did not match supported /sessions/<id> format"
        in caplog.text
    )


# ---------------------------------------------------------------------------
# Done-tier move sweep (METH-68)
# ---------------------------------------------------------------------------


_POPULATED_STORY = """\
---
title: Finished story
jira_key: METH-1
---

## Post-execution notes

```yaml
actual_hours: 3.5
agent_session_url: "https://app.devin.ai/sessions/abc"
agent_acus: 12.4
```
"""


def test_terminal_status_reader_is_none_without_jira_credentials(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Adopters without Jira secrets keep pre-METH-68 ACU-only behavior."""
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")

    assert build_terminal_status_reader({}) is None
    assert "Done-tier story moves are disabled" in caplog.text
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


_JIRA_CONFIG = {
    "JIRA_CLOUD_ID": "cloud-123",
    "JIRA_OAUTH_CLIENT_ID": "client-id",
    "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
}


@pytest.mark.parametrize(
    "configured",
    [
        pytest.param(names, id="+".join(sorted(names)))
        for names in (
            ("JIRA_CLOUD_ID",),
            ("JIRA_OAUTH_CLIENT_ID",),
            ("JIRA_OAUTH_CLIENT_SECRET",),
            ("JIRA_CLOUD_ID", "JIRA_OAUTH_CLIENT_ID"),
            ("JIRA_CLOUD_ID", "JIRA_OAUTH_CLIENT_SECRET"),
            ("JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET"),
        )
    ],
)
def test_terminal_status_reader_warns_on_partial_jira_configuration(
    configured: tuple[str, ...],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """METH-73: partial wiring means someone intended the sweep on — say so loudly.

    Every some-but-not-all permutation warns and names exactly the missing
    pieces; the line is ``::warning::``-prefixed so GitHub Actions annotates the
    run instead of the misconfiguration passing as a green ACU-only run.
    """
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")
    environ = {name: _JIRA_CONFIG[name] for name in configured}

    assert build_terminal_status_reader(environ) is None

    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert message.startswith("::warning::")
    named_missing = message.split(" unset while")[0]
    for name in _JIRA_CONFIG:
        assert (name in named_missing) is (name not in configured)


def test_done_move_sweep_is_skipped_when_jira_is_unconfigured(tmp_path: Path) -> None:
    stories = tmp_path / "docs" / "stories" / "stories"
    stories.mkdir(parents=True)
    story_path = stories / "finished.md"
    story_path.write_text(_POPULATED_STORY, encoding="utf-8")

    moved = run_done_move_sweep(
        str(tmp_path / "docs" / "stories" / "**" / "*.md"),
        str(tmp_path / "docs" / "stories"),
        {},
    )

    assert moved == []
    assert story_path.exists()


def test_done_move_sweep_retires_a_terminal_populated_story(tmp_path: Path) -> None:
    """The populator's sweep is the story-move owner: terminal + populated retires."""
    stories_root = tmp_path / "docs" / "stories"
    (stories_root / "stories").mkdir(parents=True)
    story_path = stories_root / "stories" / "finished.md"
    story_path.write_text(_POPULATED_STORY, encoding="utf-8")

    with patch(
        "methodology_framework.populate_acus.build_terminal_status_reader",
        return_value=lambda key: key == "METH-1",
    ):
        moved = run_done_move_sweep(
            str(stories_root / "**" / "*.md"),
            str(stories_root),
            {
                "JIRA_CLOUD_ID": "cloud",
                "JIRA_OAUTH_CLIENT_ID": "id",
                "JIRA_OAUTH_CLIENT_SECRET": "s",
            },
        )

    target = stories_root / "done" / "stories" / "finished.md"
    assert moved == [(story_path, target)]
    assert target.read_text(encoding="utf-8") == _POPULATED_STORY
    # A pre-sidecar story keeps retiring without one: only a write-off gets one.
    assert not (stories_root / "done" / "stories" / "finished.sidecar.json").exists()


_UNRECOVERABLE_STORY = _POPULATED_STORY.replace(
    "agent_acus: 12.4", "agent_acus: unrecoverable # creator deleted"
).replace("sessions/abc", "sessions/abc123def456")


def test_done_move_sweep_writes_a_null_acus_sidecar_for_an_unrecoverable_story(
    tmp_path: Path,
) -> None:
    """DFCT-20261025: a written-off story retires with a sidecar, agent_acus null."""
    stories_root = tmp_path / "docs" / "stories"
    (stories_root / "stories").mkdir(parents=True)
    story_path = stories_root / "stories" / "orphaned.md"
    story_path.write_text(_UNRECOVERABLE_STORY, encoding="utf-8")
    derived = {"merged_at": "2026-10-25T12:00:00Z"}
    seen: list[Path] = []

    def deriver(path: Path) -> dict[str, JsonValue]:
        seen.append(path)
        return dict(derived)

    with patch(
        "methodology_framework.populate_acus.build_terminal_status_reader",
        return_value=lambda key: key == "METH-1",
    ):
        moved = run_done_move_sweep(
            str(stories_root / "**" / "*.md"),
            str(stories_root),
            dict(_JIRA_CONFIG),
            outcomes_deriver=deriver,
        )

    target = stories_root / "done" / "stories" / "orphaned.md"
    assert moved == [(story_path, target)]
    # Derived and written at the pre-move path, then moved beside the story.
    assert seen == [story_path]
    assert not (stories_root / "stories" / "orphaned.sidecar.json").exists()
    sidecar = json.loads(
        (stories_root / "done" / "stories" / "orphaned.sidecar.json").read_text(encoding="utf-8")
    )
    assert sidecar["agent_acus"] is None
    assert sidecar["executor"]["session_url"] == "https://app.devin.ai/sessions/abc123def456"
    assert sidecar["executor"]["session_id"] == "abc123def456"
    assert sidecar["executor"]["session_status"] is None
    assert sidecar["outcomes"] == derived


def test_done_move_sweep_dry_run_writes_no_unrecoverable_sidecar(tmp_path: Path) -> None:
    stories_root = tmp_path / "docs" / "stories"
    (stories_root / "stories").mkdir(parents=True)
    story_path = stories_root / "stories" / "orphaned.md"
    story_path.write_text(_UNRECOVERABLE_STORY, encoding="utf-8")

    with patch(
        "methodology_framework.populate_acus.build_terminal_status_reader",
        return_value=lambda key: key == "METH-1",
    ):
        run_done_move_sweep(
            str(stories_root / "**" / "*.md"),
            str(stories_root),
            dict(_JIRA_CONFIG),
            dry_run=True,
        )

    assert story_path.exists()
    assert not list(stories_root.rglob("*.sidecar.json"))


# ---------------------------------------------------------------------------
# Sidecar flow outcomes (METH-105)
# ---------------------------------------------------------------------------
#
# The derivation is exercised against RECORDED responses from one real PR of this
# repo (invoice-cloud/Flywheel#385, trimmed to the fields the derivation reads):
# a PR that opened red, was pushed to twelve more times and carried real review
# traffic. Hand-invented shapes would prove only that the code agrees with
# itself (the METH-102 lesson).

GITHUB_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "github_outcomes"
FIXTURE_SLUG = "invoice-cloud/Flywheel"
FIXTURE_PR = 385


def _fixture(name: str) -> JsonValue:
    parsed: JsonValue = json.loads((GITHUB_FIXTURES / name).read_text(encoding="utf-8"))
    return parsed


def _recorded_fetcher(
    *,
    pull_overrides: dict[str, JsonValue] | None = None,
    missing: tuple[str, ...] = (),
    extra_routes: dict[str, JsonValue] | None = None,
) -> JsonFetcher:
    """A fetcher answering from the recorded responses.

    *missing* names path suffixes that answer ``None`` (the API-unreadable case);
    *pull_overrides* patches the recorded PR document, which is how the
    first-pushed-head scenarios are varied without inventing a response shape.
    """
    pull = dict(_as_mapping(_fixture("pull.json")))
    pull.update(pull_overrides or {})
    check_runs = _as_mapping(_fixture("check-runs.json"))
    commit_stats = _as_mapping(_fixture("commit-stats.json"))
    merge_sha = pull["merge_commit_sha"]

    routes: dict[str, JsonValue] = {
        f"repos/{FIXTURE_SLUG}/pulls/{FIXTURE_PR}": pull,
        f"repos/{FIXTURE_SLUG}/pulls/{FIXTURE_PR}/commits": _fixture("commits.json"),
        f"repos/{FIXTURE_SLUG}/pulls/{FIXTURE_PR}/reviews": _fixture("reviews.json"),
        f"repos/{FIXTURE_SLUG}/pulls/{FIXTURE_PR}/comments": _fixture("comments.json"),
        f"repos/{FIXTURE_SLUG}/commits/{merge_sha}/pulls": _fixture("commit-pulls.json"),
    }
    for sha, payload in check_runs.items():
        routes[f"repos/{FIXTURE_SLUG}/commits/{sha}/check-runs"] = payload
    for sha, payload in commit_stats.items():
        routes[f"repos/{FIXTURE_SLUG}/commits/{sha}"] = payload
    routes.update(_ruleset_routes())
    routes.update(extra_routes or {})

    def fetch(path: str) -> JsonValue | None:
        if any(path.endswith(suffix) for suffix in missing):
            return None
        return routes.get(path)

    return fetch


def _as_mapping(value: JsonValue) -> dict[str, JsonValue]:
    assert isinstance(value, dict)
    return value


def _as_sequence(value: JsonValue) -> list[JsonValue]:
    assert isinstance(value, list)
    return value


def _outcomes_from_fixtures(**kwargs: object) -> dict[str, JsonValue]:
    fetch = _recorded_fetcher(**kwargs)  # type: ignore[arg-type]
    return derive_outcomes_for_pr(FIXTURE_PR, FIXTURE_SLUG, fetch).as_payload()


def test_outcomes_are_derived_from_the_recorded_pr() -> None:
    """The whole block, against the recorded responses of one real PR.

    #385 opened on a head whose four required checks were green (its 2 failures and
    1 cancellation are advisory: Cycode SAST, review, the review-skill evals) and no
    required check went red on any later commit, so the first pass is green and no
    fix commit followed a red. It alternated review
    and push six times before merging 2h17m after it opened. It merged 4242
    additions and 14 deletions over 57 files — the recorded-fixture shape the
    docstring names as the outlier class — of which 2399 lines were pushed after
    the PR's first head.

    The dict is compared whole, so this assertion is the exhaustive-keys registry
    for the outcomes block: adding a field means updating it here.
    """
    outcomes = _outcomes_from_fixtures()

    assert outcomes == {
        "pr_number": 385,
        "opened_at": "2026-09-02T15:41:23Z",
        "merged_at": "2026-09-02T17:58:52Z",
        "open_to_merge_hours": 2.29,
        "first_pass_ci": True,
        "fix_commits_after_first_red": 0,
        "review_cycles": 6,
        "additions": 4242,
        "deletions": 14,
        "changed_files": 57,
        "review_churn_loc": 2399,
        "review_cost_usd": None,
        "review_runs": None,
        "ready_to_merge_hours": None,
        "refutation_cost_usd": None,
        "refutation_runs": None,
        "drift_events_by_type": None,
        "authoring_stages": None,
        "second_review_findings": None,
    }


def test_first_pass_ci_is_true_when_the_first_pushed_head_was_all_green() -> None:
    """A PR opened after its last push has that green head as its first push.

    Same recorded responses, opened once the branch had reached the head whose
    fourteen checks all concluded success: first_pass_ci is true, and the fix
    count is unaffected (only advisory runs ever went red on #385).
    """
    outcomes = _outcomes_from_fixtures(
        pull_overrides={"created_at": "2026-09-02T17:00:00Z"},
    )

    assert outcomes["first_pass_ci"] is True
    assert outcomes["fix_commits_after_first_red"] == 0


# The first pushed head of #385 under the recorded pull document.
FIRST_HEAD = "2a32fc21c961156a78e3f6c77f591bf48cd64a04"
REQUIRED_CONTEXTS = frozenset(
    {
        "lint-typecheck-test",
        "workflow-lint",
        "story-post-exec-gate / post-exec-gate",
        "story-lint / story-lint",
    }
)


def _ruleset_routes(
    *,
    list_overrides: dict[int, dict[str, JsonValue]] | None = None,
    detail_overrides: dict[int, dict[str, JsonValue]] | None = None,
) -> dict[str, JsonValue]:
    """Routes for the recorded rulesets responses, optionally patched per ruleset id."""
    recorded = _as_mapping(_fixture("rulesets.json"))
    listing: list[JsonValue] = []
    for raw in _as_sequence(recorded["list"]):
        entry = dict(_as_mapping(raw))
        entry.update((list_overrides or {}).get(int(str(entry["id"])), {}))
        listing.append(entry)
    routes: dict[str, JsonValue] = {f"repos/{FIXTURE_SLUG}/rulesets": listing}
    for ruleset_id, raw in _as_mapping(recorded["details"]).items():
        detail = dict(_as_mapping(raw))
        detail.update((detail_overrides or {}).get(int(ruleset_id), {}))
        routes[f"repos/{FIXTURE_SLUG}/rulesets/{ruleset_id}"] = detail
    return routes


def _wave_runs() -> list[dict[str, JsonValue]]:
    """The recorded check runs of PR #593's first pushed head (METH-179's wave PR)."""
    payload = _as_mapping(_fixture("check-runs-wave-first-head.json"))
    return [dict(_as_mapping(run)) for run in _as_sequence(payload["check_runs"])]


def _with_conclusions(
    runs: list[dict[str, JsonValue]], **by_name: JsonValue
) -> list[dict[str, JsonValue]]:
    patched = []
    for run in runs:
        entry = dict(run)
        if entry["name"] in by_name:
            entry["conclusion"] = by_name[str(entry["name"])]
            if entry["conclusion"] is None:
                entry["status"] = "in_progress"
        patched.append(entry)
    return patched


def _head_routes(runs: list[dict[str, JsonValue]]) -> dict[str, JsonValue]:
    check_runs: list[JsonValue] = list(runs)
    return {
        f"repos/{FIXTURE_SLUG}/commits/{FIRST_HEAD}/check-runs": {
            "total_count": len(runs),
            "check_runs": check_runs,
        }
    }


def _wave_outcomes(
    runs: list[dict[str, JsonValue]] | None = None,
    *,
    extra_routes: dict[str, JsonValue] | None = None,
) -> dict[str, JsonValue]:
    """#385's recorded PR with its first pushed head answering *runs* (default: the wave head)."""
    routes = _head_routes(_wave_runs() if runs is None else runs)
    routes.update(extra_routes or {})
    fetch = _recorded_fetcher(extra_routes=routes)
    return derive_outcomes_for_pr(FIXTURE_PR, FIXTURE_SLUG, fetch).as_payload()


def test_first_pass_ci_ignores_advisory_runs_on_the_recorded_wave_head() -> None:
    """(a) The real first head of a wave PR: four required runs green beside advisory reds.

    #593's first pushed head carries ``Cycode: SAST`` = failure and ``review`` =
    cancelled next to the four required checks, all success. Only the required
    checks are evidence, so the first pass is green.
    """
    runs = _wave_runs()
    pairs = {(run["name"], run["conclusion"]) for run in runs}
    assert ("Cycode: SAST", "failure") in pairs
    assert ("review", "cancelled") in pairs
    assert {(name, "success") for name in REQUIRED_CONTEXTS} <= pairs

    outcomes = _wave_outcomes()

    assert outcomes["first_pass_ci"] is True


def test_first_pass_ci_counts_a_skipped_required_run_as_no_evidence() -> None:
    """(a') Three required runs success and one required run skipped is a green first pass."""
    runs = _with_conclusions(_wave_runs(), **{"workflow-lint": "skipped"})

    assert _wave_outcomes(runs)["first_pass_ci"] is True


def test_first_pass_ci_failure_wins_over_a_pending_required_run() -> None:
    """(a'') One required run failure plus one not yet concluded is False (rule 2 before 3)."""
    runs = _with_conclusions(
        _wave_runs(), **{"lint-typecheck-test": "failure", "workflow-lint": None}
    )

    assert _wave_outcomes(runs)["first_pass_ci"] is False


def test_first_pass_ci_is_null_when_every_required_run_skipped() -> None:
    """(a''') All required runs skipped is no evidence either way: None."""
    runs = _with_conclusions(_wave_runs(), **dict.fromkeys(REQUIRED_CONTEXTS, "skipped"))

    assert _wave_outcomes(runs)["first_pass_ci"] is None


def test_first_pass_ci_is_null_when_a_required_name_has_no_run(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """(a'''') Coverage is checked against the required set, not the runs present.

    The required set is two names; the head carries a success run for one of
    them and nothing for the other, so the partial response cannot pass vacuously.
    """
    two_required = {
        "rules": [
            {
                "type": "required_status_checks",
                "parameters": {
                    "required_status_checks": [
                        {"context": "lint-typecheck-test"},
                        {"context": "workflow-lint"},
                    ]
                },
            }
        ]
    }
    runs = [run for run in _wave_runs() if run["name"] == "lint-typecheck-test"]
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _wave_outcomes(
            runs,
            extra_routes=_ruleset_routes(detail_overrides={21011584: two_required}),
        )

    assert outcomes["first_pass_ci"] is None
    assert "workflow-lint" in caplog.text


def test_first_pass_ci_is_false_and_fix_commits_count_after_a_required_failure() -> None:
    """(b) The wave head with one required run failed: red first pass, later commits counted.

    The failure completes at 15:41:54, after which #385 carries ten more commits.
    """
    runs = _with_conclusions(_wave_runs(), **{"lint-typecheck-test": "failure"})
    for run in runs:
        if run["name"] == "lint-typecheck-test":
            run["completed_at"] = "2026-09-02T15:41:54Z"

    outcomes = _wave_outcomes(runs)

    assert outcomes["first_pass_ci"] is False
    assert outcomes["fix_commits_after_first_red"] == 10


def test_first_pass_ci_and_fix_commits_after_first_red_ignore_a_non_required_failure() -> None:
    """(c) Required runs green, a non-required run failed: True, and nothing went red.

    Every non-success run on #385's commits is advisory (Cycode, review, the
    review-skill evals), so under the required-check definition no fix commit
    followed a red.
    """
    runs = _wave_runs()
    assert any(
        run["name"] not in REQUIRED_CONTEXTS and run["conclusion"] == "failure" for run in runs
    )

    outcomes = _wave_outcomes(runs)

    assert outcomes["first_pass_ci"] is True
    assert outcomes["fix_commits_after_first_red"] == 0


@pytest.mark.parametrize("enforcement", ["evaluate", "disabled"])
def test_required_check_names_ignores_a_ruleset_not_actively_enforced(enforcement: str) -> None:
    """(c') An ``evaluate`` or ``disabled`` ruleset stages checks; it does not require them."""
    import methodology_framework.populate_acus as populate_acus

    routes = _ruleset_routes(
        list_overrides={21011584: {"enforcement": enforcement}},
        detail_overrides={21011584: {"enforcement": enforcement}},
    )

    assert populate_acus.required_check_names(FIXTURE_SLUG, routes.get) is None


def test_required_check_names_falls_back_to_ci_yml_job_names_on_403(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """(d) Rulesets unreadable (403 -> None): the ci.yml job names are the required set.

    The wave head still reads green: the reusable-workflow callers' runs
    (``changes / classify-docs-only``, ``story-lint / story-lint``, ...) carry the
    calling job id as their first segment.
    """
    import methodology_framework.populate_acus as populate_acus

    runs = _wave_runs()
    fetch = _recorded_fetcher(extra_routes=_head_routes(runs), missing=("/rulesets",))
    repo_root = Path(__file__).resolve().parent.parent
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = populate_acus.derive_outcomes_for_pr(
            FIXTURE_PR, FIXTURE_SLUG, fetch, repo_root=repo_root
        ).as_payload()

    assert outcomes["first_pass_ci"] is True
    assert (
        "first_pass_ci: rulesets unreadable — using ci.yml job names "
        "(changes, lint-typecheck-test, story-lint, story-post-exec-gate, workflow-lint)"
    ) in caplog.text


def test_first_pass_ci_is_null_with_neither_rulesets_nor_ci_yml(tmp_path: Path) -> None:
    """(d) A repo with neither source yields None for the field, never a guess."""
    import methodology_framework.populate_acus as populate_acus

    fetch = _recorded_fetcher(extra_routes=_head_routes(_wave_runs()), missing=("/rulesets",))
    outcomes = populate_acus.derive_outcomes_for_pr(
        FIXTURE_PR, FIXTURE_SLUG, fetch, repo_root=tmp_path
    ).as_payload()

    assert outcomes["first_pass_ci"] is None
    assert outcomes["fix_commits_after_first_red"] is None


def test_required_check_names_parses_the_recorded_rulesets() -> None:
    """(e) The recorded two-ruleset response: main-protection's contexts.

    ``fb-protection`` targets ``refs/heads/fb/**``, not the default branch, so it
    contributes nothing until its conditions include the default branch.
    """
    import methodology_framework.populate_acus as populate_acus

    assert populate_acus.required_check_names(FIXTURE_SLUG, _ruleset_routes().get) == (
        REQUIRED_CONTEXTS
    )


def test_required_check_names_returns_the_union_over_rulesets() -> None:
    """(e) Both rulesets covering the default branch: the union of their contexts."""
    import methodology_framework.populate_acus as populate_acus

    recorded = _as_mapping(_as_mapping(_fixture("rulesets.json"))["details"])
    fb_rules = [dict(_as_mapping(rule)) for rule in _as_sequence(recorded["25325228"]["rules"])]  # type: ignore[index]
    for rule in fb_rules:
        if rule["type"] == "required_status_checks":
            params = dict(_as_mapping(rule["parameters"]))
            params["required_status_checks"] = [{"context": "fb-only-check"}]
            rule["parameters"] = params
    routes = _ruleset_routes(
        detail_overrides={
            25325228: {
                "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
                "rules": list(fb_rules),
            }
        }
    )

    assert populate_acus.required_check_names(FIXTURE_SLUG, routes.get) == (
        REQUIRED_CONTEXTS | {"fb-only-check"}
    )


def test_required_check_names_is_fetched_once_per_fetcher() -> None:
    """The rulesets are read once per populate run, not once per story."""
    import methodology_framework.populate_acus as populate_acus

    routes = _ruleset_routes()
    calls: list[str] = []

    def fetch(path: str) -> JsonValue | None:
        calls.append(path)
        return routes.get(path)

    first = populate_acus.required_check_names(FIXTURE_SLUG, fetch)
    second = populate_acus.required_check_names(FIXTURE_SLUG, fetch)

    assert first == second == REQUIRED_CONTEXTS
    assert calls.count(f"repos/{FIXTURE_SLUG}/rulesets") == 1


def test_first_pass_ci_is_null_when_the_first_pushed_head_has_no_check_runs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """No recorded checks on that head is unknown, not green."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(
            pull_overrides={"created_at": "2026-09-02T15:30:00Z"},
        )

    assert outcomes["first_pass_ci"] is None
    assert "first_pass_ci is null" in caplog.text


def test_first_pass_ci_is_null_when_no_commit_predates_the_pr(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A PR with no commit at or before it opened has no derivable first head."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(
            pull_overrides={"created_at": "2026-09-02T15:00:00Z"},
        )

    assert outcomes["first_pass_ci"] is None
    assert "first pushed head is unknown" in caplog.text


def test_review_churn_is_zero_when_nothing_was_pushed_after_the_first_head() -> None:
    """A PR opened on its final head has size but no churn — zero, not null."""
    outcomes = _outcomes_from_fixtures(
        pull_overrides={"created_at": "2026-09-02T18:00:00Z"},
    )

    assert outcomes["review_churn_loc"] == 0
    assert outcomes["additions"] == 4242


def test_review_churn_is_null_when_the_first_pushed_head_is_unknown(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """No derivable first head means no post-head cutoff, so no churn value."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(
            pull_overrides={"created_at": "2026-09-02T15:00:00Z"},
        )

    assert outcomes["review_churn_loc"] is None
    assert outcomes["changed_files"] == 57
    assert "review_churn_loc is null" in caplog.text


def test_review_churn_is_null_when_a_commit_carries_no_readable_stats(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unreadable per-commit read nulls the churn sum rather than undercounting."""
    last_commit = _as_mapping(_as_sequence(_fixture("commits.json"))[-1])["sha"]
    assert isinstance(last_commit, str)

    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(missing=(f"commits/{last_commit}",))

    assert outcomes["review_churn_loc"] is None
    assert outcomes["fix_commits_after_first_red"] == 0
    assert "review_churn_loc is null" in caplog.text


def test_size_fields_are_null_when_the_pr_document_omits_them(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A PR document without size totals nulls those three fields alone."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(
            pull_overrides={"additions": None, "deletions": None, "changed_files": None},
        )

    assert outcomes["additions"] is None
    assert outcomes["deletions"] is None
    assert outcomes["changed_files"] is None
    assert outcomes["review_churn_loc"] == 2399
    assert "carries no size totals" in caplog.text


def test_unmerged_pr_has_null_hours_and_keeps_the_other_fields() -> None:
    """Each field degrades on its own: an open PR still has CI and cycle facts."""
    outcomes = _outcomes_from_fixtures(pull_overrides={"merged_at": None})

    assert outcomes["merged_at"] is None
    assert outcomes["open_to_merge_hours"] is None
    assert outcomes["first_pass_ci"] is True
    assert outcomes["review_cycles"] == 6


def test_unreadable_reviews_null_only_review_cycles(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unreadable reviews response nulls its own field and nothing else."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(missing=("/reviews",))

    assert outcomes["review_cycles"] is None
    assert outcomes["first_pass_ci"] is True
    assert outcomes["fix_commits_after_first_red"] == 0
    assert "review_cycles is null" in caplog.text


def test_unreadable_pull_records_only_the_pr_number(caplog: pytest.LogCaptureFixture) -> None:
    """When the PR document itself cannot be read, every derived field is null."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        outcomes = _outcomes_from_fixtures(missing=(f"pulls/{FIXTURE_PR}",))

    assert outcomes["pr_number"] == FIXTURE_PR
    assert all(outcomes[name] is None for name in OUTCOME_FIELDS if name != "pr_number")
    assert "is unreadable" in caplog.text


def test_pr_number_comes_from_the_commit_that_carries_the_notes() -> None:
    """Linkage: the notes-introducing commit resolves to its PR."""
    merge_sha = _as_mapping(_fixture("pull.json"))["merge_commit_sha"]
    assert isinstance(merge_sha, str)

    assert derive_pr_number(merge_sha, FIXTURE_SLUG, _recorded_fetcher()) == FIXTURE_PR


def test_pr_number_is_null_when_no_pr_in_this_repo_contains_the_commit(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The cross-repo case: no local PR, so the whole block is null, not guessed."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        number = derive_pr_number("0" * 40, FIXTURE_SLUG, _recorded_fetcher())

    assert number is None
    assert "outcomes are null" in caplog.text


def _story_with_implementation_pr(value: str) -> str:
    return f"""\
## Post-execution notes

```yaml
implementation_pr: "{value}"
```
"""


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://github.com/invoice-cloud/Flywheel/pull/385", ("invoice-cloud/Flywheel", 385)),
        (
            "https://github.com/invoice-cloud/Flywheel/pull/385/",
            ("invoice-cloud/Flywheel", 385),
        ),
        (
            "https://github.com/invoice-cloud/Flywheel/pull/385/files",
            ("invoice-cloud/Flywheel", 385),
        ),
        (
            "https://github.com/invoice-cloud/Flywheel/pull/385/files/",
            ("invoice-cloud/Flywheel", 385),
        ),
    ],
)
def test_implementation_pr_from_content_parses_github_urls(
    value: str,
    expected: tuple[str, int],
) -> None:
    assert implementation_pr_from_content(_story_with_implementation_pr(value)) == expected


@pytest.mark.parametrize("value", ["#123", "", "garbage"])
def test_implementation_pr_from_content_rejects_non_urls(
    value: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    story_path = Path("docs/stories/stories/example.md")
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        assert (
            implementation_pr_from_content(
                _story_with_implementation_pr(value),
                story_path=story_path,
            )
            is None
        )

    assert str(story_path) in caplog.text


def _recording_fixture_fetcher(
    *,
    slug: str = FIXTURE_SLUG,
    pull_number: int = FIXTURE_PR,
    initial: JsonFetcher | None = None,
) -> tuple[JsonFetcher, list[str]]:
    base = initial or _recorded_fetcher()
    requested: list[str] = []
    fixture_prefix = f"repos/{FIXTURE_SLUG}/"
    target_prefix = f"repos/{slug}/"

    def fetch(path: str) -> JsonValue | None:
        requested.append(path)
        translated = path.replace(target_prefix, fixture_prefix, 1)
        if path == f"repos/{slug}/pulls/{pull_number}":
            translated = f"repos/{FIXTURE_SLUG}/pulls/{FIXTURE_PR}"
        return base(translated)

    return fetch, requested


def test_derive_story_outcomes_uses_same_repo_implementation_pr_without_notes_lookup(
    tmp_path: Path,
) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(
        _story_with_implementation_pr("https://github.com/invoice-cloud/Flywheel/pull/385"),
        encoding="utf-8",
    )
    fetch, requested = _recording_fixture_fetcher()

    outcomes = derive_story_outcomes(
        story_path,
        Path("docs/stories"),
        FIXTURE_SLUG,
        fetch,
        repo_root=tmp_path,
    )

    assert outcomes is not None
    assert outcomes["pr_number"] == FIXTURE_PR
    assert outcomes["source"] == "implementation_pr"
    assert not any("/commits/" in path and path.endswith("/pulls") for path in requested)


def test_derive_story_outcomes_uses_cross_repo_implementation_pr(tmp_path: Path) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(
        _story_with_implementation_pr("https://github.com/other/project/pull/385"),
        encoding="utf-8",
    )
    fetch, requested = _recording_fixture_fetcher(slug="other/project")

    outcomes = derive_story_outcomes(
        story_path,
        Path("docs/stories"),
        FIXTURE_SLUG,
        fetch,
        repo_root=tmp_path,
    )

    assert outcomes is not None
    assert outcomes["pr_number"] == FIXTURE_PR
    assert outcomes["source"] == "implementation_pr"
    assert requested[0] == "repos/other/project/pulls/385"
    assert requested.count("repos/other/project/pulls/385") == 1
    assert all(path.startswith("repos/other/project/") for path in requested)


def test_derive_story_outcomes_returns_none_for_unreadable_cross_repo_pr(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    story_path = tmp_path / "story.md"
    url = "https://github.com/other/project/pull/404"
    story_path.write_text(_story_with_implementation_pr(url), encoding="utf-8")
    requested: list[str] = []

    def fetch(path: str) -> JsonValue | None:
        requested.append(path)
        return None

    with caplog.at_level(logging.WARNING, logger="methodology_framework.populate_acus"):
        outcomes = derive_story_outcomes(
            story_path,
            Path("docs/stories"),
            FIXTURE_SLUG,
            fetch,
            repo_root=tmp_path,
        )

    assert outcomes is None
    assert requested == ["repos/other/project/pulls/404"]
    assert url in caplog.text
    assert str(story_path) in caplog.text


def test_derive_story_outcomes_falls_back_to_notes_commit_without_field(
    tmp_path: Path,
) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(_story_with_implementation_pr(""), encoding="utf-8")
    merge_sha = _as_mapping(_fixture("pull.json"))["merge_commit_sha"]
    assert isinstance(merge_sha, str)
    fetch = _recorded_fetcher()

    with patch(
        "methodology_framework.populate_acus.find_notes_commit",
        return_value=merge_sha,
    ):
        outcomes = derive_story_outcomes(
            story_path,
            Path("docs/stories"),
            FIXTURE_SLUG,
            fetch,
            repo_root=tmp_path,
        )

    assert outcomes is not None
    assert outcomes["pr_number"] == FIXTURE_PR
    assert outcomes["source"] == "notes_commit"


def test_implementation_pr_wins_over_markdown_writeback_pr(tmp_path: Path) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(
        _story_with_implementation_pr("https://github.com/invoice-cloud/Flywheel/pull/385"),
        encoding="utf-8",
    )
    requested: list[str] = []
    base = _recorded_fetcher()

    def fetch(path: str) -> JsonValue | None:
        requested.append(path)
        if path == f"repos/{FIXTURE_SLUG}/commits/{'f' * 40}/pulls":
            return [
                {
                    "number": 999,
                    "base": {"repo": {"full_name": FIXTURE_SLUG}},
                }
            ]
        return base(path)

    with patch(
        "methodology_framework.populate_acus.find_notes_commit",
        return_value="f" * 40,
    ):
        outcomes = derive_story_outcomes(
            story_path,
            Path("docs/stories"),
            FIXTURE_SLUG,
            fetch,
            repo_root=tmp_path,
        )

    assert outcomes is not None
    assert outcomes["pr_number"] == FIXTURE_PR
    assert outcomes["pr_number"] != 999
    assert not any(path.endswith("/commits/" + "f" * 40 + "/pulls") for path in requested)


# ---------------------------------------------------------------------------
# Story -> PR linkage over real git history
# ---------------------------------------------------------------------------

_TEMPLATE_NOTES_STORY = """\
---
title: A story
jira_key: METH-42
---

## Post-execution notes

```yaml
actual_hours: 0
estimated_hours: 0
agent_session_url: ""
agent_acus: "pending"
```
"""

_WRITTEN_NOTES_STORY = """\
---
title: A story
jira_key: METH-42
---

## Post-execution notes

```yaml
actual_hours: 3.5
estimated_hours: 4
agent_session_url: "https://app.devin.ai/sessions/abc123def456"
agent_acus: "pending"
```
"""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _story_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "docs" / "stories" / "stories").mkdir(parents=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "T")
    return repo


def test_find_notes_commit_is_the_commit_that_wrote_the_notes(tmp_path: Path) -> None:
    """Filing does not count; the commit that wrote real notes does."""
    repo = _story_repo(tmp_path)
    rel = Path("docs/stories/stories/a-story.md")
    (repo / rel).write_text(_TEMPLATE_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "file the story")
    (repo / rel).write_text(_WRITTEN_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "implement the story")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    found = find_notes_commit(rel, Path("docs/stories"), repo_root=repo)

    assert found == head


def test_find_notes_commit_follows_the_retire_move(tmp_path: Path) -> None:
    """A retired story's history is read across the done-tier rename."""
    repo = _story_repo(tmp_path)
    rel = Path("docs/stories/stories/a-story.md")
    (repo / rel).write_text(_WRITTEN_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "implement the story")
    implemented = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    done = repo / "docs" / "stories" / "done" / "stories"
    done.mkdir(parents=True)
    _git(repo, "mv", str(rel), "docs/stories/done/stories/a-story.md")
    _git(repo, "commit", "-qm", "retire the story")

    found = find_notes_commit(
        Path("docs/stories/done/stories/a-story.md"),
        Path("docs/stories"),
        repo_root=repo,
    )

    assert found == implemented


def test_find_notes_commit_is_null_for_a_story_never_executed_here(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The cross-repo shape: the story exists here, its implementation does not."""
    repo = _story_repo(tmp_path)
    rel = Path("docs/stories/stories/a-story.md")
    (repo / rel).write_text(_TEMPLATE_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "file the story")

    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        found = find_notes_commit(rel, Path("docs/stories"), repo_root=repo)

    assert found is None
    assert "no revision of" in caplog.text


def test_derive_story_outcomes_is_null_without_a_linkable_commit(tmp_path: Path) -> None:
    """No linkage means a null block — never a partially guessed one."""
    repo = _story_repo(tmp_path)
    rel = Path("docs/stories/stories/a-story.md")
    (repo / rel).write_text(_TEMPLATE_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "file the story")

    outcomes = derive_story_outcomes(
        rel,
        Path("docs/stories"),
        FIXTURE_SLUG,
        _recorded_fetcher(),
        repo_root=repo,
    )

    assert outcomes is None


# ---------------------------------------------------------------------------
# Wiring: the writeback carries the block
# ---------------------------------------------------------------------------


def test_outcomes_deriver_is_disabled_without_github_configuration(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Unconfigured GitHub credentials are a quiet opt-out, like the Jira sweep."""
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        assert build_outcomes_deriver({}) is None
        assert build_outcomes_deriver({"GITHUB_TOKEN": "t"}) is None

    assert "outcome derivation is disabled" in caplog.text.lower()


def test_sidecar_carries_the_derived_outcomes(tmp_path: Path) -> None:
    """The writeback is where the outcomes block lands, beside the stamps."""
    story_path = tmp_path / "story.md"
    story_path.write_text(_WRITTEN_NOTES_STORY, encoding="utf-8")
    derived = _outcomes_from_fixtures()

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        scan_and_populate(
            str(tmp_path / "*.md"),
            "fake-token",
            "org-myorg",
            outcomes_deriver=lambda path: derived,
        )

    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["outcomes"] == derived


def test_sidecar_outcomes_are_null_without_a_deriver(tmp_path: Path) -> None:
    """No deriver, no outcomes — and the ACU writeback is unaffected."""
    story_path = tmp_path / "story.md"
    story_path.write_text(_WRITTEN_NOTES_STORY, encoding="utf-8")

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["outcomes"] is None
    assert sidecar["agent_acus"] == 7.5


def test_a_raising_deriver_never_costs_the_acu_writeback(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Outcome enrichment is best-effort: the ACU value is the thing that matters."""
    story_path = tmp_path / "story.md"
    story_path.write_text(_WRITTEN_NOTES_STORY, encoding="utf-8")

    def explode(path: Path) -> dict[str, JsonValue] | None:
        raise RuntimeError("GitHub is having a day")

    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 7.5, "status": "finished"}

        with caplog.at_level(logging.WARNING, logger="methodology_framework.populate_acus"):
            results = scan_and_populate(
                str(tmp_path / "*.md"),
                "fake-token",
                "org-myorg",
                outcomes_deriver=explode,
            )

    assert results[0].acus == 7.5
    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["outcomes"] is None
    assert "Could not derive outcomes" in caplog.text


def test_notes_written_reads_the_agent_fields_not_the_populator_stamp() -> None:
    """The predicate keys on agent-written notes, with agent_acus still pending."""
    assert notes_written(_WRITTEN_NOTES_STORY) is True
    assert notes_written(_TEMPLATE_NOTES_STORY) is False


# --- Claude Review cost (METH-162) ------------------------------------------------


def test_outcome_fields_order_is_stable() -> None:
    """New outcomes append; existing positions never move (schema_version stays 1)."""
    assert OUTCOME_FIELDS == (
        "pr_number",
        "opened_at",
        "merged_at",
        "open_to_merge_hours",
        "first_pass_ci",
        "fix_commits_after_first_red",
        "review_cycles",
        "additions",
        "deletions",
        "changed_files",
        "review_churn_loc",
        "review_cost_usd",
        "review_runs",
        "ready_to_merge_hours",
        "refutation_cost_usd",
        "refutation_runs",
        "drift_events_by_type",
        "authoring_stages",
        "second_review_findings",
    )


def test_written_outcome_fields_follow_outcome_fields_order(tmp_path: Path) -> None:
    """A derived sidecar ``outcomes`` block carries every field in OUTCOME_FIELDS order."""
    repo, story, filing = _filing_repo(tmp_path)

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, _filing_routes(filing).get, repo_root=repo
    )

    assert outcomes is not None
    assert tuple(name for name in outcomes if name != "source") == OUTCOME_FIELDS


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            "<!-- flywheel-review cost_usd=1.2345 runs=3 -->\nReviewed abc: no findings.",
            ReviewCost(cost_usd=1.2345, runs=3),
        ),
        ("<!-- flywheel-review runs=2 cost_usd=0.5000 -->", ReviewCost(cost_usd=0.5, runs=2)),
        ("<!-- flywheel-review -->\nReviewed abc: no findings.", None),
        ("Reviewed abc: no findings.", None),
    ],
)
def test_review_marker_parsing(body: str, expected: ReviewCost | None) -> None:
    assert parse_review_marker(body) == expected


def _sticky(cost: float, runs: int) -> JsonValue:
    return [
        {"user": {"login": "someone"}, "body": "LGTM"},
        {
            "user": {"login": "github-actions[bot]"},
            "body": f"<!-- flywheel-review cost_usd={cost:.4f} runs={runs} -->\nReviewed x.",
        },
    ]


def _filing_repo(tmp_path: Path) -> tuple[Path, Path, str]:
    """Two stories filed in one commit; the first is then implemented."""
    repo = _story_repo(tmp_path)
    stories = repo / "docs" / "stories" / "stories"
    (stories / "a-story.md").write_text(_TEMPLATE_NOTES_STORY, encoding="utf-8")
    (stories / "b-story.md").write_text(_TEMPLATE_NOTES_STORY, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "file two stories")
    filing = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    (stories / "a-story.md").write_text(
        _story_with_implementation_pr(f"https://github.com/{FIXTURE_SLUG}/pull/20"),
        encoding="utf-8",
    )
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "implement a-story")
    return repo, stories / "a-story.md", filing


def _filing_routes(filing: str) -> dict[str, JsonValue]:
    return {
        f"repos/{FIXTURE_SLUG}/commits/{filing}/pulls": [
            {"number": 10, "base": {"repo": {"full_name": FIXTURE_SLUG}}}
        ],
        f"repos/{FIXTURE_SLUG}/pulls/10/files": [
            {"filename": "docs/stories/stories/a-story.md", "status": "added"},
            {"filename": "docs/stories/stories/b-story.md", "status": "added"},
            {"filename": "docs/stories/stories/epic.md", "status": "added"},
            {"filename": "src/other.py", "status": "added"},
        ],
    }


def test_review_cost_adds_the_share_of_the_filing_pr(tmp_path: Path) -> None:
    repo, story, filing = _filing_repo(tmp_path)
    routes = {
        **_filing_routes(filing),
        f"repos/{FIXTURE_SLUG}/issues/20/comments": _sticky(1.0, 2),
        f"repos/{FIXTURE_SLUG}/issues/10/comments": _sticky(3.0, 1),
    }

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, routes.get, repo_root=repo
    )

    assert outcomes is not None
    # 1.0 from the implementation PR + 3.0 / 2 story files added by the filing PR.
    assert outcomes["review_cost_usd"] == pytest.approx(2.5)
    assert outcomes["review_runs"] == 3


def test_review_cost_is_null_without_any_marker(tmp_path: Path) -> None:
    repo, story, filing = _filing_repo(tmp_path)
    routes = {
        **_filing_routes(filing),
        f"repos/{FIXTURE_SLUG}/issues/20/comments": [{"user": {"login": "x"}, "body": "hi"}],
    }

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, routes.get, repo_root=repo
    )

    assert outcomes is not None
    assert outcomes["review_cost_usd"] is None
    assert outcomes["review_runs"] is None
    assert outcomes["refutation_cost_usd"] is None
    assert outcomes["refutation_runs"] is None


# --- Refutation cost and typed drift events (review-and-refutation-cost-recorded-in-sidecar)

_REVIEW_LINE = "<!-- flywheel-review cost_usd=1.0000 runs=2 -->\nReviewed abc: no findings."


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            _REVIEW_LINE
            + "\n\n<!-- flywheel-refutation cost_usd=0.7500 runs=3 round=2 -->\n"
            + "refutation: 1 new finding(s).\n<!-- /flywheel-refutation -->",
            ReviewCost(cost_usd=0.75, runs=3),
        ),
        (
            "<!-- flywheel-refutation round=1 runs=1 cost_usd=0.2500 -->",
            ReviewCost(cost_usd=0.25, runs=1),
        ),
        (_REVIEW_LINE + "\n\n<!-- flywheel-refutation -->\n<!-- /flywheel-refutation -->", None),
        (_REVIEW_LINE + "\n\n<!-- flywheel-refutation runs=1 round=1 -->", None),
        (_REVIEW_LINE + "\n\n<!-- flywheel-refutation cost_usd=0.1000 round=1 -->", None),
        (_REVIEW_LINE, None),
    ],
)
def test_refutation_marker_parsing(body: str, expected: ReviewCost | None) -> None:
    assert parse_refutation_marker(body) == expected


def test_stage_totals_do_not_shadow_either_whole_pr_marker_reader() -> None:
    review_stage = (
        'stage=stories stage_totals={"requirements":{"runs":2,"cost_usd":0.4,"findings":1},'
        '"stories":{"runs":1,"cost_usd":0.25,"findings":2}}'
    )
    refute_stage = (
        'stage=stories stage_totals={"requirements":{"runs":1,"cost_usd":0.2,"findings":2,'
        '"rounds":1},"stories":{"runs":2,"cost_usd":0.55,"findings":3,"rounds":2}}'
    )
    body = (
        f"<!-- flywheel-review {review_stage} runs=3 cost_usd=0.6500 -->\n"
        "Reviewed abc: no findings.\n\n"
        f"<!-- flywheel-refutation {refute_stage} runs=3 cost_usd=0.7500 round=3 -->\n"
        "<!-- /flywheel-refutation -->"
    )
    assert parse_review_marker(body) == ReviewCost(cost_usd=0.65, runs=3)
    assert parse_refutation_marker(body) == ReviewCost(cost_usd=0.75, runs=3)
    assert parse_review_marker(f"<!-- flywheel-review {review_stage} -->") is None
    assert parse_refutation_marker(f"<!-- flywheel-refutation {refute_stage} -->") is None


def _sticky_with_refutation(review: float, refutation: float, runs: int) -> JsonValue:
    return [
        {
            "user": {"login": "someone"},
            "body": f"<!-- flywheel-refutation cost_usd={refutation:.4f} runs=9 round=1 -->",
        },
        {
            "user": {"login": "github-actions[bot]"},
            "body": (
                f"<!-- flywheel-review cost_usd={review:.4f} runs=1 -->\nReviewed x.\n\n"
                f"<!-- flywheel-refutation cost_usd={refutation:.4f} runs={runs} round={runs} -->"
                "\nrefutation: 0 new finding(s).\n<!-- /flywheel-refutation -->"
            ),
        },
    ]


def test_refutation_cost_shares_the_filing_pr_and_counts_its_runs_in_full(
    tmp_path: Path,
) -> None:
    repo, story, filing = _filing_repo(tmp_path)
    routes = {
        **_filing_routes(filing),
        f"repos/{FIXTURE_SLUG}/issues/20/comments": _sticky(1.0, 2),
        f"repos/{FIXTURE_SLUG}/issues/10/comments": _sticky_with_refutation(3.0, 5.0, 4),
    }

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, routes.get, repo_root=repo
    )

    assert outcomes is not None
    # Implementation PR #20 carries no refutation block; 5.0 / 2 story files filed by #10.
    assert outcomes["refutation_cost_usd"] == pytest.approx(2.5)
    assert outcomes["refutation_runs"] == 4
    # The review attribution is unchanged: 1.0 + 3.0 / 2, runs 2 + 1.
    assert outcomes["review_cost_usd"] == pytest.approx(2.5)
    assert outcomes["review_runs"] == 3
    assert outcomes["authoring_stages"] is None
    assert outcomes["second_review_findings"] == 0


@pytest.mark.parametrize(("has_stop", "lead_returns"), [(False, None), (True, 0)])
def test_authoring_outcomes_lead_returns_require_a_stop(
    has_stop: bool, lead_returns: int | None
) -> None:
    comments: list[JsonValue] = [
        {
            "user": {"login": "github-actions[bot]"},
            "body": (
                '<!-- flywheel-review stage_totals={"stories":{"runs":2,"cost_usd":0.5}} -->\n'
                '<!-- flywheel-refutation stage_totals={"stories":{"rounds":1,"cost_usd":1}} -->'
            ),
        }
    ]
    if has_stop:
        comments.append(
            {"body": f"<!-- flywheel-authoring-stop stage=stories commit={'a' * 40} -->"}
        )

    stages, _ = _authoring_outcomes_for_pr(10, FIXTURE_SLUG, lambda _: comments)

    assert stages is not None
    assert stages["stories"] == {
        "review_runs": 2,
        "review_cost_usd": 0.5,
        "refutation_rounds": 1,
        "refutation_cost_usd": 1,
        "findings_raised": None,
        "lead_returns": lead_returns,
    }


def test_authoring_outcomes_read_all_comment_pages() -> None:
    path = f"repos/{FIXTURE_SLUG}/issues/10/comments"
    stop = f"<!-- flywheel-authoring-stop stage=outlines commit={'a' * 40} -->"
    responses: dict[str, JsonValue] = {
        path: [{"body": "ordinary comment"}] * 99 + [{"body": stop}],
        f"{path}?page=2": [
            {"body": stop + "\r\nPlease approve."},
            {"body": f"quoted marker\n{stop}"},
            {"body": stop.replace("a" * 40, "abc")},
            {"body": "second-review: additional finding"},
            {"body": "Quoted second-review: not a finding"},
            {"body": " second-review: leading space"},
        ],
    }

    assert _authoring_outcomes_for_pr(10, FIXTURE_SLUG, responses.get) == (
        {
            "outlines": {
                "review_runs": None,
                "review_cost_usd": None,
                "refutation_rounds": None,
                "refutation_cost_usd": None,
                "findings_raised": None,
                "lead_returns": 1,
            }
        },
        1,
    )
    del responses[f"{path}?page=2"]
    assert _authoring_outcomes_for_pr(10, FIXTURE_SLUG, responses.get) == (None, None)


@pytest.mark.parametrize(
    "comments",
    [
        [],
        [
            {
                "user": {"login": "github-actions[bot]"},
                "body": '<!-- flywheel-review stage_totals={"stories":bad} -->',
            },
            {
                "user": {"login": "someone"},
                "body": '<!-- flywheel-review stage_totals={"stories":{"runs":99}} -->',
            },
        ],
    ],
)
def test_authoring_outcomes_do_not_infer_stages_from_missing_or_invalid_totals(
    comments: JsonValue,
) -> None:
    assert _authoring_outcomes_for_pr(10, FIXTURE_SLUG, lambda _: comments) == (None, 0)


def test_refutation_and_review_markers_share_one_comments_fetch(tmp_path: Path) -> None:
    repo, story, filing = _filing_repo(tmp_path)
    routes = {
        **_filing_routes(filing),
        f"repos/{FIXTURE_SLUG}/issues/20/comments": _sticky(1.0, 2),
        f"repos/{FIXTURE_SLUG}/issues/10/comments": _sticky_with_refutation(3.0, 5.0, 4),
    }
    calls: list[str] = []

    def fetch(path: str) -> JsonValue | None:
        calls.append(path)
        return routes.get(path)

    derive_story_outcomes(story, Path("docs/stories"), FIXTURE_SLUG, fetch, repo_root=repo)

    assert calls.count(f"repos/{FIXTURE_SLUG}/issues/10/comments") == 1
    assert calls.count(f"repos/{FIXTURE_SLUG}/issues/20/comments") == 1


def test_count_drift_events_by_type_prefix() -> None:
    assert count_drift_events(
        ["file_scope_drift: x", "  ci_repeat_fail: y", "interpretation: z"]
    ) == {
        "file_scope_drift": 1,
        "estimate_overrun": 0,
        "ambiguity_escalation": 0,
        "ci_repeat_fail": 1,
        "ac_verification_fail": 0,
        "untyped": 1,
    }
    assert count_drift_events([]) == dict.fromkeys(
        (
            "file_scope_drift",
            "estimate_overrun",
            "ambiguity_escalation",
            "ci_repeat_fail",
            "ac_verification_fail",
            "untyped",
        ),
        0,
    )


def test_drift_events_by_type_reads_the_post_exec_block(tmp_path: Path) -> None:
    repo, story, filing = _filing_repo(tmp_path)
    story.write_text(
        _story_with_implementation_pr(f"https://github.com/{FIXTURE_SLUG}/pull/20").replace(
            "```\n",
            'drift_events:\n  - "file_scope_drift: tests/x.py"\n  - "untyped note"\n```\n',
        ),
        encoding="utf-8",
    )

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, _filing_routes(filing).get, repo_root=repo
    )

    assert outcomes is not None
    assert outcomes["drift_events_by_type"] == {
        "file_scope_drift": 1,
        "estimate_overrun": 0,
        "ambiguity_escalation": 0,
        "ci_repeat_fail": 0,
        "ac_verification_fail": 0,
        "untyped": 1,
    }


def test_drift_events_by_type_is_null_without_a_readable_block(tmp_path: Path) -> None:
    """Unknown, not zero: no ``drift_events`` list to read means None, not all-zero."""
    repo, story, filing = _filing_repo(tmp_path)

    outcomes = derive_story_outcomes(
        story, Path("docs/stories"), FIXTURE_SLUG, _filing_routes(filing).get, repo_root=repo
    )

    assert outcomes is not None
    assert outcomes["drift_events_by_type"] is None


# --- ready_to_merge_hours (metrics-published-per-repo-with-time-to-main) --------


def _keyed_story(tmp_path: Path) -> Path:
    story_path = tmp_path / "story.md"
    story_path.write_text(
        "---\ntitle: A story\njira_key: METH-42\n---\n\n"
        + _story_with_implementation_pr("https://github.com/invoice-cloud/Flywheel/pull/385"),
        encoding="utf-8",
    )
    return story_path


def _merged_at(outcomes: dict[str, JsonValue]) -> datetime:
    merged_at = outcomes["merged_at"]
    assert isinstance(merged_at, str)
    return datetime.fromisoformat(merged_at.replace("Z", "+00:00"))


def test_ready_to_merge_hours_runs_from_the_ready_transition_to_merge(tmp_path: Path) -> None:
    story_path = _keyed_story(tmp_path)
    fetch, _ = _recording_fixture_fetcher()
    baseline = derive_story_outcomes(
        story_path, Path("docs/stories"), FIXTURE_SLUG, fetch, repo_root=tmp_path
    )
    assert baseline is not None
    ready_at = _merged_at(baseline) - timedelta(hours=50, minutes=20)
    asked: list[str] = []

    def ready_entered(key: str) -> datetime | None:
        asked.append(key)
        return ready_at

    outcomes = derive_story_outcomes(
        story_path,
        Path("docs/stories"),
        FIXTURE_SLUG,
        fetch,
        repo_root=tmp_path,
        ready_entered=ready_entered,
    )

    assert outcomes is not None
    assert asked == ["METH-42"]
    assert outcomes["ready_to_merge_hours"] == 50.33
    assert outcomes["open_to_merge_hours"] == baseline["open_to_merge_hours"]


def test_ready_to_merge_hours_is_null_without_a_ready_transition(tmp_path: Path) -> None:
    story_path = _keyed_story(tmp_path)
    fetch, _ = _recording_fixture_fetcher()

    outcomes = derive_story_outcomes(
        story_path,
        Path("docs/stories"),
        FIXTURE_SLUG,
        fetch,
        repo_root=tmp_path,
        ready_entered=lambda key: None,
    )

    assert outcomes is not None
    assert "ready_to_merge_hours" in outcomes
    assert outcomes["ready_to_merge_hours"] is None


def test_ready_to_merge_hours_is_null_without_a_jira_reader(tmp_path: Path) -> None:
    story_path = _keyed_story(tmp_path)
    fetch, _ = _recording_fixture_fetcher()

    outcomes = derive_story_outcomes(
        story_path, Path("docs/stories"), FIXTURE_SLUG, fetch, repo_root=tmp_path
    )

    assert outcomes is not None
    assert outcomes["ready_to_merge_hours"] is None


def test_ready_entered_reader_reads_the_ready_for_agent_status() -> None:
    client = MagicMock()
    client.status_entered_at.return_value = datetime(2026, 10, 1, tzinfo=UTC)

    reader = ready_entered_reader(client)

    assert reader("METH-42") == datetime(2026, 10, 1, tzinfo=UTC)
    client.status_entered_at.assert_called_once_with("METH-42", "Ready for AI agent")


def test_ready_entered_reader_swallows_a_jira_failure(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = MagicMock()
    client.status_entered_at.side_effect = requests.HTTPError("503")

    with caplog.at_level(logging.WARNING, logger="methodology_framework.populate_acus"):
        assert ready_entered_reader(client)("METH-42") is None
    assert "METH-42" in caplog.text


def test_publish_metrics_pages_writes_latest_md(tmp_path: Path) -> None:
    (tmp_path / "docs" / "stories").mkdir(parents=True)

    written = publish_metrics_pages("docs/stories", repo_root=tmp_path)

    assert written == [tmp_path / "docs" / "metrics" / "latest.md"]


def test_publish_metrics_pages_never_fails_the_writeback(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with (
        patch(
            "methodology_framework.populate_acus.write_metrics_pages",
            side_effect=OSError("disk full"),
        ),
        caplog.at_level(logging.WARNING, logger="methodology_framework.populate_acus"),
    ):
        assert publish_metrics_pages("docs/stories", repo_root=tmp_path) == []
    assert "disk full" in caplog.text


def test_build_ready_entered_reader_is_quiet_when_jira_is_unconfigured(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")

    assert build_ready_entered_reader({}) is None
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


@pytest.mark.parametrize(
    "configured",
    [("JIRA_CLOUD_ID",), ("JIRA_OAUTH_CLIENT_ID", "JIRA_OAUTH_CLIENT_SECRET")],
)
def test_build_ready_entered_reader_warns_on_partial_jira_config(
    configured: tuple[str, ...], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="methodology_framework.populate_acus")
    environ = {name: _JIRA_CONFIG[name] for name in configured}

    assert build_ready_entered_reader(environ) is None

    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert message.startswith("::warning::")
    named_missing = message.split(" unset while")[0]
    for name in _JIRA_CONFIG:
        assert (name in named_missing) is (name not in configured)


def test_fetch_session_data_captures_created_at() -> None:
    """METH-158: the v3 ``created_at`` (epoch seconds or ISO) rides on SessionData."""
    with patch("methodology_framework.populate_acus.requests.get") as mock_get:
        mock_resp = mock_get.return_value
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"acus_consumed": 3.5, "created_at": 1760788800}

        result = fetch_session_data_from_devin("abc123", "fake-token", "org-myorg")
        assert result is not None
        assert result.created_at == datetime(2025, 10, 18, 12, 0, tzinfo=UTC)

        mock_resp.json.return_value = {"acus_consumed": 3.5}
        absent = fetch_session_data_from_devin("abc123", "fake-token", "org-myorg")
        assert absent is not None
        assert absent.created_at is None


# ---------------------------------------------------------------------------
# METH-213: every implementation session, and the story's share of authoring
# ---------------------------------------------------------------------------

_LIST_URL = "https://api.devin.ai/v3/organizations/org-myorg/sessions"
_IMPL_PR = "https://github.com/invoice-cloud/Flywheel/pull/77"


def _session_item(session_id: str, acus: float, *pr_urls: str) -> dict[str, object]:
    return {
        "session_id": session_id,
        "acus_consumed": acus,
        "pull_requests": [{"pr_url": url, "pr_state": "open"} for url in pr_urls],
    }


def test_pr_session_acus_follow_every_page() -> None:
    other = "https://github.com/invoice-cloud/Flywheel/pull/9"
    with requests_mock.Mocker() as m:
        m.get(
            _LIST_URL,
            [
                {
                    "json": {
                        "items": [
                            _session_item("devin-aaa", 1.5, _IMPL_PR),
                            _session_item("devin-zzz", 40.0, other),
                            _session_item("devin-bbb", 2.25, other, _IMPL_PR),
                        ],
                        "has_next_page": True,
                        "end_cursor": "cursor-1",
                    }
                },
                {
                    "json": {
                        "items": [_session_item("devin-ccc", 3.0, _IMPL_PR + "/")],
                        "has_next_page": False,
                        "end_cursor": None,
                    }
                },
            ],
        )
        result = fetch_pr_session_acus(_IMPL_PR, "fake-token", "org-myorg")

        assert m.call_count == 2
        assert m.request_history[1].qs["after"] == ["cursor-1"]
    assert result == {"aaa": 1.5, "bbb": 2.25, "ccc": 3.0}


def test_pr_session_acus_return_none_on_a_failed_request() -> None:
    with requests_mock.Mocker() as m:
        m.get(_LIST_URL, status_code=500)
        assert fetch_pr_session_acus(_IMPL_PR, "fake-token", "org-myorg") is None


def _notes_story(implementation_pr: str | None) -> str:
    line = f'implementation_pr: "{implementation_pr}"\n' if implementation_pr else ""
    return (
        "---\ntitle: A story\njira_key: METH-42\n---\n\n## Post-execution notes\n\n"
        "```yaml\nactual_hours: 3.5\n"
        'agent_session_url: "https://app.devin.ai/sessions/abc123def456"\n'
        'agent_acus: "pending"\n' + line + "```\n"
    )


def _mock_notes_session(m: requests_mock.Mocker, acus: float) -> None:
    m.get(f"{_LIST_URL}/devin-abc123def456", json={"acus_consumed": acus, "status": "finished"})


def test_agent_acus_sum_every_implementation_session(tmp_path: Path) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(_notes_story(_IMPL_PR), encoding="utf-8")

    with requests_mock.Mocker() as m:
        _mock_notes_session(m, 6.61)
        m.get(
            _LIST_URL,
            json={
                "items": [
                    _session_item("devin-abc123def456", 6.61, _IMPL_PR),
                    _session_item("devin-fff999", 4.311, _IMPL_PR),
                ],
                "has_next_page": False,
                "end_cursor": None,
            },
        )
        results = scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

    assert results[0].acus == 10.92
    assert "agent_acus: 10.92" in story_path.read_text(encoding="utf-8")
    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["agent_acus"] == 10.92


def test_agent_acus_fall_back_to_the_notes_session_without_implementation_pr(
    tmp_path: Path,
) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(_notes_story(None), encoding="utf-8")

    with requests_mock.Mocker() as m:
        _mock_notes_session(m, 6.61)
        results = scan_and_populate(str(tmp_path / "*.md"), "fake-token", "org-myorg")

        assert [r.url for r in m.request_history] == [f"{_LIST_URL}/devin-abc123def456"]
    assert results[0].acus == 6.61
    sidecar = json.loads((tmp_path / "story.sidecar.json").read_text(encoding="utf-8"))
    assert sidecar["agent_acus"] == 6.61


def _filed_story_repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = _story_repo(tmp_path)
    story = Path("docs/stories/stories/story-a.md")
    (repo / story).write_text("---\ntitle: A\n---\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "docs(stories): file A")
    return repo, story


def _filing_fetcher(repo: Path, story_files: int) -> JsonFetcher:
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    files = [
        {"filename": f"docs/stories/stories/story-{n}.md", "status": "added"}
        for n in range(story_files)
    ]
    responses: dict[str, JsonValue] = {
        f"repos/invoice-cloud/Flywheel/commits/{sha}/pulls": [
            {"number": 12, "base": {"repo": {"full_name": "invoice-cloud/Flywheel"}}}
        ],
        "repos/invoice-cloud/Flywheel/pulls/12/files": files,
    }
    return responses.get


def test_authoring_cost_is_shared_over_the_filing_prs_story_files(tmp_path: Path) -> None:
    repo, story = _filed_story_repo(tmp_path)
    asked: list[str] = []

    def session_acus(pr_url: str) -> dict[str, float] | None:
        asked.append(pr_url)
        return {"s1": 5.5, "s2": 3.5}

    cost = derive_authoring_cost(
        story,
        Path("docs/stories"),
        "invoice-cloud/Flywheel",
        _filing_fetcher(repo, 3),
        repo_root=repo,
        session_acus=session_acus,
    )

    assert cost == (3.0, 2)
    assert asked == ["https://github.com/invoice-cloud/Flywheel/pull/12"]


def test_authoring_cost_is_null_without_a_session(tmp_path: Path) -> None:
    repo, story = _filed_story_repo(tmp_path)
    for lookup in ({}, None):
        cost = derive_authoring_cost(
            story,
            Path("docs/stories"),
            "invoice-cloud/Flywheel",
            _filing_fetcher(repo, 3),
            repo_root=repo,
            session_acus=lambda _url, result=lookup: result,
        )
        assert cost == (None, None)


# ---------------------------------------------------------------------------
# METH-219: authoring sessions named in the filing PR or listed for it
# ---------------------------------------------------------------------------

_FILING_PR = "https://github.com/invoice-cloud/Flywheel/pull/12"


def _banner(session_id: str) -> str:
    """The Devin bot banner as GitHub returns it in Flywheel #748's body."""
    return (
        "Squash-merge this pull request.\n\n<!-- devin-bot-banner-begin -->\n---\n"
        '<p><strong><a href="https://invoicecloud.devinenterprise.com/bots/a87d04c3bf774e38">'
        "Ernest</a> opened this PR for Bpanner</strong><br>\n"
        "Implemented in session <a href="
        f'"https://invoicecloud.devinenterprise.com/sessions/{session_id}">Author stories</a>'
        '<br>\n<a href="https://invoicecloud.devinenterprise.com/review/invoice-cloud/'
        'Flywheel/pull/748">Review&nbsp;with&nbsp;Devin</a> \u00b7 <a href="'
        f"https://invoicecloud.devinenterprise.com/desktop/session/{session_id}?variant=devin"
        '">Open&nbsp;in&nbsp;Devin&nbsp;Desktop</a></p>\n<!-- devin-bot-banner-end -->\n'
    )


def test_session_ids_in_pr_body_read_both_banner_links() -> None:
    banner = _banner("d5bea27636b14e04a69b9a2b1b7d3ffe")
    assert session_ids_in_pr_body(banner) == ["d5bea27636b14e04a69b9a2b1b7d3ffe"]
    body = "Also see https://app.devin.ai/sessions/devin-0a1b2c (follow-up).\n" + banner
    assert session_ids_in_pr_body(body) == ["0a1b2c", "d5bea27636b14e04a69b9a2b1b7d3ffe"]
    assert session_ids_in_pr_body(None) == []
    assert session_ids_in_pr_body("No session here; /review/x/pull/1") == []


def _named_filing_fetcher(repo: Path, story_files: int, body: str | None) -> JsonFetcher:
    routes = _filing_fetcher(repo, story_files)

    def fetch(path: str) -> JsonValue | None:
        if path == "repos/invoice-cloud/Flywheel/pulls/12":
            return {"number": 12, "body": body}
        return routes(path)

    return fetch


def test_authoring_cost_unites_named_and_listed_sessions_once(tmp_path: Path) -> None:
    repo, story = _filed_story_repo(tmp_path)
    body = _banner("named1") + "\nhttps://app.devin.ai/sessions/both22\n"
    reads: list[str] = []

    def session_read(session_id: str) -> float:
        reads.append(session_id)
        return {"named1": 4.0, "both22": 5.0}[session_id]

    cost = derive_authoring_cost(
        story,
        Path("docs/stories"),
        "invoice-cloud/Flywheel",
        _named_filing_fetcher(repo, 3, body),
        repo_root=repo,
        session_acus=lambda _url: {"both22": 9.0, "listed3": 1.0},
        session_read=session_read,
    )

    # both22 counts once, at its individual read; (4.0 + 5.0 + 1.0) / 3 story files.
    assert cost == (3.33, 3)
    assert reads == ["named1", "both22"]


def test_authoring_cost_counts_a_named_session_the_list_misses(tmp_path: Path) -> None:
    repo, story = _filed_story_repo(tmp_path)
    cost = derive_authoring_cost(
        story,
        Path("docs/stories"),
        "invoice-cloud/Flywheel",
        _named_filing_fetcher(repo, 2, _banner("named1")),
        repo_root=repo,
        session_acus=lambda _url: {},
        session_read=lambda _sid: 9.0,
    )
    assert cost == (4.5, 1)


def _null_reason(
    caplog: pytest.LogCaptureFixture,
    story: Path,
    repo: Path,
    fetch: JsonFetcher,
    **kwargs: object,
) -> str:
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        cost = derive_authoring_cost(
            story,
            Path("docs/stories"),
            "invoice-cloud/Flywheel",
            fetch,
            repo_root=repo,
            **kwargs,  # type: ignore[arg-type]
        )
    assert cost == (None, None)
    lines = [r.getMessage() for r in caplog.records if "is null:" in r.getMessage()]
    assert len(lines) == 1
    return lines[0]


def test_every_null_authoring_result_logs_its_reason(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    repo, story = _filed_story_repo(tmp_path)
    fetch = _named_filing_fetcher(repo, 3, None)

    unfiled = Path("docs/stories/stories/never-filed.md")
    line = _null_reason(caplog, unfiled, repo, fetch, session_acus=lambda _url: {})
    assert line.endswith("is null: no filing commit")

    line = _null_reason(caplog, story, repo, lambda _path: None, session_acus=lambda _url: {})
    assert "is null: no filing PR for commit" in line

    line = _null_reason(caplog, story, repo, fetch, session_acus=lambda _url: {})
    assert line.endswith(f"is null: no session named in or listed for {_FILING_PR}")

    line = _null_reason(caplog, story, repo, fetch, session_acus=lambda _url: None)
    assert line.endswith(f"is null: failed read of the Devin session list for {_FILING_PR}")


def test_a_refused_named_session_raises_with_its_status(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    repo, story = _filed_story_repo(tmp_path)
    listed: list[str] = []

    def refused(session_id: str) -> float:
        raise AuthoringSessionUnreadableError(session_id, 403)

    with (
        caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"),
        pytest.raises(AuthoringSessionUnreadableError) as excinfo,
    ):
        derive_authoring_cost(
            story,
            Path("docs/stories"),
            "invoice-cloud/Flywheel",
            _named_filing_fetcher(repo, 3, _banner("named1")),
            repo_root=repo,
            session_acus=lambda url: listed.append(url) or {"other": 1.0},
            session_read=refused,
        )

    assert excinfo.value.session_id == "named1"
    assert excinfo.value.status_code == 403
    assert excinfo.value.filing_pr == _FILING_PR
    assert listed == []
    assert any(
        "is null: failed read of session named1 named in" in r.getMessage() for r in caplog.records
    )


def test_read_named_session_acus_uses_the_individual_session_endpoint() -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-good1", json={"acus_consumed": 2.5, "status": "finished"})
        m.get(f"{_LIST_URL}/devin-gone1", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-gone1", status_code=403)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-gone1", status_code=403)
        m.get(f"{_LIST_URL}/devin-down1", status_code=500)
        assert read_named_session_acus("good1", "fake-token", "org-myorg") == AuthoringRead(
            2.5, "individual session read"
        )
        with pytest.raises(AuthoringSessionUnreadableError) as refused:
            read_named_session_acus("gone1", "fake-token", "org-myorg")
        with pytest.raises(AuthoringSessionUnreadableError) as failed:
            read_named_session_acus("down1", "fake-token", "org-myorg")
    assert (refused.value.session_id, refused.value.status_code) == ("gone1", 403)
    assert (failed.value.session_id, failed.value.status_code) == ("down1", None)


# ---------------------------------------------------------------------------
# METH-222: a refused named session is read from Devin consumption
# ---------------------------------------------------------------------------

_ORG_CONSUMPTION_URL = "https://api.devin.ai/v3/organizations/org-myorg/consumption/daily/sessions"
_ENTERPRISE_CONSUMPTION_URL = "https://api.devin.ai/v3/enterprise/consumption/daily/sessions"


def _consumption(total: float) -> dict[str, object]:
    """A ConsumptionResponse whose day and product subtotals differ from its total."""
    return {
        "total_acus": total,
        "consumption_by_date": [
            {
                "date": 1764000000,
                "acus": 1.25,
                "acus_by_product": {"devin": 1.0, "cascade": 0.25, "terminal": 0.0},
            }
        ],
    }


def _history(m: requests_mock.Mocker) -> list[str]:
    """Every request's URL as sent (query string included), in order."""
    return [request.url for request in m.request_history]


def test_a_readable_named_session_never_reads_consumption() -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-good1", json={"acus_consumed": 2.5, "status": "finished"})
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-good1", json=_consumption(99.0))
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-good1", json=_consumption(99.0))
        read = read_named_session_acus("good1", "fake-token", "org-myorg")
        assert _history(m) == [f"{_LIST_URL}/devin-good1"]
    assert read == AuthoringRead(2.5, "individual session read")


def test_a_refused_named_session_is_read_from_organization_consumption() -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-bot1", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot1", json=_consumption(10.2))
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1", json=_consumption(99.0))
        read = read_named_session_acus("bot1", "fake-token", "org-myorg")
        assert _history(m) == [f"{_LIST_URL}/devin-bot1", f"{_ORG_CONSUMPTION_URL}/devin-bot1"]
    # total_acus, not the day's acus or a product subtotal.
    assert read == AuthoringRead(10.2, "organization consumption read")


def test_an_organization_refusal_falls_back_to_enterprise_consumption() -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-bot1", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot1", status_code=403)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1", json=_consumption(10.2))
        read = read_named_session_acus("devin-bot1", "fake-token", "org-myorg")
        assert _history(m) == [
            f"{_LIST_URL}/devin-bot1",
            f"{_ORG_CONSUMPTION_URL}/devin-bot1",
            f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1",
        ]
    assert read == AuthoringRead(10.2, "enterprise consumption read")


_ORGANIZATION_FAILURES: dict[str, dict[str, object]] = {
    "http-404": {"status_code": 404},
    "http-500": {"status_code": 500},
    "connection-error": {"exc": requests.exceptions.ConnectionError("connection refused")},
    "timeout": {"exc": requests.exceptions.Timeout("read timed out")},
    "malformed-json": {"text": "{not json"},
    "no-numeric-total": {"json": {"total_acus": "10.2", "consumption_by_date": []}},
}


@pytest.mark.parametrize("failure", list(_ORGANIZATION_FAILURES))
def test_organization_consumption_failure_falls_back_to_enterprise(failure: str) -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-bot1", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot1", **_ORGANIZATION_FAILURES[failure])
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1", json=_consumption(10.2))
        read = read_named_session_acus("bot1", "fake-token", "org-myorg")
        assert _history(m) == [
            f"{_LIST_URL}/devin-bot1",
            f"{_ORG_CONSUMPTION_URL}/devin-bot1",
            f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1",
        ]
    assert read == AuthoringRead(10.2, "enterprise consumption read")


def test_all_three_refused_reads_name_the_consumption_permissions() -> None:
    with requests_mock.Mocker() as m:
        for url in (_LIST_URL, _ORG_CONSUMPTION_URL, _ENTERPRISE_CONSUMPTION_URL):
            m.get(f"{url}/devin-bot1", status_code=403)
        with pytest.raises(AuthoringSessionUnreadableError) as refused:
            read_named_session_acus("bot1", "fake-token", "org-myorg")
        assert len(m.request_history) == 3
    assert not isinstance(refused.value, AuthoringSessionZeroConsumptionError)
    assert (refused.value.session_id, refused.value.status_code) == ("bot1", 403)
    assert refused.value.summary == "HTTP 403"
    assert refused.value.outcome == (
        "could not be read (HTTP 403 from the individual session read, the organization "
        "consumption read and the enterprise consumption read; grant ViewOrgConsumption to "
        "an organization service user or ViewAccountConsumption to an enterprise service user)"
    )


@pytest.mark.parametrize(
    ("org_status", "source"),
    [(200, "organization consumption read"), (403, "enterprise consumption read")],
)
def test_a_zero_consumption_response_is_not_a_cost(org_status: int, source: str) -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-bot1", status_code=403)
        if org_status == 200:
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot1", json=_consumption(0))
        else:
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot1", status_code=org_status)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot1", json=_consumption(0.0))
        with pytest.raises(AuthoringSessionZeroConsumptionError) as zero:
            read_named_session_acus("bot1", "fake-token", "org-myorg")
    assert zero.value.session_id == "bot1"
    assert zero.value.summary == "zero consumption response"
    assert zero.value.outcome == (
        f"has a zero consumption response (total_acus 0 from the {source})"
    )


def test_authoring_cost_line_names_each_sessions_source(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    repo, story = _filed_story_repo(tmp_path)
    body = (
        _banner("named1")
        + "\nhttps://app.devin.ai/sessions/bot22\nhttps://app.devin.ai/sessions/both33\n"
    )
    with requests_mock.Mocker() as m:
        m.get(f"{_LIST_URL}/devin-named1", json={"acus_consumed": 4.0, "status": "finished"})
        m.get(f"{_LIST_URL}/devin-bot22", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-bot22", status_code=403)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot22", json=_consumption(6.0))
        m.get(f"{_LIST_URL}/devin-both33", json={"acus_consumed": 5.0, "status": "finished"})
        with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
            cost = derive_authoring_cost(
                story,
                Path("docs/stories"),
                "invoice-cloud/Flywheel",
                _named_filing_fetcher(repo, 3, body),
                repo_root=repo,
                session_acus=lambda _url: {"devin-both33": 9.0, "listed4": 3.0},
                session_read=lambda sid: read_named_session_acus(sid, "fake-token", "org-myorg"),
            )
        assert _history(m) == [
            f"{_LIST_URL}/devin-named1",
            f"{_LIST_URL}/devin-bot22",
            f"{_ORG_CONSUMPTION_URL}/devin-bot22",
            f"{_ENTERPRISE_CONSUMPTION_URL}/devin-bot22",
            f"{_LIST_URL}/devin-both33",
        ]

    # both33 counts once, at its named read; (4.0 + 6.0 + 5.0 + 3.0) / 3 story files.
    assert cost == (6.0, 4)
    (line,) = [r.getMessage() for r in caplog.records if "Authoring cost for" in r.getMessage()]
    assert line == (
        f"Authoring cost for {story}: 4 session(s) from {_FILING_PR} (3 named, 2 listed), "
        "shared over 3: named1 4.0 (individual session read), "
        "bot22 6.0 (enterprise consumption read), both33 5.0 (individual session read), "
        "listed4 3.0 (session list)"
    )


def _walk_logs(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if "session list walk" in r.getMessage()]


def test_session_list_walk_logs_read_and_kept_across_pages(
    caplog: pytest.LogCaptureFixture,
) -> None:
    other = "https://github.com/invoice-cloud/Flywheel/pull/9"
    with (
        caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"),
        requests_mock.Mocker() as m,
    ):
        m.get(
            _LIST_URL,
            [
                {
                    "json": {
                        "items": [
                            _session_item("devin-aaa", 1.5, _FILING_PR),
                            _session_item("devin-zzz", 40.0, other),
                        ],
                        "has_next_page": True,
                        "end_cursor": "cursor-1",
                    }
                },
                {
                    "json": {
                        "items": [
                            _session_item("devin-yyy", 2.0, other),
                            _session_item("devin-ccc", 3.0, _FILING_PR),
                            _session_item("devin-xxx", 1.0),
                        ],
                        "has_next_page": False,
                    }
                },
            ],
        )
        assert fetch_pr_session_acus(_FILING_PR, "fake-token", "org-myorg") == {
            "aaa": 1.5,
            "ccc": 3.0,
        }
    assert _walk_logs(caplog) == [
        f"Devin session list walk for {_FILING_PR}: read 5 session(s), kept 2"
    ]


def test_session_list_walk_logs_an_empty_list(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"),
        requests_mock.Mocker() as m,
    ):
        m.get(_LIST_URL, json={"items": [], "has_next_page": False})
        assert fetch_pr_session_acus(_IMPL_PR, "fake-token", "org-myorg") == {}
    assert _walk_logs(caplog) == [
        f"Devin session list walk for {_IMPL_PR}: read 0 session(s), kept 0"
    ]


def test_session_list_walk_logs_a_failure_after_a_page(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"),
        requests_mock.Mocker() as m,
    ):
        m.get(
            _LIST_URL,
            [
                {
                    "json": {
                        "items": [_session_item("devin-aaa", 1.5, _IMPL_PR)],
                        "has_next_page": True,
                        "end_cursor": "cursor-1",
                    }
                },
                {"status_code": 500},
            ],
        )
        assert fetch_pr_session_acus(_IMPL_PR, "fake-token", "org-myorg") is None
    (line,) = _walk_logs(caplog)
    assert line.startswith(
        f"Devin session list walk for {_IMPL_PR} failed after reading 1 session(s), kept 1: "
    )


def _commit_story(repo: Path, name: str, content: str) -> str:
    (repo / "docs/stories/stories" / name).write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", f"docs(stories): file {name}")
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


_ALL_REFUSED_WARNING = (
    "could not be read (HTTP 403 from the individual session read, the organization "
    "consumption read and the enterprise consumption read; grant ViewOrgConsumption to "
    "an organization service user or ViewAccountConsumption to an enterprise service user)"
)
_ZERO_WARNING = (
    "has a zero consumption response (total_acus 0 from the organization consumption read)"
)
_BOTH_FAILED_WARNING = (
    "could not be read (HTTP 403 from the individual session read; the organization "
    "consumption read failed with HTTP 404; the enterprise consumption read failed with "
    "HTTP 500; grant ViewOrgConsumption to an organization service user or "
    "ViewAccountConsumption to an enterprise service user)"
)


@pytest.mark.parametrize(
    ("outcome", "warning", "summary"),
    [
        ("refused", _ALL_REFUSED_WARNING, "HTTP 403"),
        ("zero", _ZERO_WARNING, "zero consumption response"),
        ("failed", _BOTH_FAILED_WARNING, "organization HTTP 404, enterprise HTTP 500"),
    ],
)
def test_main_nulls_authoring_for_a_named_session_without_a_cost_and_goes_red(
    outcome: str,
    warning: str,
    summary: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Story a's named session has no cost; story b's, read from consumption, is written; exit 1.

    ``refused``: all three reads of aaa111 answer 403. ``zero``: its organization
    consumption read answers ``total_acus`` 0, and enterprise is never read. ``failed``:
    its organization consumption read answers 404 and its enterprise read 500. In every
    case story b's refused session
    bbb222 is costed from organization consumption and the sweep and pages still run.
    """
    import sys

    from methodology_framework.populate_acus import main

    repo = _story_repo(tmp_path)
    sha_a = _commit_story(repo, "a-refused.md", STORY_WITH_PENDING)
    sha_b = _commit_story(repo, "b-readable.md", _SECOND_PENDING_STORY)
    slug = "invoice-cloud/Flywheel"
    routes: dict[str, JsonValue] = {
        f"repos/{slug}/commits/{sha_a}/pulls": [
            {"number": 10, "base": {"repo": {"full_name": slug}}}
        ],
        f"repos/{slug}/commits/{sha_b}/pulls": [
            {"number": 11, "base": {"repo": {"full_name": slug}}}
        ],
        f"repos/{slug}/pulls/10": {"number": 10, "body": _banner("aaa111")},
        f"repos/{slug}/pulls/11": {"number": 11, "body": _banner("bbb222")},
        f"repos/{slug}/pulls/10/files": [
            {"filename": "docs/stories/stories/a-refused.md", "status": "added"}
        ],
        f"repos/{slug}/pulls/11/files": [
            {"filename": "docs/stories/stories/b-readable.md", "status": "added"}
        ],
        # One filing each (METH-224): the single-filing reads and red ending apply.
        _filing_search_path("aaa111"): _search(
            _search_item(10, "2026-11-25T16:51:15Z", _banner("aaa111"))
        ),
        _filing_search_path("bbb222"): _search(
            _search_item(11, "2026-11-25T16:51:15Z", _banner("bbb222"))
        ),
    }
    monkeypatch.chdir(repo)
    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-myorg")
    monkeypatch.setenv("GITHUB_TOKEN", "gh-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", slug)
    for name in (
        "DEVIN_SESSION_API_ROOT",
        "DEVIN_API_ROOT",
        "JIRA_OAUTH_CLIENT_ID",
        "JIRA_OAUTH_CLIENT_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)

    argv = [
        "populate_acus",
        "--story-path-pattern",
        "docs/stories/**/*.md",
        "--stories-dir",
        "docs/stories",
    ]
    with (
        patch.object(sys, "argv", argv),
        patch(
            "methodology_framework.populate_acus.build_github_fetcher",
            return_value=routes.get,
        ),
        requests_mock.Mocker() as m,
        patch("methodology_framework.populate_acus.run_done_move_sweep") as sweep,
        patch("methodology_framework.populate_acus.publish_metrics_pages") as pages,
    ):
        for notes_session in ("abc123def456", "fed654cba321"):
            m.get(
                f"{_LIST_URL}/devin-{notes_session}",
                json={"acus_consumed": 7.5, "status": "finished"},
            )
        m.get(f"{_LIST_URL}/devin-aaa111", status_code=403)
        if outcome == "refused":
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-aaa111", status_code=403)
            m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-aaa111", status_code=403)
        elif outcome == "failed":
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-aaa111", status_code=404)
            m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-aaa111", status_code=500)
        else:
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-aaa111", json=_consumption(0))
            m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-aaa111", json=_consumption(5.0))
        m.get(f"{_LIST_URL}/devin-bbb222", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-bbb222", json=_consumption(4.0))
        m.get(_LIST_URL, json={"items": [], "has_next_page": False})
        sweep.return_value = []
        pages.return_value = []
        result = main()
        enterprise_reads = [
            url for url in _history(m) if url.startswith(f"{_ENTERPRISE_CONSUMPTION_URL}/")
        ]

    out = capsys.readouterr().out
    assert result == 1
    if outcome == "zero":
        assert enterprise_reads == []
    else:
        assert enterprise_reads == [f"{_ENTERPRISE_CONSUMPTION_URL}/devin-aaa111"]
    sweep.assert_called_once()
    pages.assert_called_once()
    assert (
        "::warning::docs/stories/stories/a-refused.md: authoring session aaa111 named in "
        f"https://github.com/invoice-cloud/Flywheel/pull/10 {warning}; "
        "authoring_acus and authoring_sessions are written as null"
    ) in out
    assert f"docs/stories/stories/a-refused.md: session aaa111 ({summary})" in out
    assert (
        "::error::1 authoring session(s) unreadable \u2014 see warnings; "
        "the run populated 2 and retired 0 regardless"
    ) in out

    stories = repo / "docs/stories/stories"
    refused = json.loads((stories / "a-refused.sidecar.json").read_text(encoding="utf-8"))
    readable = json.loads((stories / "b-readable.sidecar.json").read_text(encoding="utf-8"))
    assert refused["agent_acus"] == 7.5
    assert (refused["authoring_acus"], refused["authoring_sessions"]) == (None, None)
    assert (readable["authoring_acus"], readable["authoring_sessions"]) == (4.0, 1)
    assert "agent_acus: 7.5" in (stories / "a-refused.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# METH-224: a session that files more than once is divided by billing day
# ---------------------------------------------------------------------------

_SLUG = "invoice-cloud/Flywheel"
_DIVIDED = "98aaeff74845450ea6abd7a55d08080b"
_NOV25 = 1795593600  # 2026-11-25 08:00 UTC
_NOV26 = 1795680000  # 2026-11-26 08:00 UTC
_DAY = 86400


def _filing_search_path(session_id: str) -> str:
    return "search/issues?q=" + quote_plus(f"repo:{_SLUG} is:pr in:body {session_id}")


def _search_item(
    number: int, created_at: str, body: str, *, merged: bool = True
) -> dict[str, JsonValue]:
    return {
        "number": number,
        "created_at": created_at,
        "body": body,
        "pull_request": {"merged_at": "2026-12-01T00:00:00Z" if merged else None},
    }


def _search(*items: dict[str, JsonValue], total: int | None = None) -> dict[str, JsonValue]:
    return {
        "total_count": len(items) if total is None else total,
        "incomplete_results": False,
        "items": list(items),
    }


def _days(*entries: tuple[int, float]) -> dict[str, object]:
    return {
        "total_acus": sum(acus for _date, acus in entries),
        "consumption_by_date": [
            {
                "date": date,
                "acus": acus,
                "acus_by_product": {"devin": acus, "cascade": 0.0, "terminal": 0.0},
            }
            for date, acus in entries
        ],
    }


_TWO_DAYS = _days((_NOV25, 5.5318274998305945), (_NOV26, 6.041830273865043))


def _filed_pair(
    repo: Path, first: tuple[int, str], second: tuple[int, str], session_id: str = _DIVIDED
) -> dict[str, JsonValue]:
    """Stories a and b, each the one story file of its own filing PR naming *session_id*."""
    sha_a = _commit_story(repo, "a-first.md", STORY_WITH_PENDING)
    sha_b = _commit_story(repo, "b-second.md", _SECOND_PENDING_STORY)
    routes: dict[str, JsonValue] = {}
    for sha, (number, created), name in ((sha_a, first, "a-first"), (sha_b, second, "b-second")):
        routes[f"repos/{_SLUG}/commits/{sha}/pulls"] = [
            {"number": number, "base": {"repo": {"full_name": _SLUG}}}
        ]
        routes[f"repos/{_SLUG}/pulls/{number}"] = {
            "number": number,
            "created_at": created,
            "body": _banner(session_id),
        }
        routes[f"repos/{_SLUG}/pulls/{number}/files"] = [
            {"filename": f"docs/stories/stories/{name}.md", "status": "added"}
        ]
    return routes


def _run_main(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    routes: dict[str, JsonValue],
    register: Callable[[requests_mock.Mocker], None],
) -> tuple[int, list[str]]:
    """Run ``main()`` over *repo* with GitHub answering from *routes*; (exit, Devin URLs read)."""
    import sys

    from methodology_framework.populate_acus import main

    monkeypatch.chdir(repo)
    monkeypatch.setenv("DEVIN_ENTERPRISE_ACU_TOKEN", "token")
    monkeypatch.setenv("DEVIN_ORG_ID", "org-myorg")
    monkeypatch.setenv("GITHUB_TOKEN", "gh-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", _SLUG)
    for name in (
        "DEVIN_SESSION_API_ROOT",
        "DEVIN_API_ROOT",
        "JIRA_OAUTH_CLIENT_ID",
        "JIRA_OAUTH_CLIENT_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)
    argv = [
        "populate_acus",
        "--story-path-pattern",
        "docs/stories/**/*.md",
        "--stories-dir",
        "docs/stories",
    ]
    with (
        patch.object(sys, "argv", argv),
        patch(
            "methodology_framework.populate_acus.build_github_fetcher",
            return_value=routes.get,
        ),
        requests_mock.Mocker() as m,
        patch("methodology_framework.populate_acus.run_done_move_sweep", return_value=[]),
        patch("methodology_framework.populate_acus.publish_metrics_pages", return_value=[]),
    ):
        for notes_session in ("abc123def456", "fed654cba321"):
            m.get(
                f"{_LIST_URL}/devin-{notes_session}",
                json={"acus_consumed": 7.5, "status": "finished"},
            )
        m.get(_LIST_URL, json={"items": [], "has_next_page": False})
        register(m)
        result = main()
        return result, _history(m)


def _authoring(repo: Path, name: str) -> tuple[object, object]:
    sidecar = json.loads(
        (repo / "docs/stories/stories" / f"{name}.sidecar.json").read_text(encoding="utf-8")
    )
    return sidecar["authoring_acus"], sidecar["authoring_sessions"]


def _refused_with_days(days: dict[str, object]) -> Callable[[requests_mock.Mocker], None]:
    def register(m: requests_mock.Mocker) -> None:
        m.get(f"{_LIST_URL}/devin-{_DIVIDED}", status_code=403)
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}", json=days)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-{_DIVIDED}", json=days)

    return register


def test_session_filed_twice_is_divided_by_billing_day(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Filings #778 and #782 name one session; each story is charged its own billing day."""
    repo = _story_repo(tmp_path)
    routes = _filed_pair(repo, (778, "2026-11-25T16:51:15Z"), (782, "2026-11-26T22:32:42Z"))
    routes[_filing_search_path(_DIVIDED)] = _search(
        _search_item(782, "2026-11-26T22:32:42Z", _banner(_DIVIDED)),
        _search_item(778, "2026-11-25T16:51:15Z", _banner(_DIVIDED)),
    )

    result, _reads = _run_main(repo, monkeypatch, routes, _refused_with_days(_TWO_DAYS))

    assert result == 0
    assert _authoring(repo, "a-first") == (5.53, 1)
    assert _authoring(repo, "b-second") == (6.04, 1)


def _divided_fetcher(repo: Path, extra: dict[str, JsonValue]) -> JsonFetcher:
    """Filing PR #12 (one story file, naming _DIVIDED) plus *extra* GitHub routes."""
    routes = _named_filing_fetcher(repo, 1, _banner(_DIVIDED))

    def fetch(path: str) -> JsonValue | None:
        return extra[path] if path in extra else routes(path)

    return fetch


def _story_files(number: int, *statuses: str) -> dict[str, JsonValue]:
    return {
        f"repos/{_SLUG}/pulls/{number}/files": [
            {"filename": f"docs/stories/stories/pr{number}-{n}.md", "status": status}
            for n, status in enumerate(statuses)
        ]
    }


def _derive_divided(
    repo: Path,
    story: Path,
    extra: dict[str, JsonValue],
    days: dict[str, object] | None = None,
    reads: list[str] | None = None,
) -> tuple[float | None, int | None]:
    def session_read(session_id: str) -> AuthoringRead:
        (reads if reads is not None else []).append(f"read {session_id}")
        return AuthoringRead(11.57, "organization consumption read")

    def session_days(session_id: str) -> DailyConsumption:
        (reads if reads is not None else []).append(f"days {session_id}")
        with requests_mock.Mocker() as m:
            m.get(f"{_ORG_CONSUMPTION_URL}/devin-{session_id}", json=days or _TWO_DAYS)
            return read_session_consumption_days(session_id, "fake-token", "org-myorg")

    return derive_authoring_cost(
        story,
        Path("docs/stories"),
        _SLUG,
        _divided_fetcher(repo, extra),
        repo_root=repo,
        session_acus=lambda _url: {},
        session_read=session_read,
        session_days=session_days,
    )


def test_non_filing_and_unmerged_prs_leave_a_single_filing(tmp_path: Path) -> None:
    repo, story = _filed_story_repo(tmp_path)
    extra: dict[str, JsonValue] = {
        _filing_search_path(_DIVIDED): _search(
            _search_item(12, "2026-11-25T16:51:15Z", _banner(_DIVIDED)),
            # Names the session but added no story file (an implementation PR).
            _search_item(20, "2026-11-26T10:00:00Z", _banner(_DIVIDED)),
            # Names the session and added a story file, but was never merged.
            _search_item(21, "2026-11-26T11:00:00Z", _banner(_DIVIDED), merged=False),
            # Merged and adds a story, but only mentions the id outside a session link.
            _search_item(22, "2026-11-26T12:00:00Z", f"id {_DIVIDED} in prose"),
        ),
        **_story_files(20, "modified", "added"),
        **_story_files(21, "added"),
        **_story_files(22, "added"),
    }
    extra[f"repos/{_SLUG}/pulls/20/files"] = [
        {"filename": "src/x.py", "status": "added"},
        {"filename": "docs/stories/stories/s.md", "status": "modified"},
    ]
    reads: list[str] = []
    assert _derive_divided(repo, story, extra, reads=reads) == (11.57, 1)
    # One filing: the individual read (and its consumption fallback), never a division.
    assert reads == [f"read {_DIVIDED}"]


def test_daily_consumption_reads_organization_then_enterprise_without_a_time_range() -> None:
    with requests_mock.Mocker() as m:
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}", status_code=403)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-{_DIVIDED}", json=_TWO_DAYS)
        days = read_session_consumption_days(_DIVIDED, "fake-token", "org-myorg")
        assert _history(m) == [
            f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}",
            f"{_ENTERPRISE_CONSUMPTION_URL}/devin-{_DIVIDED}",
        ]
    assert days == DailyConsumption(
        [(_NOV25, 5.5318274998305945), (_NOV26, 6.041830273865043)],
        "enterprise consumption read",
    )
    with requests_mock.Mocker() as m:
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}", json=_TWO_DAYS)
        m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-{_DIVIDED}", json=_days())
        days = read_session_consumption_days(f"devin-{_DIVIDED}", "fake-token", "org-myorg")
        assert _history(m) == [f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}"]
    assert days.source == "organization consumption read"


def test_billing_day_starts_at_0800_utc() -> None:
    def at(raw: str) -> datetime:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))

    assert billing_day(at("2026-11-26T07:59:59Z")) == billing_day(_NOV25)
    assert billing_day(at("2026-11-26T08:00:00Z")) == billing_day(_NOV26)
    assert billing_day(_NOV26 - 1) == billing_day(_NOV25)


def _divide(filing_pr: int, *filings: tuple[int, str], days: dict[str, object]) -> AuthoringRead:
    parsed = [Filing(n, datetime.fromisoformat(c.replace("Z", "+00:00"))) for n, c in filings]
    entries = [
        (_as_int(e["date"]), float(e["acus"]))  # type: ignore[index]
        for e in days["consumption_by_date"]  # type: ignore[union-attr]
    ]
    return divide_session_days(
        _DIVIDED,
        parsed,
        filing_pr,
        DailyConsumption(entries, "organization consumption read"),  # type: ignore[arg-type]
    )


def _as_int(value: object) -> int:
    assert isinstance(value, int)
    return value


def test_filings_on_one_billing_day_share_its_window_equally() -> None:
    days = _days((_NOV25, 6.0), (_NOV26, 4.0))
    filings = (
        (30, "2026-11-25T09:00:00Z"),
        (31, "2026-11-26T07:30:00Z"),  # before 08:00 UTC: still the Nov 25 billing day
        (32, "2026-11-26T08:00:00Z"),
    )
    assert _divide(30, *filings, days=days).acus == 3.0
    assert _divide(31, *filings, days=days).acus == 3.0
    shared = _divide(31, *filings, days=days)
    assert shared.source == (
        "organization consumption read, divided by billing day: filings #30, #31, #32; "
        "took 2026-11-25 shared by 2; uncharged none"
    )
    assert _divide(32, *filings, days=days).acus == 4.0


def test_days_after_the_last_filing_are_uncharged_and_logged(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    repo, story = _filed_story_repo(tmp_path)
    extra: dict[str, JsonValue] = {
        _filing_search_path(_DIVIDED): _search(
            _search_item(11, "2026-11-25T16:51:15Z", _banner(_DIVIDED)),
            _search_item(12, "2026-11-26T22:32:42Z", _banner(_DIVIDED)),
        ),
        **_story_files(11, "added"),
    }
    days = _days((_NOV25, 5.0), (_NOV26, 6.0), (_NOV26 + _DAY, 7.0), (_NOV26 + 2 * _DAY, 1.0))
    with caplog.at_level(logging.INFO, logger="methodology_framework.populate_acus"):
        assert _derive_divided(repo, story, extra, days) == (6.0, 1)
    (line,) = [r.getMessage() for r in caplog.records if "Authoring cost for" in r.getMessage()]
    assert line == (
        f"Authoring cost for {story}: 1 session(s) from {_FILING_PR} (1 named, 0 listed), "
        f"shared over 1: {_DIVIDED} 6.0 (organization consumption read, divided by billing "
        "day: filings #11, #12; took 2026-11-26; uncharged 2026-11-27, 2026-11-28)"
    )


def test_a_divided_session_is_summed_with_other_sessions_and_counted_once(
    tmp_path: Path,
) -> None:
    repo, story = _filed_story_repo(tmp_path)
    body = _banner(_DIVIDED) + "\nhttps://app.devin.ai/sessions/other1\n"
    routes = _named_filing_fetcher(repo, 2, body)
    extra: dict[str, JsonValue] = {
        _filing_search_path(_DIVIDED): _search(
            _search_item(11, "2026-11-25T16:51:15Z", _banner(_DIVIDED)),
            _search_item(12, "2026-11-26T22:32:42Z", body),
        ),
        _filing_search_path("other1"): _search(_search_item(12, "2026-11-26T22:32:42Z", body)),
        **_story_files(11, "added"),
    }

    def fetch(path: str) -> JsonValue | None:
        return extra[path] if path in extra else routes(path)

    with requests_mock.Mocker() as m:
        m.get(f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}", json=_TWO_DAYS)
        cost = derive_authoring_cost(
            story,
            Path("docs/stories"),
            _SLUG,
            fetch,
            repo_root=repo,
            session_acus=lambda _url: {_DIVIDED: 11.57, "listed2": 2.0},
            session_read=lambda _sid: 4.0,
            session_days=lambda sid: read_session_consumption_days(sid, "t", "org-myorg"),
        )
    # (6.04 for the divided session + 4.0 + 2.0 listed) over the PR's 2 story files.
    assert cost == (round((6.041830273865043 + 4.0 + 2.0) / 2, 2), 3)


_INCOMPLETE_SEARCHES: dict[str, tuple[JsonValue | None, str]] = {
    "failed": (None, "the search for its filings failed (no readable GitHub search response)"),
    "incomplete": (
        {**_search(), "incomplete_results": True},
        "the search for its filings is incomplete (GitHub reported incomplete_results)",
    ),
    "short-page": (
        _search(_search_item(778, "2026-11-25T16:51:15Z", _banner(_DIVIDED)), total=101),
        "the search for its filings is incomplete (1 of 101 results returned)",
    ),
    "filing-missing": (
        _search(_search_item(782, "2026-11-26T22:32:42Z", _banner(_DIVIDED))),
        "the search for its filings did not return the filing PR #778",
    ),
}


_NO_DAYS = {"total_acus": 11.57}
_DIVISION_OUTCOMES: dict[str, tuple[Callable[[requests_mock.Mocker], None], str]] = {
    "no-consumption-by-date": (
        _refused_with_days(_NO_DAYS),  # type: ignore[arg-type]
        "no daily consumption: the organization consumption read failed with HTTP 200 and "
        "no consumption_by_date; the enterprise consumption read failed with HTTP 200 and "
        "no consumption_by_date",
    ),
    "zero-window": (
        _refused_with_days(_days((_NOV26, 6.041830273865043))),
        "its billing-day window for PR #778 adds up to zero",
    ),
    "both-reads-fail": (
        lambda m: (
            (
                m.get(f"{_LIST_URL}/devin-{_DIVIDED}", status_code=403),
                m.get(f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}", status_code=403),
                m.get(f"{_ENTERPRISE_CONSUMPTION_URL}/devin-{_DIVIDED}", status_code=500),
            )
            and None
        ),
        "no daily consumption: the organization consumption read failed with HTTP 403; the "
        "enterprise consumption read failed with HTTP 500",
    ),
}


def _warned(out: str, reason: str, pr: int = 778, story: str = "a-first") -> bool:
    return (
        f"::warning::docs/stories/stories/{story}.md: authoring session {_DIVIDED} named in "
        f"https://github.com/{_SLUG}/pull/{pr} files more than once and cannot be divided by "
        f"billing day: {reason}; authoring_acus and authoring_sessions are written as null"
    ) in out


@pytest.mark.parametrize("outcome", list(_DIVISION_OUTCOMES))
def test_an_unavailable_division_is_null_and_warned_without_a_red_run(
    outcome: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    register, reason = _DIVISION_OUTCOMES[outcome]
    repo = _story_repo(tmp_path)
    routes = _filed_pair(repo, (778, "2026-11-25T16:51:15Z"), (782, "2026-11-26T22:32:42Z"))
    routes[_filing_search_path(_DIVIDED)] = _search(
        _search_item(778, "2026-11-25T16:51:15Z", _banner(_DIVIDED)),
        _search_item(782, "2026-11-26T22:32:42Z", _banner(_DIVIDED)),
    )

    result, reads = _run_main(repo, monkeypatch, routes, register)

    out = capsys.readouterr().out
    assert result == 0
    assert "::error::" not in out
    assert _warned(out, reason)
    assert _authoring(repo, "a-first") == (None, None)
    # Never the whole total: no individual read of a divided session either.
    assert f"{_LIST_URL}/devin-{_DIVIDED}" not in reads
    assert all("?" not in url for url in reads if "/consumption/" in url)
    if outcome == "zero-window":
        assert _authoring(repo, "b-second") == (6.04, 1)
    else:
        assert _warned(out, reason, 782, "b-second")
        assert _authoring(repo, "b-second") == (None, None)


@pytest.mark.parametrize("search", list(_INCOMPLETE_SEARCHES))
def test_a_failed_or_incomplete_filing_search_is_null_and_warned_without_a_red_run(
    search: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answer, reason = _INCOMPLETE_SEARCHES[search]
    repo = _story_repo(tmp_path)
    routes = _filed_pair(repo, (778, "2026-11-25T16:51:15Z"), (782, "2026-11-26T22:32:42Z"))
    if answer is not None:
        routes[_filing_search_path(_DIVIDED)] = answer

    result, reads = _run_main(repo, monkeypatch, routes, _refused_with_days(_TWO_DAYS))

    out = capsys.readouterr().out
    assert result == 0
    assert "::error::" not in out
    assert _warned(out, reason)
    assert _authoring(repo, "a-first") == (None, None)
    if search == "filing-missing":
        # #782's own search names only itself: one filing, read whole as before.
        assert _authoring(repo, "b-second") == (11.57, 1)
    else:
        assert not [url for url in reads if _DIVIDED in url]


def test_a_single_filing_keeps_the_whole_total_and_its_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _story_repo(tmp_path)
    routes = _filed_pair(repo, (778, "2026-11-25T16:51:15Z"), (779, "2026-11-25T17:00:00Z"))
    routes[f"repos/{_SLUG}/pulls/779"] = {"number": 779, "body": _banner("solo22")}
    for number, session in ((778, _DIVIDED), (779, "solo22")):
        routes[_filing_search_path(session)] = _search(
            _search_item(number, "2026-11-25T16:51:15Z", _banner(session))
        )

    def register(m: requests_mock.Mocker) -> None:
        _refused_with_days(_TWO_DAYS)(m)
        m.get(f"{_LIST_URL}/devin-solo22", json={"acus_consumed": 3.0, "status": "finished"})

    result, reads = _run_main(repo, monkeypatch, routes, register)

    assert result == 0
    assert "::warning::" not in capsys.readouterr().out
    # The whole total_acus after the refused individual read; the readable one never
    # reads consumption.
    assert _authoring(repo, "a-first") == (11.57, 1)
    assert _authoring(repo, "b-second") == (3.0, 1)
    assert [url for url in reads if _DIVIDED in url or "solo22" in url] == [
        f"{_LIST_URL}/devin-{_DIVIDED}",
        f"{_ORG_CONSUMPTION_URL}/devin-{_DIVIDED}",
        f"{_LIST_URL}/devin-solo22",
    ]
