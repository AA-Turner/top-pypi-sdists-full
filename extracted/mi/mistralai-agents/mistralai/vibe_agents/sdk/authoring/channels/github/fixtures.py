"""Mock GitHub events, for testing inbounds without GitHub, such as ``github.fixtures.pull_request(number=42)``.

Each function returns the event as Triggers delivers it: the webhook it came from, GitHub's ``X-GitHub-Event`` as
``event_type``, a dedup key built the way Mistral's webhook ingest builds it, and a full GitHub payload. The payloads
start from GitHub's own examples, and the SDK's tests check them against the ingest's provider contracts,
except ``issue()``, whose ``issues`` event has no contract there yet. Change any field of the result with
``model_copy(update=...)``, or of its body with a dict passed as ``extra``.
"""

from __future__ import annotations

import copy
import json
import re
import uuid
from functools import cache
from importlib import resources
from typing import Any
from uuid import UUID

from ..fixtures import WebhookEvent
from ..fixtures import webhook as _webhook_event
from ..inbound import Webhook
from .events import AuthorAssociation, PullRequestCommentKind, ReviewState

_TEMPLATE_REPOSITORY = "Codertocat/Hello-World"
_DEFAULT_REPOSITORY = "acme/api"
_DEFAULT_AUTHOR = "octocat"


@cache
def _template(name: str) -> str:
    return resources.files(__package__).joinpath("_payloads", f"{name}.json").read_text(encoding="utf-8")


def _payload(name: str, repository: str) -> dict[str, Any]:
    if repository.count("/") != 1 or not all(repository.split("/")):
        raise ValueError(f"repository must be an owner and a name, such as 'acme/api', not {repository!r}")
    owner, name_ = repository.split("/")
    text = _template(name).replace(_TEMPLATE_REPOSITORY, repository)
    body: dict[str, Any] = json.loads(text)
    _rename_repositories(body, repository, owner, name_)
    return body


def _rename_repositories(value: Any, repository: str, owner: str, name: str) -> None:  # noqa: ANN401 - a JSON value
    """Every repository object of the payload (the event's, and a pull request's base and head) is ``repository``."""
    if isinstance(value, dict):
        if value.get("full_name") == repository and isinstance(value.get("owner"), dict):
            value["name"] = name
            value["owner"] = _user(value["owner"], owner, bot=False)
        for item in value.values():
            _rename_repositories(item, repository, owner, name)
    elif isinstance(value, list):
        for item in value:
            _rename_repositories(item, repository, owner, name)


def _user(template: dict[str, Any], login: str, *, bot: bool) -> dict[str, Any]:
    user = copy.deepcopy(template)
    old = user["login"]
    for field, value in list(user.items()):
        if isinstance(value, str):
            user[field] = value.replace(f"/{old}", f"/{login}")
    user["login"] = login
    user["type"] = "Bot" if bot else "User"
    return user


def _renumber(value: Any, old: int, new: int) -> Any:  # noqa: ANN401 - a JSON value
    """Every URL of the payload that names the pull request or issue ``old`` names ``new`` instead."""
    if isinstance(value, dict):
        return {key: _renumber(item, old, new) for key, item in value.items()}
    if isinstance(value, list):
        return [_renumber(item, old, new) for item in value]
    if isinstance(value, str) and value.startswith("https://"):
        return re.sub(rf"/(pull|pulls|issues)/{old}(?=$|[/#?.])", rf"/\g<1>/{new}", value)
    return value


def _event(
    event_type: str,
    body: dict[str, Any],
    *,
    webhook: Webhook | UUID | str | None,
    dedup_key: str | None,
    extra: dict[str, Any] | None,
) -> WebhookEvent:
    if extra:
        body = {**body, **extra}
    if dedup_key is None:
        # The webhook ingest's key: the webhook's source (the App installation), then GitHub's delivery id.
        installation = body.get("installation") or {}
        dedup_key = f"github:installation:{installation.get('id', 1)}:event:{uuid.uuid4()}"
    return _webhook_event(body=body, webhook=webhook, provider="github", event_type=event_type, dedup_key=dedup_key)


