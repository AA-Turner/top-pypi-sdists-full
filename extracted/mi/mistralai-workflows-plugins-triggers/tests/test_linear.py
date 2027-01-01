from functools import partial
from typing import Any

from _key_cases import ErrorCase, key_tests, same_key

from mistralai.workflows.plugins.triggers import MissingRoutingKey, linear


def _payload(body: Any) -> dict[str, Any]:
    return {"method": "POST", "headers": {"content-type": "application/json"}, "query_params": {}, "body": body}


_SESSION_ID = "6f1c2a8e-3b4d-4e5f-9a0b-1c2d3e4f5a6b"
_ISSUE_ID = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
_OTHER_ISSUE_ID = "9f8e7d6c-5b4a-4c3d-8e2f-1a0b9c8d7e6f"
_PROJECT_ID = "1d2e3f4a-5b6c-4d7e-8f9a-0b1c2d3e4f5a"


def _linear(body: dict[str, Any]) -> linear.Event:
    return linear.Event.model_validate(_payload(body))


def _issue(action: str) -> linear.Event:
    return _linear({"type": "Issue", "action": action, "data": {"id": _ISSUE_ID, "identifier": "WFL-1"}})


def _issue_with_id(issue_id: str) -> linear.Event:
    return _linear({"type": "Issue", "action": "create", "data": {"id": issue_id, "identifier": "WFL-1"}})


def _session_event(action: str, **data: Any) -> linear.Event:
    return _linear({"type": "AgentSessionEvent", "action": action, "agentSession": {"id": _SESSION_ID}, **data})


def _comment(action: str = "create", **data: Any) -> linear.Event:
    return _linear({"type": "Comment", "action": action, "data": {"body": "hello", **data}})


_SESSION_KEY = {"linear_session": _SESSION_ID}
_ISSUE_KEY = {"linear_issue": _ISSUE_ID}
_PROJECT_KEY = {"linear_project": _PROJECT_ID}
_PROJECT_UPDATED = _linear({"type": "Project", "action": "update", "data": {"id": _PROJECT_ID}})
_ACTIONS = ("create", "update", "remove")

_AGENT_SESSION_WITH_ISSUE = {"id": _SESSION_ID, "issue": {"id": _ISSUE_ID}}

TestKeys = key_tests(
    [
        *same_key(
            linear.session_key,
            _SESSION_KEY,
            _session_event("created"),
            _session_event("prompted"),
            session_id=_SESSION_ID.upper(),
        ),
        *same_key(
            linear.issue_key,
            _ISSUE_KEY,
            *(_issue(action) for action in _ACTIONS),
            *(_comment(action, issueId=_ISSUE_ID) for action in _ACTIONS),
            _comment(issue={"id": _ISSUE_ID, "identifier": "WFL-1"}),
            _comment(issueId=_ISSUE_ID, issue={"id": _OTHER_ISSUE_ID}),
            _session_event("created", agentSession=_AGENT_SESSION_WITH_ISSUE),
            _session_event("prompted", issue={"id": _ISSUE_ID}),
            _session_event("prompted", agentSession=_AGENT_SESSION_WITH_ISSUE, issue={"id": _OTHER_ISSUE_ID}),
            issue_id=_ISSUE_ID.upper(),
        ),
        *same_key(linear.project_key, _PROJECT_KEY, _PROJECT_UPDATED, project_id=_PROJECT_ID.upper()),
    ],
    [
        ErrorCase(partial(linear.issue_key, _comment()), MissingRoutingKey, "no body.data.issueId"),
        ErrorCase(
            partial(linear.issue_key, _session_event("prompted")),
            MissingRoutingKey,
            "no body.data.agentSession.issue.id",
        ),
        ErrorCase(partial(linear.session_key, _issue("create")), TypeError, "does not accept IssueCreated"),
        ErrorCase(partial(linear.issue_key, _PROJECT_UPDATED), TypeError, "does not accept ProjectUpdated"),
        ErrorCase(partial(linear.project_key, _issue("create")), TypeError, "does not accept IssueCreated"),
        ErrorCase(partial(linear.issue_key, issue_id="WFL-1"), ValueError, "expects a UUID, got 'WFL-1'"),
        ErrorCase(partial(linear.issue_key, _issue_with_id("issue-id")), MissingRoutingKey, "'issue-id' is not a UUID"),
    ],
)
