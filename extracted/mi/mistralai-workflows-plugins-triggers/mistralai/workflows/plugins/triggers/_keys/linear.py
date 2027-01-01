from __future__ import annotations

from typing import overload

from mistralai.workflows.plugins.triggers._keys._common import canonical_uuid, parts, require, unsupported
from mistralai.workflows.plugins.triggers.models.linear import (
    AgentSessionCreated,
    AgentSessionPrompted,
    IssueCommentCreated,
    IssueCommentDeleted,
    IssueCommentUpdated,
    IssueCreated,
    IssueDeleted,
    IssueUpdated,
    ProjectUpdated,
)

SessionEvent = AgentSessionCreated | AgentSessionPrompted
IssueEvent = (
    IssueCreated
    | IssueUpdated
    | IssueDeleted
    | IssueCommentCreated
    | IssueCommentUpdated
    | IssueCommentDeleted
    | SessionEvent
)
ProjectEvent = ProjectUpdated


@overload
def session_key(event: SessionEvent, /) -> dict[str, str]: ...
@overload
def session_key(*, session_id: str) -> dict[str, str]: ...
def session_key(event: SessionEvent | None = None, /, *, session_id: str | None = None) -> dict[str, str]:
    """An agent session, from its created and prompted events or from its id."""
    (value,) = parts("session_key", event, _session, session_id=session_id)
    return {"linear_session": canonical_uuid("session_key", event, value)}


@overload
def issue_key(event: IssueEvent, /) -> dict[str, str]: ...
@overload
def issue_key(*, issue_id: str) -> dict[str, str]: ...
def issue_key(event: IssueEvent | None = None, /, *, issue_id: str | None = None) -> dict[str, str]:
    """An issue, from its events, its comments and its agent sessions, or from its id (a UUID, not ``ENG-123``)."""
    (value,) = parts("issue_key", event, _issue, issue_id=issue_id)
    return {"linear_issue": canonical_uuid("issue_key", event, value)}


@overload
def project_key(event: ProjectEvent, /) -> dict[str, str]: ...
@overload
def project_key(*, project_id: str) -> dict[str, str]: ...
def project_key(event: ProjectEvent | None = None, /, *, project_id: str | None = None) -> dict[str, str]:
    """A project, from its events or from its id."""
    (value,) = parts("project_key", event, _project, project_id=project_id)
    return {"linear_project": canonical_uuid("project_key", event, value)}


def _session(event: SessionEvent) -> tuple[str]:
    match event:
        case AgentSessionCreated() | AgentSessionPrompted():
            return (event.body.data.agentSession.id,)
    raise unsupported("session_key", event)


def _issue(event: IssueEvent) -> tuple[str]:
    match event:
        case IssueCreated() | IssueUpdated() | IssueDeleted():
            return (event.body.data.id,)
        case IssueCommentCreated() | IssueCommentUpdated() | IssueCommentDeleted():
            return (require(event, "body.data.issueId", event.body.data.issueId),)
        case AgentSessionCreated() | AgentSessionPrompted():
            data = event.body.data
            issue = data.agentSession.issue or data.issue
            return (require(event, "body.data.agentSession.issue.id", issue.id if issue else None),)
    raise unsupported("issue_key", event)


def _project(event: ProjectEvent) -> tuple[str]:
    match event:
        case ProjectUpdated():
            return (event.body.data.id,)
    raise unsupported("project_key", event)
