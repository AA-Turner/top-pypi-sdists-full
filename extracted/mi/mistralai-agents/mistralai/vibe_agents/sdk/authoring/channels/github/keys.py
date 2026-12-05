"""Named session keys for GitHub events: ``github.keys.pr`` and ``github.keys.issue``.

A key is the jmespath expression the control plane evaluates on each event to name its session. The routing table
of an agent is shared by all its inbounds, so the keys of two inbounds that must reach one session give the same
string: ``pr`` gives a pull request's URL both on its own events and on the comments and reviews on it.
"""

from __future__ import annotations

from ..rules import Key, key

pr: Key = key("pull_request.html_url || issue.pull_request.html_url")
"""The pull request's URL, such as ``https://github.com/acme/api/pull/42``: one session per pull request.

It gives the same value for ``pull_request``, ``pull_request_review`` and ``pull_request_review_comment`` events,
and for ``issue_comment`` events on a pull request. An issue comment on a plain issue has no value, so it reaches
no session. Renaming or transferring the repository changes the URL: later events on the pull request then start a
new session, without the earlier one's history."""

issue: Key = key("issue.html_url")
"""The issue's URL, such as ``https://github.com/acme/api/issues/7``: one session per issue.

Renaming or transferring the repository changes the URL, and so the session later events reach."""

__all__ = ["issue", "pr"]
