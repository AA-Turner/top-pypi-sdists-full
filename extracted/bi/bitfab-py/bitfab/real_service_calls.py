from __future__ import annotations

from bitfab import service_calls
from bitfab.sandbox import (
    POSTGRES_SANDBOX_NAME,
    WithoutSandbox,
    block_without_sandbox,
)
from bitfab.sandbox_modes import SERVICE_MODES
from bitfab.warn_once import warn_once


def _is_known(service: str) -> bool:
    wanted = service.lower()
    session = service_calls.active_session()
    return wanted in SERVICE_MODES or (
        session is not None
        and any(sandbox.name.lower() == wanted for sandbox in session.sandboxes)
    )


def _check(services: tuple[str, ...]) -> None:
    if not service_calls.sandboxing():
        return
    for service in services:
        if service.lower() != POSTGRES_SANDBOX_NAME and not _is_known(service):
            warn_once(
                f"without-sandbox:{service}",
                f"without_sandbox names {service!r}, but no sandbox here has "
                "that name, so it changes nothing. It takes a built-in service "
                f"({', '.join(SERVICE_MODES)}) or the name of a sandbox of your own.",
            )


def without_sandbox(*services: str, name: str | None = None) -> WithoutSandbox:
    """Let a block's calls to the named services reach the real service in a scenario run.

    Use it as a ``with`` block, in sync or async code, or as a decorator::

        with without_sandbox("slack"):
            slack.chat_postMessage(channel="#tool-log", text=line)


        @without_sandbox("slack")
        async def log_tool_call(line): ...

    The sandboxes keep answering every other call. Outside a scenario run it changes
    nothing. Every scenario run really repeats what the block does, a read in the
    block sees the real service without the writes the sandbox faked, and the
    calls are not recorded on the run's trace. Tasks and threads the block
    starts are covered too. Do not ``yield`` inside the block.

    Args:
        services: Built-in service keys (``"slack"``, ``"github"``) and the
            names of your own sandboxes. A query always goes to the database
            your code connected to, so ``"postgres"`` only allows the block's
            queries to your real database, which a scenario run otherwise refuses.
        name: Deprecated. The sandbox to turn off, for
            ``sandboxes=[without_sandbox(name="Slack")]``. Pass
            ``sandbox_off("Slack")`` there instead.
    """
    if name is not None:
        services = (*services, name)
    if not services or not all(isinstance(service, str) for service in services):
        raise TypeError(
            "without_sandbox takes the services to call, such as "
            'without_sandbox("slack").'
        )
    return block_without_sandbox(services, _check)
