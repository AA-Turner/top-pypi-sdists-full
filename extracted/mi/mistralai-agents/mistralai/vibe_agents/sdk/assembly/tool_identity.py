"""The identity that a Mistral-owned connector tool, such as generate_image, calls Mistral as, chosen by the
Host that runs the tool.

An Agents worker starts each tool call inside ``tools_act_as_session_user()``, so such a tool calls Mistral
as the session user, as the worker's own connectors do (``MistralConnectorApi.from_workflow_context``).
Anywhere else, including ``agent.run()`` in your process or in your own Temporal activity, it uses the
local key, as the local transport's connectors do (``MistralConnectorApi.from_local_environment``).

This module imports no worker code, so a tool can import it.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from mistralai.vibe_agents.sdk.assembly.connectors import MistralConnectorApi

_acts_as_session_user: ContextVar[bool] = ContextVar("tools_act_as_session_user", default=False)


@contextmanager
def tools_act_as_session_user() -> Iterator[None]:
    """Make ``tool_connector_api()`` choose the session user in this context and in the tasks started inside
    the block (they copy the context). Other tool calls keep the local key."""

    token = _acts_as_session_user.set(True)
    try:
        yield
    finally:
        _acts_as_session_user.reset(token)


def tool_connector_api() -> MistralConnectorApi:
    """The connectors API client for one tool call, with the identity the Host chose.

    Raises:
        MissingLocalMistralIdentity: Outside a worker tool call, when the process has no key.
        SdkError: When the local or the worker key is malformed.
    """

    if _acts_as_session_user.get():
        return MistralConnectorApi.from_workflow_context("auto")
    return MistralConnectorApi.from_local_environment("auto")


__all__ = ["tool_connector_api", "tools_act_as_session_user"]
