"""The built-in GitHub inbounds: pull requests, comments and reviews on them, and issues."""

from __future__ import annotations

import time
from typing import Any, Final, Self

from pydantic import PrivateAttr

from mistralai.vibe_agents.session_workflow.commands import JsonValue

from ..inbound import InboundContext, InboundEvent, MatchInbound, Subscription, _public_path
from ..rules import SessionRule, per
from . import keys
from ._prompts import DefaultPrompt, issue_prompt, pull_request_comment_prompt, pull_request_prompt
from .events import IssueEvent, PullRequestCommentEvent, PullRequestEvent
from .marker import agent_marker, marker_instruction, not_marked

# The name an inbound marks with before an ``Agent`` declares it: only ``Channels`` checks such an inbound.
_UNBOUND_AGENT_NAME: Final = "agent"

PUSHES_PER_HOUR: Final = 20
"""The pushes that reach ``github.PullRequests``' ``on_pull_request`` in one session in an hour, so to one pull request
by default: the others are dropped. A push carries no mark, so an agent that pushes whenever it hears of a push would
otherwise loop; a person rarely pushes this often. The window slides: an agent that pushes after each of its turns
on its own pull request still runs up to 20 turns an hour on it, for as long as the pushes keep coming."""
_PUSHES_STATE_KEY: Final = "github.pull_requests.pushes"
_HOUR_SECONDS: Final = 3600.0

# The key of the standing instruction to mark: one per agent, however many GitHub built-ins it declares.
_MARK_INSTRUCTIONS_KEY: Final = "mistral.channels.github.mark"


class _GitHubInbound(MatchInbound):
    """A built-in GitHub inbound: it drops the events that carry its agent's mark, and tells the agent to mark."""

    _agent_name: str = PrivateAttr(default=_UNBOUND_AGENT_NAME)

    def _for_agent(self, agent_name: str) -> Self:
        copy = self.model_copy()
        copy._agent_name = agent_name
        return copy

    def subscription(self) -> Subscription:
        """The events of ``webhook`` that ``match`` selects, less those that carry the agent's mark.

        The mark is checked on top of ``match``, in a subclass too: a subclass that receives other events still drops
        what the agent wrote.
        """
        return Subscription(
            webhook=self.webhook, match=f"({self.match}) && {not_marked(agent_marker(self._agent_name))}"
        )

    def _instructions(self) -> dict[str, str]:
        # Every session of the agent starts with it, whatever started the session: the agent may write on GitHub
        # from a Slack message or a direct session too, or from a custom handler's prompt.
        return {_MARK_INSTRUCTIONS_KEY: marker_instruction(self._agent_name)}

    async def _send(self, ctx: InboundContext, default: DefaultPrompt | None) -> None:
        if default is None:
            return
        # Again in the prompt of each GitHub event: a reminder where it matters most.
        prompt = f"{default.prompt}\n\n{marker_instruction(self._agent_name)}"
        await ctx.session.send_message(prompt, context=default.context)


def _push_allowed(ctx: InboundContext) -> bool:
    """Whether this push reaches the handler: count it in the session's state, at most ``PUSHES_PER_HOUR`` an hour."""
    now = time.time()
    previous = ctx.state.get(_PUSHES_STATE_KEY)
    times = [float(t) for t in previous if isinstance(t, int | float)] if isinstance(previous, list) else []
    recent: list[JsonValue] = [t for t in times if now - t < _HOUR_SECONDS]
    if len(recent) >= PUSHES_PER_HOUR:
        ctx.state[_PUSHES_STATE_KEY] = recent
        return False
    ctx.state[_PUSHES_STATE_KEY] = [*recent, now]
    return True


