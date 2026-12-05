"""A hook's notice to the user: ``experimental.notice(ctx, message)``.

The host gives a Hook call its way to post notices (``hook_call_outputs``), so a Hook holds no transport.
"""

from typing import Literal, get_args

from mistralai.vibe_agents.sdk.authoring.contracts import HookCallbackContext
from mistralai.vibe_agents.sdk.authoring.hook_call import running_hook_call

# A plain alias, not `type`: the reference prints the levels themselves.
_Level = Literal["info", "warning", "error"]

# A notice is sent in a Session event, and the events API drops an event over 2 MB with only a log.
_MAX_MESSAGE_LENGTH = 4_000


async def notice(ctx: HookCallbackContext, message: str, *, level: _Level = "info") -> None:
    """Show the user a notice in the session, which the model never sees.

    A client that renders the session shows it as a card, with ``message`` as its Markdown body; ``agents chat`` prints
    warning and error notices. Links in ``message`` are rendered, so never put model or tool output in it unescaped. A
    hook call that the session retries shows each of its notices once. Best effort: a notice that cannot be posted is
    logged, and the hook goes on. A local session, and a task that outlives its hook call, show nothing. Experimental.

    Args:
        ctx: The context the hook method got.
        message: What the user reads, in Markdown, at most 4,000 characters, such as
            ``"**Heads up**: this repository is archived."``.
        level: How the card looks: ``"info"``, ``"warning"`` or ``"error"``.

    Raises:
        TypeError: ``ctx`` is not a hook method's, or ``message`` is not a string.
        ValueError: ``message`` is longer than 4,000 characters, or ``level`` is not one of the three.
    """
    if not isinstance(ctx, HookCallbackContext):
        raise TypeError(f"notice() takes a hook method's ctx, not {type(ctx).__name__}")
    if not isinstance(message, str):
        raise TypeError(f"notice() takes a str message, not {type(message).__name__}")
    if len(message) > _MAX_MESSAGE_LENGTH:
        raise ValueError(f"notice() takes a message of at most {_MAX_MESSAGE_LENGTH} characters, not {len(message)}")
    if level not in get_args(_Level):
        raise ValueError(f"notice() takes level 'info', 'warning' or 'error', not {level!r}")
    scope = running_hook_call()
    key = ctx._next_key("notice")
    if scope is None or key is None:
        return
    await scope.notices(session=ctx.session, key=key, level=level, message=message)


__all__ = ["notice"]
