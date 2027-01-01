import json
from functools import partial
from typing import Any

from _events import FIXTURES
from _key_cases import ErrorCase, KeyCase, key_tests, same_key

from mistralai.workflows.plugins.triggers import MissingRoutingKey, github

# Real deliveries from octokit/webhooks (the provider contracts' fixtures plus push, review_requested and issues).
_FIXTURES = FIXTURES / "github"


def _body(name: str) -> dict[str, Any]:
    return json.loads((_FIXTURES / f"{name}.json").read_text())


def _payload(event_name: str | None, body: Any) -> dict[str, Any]:
    headers = {"content-type": "application/json"}
    if event_name is not None:
        headers["x-github-event"] = event_name
    return {"method": "POST", "headers": headers, "query_params": {}, "body": body}


def _event(event_name: str, fixture: str, **changes: Any) -> github.Event:
    return github.Event.model_validate(_payload(event_name, _body(fixture) | changes))


def _with_pull_request(fixture: str, **head: Any) -> dict[str, Any]:
    pull_request = _body(fixture)["pull_request"]
    return pull_request | {"head": pull_request["head"] | head}


def _with_check_run_pull_requests(*pull_requests: dict[str, Any]) -> dict[str, Any]:
    return _body("check_run_completed")["check_run"] | {"pull_requests": list(pull_requests)}


def _pull_request_minimal(url: str, number: int) -> dict[str, Any]:
    pull_request = _body("check_run_completed")["check_run"]["pull_requests"][0]
    return pull_request | {"url": url, "number": number}


_REPO = "Codertocat/Hello-World"
_SHA = "ec26c3e57ca3a959ca5aad62de7213c562f8c821"
_PR_KEY = {"github_pr": "codertocat/hello-world#2"}
_ISSUE_COMMENT_ON_PR = _body("issue_comment_created")["issue"] | {
    "number": 2,
    "pull_request": {"url": f"https://api.github.com/repos/{_REPO}/pulls/2"},
}


_PR_URL = f"https://api.github.com/repos/{_REPO}/pulls/2"
_UPSTREAM_PR_URL = "https://ghe.example.com/api/v3/repos/Upstream/Hello-World/pulls/7"
_ISSUE_KEY = {"github_issue": "codertocat/hello-world#1"}
_COMMIT_KEY = {"github_commit": f"codertocat/hello-world@{_SHA}"}
_BRANCH_KEY = {"github_branch": "codertocat/hello-world:changes"}
_PUSH = _event("push", "push", ref="refs/heads/changes", after=_SHA, deleted=False)
_PR_OPENED = _event("pull_request", "pull_request_opened")
_CHECK_RUN = _event("check_run", "check_run_completed")
_PR_COMMENT = _event("issue_comment", "issue_comment_created", issue=_ISSUE_COMMENT_ON_PR)
_ISSUE_COMMENT = _event("issue_comment", "issue_comment_created")
_FORK = _body("pull_request_opened")["pull_request"]["head"]["repo"] | {"full_name": "Forker/Hello-World"}


def _check_run(*pull_requests: dict[str, Any]) -> github.Event:
    return _event("check_run", "check_run_completed", check_run=_with_check_run_pull_requests(*pull_requests))


def _pr_head(**head: Any) -> github.Event:
    return _event("pull_request", "pull_request_opened", pull_request=_with_pull_request("pull_request_opened", **head))


_PR_CLOSED = _event("pull_request", "pull_request_opened", action="closed")
_REVIEW = _event("pull_request_review", "pull_request_review_submitted")
_REVIEW_COMMENT = _event("pull_request_review_comment", "pull_request_review_comment_created")
_TWO_PR_CHECK_RUN = _check_run(_pull_request_minimal(_PR_URL, 2), _pull_request_minimal(_UPSTREAM_PR_URL, 7))
# A URL without the repository falls back to the check run's.
_UNPARSED_URL_CHECK_RUN = _check_run(_pull_request_minimal(f"{_PR_URL}/files", 3))
_PUSH_DELETING_TAG = _event("push", "push")

TestKeys = key_tests(
    [
        *same_key(
            github.pr_key, _PR_KEY, _PR_OPENED, _PR_CLOSED, _REVIEW, _REVIEW_COMMENT, _PR_COMMENT, repo=_REPO, number=2
        ),
        KeyCase(partial(github.pr_keys, _REVIEW), [_PR_KEY]),
        KeyCase(partial(github.pr_keys, _check_run()), []),
        KeyCase(partial(github.pr_keys, _check_run(_pull_request_minimal(_PR_URL, 2))), [_PR_KEY]),
        KeyCase(partial(github.pr_keys, _TWO_PR_CHECK_RUN), [_PR_KEY, {"github_pr": "upstream/hello-world#7"}]),
        KeyCase(partial(github.pr_keys, _UNPARSED_URL_CHECK_RUN), [{"github_pr": "codertocat/hello-world#3"}]),
        *same_key(
            github.issue_key, _ISSUE_KEY, _event("issues", "issues_opened"), _ISSUE_COMMENT, repo=_REPO, number=1
        ),
        *same_key(github.commit_key, _COMMIT_KEY, _CHECK_RUN, _PR_OPENED, _PUSH, repo=_REPO, sha=_SHA.upper()),
        *same_key(github.branch_key, _BRANCH_KEY, _PUSH, _PR_OPENED, repo=_REPO, branch="changes"),
        *same_key(github.branch_key, _BRANCH_KEY, repo=_REPO, branch="refs/heads/changes"),
        *same_key(
            github.branch_key, {"github_branch": "codertocat/hello-world:Feature/X"}, repo=_REPO, branch="Feature/X"
        ),
        *same_key(github.branch_key, {"github_branch": "forker/hello-world:changes"}, _pr_head(repo=_FORK)),
    ],
    [
        ErrorCase(partial(github.pr_key, _CHECK_RUN), TypeError, "use pr_keys or commit_key"),
        ErrorCase(partial(github.pr_key, _PUSH_DELETING_TAG), TypeError, r"^pr_key\(\) does not accept Push$"),
        ErrorCase(partial(github.pr_keys, _PUSH_DELETING_TAG), TypeError, r"^pr_keys\(\) does not accept Push$"),
        ErrorCase(partial(github.pr_key, _ISSUE_COMMENT), MissingRoutingKey, "use issue_key"),
        ErrorCase(partial(github.issue_key, _PR_COMMENT), MissingRoutingKey, "use pr_key"),
        ErrorCase(partial(github.commit_key, _PUSH_DELETING_TAG), MissingRoutingKey, "deleted the branch"),
        ErrorCase(
            partial(github.branch_key, _PUSH_DELETING_TAG), MissingRoutingKey, "refs/tags/simple-tag is not a branch"
        ),
        ErrorCase(partial(github.branch_key, _pr_head(repo=None)), MissingRoutingKey, "body.pull_request.head.repo"),
        ErrorCase(partial(github.pr_key, repo=_REPO, number="#2"), ValueError, "expects an int number"),
        ErrorCase(partial(github.issue_key, repo=_REPO, number="1"), ValueError, "expects an int number"),
        ErrorCase(partial(github.branch_key, repo=_REPO, branch="refs/tags/v1"), ValueError, "expects a branch"),
        ErrorCase(partial(github.pr_key, repo=_REPO, number=0), ValueError, "invalid number: 0"),
        ErrorCase(partial(github.pr_key, repo=_REPO, number=-1), ValueError, "invalid number: -1"),
        ErrorCase(partial(github.pr_key, repo=_REPO, number=True), ValueError, "expects an int number"),
    ],
)