@_public_path("mistralai.agents.experimental.channels.github:PullRequests")
class PullRequests(_GitHubInbound):
    """Pull request events from GitHub: one session per pull request by default.

    It receives the ``pull_request`` events the default handler summarizes: a pull request opened, reopened, marked
    as ready for review, pushed to, merged or closed. Other actions, such as ``labeled`` or ``edited``, never reach
    the agent, so they never start a session: set ``match`` in a subclass to receive them.

    It receives only the pull requests of the repository's owner, members of its organization and collaborators
    (GitHub's ``author_association``), and those a bot (a GitHub App installed on the repository) opened: on a public
    repository, anyone else's never reach the agent, so they never start a session. To receive everyone's, set ``match``
    in a subclass without that condition; the session acts as the agent, with its tools and connectors:

    ```python
    class EveryonesPullRequests(github.PullRequests):
        match = "event_type == 'pull_request' && contains(['opened', 'synchronize', 'closed'], action)"
    ```

    A pull request with the agent's mark in its description (``github.agent_marker``) does not reach it when it is
    opened, reopened or marked as ready for review: the agent opened it. Its other events do, such as a push or a
    merge. At most ``github.PUSHES_PER_HOUR`` pushes reach
    ``on_pull_request`` in a session in an hour, and the others are dropped: a push carries no mark, so an agent that
    pushes whenever it hears of a push would otherwise loop.

    Override ``on_pull_request`` to send your own prompt:

    ```python
    class ReviewNewPullRequests(github.PullRequests):
        async def on_pull_request(self, ctx: channels.InboundContext, event: github.PullRequestEvent) -> None:
            if event.action != "opened":
                return  # dropped: no turn
            await ctx.session.send_message(f"Review pull request #{event.number} in {event.repository}: {event.url}")
    ```

    Args:
        webhook: The webhook your repository or organization sends its events to, with the ``pull_request`` event
            selected, and its content type set to ``application/json``.
        session: Which session each event reaches. Defaults to ``channels.per(github.keys.pr)``, the session that
            the comments on the same pull request reach with ``github.PullRequestComments``.
        id: The inbound's id. Defaults to ``github.pull_requests``.
    """

    type = "github.pull_requests"
    match = (
        "event_type == 'pull_request'"
        " && contains(['opened', 'reopened', 'ready_for_review', 'synchronize', 'closed'], action)"
        " && (contains(['OWNER', 'MEMBER', 'COLLABORATOR'], pull_request.author_association)"
        " || pull_request.user.type == 'Bot')"
    )
    session: SessionRule = per(keys.pr)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Call ``on_pull_request`` with the typed event, unless it is a push past ``github.PUSHES_PER_HOUR``.
        Override ``on_pull_request`` rather than this method.

        Args:
            ctx: The session the event reached.
            event: The event, with GitHub's payload as its body.
        """
        typed = PullRequestEvent.from_event(event)
        if typed.action == "synchronize" and not _push_allowed(ctx):
            return  # dropped: no turn
        await self.on_pull_request(ctx, typed)

    async def on_pull_request(self, ctx: InboundContext, event: PullRequestEvent) -> None:
        """Handle one pull request event: send a prompt, or return to drop it.

        The default sends a line such as ``@octocat opened pull request #42 in acme/api: <url>`` and
        ``github.marker_instruction``, with the title and the description as untrusted context, for the actions it
        summarizes, and drops the others.

        Args:
            ctx: The session the event reached.
            event: The event.
        """
        await self._send(ctx, pull_request_prompt(event))


@_public_path("mistralai.agents.experimental.channels.github:PullRequestComments")
class PullRequestComments(_GitHubInbound):
    """Comments and reviews on pull requests: by default, the session of the pull request.

    It receives new comments in a pull request's conversation (GitHub's ``issue_comment``), new comments on its
    diff (``pull_request_review_comment``), and submitted reviews that approve, request changes or have a summary
    (``pull_request_review``).

    It receives only those of the repository's owner, members of its organization and collaborators (GitHub's
    ``author_association``), and those of bots (GitHub Apps installed on the repository): on a public repository,
    anyone else's never reach the agent. To receive everyone's, set ``match`` in a subclass without that condition.

    Bots' comments reach it so that the agent can read them, such as a CI or a review bot's. The agent's own do not,
    when they end with its mark (``github.agent_marker``): GitHub's webhook does not say which account is the agent's,
    since the agent comments as the user whose GitHub connector it uses. So every session of an agent that declares
    a GitHub built-in starts with ``github.marker_instruction``, which tells it to end what it writes on GitHub with
    the mark, whatever started the session, and this inbound drops the comments and reviews that carry it. To drop
    every bot's comments too:

    ```python
    class PeoplesComments(github.PullRequestComments):
        async def on_comment(self, ctx: channels.InboundContext, event: github.PullRequestCommentEvent) -> None:
            if event.sender_is_bot:
                return  # dropped: no turn
            await super().on_comment(ctx, event)
    ```

    Args:
        webhook: The webhook your repository or organization sends its events to, with the ``issue_comment``,
            ``pull_request_review_comment`` and ``pull_request_review`` events selected, and its content type set to
            ``application/json``.
        session: Which session each comment reaches. Defaults to ``channels.per(github.keys.pr, create=False)``:
            the session of the pull request, which ``github.PullRequests`` starts. A comment never starts one: a
            comment on a pull request with no live session, such as one opened before the agent was deployed or by
            someone the agent does not hear, is dropped. A pull request the agent opened has no session either, as
            ``github.PullRequests`` drops its opening: an agent that waits for reviews on the pull requests it opens
            sets ``session=channels.per(github.keys.pr)``, so that comments start sessions too, on every pull request
            whose comments it hears.
        id: The inbound's id. Defaults to ``github.pull_request_comments``.
    """

    type = "github.pull_request_comments"
    # GitHub sends an empty ``commented`` review with every comment on the diff: those are left out.
    match = (
        "((event_type == 'issue_comment' && action == 'created' && issue.pull_request)"
        " || (event_type == 'pull_request_review_comment' && action == 'created')"
        " || (event_type == 'pull_request_review' && action == 'submitted'"
        " && (review.body || review.state != 'commented')))"
        " && (contains(['OWNER', 'MEMBER', 'COLLABORATOR'], (comment || review).author_association)"
        " || (comment || review).user.type == 'Bot')"
    )
    # A comment only continues its pull request's session: a bot's comment on an outsider's pull request, which
    # ``PullRequests`` never opens a session for, reaches nothing.
    session: SessionRule = per(keys.pr, create=False)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Call ``on_comment`` with the typed event. Override ``on_comment`` rather than this method.

        Args:
            ctx: The session the event reached.
            event: The event, with GitHub's payload as its body.
        """
        await self.on_comment(ctx, PullRequestCommentEvent.from_event(event))

    async def on_comment(self, ctx: InboundContext, event: PullRequestCommentEvent) -> None:
        """Handle one comment or review: send a prompt, or return to drop it.

        The default sends a line such as ``@octocat commented on pull request #42 in acme/api: <url>`` and
        ``github.marker_instruction``, with the comment as untrusted context.

        Args:
            ctx: The session the comment reached.
            event: The comment or the review.
        """
        await self._send(ctx, pull_request_comment_prompt(event))


