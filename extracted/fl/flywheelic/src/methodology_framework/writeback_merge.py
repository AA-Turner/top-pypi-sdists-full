"""Merge a writeback PR as the loop app once the framework has verified its checks.

The one mechanism that lands the loop's bookkeeping PRs — the sync's rolling
``jira_key`` writeback, the populator's ``automated/populate-acus`` PR and the
router's ``notes writeback: <slug>`` PR (decision record: ``methodology/followups.md``
§ "Writeback PRs merge as the bypass actor after verified checks"). GitHub
auto-merge honours the review rule and never uses the actor's bypass, so it waits
on a human approval nobody needs to give. This module merges through the merge API
as the ruleset's bypass actor instead — but only after it has itself verified every
required status check the rulesets name is ``success`` on the PR's head sha, and,
for a router writeback, that the implementation PR it names has merged. Bypass
skips the review rule; it never skips a check.

Every run re-reads the live PR, check runs and ``merged`` flag; nothing is carried
from the triggering event except which PR to look at, so events arriving out of
order or concurrently are safe by construction.

Usage::

    python -m methodology_framework.writeback_merge \\
        --event "$GITHUB_EVENT_PATH" --bindings .flywheel/playbook-bindings.yml
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import requests
import yaml

from methodology_framework.populate_acus import build_github_fetcher, check_run_matches
from methodology_framework.required_checks import JsonFetcher, required_check_names
from methodology_framework.story_model import JsonValue
from methodology_framework.writeback import SQUASH_MERGE_SUBJECT, WRITEBACK_BRANCH

logger = logging.getLogger(__name__)

WRITEBACK_LABEL = "writeback"
AGENT_IDENTITIES_KEY = "AGENT_COMMIT_IDENTITIES"
FAILED_CONCLUSIONS = frozenset({"failure", "cancelled", "timed_out"})
DEFAULT_GITHUB_API_ROOT = "https://api.github.com"

_PR_LINE_RE = r"^[\s>*_-]*{label}:?[*_]*:?\s*(?P<ref>\S+)"
_IMPLEMENTATION_LINE_RE = re.compile(
    _PR_LINE_RE.format(label="Implementation PR"), re.MULTILINE | re.IGNORECASE
)
_WRITEBACK_LINE_RE = re.compile(
    _PR_LINE_RE.format(label="Writeback PR"), re.MULTILINE | re.IGNORECASE
)
_PR_URL_RE = re.compile(r"https://github\.com/(?P<slug>[^/\s]+/[^/\s]+)/pull/(?P<number>[0-9]+)")
_PR_NUMBER_RE = re.compile(r"^#?(?P<number>[0-9]+)$")


@dataclass(frozen=True)
class MergeDecision:
    """Whether to merge the writeback PR, and why (or why not)."""

    merge: bool
    reason: str
    details: tuple[str, ...] = ()


class MergeApi(Protocol):
    """The slice of the GitHub REST API the merge needs: reads and the merge call."""

    def get(self, path: str) -> JsonValue | None: ...

    def merge(self, slug: str, number: int, body: dict[str, Any]) -> tuple[int, str]: ...


def _no(reason: str, details: tuple[str, ...] = ()) -> MergeDecision:
    return MergeDecision(merge=False, reason=reason, details=details)


def agent_identities(bindings: Mapping[str, Any]) -> list[str]:
    """The ``AGENT_COMMIT_IDENTITIES`` regexes; an absent or malformed key is empty."""
    value = bindings.get(AGENT_IDENTITIES_KEY)
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item]


def eligibility(pr: Mapping[str, Any], bindings: Mapping[str, Any]) -> str | None:
    """The reason *pr* is not a mergeable writeback PR, or None when it is one.

    Everything ``evaluate`` checks that needs no check runs, so a run can stop
    before reading the rulesets for a PR that is not a writeback at all.
    """
    if pr.get("state") not in (None, "open") or pr.get("merged") is True:
        return "pr_not_open"
    labels = {(label or {}).get("name") for label in pr.get("labels") or []}
    if WRITEBACK_LABEL not in labels:
        return "not_labelled_writeback"
    login = (pr.get("user") or {}).get("login") or ""
    if not any(re.fullmatch(pattern, login) for pattern in agent_identities(bindings)):
        return "author_not_an_agent"
    base = pr.get("base") or {}
    default_branch = (base.get("repo") or {}).get("default_branch")
    if not default_branch or base.get("ref") != default_branch:
        return "base_not_default_branch"
    if pr.get("draft") is True:
        return "draft"
    return None


def _run_id(run: dict[str, Any]) -> int:
    value = run.get("id")
    return value if isinstance(value, int) else -1


def _latest_run(runs: list[dict[str, Any]]) -> dict[str, Any]:
    return max(runs, key=_run_id)


def _check_state(
    check_runs: list[dict[str, Any]], required: frozenset[str]
) -> tuple[str | None, list[str]]:
    """The check state and the sorted required contexts that are not ``success``.

    The state is ``checks_failed``, ``checks_pending`` or None when every required
    check is green. Per required context the newest matching run decides (a re-run
    supersedes the run it repeats). Any failed context wins over a pending one.
    """
    failed = False
    not_success: list[str] = []
    for context in sorted(required):
        matching = [
            run for run in check_runs if check_run_matches(str(run.get("name") or ""), context)
        ]
        conclusion = _latest_run(matching).get("conclusion") if matching else None
        if conclusion == "success":
            continue
        not_success.append(context)
        if conclusion in FAILED_CONCLUSIONS:
            failed = True
    if failed:
        return "checks_failed", not_success
    return ("checks_pending" if not_success else None), not_success


def evaluate(
    pr: dict[str, Any],
    check_runs: list[dict[str, Any]],
    required: frozenset[str],
    implementation_merged: bool | None,
    bindings: Mapping[str, Any],
) -> MergeDecision:
    """Decide whether the writeback PR *pr* merges now.

    ``check_runs`` are the head sha's runs; ``required`` the rulesets' required
    contexts; ``implementation_merged`` the ``merged`` flag of the PR named by the
    body's ``Implementation PR:`` line, None when the body has no such line.
    """
    reason = eligibility(pr, bindings)
    if reason is not None:
        return _no(reason)
    if not required:
        return _no("required_checks_unknown")
    checks, contexts = _check_state(check_runs, required)
    if checks is not None:
        return _no(checks, tuple(contexts))
    if implementation_merged is False:
        return _no("implementation_unmerged")
    return MergeDecision(merge=True, reason=f"{len(required)} required checks success")


def _pr_ref(match: re.Match[str] | None, repo_slug: str) -> tuple[str, int] | None:
    """``(slug, number)`` from a ``… PR:`` line's value (a URL, ``#n`` or ``n``)."""
    if match is None:
        return None
    ref = match.group("ref").strip("<>()[]*_`")
    url = _PR_URL_RE.search(ref)
    if url:
        return url.group("slug"), int(url.group("number"))
    number = _PR_NUMBER_RE.match(ref)
    if number:
        return repo_slug, int(number.group("number"))
    return None