def pull_request(
    *,
    action: str = "opened",
    number: int = 1,
    repository: str = _DEFAULT_REPOSITORY,
    title: str = "Update the README with new information.",
    body: str | None = "This is a pretty simple change that we need to pull into main.",
    author: str = _DEFAULT_AUTHOR,
    author_association: AuthorAssociation = "OWNER",
    author_is_bot: bool = False,
    sender: str | None = None,
    sender_is_bot: bool = False,
    draft: bool = False,
    merged: bool = False,
    webhook: Webhook | UUID | str | None = None,
    dedup_key: str | None = None,
    extra: dict[str, Any] | None = None,
) -> WebhookEvent:
    """A ``pull_request`` event.

    Args:
        action: GitHub's action, such as ``opened``, ``synchronize``, ``closed`` or ``labeled``.
        number: The pull request's number.
        repository: The repository's full name.
        title: The pull request's title.
        body: Its description.
        author: The login of its author.
        author_association: How its author is related to the repository, such as ``NONE`` for an account with no tie to
            it.
        author_is_bot: Whether its author is a bot, such as Dependabot.
        sender: The login of the account that caused the event. Defaults to ``author``.
        sender_is_bot: Whether that account is a bot. Without ``sender``, true too when ``author_is_bot`` is.
        draft: Whether the pull request is a draft.
        merged: For ``closed``: whether it was merged.
        webhook: The webhook it came from, or its ID. None for any webhook.
        dedup_key: The dedup key. Defaults to a new one.
        extra: Fields to set at the top level of the payload.
    """
    payload = _payload("pull_request_opened", repository)
    payload = _renumber(payload, payload["number"], number)
    pr = payload["pull_request"]
    payload["action"] = action
    payload["number"] = number
    pr.update(number=number, title=title, body=body, draft=draft)
    pr["user"] = _user(pr["user"], author, bot=author_is_bot)
    pr["author_association"] = author_association
    payload["sender"] = _user(
        payload["sender"], sender or author, bot=sender_is_bot or (sender is None and author_is_bot)
    )
    if action == "closed":
        pr.update(state="closed", closed_at=pr["updated_at"], merged=merged)
        if merged:
            pr.update(merged_at=pr["updated_at"], merged_by=payload["sender"])
    elif action == "synchronize":
        payload.update(before="0" * 40, after=pr["head"]["sha"])
    elif action == "edited":
        payload["changes"] = {}
    elif action in {"labeled", "unlabeled"}:
        payload["label"] = {
            "id": 1,
            "node_id": "MDU6TGFiZWwx",
            "url": f"https://api.github.com/repos/{repository}/labels/bug",
            "name": "bug",
            "color": "d73a4a",
            "default": True,
            "description": "Something isn't working",
        }
    elif action == "converted_to_draft":
        pr["draft"] = True
    return _event("pull_request", payload, webhook=webhook, dedup_key=dedup_key, extra=extra)