@_public_path("mistralai.agents.experimental.channels.github:Issues")
class Issues(_GitHubInbound):
    """Issue events from GitHub: one session per issue by default.

    It receives the ``issues`` events the default handler summarizes: an issue opened, reopened or closed. Other
    actions, such as ``labeled``, never reach the agent: set ``match`` in a subclass to receive them. Comments on
    issues are not part of it.

    It receives only the issues of the repository's owner, members of its organization and collaborators (GitHub's
    ``author_association``), and those a bot opened: on a public repository, anyone else's never reach the agent. To
    receive everyone's, set ``match`` in a subclass without that condition; the session acts as the agent, with its
    tools and connectors.

    An issue with the agent's mark in its description (``github.agent_marker``) does not reach it when it is opened
    or reopened: the agent opened it. Its closing does.

    Args:
        webhook: The webhook your repository or organization sends its events to, with the ``issues`` event
            selected, and its content type set to ``application/json``.
        session: Which session each event reaches. Defaults to ``channels.per(github.keys.issue)``.
        id: The inbound's id. Defaults to ``github.issues``.
    """

    type = "github.issues"
    match = (
        "event_type == 'issues' && contains(['opened', 'reopened', 'closed'], action)"
        " && (contains(['OWNER', 'MEMBER', 'COLLABORATOR'], issue.author_association) || issue.user.type == 'Bot')"
    )
    session: SessionRule = per(keys.issue)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Call ``on_issue`` with the typed event. Override ``on_issue`` rather than this method.

        Args:
            ctx: The session the event reached.
            event: The event, with GitHub's payload as its body.
        """
        await self.on_issue(ctx, IssueEvent.from_event(event))

    async def on_issue(self, ctx: InboundContext, event: IssueEvent) -> None:
        """Handle one issue event: send a prompt, or return to drop it.

        The default sends a line such as ``@octocat opened issue #7 in acme/api: <url>`` and
        ``github.marker_instruction``, with the title and the description as untrusted context, for the actions it
        summarizes, and drops the others.

        Args:
            ctx: The session the event reached.
            event: The event.
        """
        await self._send(ctx, issue_prompt(event))


__all__ = [
    "PUSHES_PER_HOUR",
    "Issues",
    "PullRequestComments",
    "PullRequests",
]
