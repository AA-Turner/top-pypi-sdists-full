"""The typed events of the built-in GitHub inbounds: what their handlers get instead of the raw payload."""

from __future__ import annotations

from types import ModuleType
from typing import TYPE_CHECKING, Any, Literal, Self, get_args

from pydantic import BaseModel, ConfigDict

from ..inbound import InboundEvent

if TYPE_CHECKING:
    from mistralai.workflows.plugins.triggers.models.github import Repository, SimpleUser


def _payloads() -> ModuleType:
    # GitHub's payloads as the Triggers plugin types them, generated from GitHub's pinned webhook schema. Imported on
    # the first event: building its classes takes a few hundred milliseconds that an agent with no GitHub inbound
    # does not pay.
    from mistralai.workflows.plugins.triggers.models import github

    return github


def _login(user: object) -> str | None:
    # The login of a user the payload may leave out or name without one.
    login = getattr(user, "login", None)
    return login if isinstance(login, str) else None


PullRequestCommentKind = Literal["comment", "review_comment", "review"]
"""Which kind of comment: one in the conversation, one on a line of the diff, or a submitted review."""

ReviewState = Literal["approved", "changes_requested", "commented", "dismissed"]
"""The state of a pull request review, as GitHub's webhook spells it."""

IssueState = Literal["open", "closed"]
"""Whether an issue is open or closed."""

AuthorAssociation = Literal[
    "OWNER",
    "MEMBER",
    "COLLABORATOR",
    "CONTRIBUTOR",
    "FIRST_TIME_CONTRIBUTOR",
    "FIRST_TIMER",
    "MANNEQUIN",
    "NONE",
]
"""How the author is related to the repository, as GitHub's ``author_association`` spells it: ``OWNER``, ``MEMBER``
of its organization, ``COLLABORATOR``, ``CONTRIBUTOR`` (a commit of theirs was merged), ``FIRST_TIME_CONTRIBUTOR``,
``FIRST_TIMER``, ``MANNEQUIN`` (an imported account) or ``NONE`` (none of these)."""


def _known[ValueT: str](value: str | None, known: tuple[ValueT, ...]) -> ValueT | None:
    """``value`` when it is one of ``known``, or None for a value GitHub adds later."""
    for candidate in known:
        if value == candidate:
            return candidate
    return None


_REVIEW_STATES: tuple[ReviewState, ...] = get_args(ReviewState)
_AUTHOR_ASSOCIATIONS: tuple[AuthorAssociation, ...] = get_args(AuthorAssociation)
_ISSUE_STATES: tuple[IssueState, ...] = get_args(IssueState)


class _GitHubEvent(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    action: str
    """GitHub's ``action``, such as ``opened`` or ``created``."""
    repository: str
    """The repository's full name, such as ``acme/api``."""
    sender: str
    """The login of the account that caused the event, such as ``octocat`` or ``dependabot[bot]``."""
    sender_is_bot: bool
    """Whether that account is a bot (a GitHub App)."""
    dedup_key: str
    """The same for every delivery of this GitHub event."""
    raw: dict[str, Any]
    """GitHub's payload, as the webhook received it."""

    @staticmethod
    def _common(
        event: InboundEvent[dict[str, Any]], action: str, repository: Repository, sender: SimpleUser | None
    ) -> dict[str, Any]:
        if sender is None:
            raise ValueError("the GitHub event has no sender")
        return {
            "action": action,
            "repository": repository.full_name,
            "sender": sender.login,
            "sender_is_bot": sender.type == "Bot",
            "dedup_key": event.dedup_key,
            "raw": event.body,
        }


class PullRequestEvent(_GitHubEvent):
    """A ``pull_request`` event: a pull request was opened, pushed to, closed, labelled, and so on."""

    number: int
    """The pull request's number."""
    url: str
    """The pull request's page, such as ``https://github.com/acme/api/pull/42``."""
    title: str
    """The title, as its author wrote it."""
    body: str | None
    """The description, as its author wrote it. None when it is empty."""
    author: str | None
    """The login of the pull request's author; None when the payload names none."""
    author_association: AuthorAssociation | None
    """How the pull request's author is related to the repository, such as ``MEMBER``, ``COLLABORATOR`` or ``NONE``;
    None for a value GitHub adds later.
    The built-in's ``match`` lets only ``OWNER``, ``MEMBER``, ``COLLABORATOR`` and bots through: check it in a subclass
    that widens ``match``."""
    draft: bool
    """Whether the pull request is a draft."""
    merged: bool
    """Whether it is merged: with a ``closed`` action, whether it was merged rather than closed."""

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]]) -> Self:
        """The typed event of a ``pull_request`` delivery.

        Args:
            event: The event, with GitHub's payload as its body.

        Raises:
            pydantic.ValidationError: When the body is not a ``pull_request`` payload.
        """
        payload = _payloads().PullRequestEventBody.model_validate(event.body)
        pull_request = payload.pull_request
        return cls(
            **cls._common(event, payload.action, payload.repository, payload.sender),
            number=pull_request.number,
            url=pull_request.html_url,
            title=pull_request.title,
            body=pull_request.body or None,
            author=_login(pull_request.user),
            author_association=_known(pull_request.author_association, _AUTHOR_ASSOCIATIONS),
            draft=pull_request.draft is True,
            merged=pull_request.merged is True,
        )


