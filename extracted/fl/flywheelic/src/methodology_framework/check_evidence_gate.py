"""Report the advisory regression evidence decision for a pull request."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import requests
import yaml

from methodology_framework.evidence_gate import Decision, evaluate_evidence
from methodology_framework.story_model import DEFAULT_STORIES_DIR

_SUITE_WAIT_SECONDS = 600


def _read_check(
    api_url: str, repo: str, token: str, pr_number: int, name: str, sha: str
) -> str | None:
    url = f"{api_url}/repos/{repo}/commits/{sha}/check-runs"
    matches: list[dict[str, object]] = []
    page = 1
    while True:
        response = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
            },
            params=[("check_name", name), ("filter", "latest"), ("per_page", 100), ("page", page)],
            timeout=15,
        )
        response.raise_for_status()
        for check in response.json()["check_runs"]:
            if (
                check["name"] == name
                and check["head_sha"] == sha
                and check["app"]["slug"] == "github-actions"
                and (
                    not check["pull_requests"]
                    or any(pr["number"] == pr_number for pr in check["pull_requests"])
                )
            ):
                matches.append(check)
        if "next" not in response.links:
            break
        page += 1
    if not matches:
        return None
    if len(matches) != 1:
        return "ambiguous"
    if matches[0].get("status") != "completed":
        return "pending"
    conclusion = matches[0].get("conclusion")
    return conclusion if isinstance(conclusion, str) and conclusion else "unevaluable"


def _suite_result(name: str, sha: str) -> str | None:
    token = os.environ.get("GH_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    api_url = os.environ.get("GITHUB_API_URL")
    pr_number = os.environ.get("PR_NUMBER", "")
    if not (token and repo and api_url and pr_number.isdecimal()):
        return "unavailable (missing GitHub PR context)"
    deadline = time.monotonic() + _SUITE_WAIT_SECONDS
    try:
        while True:
            result = _read_check(api_url, repo, token, int(pr_number), name, sha)
            remaining = deadline - time.monotonic()
            if result not in (None, "pending") or remaining <= 0:
                return result
            time.sleep(min(15, remaining))
    except (requests.RequestException, KeyError, ValueError, TypeError, AttributeError):
        return "unavailable (could not read GitHub check runs)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--stories-dir", default=DEFAULT_STORIES_DIR)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--head-ref", default="HEAD")
    parser.add_argument("--pr-title", default="")
    args = parser.parse_args(argv)
    try:
        decision = evaluate_evidence(
            args.repo_root,
            args.stories_dir,
            args.base_ref,
            args.head_ref,
            args.pr_title,
            _suite_result,
        )
    except (OSError, ValueError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        decision = Decision(unmet=(f"Could not evaluate regression evidence: {exc}",))
    for notice in decision.notices:
        print(f"Evidence gate (advisory): {notice}")
    for finding in decision.unmet:
        print(f"Evidence gate (advisory) — unmet: {' '.join(finding.splitlines())}")
    if not decision.notices and not decision.unmet:
        print("Evidence gate (advisory): all applicable checks met.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
