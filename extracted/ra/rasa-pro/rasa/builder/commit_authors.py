"""Who the commits the builder writes for a Studio user are authored by.

Studio's proxy names the signed-in user in the `X-User-Identity` header, and a
background job carries the same name and email in its payload. Commits made for
that user are authored and committed by them, with Rasa as co-author, so the
agent's repository shows who asked for each change.

Commits already in an agent's history keep the author they were written with:
nothing here rewrites history.
"""

import base64
import binascii
import json
from typing import Any, Dict, Optional

import structlog
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from rasa.builder.models import GitCommitInfo

structlogger = structlog.get_logger()

# Who the builder's own commits are by, and the co-author of a user's. The
# builder's commits before SWI-2283 used the same address.
STUDIO_APP_NAME = "Rasa"
STUDIO_APP_EMAIL = "noreply@rasa.com"
STUDIO_APP_CO_AUTHOR = f"{STUDIO_APP_NAME} <{STUDIO_APP_EMAIL}>"

# The keys of a job payload that carry the user a job commits for.
PAYLOAD_AUTHOR_NAME = "author_name"
PAYLOAD_AUTHOR_EMAIL = "author_email"

_HEADER_BREAKING_CHARACTERS = "<>\n\r\0"
# Git trims these from the ends of an author name and refuses a name made only of
# them, as it does whitespace and control characters (`crud` in git's ident.c).
_GIT_TRIMMED_NAME_CHARACTERS = frozenset(",:;<>\"\\'")


class StudioUser(BaseModel):
    """The Studio user a request or job acts for, as Studio names them."""

    model_config = ConfigDict(
        frozen=True, hide_input_in_errors=True, str_strip_whitespace=True
    )

    id: Optional[str] = Field(None, max_length=200)
    name: str = Field(..., min_length=1, max_length=200)
    email: str = Field(..., min_length=3, max_length=320)

    @field_validator("name", "email")
    @classmethod
    def validate_commit_identity(cls, value: str) -> str:
        """Reject characters that would break the commit's author header."""
        if any(char in value for char in _HEADER_BREAKING_CHARACTERS):
            raise ValueError("Must not contain <, > or control characters")
        return value


def studio_user_from_header(value: Optional[str]) -> Optional[StudioUser]:
    """Read the user from `X-User-Identity`: base64 of JSON with name and email.

    Args:
        value: The header's value, if the request had one.

    Returns:
        The user, or None when the header is missing or cannot be read. A commit
        for no user is authored by Rasa.
    """
    if not value:
        return None
    try:
        decoded = base64.b64decode(value, validate=True).decode("utf-8")
        return StudioUser.model_validate(json.loads(decoded))
    except (binascii.Error, ValueError, ValidationError) as exc:
        structlogger.warning(
            "commit_authors.unreadable_user_identity", error_type=type(exc).__name__
        )
        return None


def studio_user_from_payload(payload: Dict[str, Any]) -> Optional[StudioUser]:
    """Read the user a background job commits for from its payload.

    Args:
        payload: The job's payload, as `author_payload` wrote it.

    Returns:
        The user, or None when the payload names nobody or names them badly.
    """
    name = payload.get(PAYLOAD_AUTHOR_NAME)
    email = payload.get(PAYLOAD_AUTHOR_EMAIL)
    if not name or not email:
        return None
    try:
        return StudioUser(id=payload.get("user_id"), name=name, email=email)
    except ValidationError:
        structlogger.warning("commit_authors.unreadable_job_author")
        return None


def author_payload(user: Optional[StudioUser]) -> Dict[str, str]:
    """Return the job payload keys that let a background job commit as `user`."""
    if user is None:
        return {}
    return {PAYLOAD_AUTHOR_NAME: user.name, PAYLOAD_AUTHOR_EMAIL: user.email}


def git_author_name(name: str, email: str) -> str:
    """Return `name`, or `email` when git would refuse `name` as an author name.

    Git refuses a name made only of whitespace, control characters, quotes,
    backslashes or `, : ; < >`, so a Studio user named `,` could not commit
    otherwise.

    Args:
        name: The Studio user's display name.
        email: The Studio user's email, shown instead of a name git refuses.

    Returns:
        The name for the commit's author and committer.
    """
    if any(
        ord(char) > ord(" ") and char not in _GIT_TRIMMED_NAME_CHARACTERS
        for char in name
    ):
        return name
    return email


def commit_info_for(
    user: Optional[StudioUser], message: Optional[str]
) -> GitCommitInfo:
    """Return the author and message of a commit the builder makes for `user`.

    Args:
        user: Who asked for the change, or None when Studio did not say.
        message: The commit message; None lets the caller describe the change.

    Returns:
        The user as author with Rasa as co-author, or Rasa alone when there is
        no user.
    """
    if user is None:
        return GitCommitInfo(
            author=STUDIO_APP_NAME, email=STUDIO_APP_EMAIL, message=message
        )
    return GitCommitInfo(
        author=git_author_name(user.name, user.email),
        email=user.email,
        message=message,
        co_authored_by=STUDIO_APP_CO_AUTHOR,
    )


def commit_identity_env(commit_info: GitCommitInfo) -> Dict[str, str]:
    """Return the environment that makes git write a commit as `commit_info`'s author.

    The author is the committer too, so a host shows one person for the commit.
    """
    return {
        "GIT_AUTHOR_NAME": commit_info.author,
        "GIT_AUTHOR_EMAIL": commit_info.email,
        "GIT_COMMITTER_NAME": commit_info.author,
        "GIT_COMMITTER_EMAIL": commit_info.email,
    }


def commit_message(commit_info: GitCommitInfo) -> str:
    """Return the message of `commit_info`, ending in its `Co-authored-by` trailer."""
    message = commit_info.message or ""
    if commit_info.co_authored_by:
        message = f"{message}\n\nCo-authored-by: {commit_info.co_authored_by}"
    return message