class PullRequestCommentEvent(_GitHubEvent):
    """A comment or a review on a pull request.

    ``kind`` says which: ``comment`` for a comment in the conversation (GitHub's ``issue_comment``), ``review_comment``
    for a comment on a line of the diff (``pull_request_review_comment``), and ``review`` for a submitted review
    (``pull_request_review``).
    """

    kind: PullRequestCommentKind
    """``comment``, ``review_comment`` or ``review``."""
    number: int
    """The pull request's number."""
    pull_request_url: str
    """The pull request's page, such as ``https://github.com/acme/api/pull/42``."""
    url: str
    """The comment's or the review's page."""
    body: str | None
    """The comment or the review's summary, as its author wrote it. None when it is empty."""
    author: str | None
    """The login of the comment's or the review's author; None when the payload names none."""
    author_association: AuthorAssociation | None
    """How the comment's or the review's author is related to the repository, such as ``MEMBER``,
    ``COLLABORATOR`` or ``NONE``; None for a value GitHub adds later.
    The built-in's ``match`` lets only ``OWNER``, ``MEMBER``, ``COLLABORATOR`` and bots through: check it in a subclass
    that widens ``match``."""
    pull_request_author: str | None
    """The login of the pull request's author; None when the payload names none. The author chose the names of the
    pull request's files, such as ``path``."""
    path: str | None = None
    """For a ``review_comment``: the file it is on, as the pull request's author named it."""
    line: int | None = None
    """For a ``review_comment``: the line it is on, when it is on one."""
    review_state: ReviewState | None = None
    """For a ``review``: ``approved``, ``changes_requested``, ``commented`` or ``dismissed``; None for a state GitHub
    adds later."""

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]]) -> Self:
        """The typed event of an ``issue_comment``, ``pull_request_review_comment`` or ``pull_request_review`` delivery.

        Args:
            event: The event, with GitHub's payload as its body.

        Raises:
            pydantic.ValidationError: When the body is not a payload of the event's type.
            ValueError: When the event is of another type.
        """
        github = _payloads()
        match event.event_type:
            case "issue_comment":
                comment = github.IssueCommentEventBody.model_validate(event.body)
                issue = comment.issue
                return cls(
                    **cls._common(event, comment.action, comment.repository, comment.sender),
                    kind="comment",
                    number=issue.number,
                    pull_request_url=(issue.pull_request and issue.pull_request.html_url) or issue.html_url,
                    url=comment.comment.html_url,
                    body=comment.comment.body or None,
                    author=_login(comment.comment.user),
                    author_association=_known(comment.comment.author_association, _AUTHOR_ASSOCIATIONS),
                    pull_request_author=_login(issue.user),
                )
            case "pull_request_review_comment":
                review_comment = github.PullRequestReviewCommentEventBody.model_validate(event.body)
                return cls(
                    **cls._common(event, review_comment.action, review_comment.repository, review_comment.sender),
                    kind="review_comment",
                    number=review_comment.pull_request.number,
                    pull_request_url=review_comment.pull_request.html_url,
                    url=review_comment.comment.html_url,
                    body=review_comment.comment.body or None,
                    author=_login(review_comment.comment.user),
                    author_association=_known(review_comment.comment.author_association, _AUTHOR_ASSOCIATIONS),
                    pull_request_author=_login(review_comment.pull_request.user),
                    path=review_comment.comment.path,
                    line=review_comment.comment.line,
                )
            case "pull_request_review":
                review = github.PullRequestReviewEventBody.model_validate(event.body)
                return cls(
                    **cls._common(event, review.action, review.repository, review.sender),
                    kind="review",
                    number=review.pull_request.number,
                    pull_request_url=review.pull_request.html_url,
                    url=review.review.html_url,
                    body=review.review.body or None,
                    author=_login(review.review.user),
                    author_association=_known(review.review.author_association, _AUTHOR_ASSOCIATIONS),
                    pull_request_author=_login(review.pull_request.user),
                    review_state=_known(review.review.state, _REVIEW_STATES),
                )
            case _:
                raise ValueError(f"not a comment or a review on a pull request: event type {event.event_type!r}")


class IssueEvent(_GitHubEvent):
    """An ``issues`` event: an issue was opened, closed, labelled, and so on."""

    number: int
    """The issue's number."""
    url: str
    """The issue's page, such as ``https://github.com/acme/api/issues/7``."""
    title: str
    """The title, as its author wrote it."""
    body: str | None
    """The description, as its author wrote it. None when it is empty."""
    author: str | None
    """The login of the issue's author; None when the payload names none."""
    author_association: AuthorAssociation | None
    """How the issue's author is related to the repository, such as ``MEMBER``, ``COLLABORATOR`` or ``NONE``;
    None for a value GitHub adds later.
    The built-in's ``match`` lets only ``OWNER``, ``MEMBER``, ``COLLABORATOR`` and bots through: check it in a subclass
    that widens ``match``."""
    state: IssueState | None
    """``open`` or ``closed``; None when the payload names none, or for a state GitHub adds later."""

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]]) -> Self:
        """The typed event of an ``issues`` delivery.

        Args:
            event: The event, with GitHub's payload as its body.

        Raises:
            pydantic.ValidationError: When the body is not an ``issues`` payload.
        """
        payload = _payloads().IssuesEventBody.model_validate(event.body)
        issue = payload.issue
        return cls(
            **cls._common(event, payload.action, payload.repository, payload.sender),
            number=issue.number,
            url=issue.html_url,
            title=issue.title,
            body=issue.body or None,
            author=_login(issue.user),
            author_association=_known(issue.author_association, _AUTHOR_ASSOCIATIONS),
            state=_known(issue.state, _ISSUE_STATES),
        )


__all__ = [
    "AuthorAssociation",
    "IssueEvent",
    "IssueState",
    "PullRequestCommentEvent",
    "PullRequestCommentKind",
    "PullRequestEvent",
    "ReviewState",
]
