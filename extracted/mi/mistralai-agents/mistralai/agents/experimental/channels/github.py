"""Built-in GitHub inbounds: pull requests, the comments and reviews on them, and issues.

Declare them with a webhook your repository, organization or GitHub App sends its events to:

```python
from mistralai.agents.experimental import channels
from mistralai.agents.experimental.channels import github

channels.Channels(inbounds=[
    github.PullRequests(webhook=channels.Webhook(id="...")),
    github.PullRequestComments(webhook=channels.Webhook(id="...")),
])
```

Both reach one session per pull request: ``github.keys.pr`` names it. ``PullRequests`` starts it; a comment only
continues it. They receive only the events of the
repository's owner, members and collaborators, and of bots: on a public repository, anyone else's never reach the agent.
What the agent writes ends with its hidden mark, ``github.agent_marker``, and never comes back to it.
``github.fixtures`` builds mock events for tests.
This module is experimental: a minor release may change it.
"""

from mistralai.agents.experimental import channels as _channels  # noqa: F401 - the parent's import setup
from mistralai.vibe_agents.sdk.authoring.channels.github import (
    PUSHES_PER_HOUR,
    AuthorAssociation,
    IssueEvent,
    Issues,
    IssueState,
    PullRequestCommentEvent,
    PullRequestCommentKind,
    PullRequestComments,
    PullRequestEvent,
    PullRequests,
    ReviewState,
    agent_marker,
    fixtures,
    keys,
    marker_instruction,
)

__all__ = [
    "PUSHES_PER_HOUR",
    "AuthorAssociation",
    "IssueEvent",
    "IssueState",
    "Issues",
    "PullRequestCommentEvent",
    "PullRequestCommentKind",
    "PullRequestComments",
    "PullRequestEvent",
    "PullRequests",
    "ReviewState",
    "agent_marker",
    "fixtures",
    "keys",
    "marker_instruction",
]