def pull_request_comment(
    *,
    kind: PullRequestCommentKind = "comment",
    number: int = 1,
    repository: str = _DEFAULT_REPOSITORY,
    body: str | None = "Looks good to me.",
    author: str = _DEFAULT_AUTHOR,
    author_association: AuthorAssociation = "OWNER",
    sender_is_bot: bool = False,
    pull_request_author: str = _DEFAULT_AUTHOR,
    path: str = "README.md",
    line: int | None = 1,
    review_state: ReviewState = "commented",
    action: str | None = None,
    webhook: Webhook | UUID | str | None = None,
    dedup_key: str | None = None,
    extra: dict[str, Any] | None = None,
) -> WebhookEvent:
    """A comment or a review on a pull request.

    Args:
        kind: ``comment`` for a comment in the conversation (``issue_comment``), ``review_comment`` for one on the
            diff (``pull_request_review_comment``), ``review`` for a submitted review (``pull_request_review``).
        number: The pull request's number.
        repository: The repository's full name.
        body: The comment, or the review's summary. None for an empty one.
        author: The login of the comment's author, who is also the event's sender.
        author_association: How the author is related to the repository, such as ``NONE`` for an account with no tie to
            it. GitHub gives a bot's ``NONE``.
        sender_is_bot: Whether that account is a bot.
        pull_request_author: The login of the pull request's author.
        path: For a ``review_comment``: the file it is on.
        line: For a ``review_comment``: the line it is on.
        review_state: For a ``review``: its verdict.
        action: GitHub's action. Defaults to ``created`` for a comment and ``submitted`` for a review.
        webhook: The webhook it came from, or its ID. None for any webhook.
        dedup_key: The dedup key. Defaults to a new one.
        extra: Fields to set at the top level of the payload.
    """
    match kind:
        case "comment":
            payload = _payload("issue_comment_created", repository)
            payload = _renumber(payload, payload["issue"]["number"], number)
            issue = payload["issue"]
            issue["number"] = number
            issue["user"] = _user(issue["user"], pull_request_author, bot=False)
            issue_url = issue["html_url"]
            # GitHub gives an issue that is a pull request its pull request's links.
            pr_html_url = issue_url.replace(f"/issues/{number}", f"/pull/{number}")
            issue["html_url"] = pr_html_url
            issue["pull_request"] = {
                "url": f"https://api.github.com/repos/{repository}/pulls/{number}",
                "html_url": pr_html_url,
                "diff_url": f"{pr_html_url}.diff",
                "patch_url": f"{pr_html_url}.patch",
                "merged_at": None,
            }
            comment = payload["comment"]
            comment["html_url"] = comment["html_url"].replace(f"/issues/{number}", f"/pull/{number}")
            event_type = "issue_comment"
            payload["action"] = action or "created"
        case "review_comment":
            payload = _payload("pull_request_review_comment_created", repository)
            payload = _renumber(payload, payload["pull_request"]["number"], number)
            payload["pull_request"]["number"] = number
            payload["pull_request"]["user"] = _user(payload["pull_request"]["user"], pull_request_author, bot=False)
            comment = payload["comment"]
            comment.update(path=path, line=line, original_line=line)
            event_type = "pull_request_review_comment"
            payload["action"] = action or "created"
        case "review":
            payload = _payload("pull_request_review_submitted", repository)
            payload = _renumber(payload, payload["pull_request"]["number"], number)
            payload["pull_request"]["number"] = number
            payload["pull_request"]["user"] = _user(payload["pull_request"]["user"], pull_request_author, bot=False)
            comment = payload["review"]
            comment["state"] = review_state
            event_type = "pull_request_review"
            payload["action"] = action or "submitted"
        case _:
            raise ValueError(f"kind must be 'comment', 'review_comment' or 'review', not {kind!r}")
    # GitHub sends an empty comment as "" and a review with no summary as null.
    comment["body"] = body if body is not None or kind == "review" else ""
    comment["user"] = _user(comment["user"], author, bot=sender_is_bot)
    comment["author_association"] = author_association
    payload["sender"] = _user(payload["sender"], author, bot=sender_is_bot)
    return _event(event_type, payload, webhook=webhook, dedup_key=dedup_key, extra=extra)


def issue(
    *,
    action: str = "opened",
    number: int = 1,
    repository: str = _DEFAULT_REPOSITORY,
    title: str = "Spelling error in the README file",
    body: str | None = "It looks like you accidentally spelled 'commit' with two 't's.",
    author: str = _DEFAULT_AUTHOR,
    author_association: AuthorAssociation = "OWNER",
    author_is_bot: bool = False,
    sender: str | None = None,
    sender_is_bot: bool = False,
    webhook: Webhook | UUID | str | None = None,
    dedup_key: str | None = None,
    extra: dict[str, Any] | None = None,
) -> WebhookEvent:
    """An ``issues`` event.

    Its payload is not checked against a provider contract: Mistral's webhook ingest has none for ``issues`` yet.

    Args:
        action: GitHub's action, such as ``opened``, ``closed`` or ``labeled``.
        number: The issue's number.
        repository: The repository's full name.
        title: The issue's title.
        body: Its description.
        author: The login of its author.
        author_association: How its author is related to the repository, such as ``NONE`` for an account with no tie to
            it.
        author_is_bot: Whether its author is a bot.
        sender: The login of the account that caused the event. Defaults to ``author``.
        sender_is_bot: Whether that account is a bot. Without ``sender``, true too when ``author_is_bot`` is.
        webhook: The webhook it came from, or its ID. None for any webhook.
        dedup_key: The dedup key. Defaults to a new one.
        extra: Fields to set at the top level of the payload.
    """
    payload = _payload("issues_opened", repository)
    payload = _renumber(payload, payload["issue"]["number"], number)
    item = payload["issue"]
    payload["action"] = action
    item.update(number=number, title=title, body=body)
    item["user"] = _user(item["user"], author, bot=author_is_bot)
    item["author_association"] = author_association
    payload["sender"] = _user(
        payload["sender"], sender or author, bot=sender_is_bot or (sender is None and author_is_bot)
    )
    if action == "closed":
        item.update(state="closed", closed_at=item["updated_at"])
    return _event("issues", payload, webhook=webhook, dedup_key=dedup_key, extra=extra)


__all__ = ["issue", "pull_request", "pull_request_comment"]
