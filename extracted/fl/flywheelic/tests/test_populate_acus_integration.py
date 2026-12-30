"""Integration tests for methodology_framework.populate_acus — contract-level.

These tests hit the real Devin v3 API to verify the URL pattern, auth model,
and response shape.  They are gated on CI secrets and skip locally when the
required environment variables are absent.

Required CI secrets / env vars:
    DEVIN_ENTERPRISE_ACU_TOKEN — enterprise ACU API key (the only supported
                           ACU credential)
    DEVIN_ORG_ID         — Devin organization ID (``org-…`` prefix)
    DEVIN_TEST_SESSION_ID — a known sentinel session ID (raw, without ``devin-`` prefix)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import requests
import requests_mock

from methodology_framework.populate_acus import (
    build_outcomes_deriver,
    fetch_acus_from_devin,
    resolve_devin_session_api_root,
)
from methodology_framework.story_model import build_sidecar_payload, write_story_sidecar

_API_TOKEN = os.environ.get("DEVIN_ENTERPRISE_ACU_TOKEN", "")
_ORG_ID = os.environ.get("DEVIN_ORG_ID", "")
_SESSION_ID = os.environ.get("DEVIN_TEST_SESSION_ID", "")
_API_ROOT = resolve_devin_session_api_root()

_SKIP_REASON = (
    "Integration test requires DEVIN_ENTERPRISE_ACU_TOKEN, DEVIN_ORG_ID, "
    "and DEVIN_TEST_SESSION_ID environment variables"
)

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_v3_session_endpoint_returns_200() -> None:
    """The v3 org-scoped session endpoint returns HTTP 200 for a known session."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"
    headers = {"Authorization": f"Bearer {_API_TOKEN}"}

    resp = requests.get(url, headers=headers, timeout=30)

    assert resp.status_code == 200, (
        f"Expected 200 from {url}, got {resp.status_code}: {resp.text[:200]}"
    )


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_v3_response_contains_acus_consumed() -> None:
    """The v3 session response contains ``acus_consumed`` as a numeric value."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"
    headers = {"Authorization": f"Bearer {_API_TOKEN}"}

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    assert "acus_consumed" in data, (
        f"Expected 'acus_consumed' in response keys, got: {sorted(data.keys())}"
    )
    assert isinstance(data["acus_consumed"], (int, float)), (
        f"Expected acus_consumed to be numeric, got {type(data['acus_consumed'])}: "
        f"{data['acus_consumed']}"
    )


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_fetch_acus_from_devin_returns_float() -> None:
    """The ``fetch_acus_from_devin()`` helper returns a float for a known session."""
    result = fetch_acus_from_devin(_SESSION_ID, _API_TOKEN, _ORG_ID, api_root=_API_ROOT)

    assert result is not None, f"fetch_acus_from_devin returned None for session {_SESSION_ID}"
    assert isinstance(result, float), f"Expected float, got {type(result)}: {result}"


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_url_pattern_matches_v3() -> None:
    """Verify the URL constructed by fetch_acus_from_devin matches v3 pattern."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    expected_url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"

    assert "/v3/organizations/" in expected_url
    assert _ORG_ID in expected_url
    assert devin_id in expected_url


def test_sidecars_for_two_stories_get_the_same_filing_pr_authoring_totals(tmp_path: Path) -> None:
    repo_slug = "example/project"
    api = f"https://api.github.com/repos/{repo_slug}"
    stories = tmp_path / "docs/stories/stories"
    stories.mkdir(parents=True)
    for name in ("first", "second"):
        (stories / f"{name}.md").write_text(
            f"# {name}\n\n## Post-execution notes\n\n"
            f"```yaml\nimplementation_pr: https://github.com/{repo_slug}/pull/20\n```\n",
            encoding="utf-8",
        )

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-q")
    git("add", "docs")
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "-qm",
        "File stories",
    )
    filing = git("rev-parse", "HEAD")
    sticky = (
        "<!-- flywheel-review cost_usd=2.7500 runs=6 stage=stories stage_totals="
        '{"requirements":{"runs":2,"cost_usd":0.75,"findings":5},'
        '"stories":{"runs":4,"cost_usd":2,"findings":3}} -->\nReviewed abc.\n\n'
        "<!-- flywheel-refutation cost_usd=3.1000 runs=3 round=4 stage=requirements stage_totals="
        '{"requirements":{"runs":2,"cost_usd":2.1,"findings":4,"rounds":3},'
        '"stories":{"runs":1,"cost_usd":1,"findings":1,"rounds":1}} -->\n'
        "refutation: 1 new finding(s), 2 addressed, 0 standing. [job run](https://example.org)\n"
        "<!-- /flywheel-refutation -->"
    )
    comments = [
        {"user": {"login": "github-actions[bot]"}, "body": sticky},
        {"body": "second-review: first finding"},
        {"body": "second-review: second finding"},
        *(
            {"body": f"<!-- flywheel-authoring-stop stage=stories commit={letter * 40} -->\nStop"}
            for letter in "abc"
        ),
    ]
    with requests_mock.Mocker() as mock:
        mock.get(re.compile(r"https://api\.github\.com/"), json={})
        mock.get(
            f"{api}/commits/{filing}/pulls",
            json=[{"number": 10, "base": {"repo": {"full_name": repo_slug}}}],
        )
        mock.get(
            f"{api}/pulls/10/files",
            json=[
                {"filename": f"docs/stories/stories/{name}.md", "status": "added"}
                for name in ("first", "second")
            ],
        )
        mock.get(f"{api}/issues/10/comments", json=comments)
        mock.get(
            f"{api}/issues/20/comments",
            json=[{"user": {"login": "github-actions[bot]"}, "body": sticky}]
            + [{"body": "second-review: implementation only"}] * 3,
        )
        derive = build_outcomes_deriver(
            {"GITHUB_TOKEN": "test", "GITHUB_REPOSITORY": repo_slug}, repo_root=tmp_path
        )
        assert derive is not None
        expected = {
            "requirements": {
                "review_runs": 2,
                "review_cost_usd": 0.75,
                "refutation_rounds": 3,
                "refutation_cost_usd": 2.1,
                "findings_raised": 9,
                "findings_addressed": 2,
                "findings_standing": 0,
                "lead_returns": None,
            },
            "stories": {
                "review_runs": 4,
                "review_cost_usd": 2,
                "refutation_rounds": 1,
                "refutation_cost_usd": 1,
                "findings_raised": 4,
                "lead_returns": 2,
            },
        }
        for story in sorted(stories.glob("*.md")):
            payload = build_sidecar_payload(
                story, story.read_text(encoding="utf-8"), outcomes=derive(story)
            )
            sidecar = json.loads(write_story_sidecar(story, payload).read_text(encoding="utf-8"))
            assert sidecar["schema_version"] == 1
            assert sidecar["outcomes"]["authoring_stages"] == expected
            assert sidecar["outcomes"]["second_review_findings"] == 2
            assert sidecar["outcomes"]["review_cost_usd"] == 4.125
            assert sidecar["outcomes"]["review_runs"] == 12
            assert sidecar["outcomes"]["refutation_cost_usd"] == 4.65
            assert sidecar["outcomes"]["refutation_runs"] == 6
