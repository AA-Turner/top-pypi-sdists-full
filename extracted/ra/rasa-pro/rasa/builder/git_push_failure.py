"""Tell from git's output why a fetch or push to a remote failed.

Git and the Git hosts say why in plain text only, so the text is matched. Git
runs with `LC_ALL=C` for this, which keeps its own messages in English. Hosts
answer in English either way.
"""

import re
from enum import Enum
from typing import NamedTuple


class GitPushFailure(str, Enum):
    """Why the remote did not take the push."""

    UNREACHABLE = "unreachable"
    ACCESS_REFUSED = "access_refused"
    REJECTED = "rejected"
    NOT_FAST_FORWARD = "not_fast_forward"
    UNKNOWN = "unknown"


# Checked in this order. Git prints `[remote rejected]` only after the remote
# took the credential, so a protected branch is a rejection even when the host
# says "not allowed". A refused credential is also "unable to access".
_PATTERNS = (
    (
        GitPushFailure.NOT_FAST_FORWARD,
        re.compile(r"\[rejected\].*\((?:fetch first|non-fast-forward)\)"),
    ),
    (
        GitPushFailure.REJECTED,
        re.compile(
            r"\[remote rejected\]|pre-receive hook declined|protected branch",
            re.IGNORECASE,
        ),
    ),
    (
        GitPushFailure.ACCESS_REFUSED,
        re.compile(
            r"returned error: 40[134]"
            r"|authentication failed"
            r"|could not read (?:username|password)"
            r"|invalid username or password"
            r"|http basic: access denied"
            r"|repository not found"
            r"|permission to .* denied"
            r"|you are not allowed to push",
            re.IGNORECASE,
        ),
    ),
    (
        GitPushFailure.UNREACHABLE,
        re.compile(
            r"could not resolve host"
            r"|failed to connect"
            r"|couldn't connect to server"
            r"|connection (?:refused|timed out|reset)"
            r"|operation timed out"
            r"|network is unreachable"
            r"|ssl_error|ssl connect error|gnutls_handshake",
            re.IGNORECASE,
        ),
    ),
)


def classify_push_failure(output: str) -> GitPushFailure:
    """Return why the remote did not take the push, from git's error output."""
    for failure, pattern in _PATTERNS:
        if pattern.search(output):
            return failure
    return GitPushFailure.UNKNOWN


class PushFailureAnswer(NamedTuple):
    """The code and message a caller gets for a failed push.

    `reason` is the part of the message that says what went wrong, without
    what happened to the changes.
    """

    code: str
    message: str
    reason: str = ""


_NOT_SENT = (
    "Nothing was sent to the repository. Your changes stay local. Studio tries "
    "again after your next change, or when you push again."
)
# Another push fails the same way until the agent has the repository's changes.
_NOT_SENT_UNTIL_IN_AGENT = (
    "Nothing was sent to the repository, and your changes stay local. Studio "
    "can't push until the repository's changes are in the agent."
)


def _answer(code: str, reason: str, outcome: str) -> PushFailureAnswer:
    return PushFailureAnswer(code, f"{reason} {outcome}", reason)


PUSH_FAILURE_ANSWERS = {
    GitPushFailure.UNREACHABLE: _answer(
        "remote_unreachable", "Studio could not reach the repository.", _NOT_SENT
    ),
    GitPushFailure.ACCESS_REFUSED: _answer(
        "access_refused",
        "The repository refused Studio's access. Check the Git connection.",
        _NOT_SENT,
    ),
    GitPushFailure.REJECTED: _answer(
        "push_rejected",
        "The repository refused the push, for example because the branch is "
        "protected.",
        _NOT_SENT,
    ),
    GitPushFailure.NOT_FAST_FORWARD: _answer(
        "diverged",
        "The repository has changes the agent does not have.",
        _NOT_SENT_UNTIL_IN_AGENT,
    ),
    GitPushFailure.UNKNOWN: _answer(
        "push_failed", "Pushing to the repository failed.", _NOT_SENT
    ),
}

BRANCH_BUSY_ANSWER = _answer(
    "git_operation_in_progress",
    "Another change to the branch was in progress.",
    _NOT_SENT,
)
BRANCH_NAME_CONFLICT_CODE = "branch_name_conflict"
_REPOSITORY_ERROR = "The agent's Git repository could not be prepared for the push."
REPOSITORY_ERROR_ANSWER = PushFailureAnswer(
    "repository_error", _REPOSITORY_ERROR, _REPOSITORY_ERROR
)


def main_sent_answer(branch: str, answer: PushFailureAnswer) -> PushFailureAnswer:
    """Return the answer for a branch push that failed after main went through."""
    return PushFailureAnswer(
        answer.code,
        f"Studio sent the agent's main to the repository, but not the branch "
        f"'{branch}'. {answer.reason} The branch's changes stay local.",
        answer.reason,
    )
