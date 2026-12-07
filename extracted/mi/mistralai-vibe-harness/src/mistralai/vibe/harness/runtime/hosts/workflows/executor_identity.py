"""The Session user's identity for a completion of an on-behalf-of execution.

The Workflows SDK owns the exchange of an execution token for the user's JWT, its cache, and its
refusals, in the `AsyncExecutorCredentialsHook` that connectors and file uploads use. This module
only decides when a completion may carry that JWT, and borrows the hook to get it.

The Workflows API names the user from its own record of the execution, never from the start
input. The JWT is a credential of that user, so it only goes to the origin that minted it, and it
is never part of an activity input: Workflow history keeps every input.

Every Mistral Workflows import is deferred. This package reaches Workflow code, where the
Temporal sandbox restricts the transport packages the exchange pulls in.
"""

import functools
from typing import TYPE_CHECKING

from ...completion.config import DEFAULT_MISTRAL_SERVER_URL
from ...http import url_origin

if TYPE_CHECKING:
    from mistralai.workflows.hooks.executor_credentials_hook import AsyncExecutorCredentialsHook

# A run with no user, an unknown execution token, a worker that may not act for the execution,
# or an execution that no longer runs.
_PERMANENT_REFUSALS = frozenset({400, 403, 404, 409})


def runs_on_behalf_of_a_user() -> bool:
    """Whether the current execution acts for the user who started it."""

    from mistralai.workflows.core.temporal.context_handler_interceptor import (  # noqa: PLC0415
        retrieve_context,
    )

    context = retrieve_context()
    return context is not None and bool(context.on_behalf_of)


def accepts_identity_token(base_url: str | None) -> bool:
    """Whether a completion sent to `base_url` may carry the Session user's identity JWT.

    Only the origin of the Workflows API that minted the token may receive it; no `base_url`
    means Mistral's public API. Another environment's edge would refuse the token and fail the
    turn, so any other endpoint keeps the credential it would get without a user: the config's
    key, or the worker's own where `MISTRAL_API_KEY` may go. A mismatch can cost the
    attribution, never the completion.
    """

    return url_origin(base_url or DEFAULT_MISTRAL_SERVER_URL) == url_origin(_workflows_server_url())


async def session_user_authorization() -> str:
    """The `Authorization` value that acts as the user who started the current execution."""

    import httpx  # noqa: PLC0415
    from mistralai.workflows.exceptions import WorkflowError  # noqa: PLC0415
    from mistralai.workflows.worker_client.errors import SDKError  # noqa: PLC0415

    # The completion provider builds its own client, so the hook authorizes a request to the
    # origin that minted the token, and the caller copies the header to the completion.
    request = httpx.Request("POST", _workflows_server_url())
    try:
        await _executor_credentials()(request)
    except SDKError as error:
        # The hook stops retries only on some of these, depending on the Workflows SDK
        # version; every one of them gets the same answer on each attempt.
        if error.status_code in _PERMANENT_REFUSALS:
            raise WorkflowError(
                f"The Workflows API refused the Session user's identity: {error}",
                non_retryable=True,
            ) from error
        raise
    return request.headers["Authorization"]


@functools.cache
def _executor_credentials() -> "AsyncExecutorCredentialsHook":
    """One hook for the worker process, as for file uploads.

    The hook opens its own client to the Workflows API and has no close, so one per completion
    would leak that client. Sharing it is safe: it caches each JWT under the execution token of
    the activity's context, so a completion only ever gets the JWT of its own execution.
    """

    from mistralai.workflows.core.auth import get_token_provider  # noqa: PLC0415
    from mistralai.workflows.hooks.executor_credentials_hook import (  # noqa: PLC0415
        AsyncExecutorCredentialsHook,
    )

    return AsyncExecutorCredentialsHook(
        _workflows_server_url(), token_provider=get_token_provider()
    )


def _workflows_server_url() -> str:
    from mistralai.workflows.core.config.config import config as workflows_config  # noqa: PLC0415

    return workflows_config.worker.server_url


__all__ = [
    "accepts_identity_token",
    "runs_on_behalf_of_a_user",
    "session_user_authorization",
]
