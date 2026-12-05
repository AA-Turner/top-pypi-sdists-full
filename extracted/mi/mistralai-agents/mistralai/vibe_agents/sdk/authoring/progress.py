"""A hook's long operation shown as a progress card: ``experimental.progress(ctx, title, content)``.

The host gives a Hook call its cards (``hook_call_outputs``), so a Hook holds no transport. A sandbox hook's
steps show on the card the Session shows while it prepares the sandbox (``SandboxCallbackContext._progress``).
"""

import asyncio
import contextlib
from collections.abc import AsyncIterator, Awaitable, Callable

from mistralai.vibe_agents.sdk.authoring.contracts import HookCallbackContext, SandboxCallbackContext
from mistralai.vibe_agents.sdk.authoring.hook_call import ProgressOutcome, running_hook_call


class OperationProgress:
    """The progress card of one operation, which ``experimental.progress`` yields."""

    def __init__(self, _show_step: Callable[[str, str | None], Awaitable[object]]) -> None:
        # Private: `experimental.progress` makes it, with the card's own way to show a step.
        self._show_step = _show_step

    async def step(self, content: str, *, code: str | None = None) -> None:
        """Show the operation's next step on its card.

        Args:
            content: What the operation does now, in a few words, such as ``"installing dependencies..."``.
            code: A stable identifier of the step that clients may localize instead of ``content``.
        """
        await self._show_step(content, code)


async def _no_step(content: str, code: str | None) -> None:
    del content, code


@contextlib.asynccontextmanager
async def progress(
    ctx: HookCallbackContext | SandboxCallbackContext, title: str, content: str, *, code: str | None = None
) -> AsyncIterator[OperationProgress]:
    """Show a long operation of a hook as a progress card: its title, then each step, then its outcome.

    The card opens at ``content``, shows each ``step()``, and completes when the block ends: as succeeded
    when it returns, as failed when it raises, and as cancelled when it is cancelled. The exception
    propagates. In a sandbox hook's ``on_create`` while the Session prepares the sandbox, the steps show
    on the card the Session shows for that instead, which then completes with the sandbox. A local
    Session, a sandbox hook outside that preparation, and a task that outlives its hook call show
    nothing; a card such a task opened during the call completes as cancelled when the call ends. Experimental.

    Args:
        ctx: The context the hook method or the sandbox hook got.
        title: What the operation is, the card's title, such as ``"Installing dependencies"``.
        content: Its first step, in a few words, such as ``"resolving versions..."``.
        code: A stable identifier of the step that clients may localize instead of ``content``.
    """
    if isinstance(ctx, SandboxCallbackContext):
        step = ctx._progress
        if step is not None and await step(content, code):
            yield OperationProgress(step)
        else:
            yield OperationProgress(_no_step)
        return
    if not isinstance(ctx, HookCallbackContext):
        raise TypeError(f"progress() takes a hook's or a sandbox hook's ctx, not {type(ctx).__name__}")
    scope = running_hook_call()
    key = ctx._next_key("progress")
    if scope is None or key is None:
        yield OperationProgress(_no_step)
        return
    card = scope.cards(session=ctx.session, key=key, title=title)
    scope.unfinished.append(card)
    await card.open(content, code=code)

    async def show_step(step_content: str, step_code: str | None) -> None:
        if scope.open:
            await card.step(step_content, code=step_code)

    async def complete(outcome: ProgressOutcome) -> None:
        if scope.open:
            await card.complete(outcome)
            # Only once sent: a completion cancelled on its way is left for the end of the call to send.
            scope.unfinished.remove(card)

    try:
        yield OperationProgress(show_step)
    except asyncio.CancelledError:
        # One cancellation is delivered once, so closing the card still runs before it propagates.
        await complete("cancelled")
        raise
    except Exception:
        await complete("failure")
        raise
    await complete("success")


__all__ = ["OperationProgress", "progress"]
