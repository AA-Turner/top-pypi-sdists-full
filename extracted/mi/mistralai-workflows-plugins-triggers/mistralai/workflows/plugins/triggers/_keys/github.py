from __future__ import annotations

import re
from typing import overload

from mistralai.workflows.plugins.triggers._keys._common import MissingRoutingKey, parts, require, unsupported
from mistralai.workflows.plugins.triggers.models.github import (
    CheckRunEvent,
    IssueCommentEvent,
    IssuesEvent,
    PullRequestEvent,
    PullRequestMinimal,
    PullRequestReviewCommentEvent,
    PullRequestReviewEvent,
    Push,
)

PullRequestKeyEvent = PullRequestEvent | PullRequestReviewEvent | PullRequestReviewCommentEvent | IssueCommentEvent
IssueKeyEvent = IssuesEvent | IssueCommentEvent
CommitKeyEvent = CheckRunEvent | Push | PullRequestEvent
BranchKeyEvent = Push | PullRequestEvent

_BRANCH_REF_PREFIX = "refs/heads/"
_DELETED_SHA = "0" * 40
_PULL_REQUEST_URL = re.compile(r"/repos/(?P<repo>[^/]+/[^/]+)/pulls/\d+$")
_CHECK_RUN_HINT = "a check run belongs to zero or more pull requests, use pr_keys or commit_key"


@overload
def pr_key(event: PullRequestKeyEvent, /) -> dict[str, str]: ...
@overload
def pr_key(*, repo: str, number: int) -> dict[str, str]: ...
def pr_key(
    event: PullRequestKeyEvent | None = None, /, *, repo: str | None = None, number: int | None = None
) -> dict[str, str]:
    """A pull request, from any of its events (reviews, comments, changes) or from its repo and number.

    Check runs are not accepted: use :func:`pr_keys` or :func:`commit_key`.
    """
    full_name, pr_number = parts("pr_key", event, _pull_request, repo=repo, number=_number("pr_key", number))
    return _pr(full_name, pr_number)


def pr_keys(event: PullRequestKeyEvent | CheckRunEvent, /) -> list[dict[str, str]]:
    """The pull requests of an event: one for a pull request event, zero or more for a check run.

    GitHub leaves a check run's pull requests empty when its branch is in a fork, so a workflow waiting for the CI
    of a pull request from a fork should follow :func:`commit_key` instead.
    """
    if not isinstance(event, PullRequestKeyEvent | CheckRunEvent):
        raise unsupported("pr_keys", event)
    if isinstance(event, CheckRunEvent):
        return [
            _pr(_check_run_pull_request_repo(event, pr), str(pr.number)) for pr in event.body.check_run.pull_requests
        ]
    return [pr_key(event)]


@overload
def issue_key(event: IssueKeyEvent, /) -> dict[str, str]: ...
@overload
def issue_key(*, repo: str, number: int) -> dict[str, str]: ...
def issue_key(
    event: IssueKeyEvent | None = None, /, *, repo: str | None = None, number: int | None = None
) -> dict[str, str]:
    """An issue, from any of its events or comments, or from its repo and number. Pull requests use :func:`pr_key`."""
    full_name, issue_number = parts("issue_key", event, _issue, repo=repo, number=_number("issue_key", number))
    return {"github_issue": f"{full_name.lower()}#{issue_number}"}


@overload
def commit_key(event: CommitKeyEvent, /) -> dict[str, str]: ...
@overload
def commit_key(*, repo: str, sha: str) -> dict[str, str]: ...
def commit_key(
    event: CommitKeyEvent | None = None, /, *, repo: str | None = None, sha: str | None = None
) -> dict[str, str]:
    """A commit, e.g. to wait for its check runs. For a pull request, the commit is its head."""
    full_name, commit_sha = parts("commit_key", event, _commit, repo=repo, sha=sha)
    return {"github_commit": f"{full_name.lower()}@{commit_sha.lower()}"}


@overload
def branch_key(event: BranchKeyEvent, /) -> dict[str, str]: ...
@overload
def branch_key(*, repo: str, branch: str) -> dict[str, str]: ...
def branch_key(
    event: BranchKeyEvent | None = None, /, *, repo: str | None = None, branch: str | None = None
) -> dict[str, str]:
    """A branch, e.g. to follow its pushes. For a pull request, the branch is its head, in the fork if it has one."""
    full_name, ref = parts("branch_key", event, _branch, repo=repo, branch=branch)
    branch_name = ref.removeprefix(_BRANCH_REF_PREFIX)
    if branch_name.startswith("refs/"):
        raise ValueError(f"branch_key() expects a branch, got {ref!r}")
    return {"github_branch": f"{full_name.lower()}:{branch_name}"}


def _number(builder: str, number: int | None) -> int | None:
    # A string would be used verbatim, e.g. "#42" would build "owner/repo##42".
    if number is not None and (not isinstance(number, int) or isinstance(number, bool)):
        raise ValueError(f"{builder}() expects an int number, got {number!r}")
    return number


def _pr(full_name: str, number: str) -> dict[str, str]:
    return {"github_pr": f"{full_name.lower()}#{number}"}


def _pull_request(event: PullRequestKeyEvent) -> tuple[str, str]:
    match event:
        case PullRequestEvent():
            return event.body.repository.full_name, str(event.body.number)
        case PullRequestReviewEvent() | PullRequestReviewCommentEvent():
            return event.body.repository.full_name, str(event.body.pull_request.number)
        case IssueCommentEvent():
            if event.body.issue.pull_request is None:
                raise MissingRoutingKey(event, "the comment is on an issue, use issue_key")
            return event.body.repository.full_name, str(event.body.issue.number)
        case CheckRunEvent():
            raise unsupported("pr_key", event, _CHECK_RUN_HINT)
    raise unsupported("pr_key", event)


def _check_run_pull_request_repo(event: CheckRunEvent, pull_request: PullRequestMinimal) -> str:
    # The pull request can target another repository than the check run's, and its base repo only has a URL.
    match = _PULL_REQUEST_URL.search(pull_request.url)
    return match["repo"] if match else event.body.repository.full_name


def _issue(event: IssueKeyEvent) -> tuple[str, str]:
    match event:
        case IssuesEvent() | IssueCommentEvent():
            if isinstance(event, IssueCommentEvent) and event.body.issue.pull_request is not None:
                raise MissingRoutingKey(event, "the comment is on a pull request, use pr_key")
            return event.body.repository.full_name, str(event.body.issue.number)
    raise unsupported("issue_key", event)


def _commit(event: CommitKeyEvent) -> tuple[str, str]:
    match event:
        case CheckRunEvent():
            return event.body.repository.full_name, event.body.check_run.head_sha
        case Push():
            if event.body.after == _DELETED_SHA:
                raise MissingRoutingKey(event, "the push deleted the branch")
            return event.body.repository.full_name, event.body.after
        case PullRequestEvent():
            return event.body.repository.full_name, event.body.pull_request.head.sha
    raise unsupported("commit_key", event)


def _branch(event: BranchKeyEvent) -> tuple[str, str]:
    match event:
        case Push():
            if not event.body.ref.startswith(_BRANCH_REF_PREFIX):
                raise MissingRoutingKey(event, f"{event.body.ref} is not a branch")
            return event.body.repository.full_name, event.body.ref
        case PullRequestEvent():
            head = event.body.pull_request.head
            head_repo = require(event, "body.pull_request.head.repo", head.repo.full_name if head.repo else None)
            return head_repo, head.ref
    raise unsupported("branch_key", event)