def implementation_pr_ref(body: str, repo_slug: str) -> tuple[str, int] | None:
    """The implementation PR a writeback PR's body names, or None."""
    return _pr_ref(_IMPLEMENTATION_LINE_RE.search(body or ""), repo_slug)


def writeback_pr_ref(body: str, repo_slug: str) -> tuple[str, int] | None:
    """The writeback PR an implementation PR's body names, or None."""
    return _pr_ref(_WRITEBACK_LINE_RE.search(body or ""), repo_slug)


def is_sweep(event: Mapping[str, Any], pr_arg: int | None) -> bool:
    """True for a ``schedule`` run, or a ``workflow_dispatch`` whose ``pr`` input is empty."""
    if pr_arg is not None:
        return False
    if "schedule" in event:
        return True
    inputs = event.get("inputs")
    return isinstance(inputs, Mapping) and not str(inputs.get("pr") or "").strip()


def sweep_prs(api: MergeApi, repo_slug: str) -> list[int] | None:
    """Every open ``writeback``-labelled PR of *repo_slug*, ascending; None when unreadable."""
    pulls = api.get(f"/repos/{repo_slug}/pulls?state=open&per_page=100")
    if not isinstance(pulls, list):
        return None
    numbers: set[int] = set()
    for pr in pulls:
        if not isinstance(pr, dict):
            continue
        number = pr.get("number")
        labels = pr.get("labels")
        names = (
            {label.get("name") for label in labels or [] if isinstance(label, dict)}
            if isinstance(labels, list)
            else set()
        )
        if isinstance(number, int) and WRITEBACK_LABEL in names:
            numbers.add(number)
    return sorted(numbers)


