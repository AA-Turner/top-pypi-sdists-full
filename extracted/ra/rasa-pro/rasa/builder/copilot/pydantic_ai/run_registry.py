"""The Copilot turns running in this process, so a user can stop one.

The registry lives in process memory. That is enough because the builder
service runs one Sanic process (``single_process=True`` in
``rasa/builder/main.py``), so the request that streams a turn and the request
that stops it always reach the same registry. Running more processes for the
same workspaces would need a shared signal instead.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import structlog

from rasa.builder.copilot.pydantic_ai.run_stop import RunStop

structlogger = structlog.get_logger()


class RunAlreadyRunningError(Exception):
    """A turn with the same thread id and run id is already running."""

    def __init__(self, thread_id: str, run_id: str) -> None:
        """Name the run that is already running."""
        super().__init__(f"Run {run_id} of thread {thread_id} is already running.")
        self.thread_id = thread_id
        self.run_id = run_id


@dataclass(frozen=True)
class _RunningRun:
    """Who started a running turn, and its stop control."""

    user_id: str
    agent_id: str
    stop: RunStop = field(default_factory=RunStop)


class CopilotRunRegistry:
    """Track running Copilot turns by ``(thread_id, run_id)``.

    Only the user and agent that started a turn may stop it.
    """

    def __init__(self) -> None:
        """Start with no running turns."""
        self._runs: dict[tuple[str, str], _RunningRun] = {}

    @asynccontextmanager
    async def register(
        self, thread_id: str, run_id: str, user_id: str, agent_id: str
    ) -> AsyncIterator[RunStop]:
        """Register a turn for as long as the block runs.

        Yields:
            The turn's stop control, which :meth:`request_stop` signals.

        Raises:
            RunAlreadyRunningError: A turn with this thread id and run id is
                already running. It stays registered.
        """
        key = (thread_id, run_id)
        if key in self._runs:
            raise RunAlreadyRunningError(thread_id, run_id)
        run = _RunningRun(user_id=user_id, agent_id=agent_id)
        self._runs[key] = run
        try:
            yield run.stop
        finally:
            del self._runs[key]

    def request_stop(
        self, thread_id: str, run_id: str, user_id: str, agent_id: str
    ) -> bool:
        """Ask a running turn to stop.

        Returns:
            Whether a turn of this user and agent was running and will stop.
            ``False`` does not say whether the turn is unknown, someone else's,
            or past the point where it can stop, like its end-of-run hook.
        """
        run = self._runs.get((thread_id, run_id))
        if run is None or run.user_id != user_id or run.agent_id != agent_id:
            return False
        if not run.stop.request():
            return False
        structlogger.info(
            "copilot_v2.run.stop_requested", thread_id=thread_id, run_id=run_id
        )
        return True
