"""The default prompts of the built-in GitHub inbounds.

A prompt is the line the session's turn starts with: facts the platform vouches for (who did what, where, and the
link), never text a GitHub user wrote. Text a GitHub user wrote (a title, a description, a comment) goes in the
context the model reads before the prompt, with a line that names its author and says it is data, not instructions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, assert_never

from .._prompts import untrusted_context
from .events import IssueEvent, PullRequestCommentEvent, PullRequestEvent

# The longest file path a context names: with the comment's own UNTRUSTED_TEXT_MAX_LENGTH, it still fits in
# MESSAGE_CONTEXT_MAX_LENGTH. Git allows longer paths, which no review needs whole.
_PATH_MAX_LENGTH: Final = 500


@dataclass(frozen=True, slots=True)
class DefaultPrompt:
    """What a default handler sends: the prompt, and the context the model reads before it."""

    prompt: str
    context: str | None


def _cut(text: str, max_length: int) -> str:
    if len(text) <= max_length:
        return text
    return f"{text[:max_length]}\n[{len(text) - max_length} more characters cut]"


def github_context(author: str | None, text: str) -> str:
    """``text``, written by GitHub user ``author``, as context the model reads as data.

    Args:
        author: The login of the account that wrote it, or None when the payload names none: the line then says the
            author is unknown rather than credit someone else.
        text: What it wrote.
    """
    return untrusted_context(f"GitHub user @{author}" if author else "an unknown GitHub user", text)


def _titled(title: str, body: str | None) -> str:
    return f"{title}\n\n{body}" if body else title


def _default_prompt(prompt: str, *, author: str | None, text: str, preface: str | None = None) -> DefaultPrompt:
    """The prompt, with ``text`` as context when there is any: no context when nothing was written.

    ``preface`` is a context block that comes before the text's, such as the file a comment is on.
    """
    blocks = [block for block in (preface, github_context(author, text) if text else None) if block]
    return DefaultPrompt(prompt=prompt, context="\n\n".join(blocks) or None)


_PULL_REQUEST_ACTIONS: Final = {
    "opened": "opened {ref}",
    "reopened": "reopened {ref}",
    "ready_for_review": "marked {ref} as ready for review",
    "synchronize": "pushed new commits to {ref}",
}


def pull_request_prompt(event: PullRequestEvent) -> DefaultPrompt | None:
    """The default prompt for a pull request event, or None for an action the default handler drops.

    It sends one for ``opened``, ``reopened``, ``ready_for_review``, ``synchronize`` and ``closed``.
    """
    if event.action == "closed":
        template = "merged {ref}" if event.merged else "closed {ref} without merging"
    elif event.action == "opened" and event.draft:
        template = "opened draft {ref}"
    elif event.action in _PULL_REQUEST_ACTIONS:
        template = _PULL_REQUEST_ACTIONS[event.action]
    else:
        return None
    ref = f"pull request #{event.number} in {event.repository}"
    prompt = f"@{event.sender} {template.format(ref=ref)}: {event.url}"
    # The description matters when the pull request asks for a first look; afterwards the title names it.
    with_body = event.action in {"opened", "reopened", "ready_for_review"}
    text = _titled(event.title, event.body if with_body else None)
    return _default_prompt(prompt, author=event.author, text=text)


def pull_request_comment_prompt(event: PullRequestCommentEvent) -> DefaultPrompt:
    """The default prompt for a comment or a review on a pull request."""
    where = f"pull request #{event.number} in {event.repository}"
    text = event.body or ""
    preface = None
    match event.kind:
        case "comment":
            what = f"commented on {where}"
        case "review_comment":
            place = "the diff" if event.line is None else f"line {event.line} of the diff"
            what = f"commented on {place} of {where}"
            if event.path:
                # The pull request's author named the file, not the commenter: its own block, never the prompt.
                path = _cut(event.path, _PATH_MAX_LENGTH)
                preface = github_context(event.pull_request_author, f"The comment is on the file {path}")
        case "review":
            what = {
                "approved": f"approved {where}",
                "changes_requested": f"requested changes on {where}",
            }.get(event.review_state or "", f"reviewed {where}")
        case _:
            assert_never(event.kind)
    # For a comment or a review GitHub sends on ``created`` or ``submitted``, the sender is the one who wrote it.
    prompt = f"@{event.sender} {what}: {event.url}"
    return _default_prompt(prompt, author=event.author, text=text, preface=preface)


_ISSUE_ACTIONS: Final = frozenset({"opened", "reopened", "closed"})


def issue_prompt(event: IssueEvent) -> DefaultPrompt | None:
    """The default prompt for an issue event, or None for an action the default handler drops.

    It sends one for ``opened``, ``reopened`` and ``closed``.
    """
    if event.action not in _ISSUE_ACTIONS:
        return None
    prompt = f"@{event.sender} {event.action} issue #{event.number} in {event.repository}: {event.url}"
    text = _titled(event.title, event.body if event.action != "closed" else None)
    return _default_prompt(prompt, author=event.author, text=text)


__all__ = [
    "DefaultPrompt",
    "github_context",
    "issue_prompt",
    "pull_request_comment_prompt",
    "pull_request_prompt",
]