def candidate_prs(
    event: Mapping[str, Any],
    repo_slug: str,
    pr_arg: int | None,
    *,
    api: MergeApi | None = None,
) -> list[int] | None:
    """The PR numbers in *repo_slug* the triggering event asks this run to consider.

    A sweep (``is_sweep``) lists the open writeback PRs through *api*: it is the
    release for a PR whose last required check fired no event this workflow
    listens to. None means the sweep could not read the open PR list.
    """
    if pr_arg is not None:
        return [pr_arg]
    inputs = event.get("inputs")
    if isinstance(inputs, Mapping) and str(inputs.get("pr") or "").strip():
        raw = str(inputs["pr"]).strip().lstrip("#")
        return [int(raw)] if raw.isdigit() else []
    for source in ("check_suite", "workflow_run"):
        suite = event.get(source)
        if isinstance(suite, Mapping):
            # Empty for fork PRs — none of the writers use forks, so empty is "not ours".
            return [
                int(entry["number"])
                for entry in suite.get("pull_requests") or []
                if isinstance(entry, Mapping) and isinstance(entry.get("number"), int)
            ]
    pr = event.get("pull_request")
    if isinstance(pr, Mapping):
        if pr.get("merged") is not True:
            return []
        ref = writeback_pr_ref(str(pr.get("body") or ""), repo_slug)
        if ref is None:
            return []
        slug, number = ref
        if slug.lower() != repo_slug.lower():
            print(f"no-op: writeback PR {slug}#{number} lives in another repository")
            return []
        return [number]
    if api is not None and is_sweep(event, pr_arg):
        return sweep_prs(api, repo_slug)
    return []


def _as_dict(value: JsonValue | None) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _check_runs(api: MergeApi, slug: str, sha: str) -> list[dict[str, Any]] | None:
    payload = api.get(f"repos/{slug}/commits/{sha}/check-runs")
    if not isinstance(payload, dict):
        return None
    runs = payload.get("check_runs")
    return [run for run in runs if isinstance(run, dict)] if isinstance(runs, list) else None


def _already_merged(status: int, message: str, api: MergeApi, slug: str, number: int) -> bool:
    if status not in (405, 409):
        return False
    if "already merged" in message.lower():
        return True
    return _as_dict(api.get(f"repos/{slug}/pulls/{number}")).get("merged") is True


def write_summary(line: str) -> None:
    """Print *line*, and append it to ``$GITHUB_STEP_SUMMARY`` when that is set."""
    print(line)
    _append_summary(line)


