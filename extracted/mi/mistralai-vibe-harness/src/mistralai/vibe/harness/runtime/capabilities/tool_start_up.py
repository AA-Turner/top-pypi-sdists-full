"""Where an app's tool call is, as its Host's code marks it: kept apart from `app_tool_calls`, so a
Host marks the start-up of a tool without importing the App Server's models."""

import contextlib
from collections.abc import Iterator
from contextvars import ContextVar
from typing import Literal

# Where an app's call is when its limit passes: a Hook before the tool, the Host still starting
# the tool, the tool running, or a `post_tool_call` Hook after it.
type AppToolCallStage = Literal["before_tool", "starting", "running", "returned"]


class AppToolCallProgress:
    """How far one app's call got, which `LimitedAppToolCall` reads as its limit passes."""

    __slots__ = ("stage",)

    def __init__(self) -> None:
        self.stage: AppToolCallStage = "before_tool"


# Set inside an app's call's own task, so the Host code its tool runs reaches it with no argument.
APP_TOOL_CALL_PROGRESS: ContextVar[AppToolCallProgress | None] = ContextVar(
    "app_tool_call_progress", default=None
)


@contextlib.contextmanager
def tool_start_up() -> Iterator[None]:
    """Mark what a Host does for a tool before the tool's own request goes out, such as
    provisioning the sandbox its MCP server runs in, or starting that server.

    An app's call whose limit passes inside it answers that the tool did not run, rather than that
    it may have: the app can call it again. Outside the tool of an app's call, it does nothing.
    """

    progress = APP_TOOL_CALL_PROGRESS.get()
    if progress is None or progress.stage != "running":
        yield
        return
    progress.stage = "starting"
    try:
        yield
    finally:
        progress.stage = "running"


__all__ = ["APP_TOOL_CALL_PROGRESS", "AppToolCallProgress", "AppToolCallStage", "tool_start_up"]