def _append_summary(line: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as summary:
            summary.write(line + "\n")


def no_op_verdict(number: int, decision: MergeDecision) -> str:
    """The summary line for a decision that does not merge."""
    details = ", ".join(decision.details)
    if decision.reason == "checks_pending" and details:
        return f"- #{number}: no-op checks_pending — waiting on: {details}"
    if decision.reason == "checks_failed" and details:
        return f"- #{number}: no-op checks_failed — failed: {details}"
    return f"- #{number}: no-op {decision.reason}"


def process_pr(
    api: MergeApi,
    repo_slug: str,
    number: int,
    bindings: Mapping[str, Any],
    *,
    merge_actor: str,
) -> int:
    """Evaluate and, when every condition holds, merge PR *number*. Returns an exit code.

    Every evaluation ends in exactly one verdict line (``write_summary``), so a
    stranded PR is diagnosable from the run's job summary.
    """
    code, verdict = _process_pr(api, repo_slug, number, bindings, merge_actor=merge_actor)
    write_summary(verdict)
    return code


def _process_pr(
    api: MergeApi,
    repo_slug: str,
    number: int,
    bindings: Mapping[str, Any],
    *,
    merge_actor: str,
) -> tuple[int, str]:
    pr = _as_dict(api.get(f"repos/{repo_slug}/pulls/{number}"))
    if not pr:
        message = f"could not read PR #{number} of {repo_slug}"
        print(f"::error::{message}")
        return 1, f"- #{number}: error {message}"
    reason = eligibility(pr, bindings)
    if reason is not None:
        return 0, no_op_verdict(number, _no(reason))

    required = required_check_names(repo_slug, api.get)
    if required is None:
        print(
            f"::error::required status checks of {repo_slug} are unknown — the rulesets are "
            "unreadable (the loop app needs `administration: read`) or no active "
            "default-branch ruleset names a check (repo-bootstrap-checklist row 2.6a). "
            f"Not merging #{number}: a merge decided on an unknown check set is never safe."
        )
        return 1, f"- #{number}: error required status checks of {repo_slug} are unknown"

    head_sha = str((pr.get("head") or {}).get("sha") or "")
    runs = _check_runs(api, repo_slug, head_sha) if head_sha else None
    if runs is None:
        message = f"could not read the check runs of #{number} head {head_sha or '<none>'}"
        print(f"::error::{message}")
        return 1, f"- #{number}: error {message}"

    implementation_merged: bool | None = None
    impl = implementation_pr_ref(str(pr.get("body") or ""), repo_slug)
    if impl is not None:
        impl_slug, impl_number = impl
        impl_pr = _as_dict(api.get(f"repos/{impl_slug}/pulls/{impl_number}"))
        implementation_merged = impl_pr.get("merged") is True

    decision = evaluate(pr, runs, required, implementation_merged, bindings)
    if not decision.merge:
        return 0, no_op_verdict(number, decision)

    body: dict[str, Any] = {"merge_method": "squash", "sha": head_sha}
    if (pr.get("head") or {}).get("ref") == WRITEBACK_BRANCH:
        body["commit_title"] = SQUASH_MERGE_SUBJECT
    status, message = api.merge(repo_slug, number, body)
    if 200 <= status < 300:
        print(f"merged #{number} as {merge_actor}: {decision.reason}")
        return 0, f"- #{number}: merged as {merge_actor} ({decision.reason})"
    if _already_merged(status, message, api, repo_slug, number):
        print(f"#{number} already merged by a concurrent run")
        return 0, f"- #{number}: no-op already_merged"
    failure = f"merge of #{number} failed: HTTP {status}: {message}"
    print(f"::error::{failure}")
    return 1, f"- #{number}: error {failure}"


def run(
    event: Mapping[str, Any],
    bindings: Mapping[str, Any],
    repo_slug: str,
    api: MergeApi,
    *,
    pr_arg: int | None = None,
    merge_actor: str = "the loop app",
) -> int:
    """Process every PR the event names; the worst exit code wins."""
    if not agent_identities(bindings):
        print(
            f"::warning::{AGENT_IDENTITIES_KEY} is unset or empty in the bindings — "
            "no writeback PR can merge until it names the agent identities"
        )
    numbers = candidate_prs(event, repo_slug, pr_arg, api=api)
    if numbers is None:
        print(f"::error::could not list open PRs of {repo_slug}")
        _append_summary(f"- error: could not list open PRs of {repo_slug}")
        return 1
    if not numbers:
        if is_sweep(event, pr_arg):
            write_summary("no-op: sweep found no open writeback PR")
        else:
            print("no-op: the event names no writeback PR candidate")
        return 0
    return max(
        process_pr(api, repo_slug, number, bindings, merge_actor=merge_actor) for number in numbers
    )


class GitHubMergeApi:
    """``MergeApi`` over the GitHub REST API, authenticated as the loop app."""

    def __init__(self, token: str, *, api_root: str = DEFAULT_GITHUB_API_ROOT) -> None:
        self._root = api_root.strip().rstrip("/") or DEFAULT_GITHUB_API_ROOT
        self._token = token
        self._fetch: JsonFetcher = build_github_fetcher(token, api_root=self._root)

    def get(self, path: str) -> JsonValue | None:
        return self._fetch(path)

    def merge(self, slug: str, number: int, body: dict[str, Any]) -> tuple[int, str]:
        resp = requests.put(
            f"{self._root}/repos/{slug}/pulls/{number}/merge",
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json=body,
            timeout=30,
        )
        try:
            message = str(resp.json().get("message") or "")
        except (ValueError, AttributeError):
            message = resp.text
        return resp.status_code, message


def _load_bindings(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def main(argv: Sequence[str] | None = None, api: MergeApi | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Merge a writeback PR as the loop app once its required checks are green."
    )
    parser.add_argument("--event", required=True, type=Path, help="triggering event JSON")
    parser.add_argument("--bindings", required=True, type=Path, help="playbook bindings YAML")
    parser.add_argument("--pr", type=int, default=None, help="PR number (recovery dispatch)")
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", ""),
        help="owner/repo (default: $GITHUB_REPOSITORY)",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if not args.repo:
        print("::error::no repository: pass --repo or set GITHUB_REPOSITORY")
        return 1
    event = json.loads(args.event.read_text(encoding="utf-8"))
    if not isinstance(event, dict):
        event = {}
    if api is None:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
        if not token:
            print("::error::no token: set GH_TOKEN to the loop app's installation token")
            return 1
        api = GitHubMergeApi(
            token, api_root=os.environ.get("GITHUB_API_URL") or DEFAULT_GITHUB_API_ROOT
        )
    return run(
        event,
        _load_bindings(args.bindings),
        args.repo,
        api,
        pr_arg=args.pr,
        merge_actor=os.environ.get("FLYWHEEL_MERGE_ACTOR") or "the loop app",
    )


if __name__ == "__main__":
    sys.exit(main())
