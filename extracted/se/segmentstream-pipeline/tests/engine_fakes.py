"""What the Workflow SDK gives the engine, faked: workflows, their dispatch and status."""

from __future__ import annotations

import asyncio


class Children:
    """Attempt workflows as the runtime sees them: a dispatched one runs until told otherwise.

    It is both the :class:`~segmentstream.engine.orchestration.Launcher` a tick dispatches
    through and the runtime's ``workflow_status``, for coordinators too (see
    :class:`Coordinators`). ``dispatch_error`` makes the next dispatch raise, after creating
    the workflow when ``created_before_error`` says so, as a start whose queue write failed
    would. While ``stall`` is set, every status request waits until it is released.
    """

    def __init__(self) -> None:
        self.status: dict[str, str] = {}
        self.dispatched: list[tuple[str, str, int, str]] = []
        self.asked: list[str] = []
        self.dispatch_error: Exception | None = None
        self.created_before_error = False
        self._ids = 0
        self.coordinators = Coordinators(self)
        self.stall: asyncio.Event | None = None

    def new_run_id(self) -> str:
        self._ids += 1
        return f"wattempt_{self._ids}"

    async def dispatch(self, run_id: str, step_id: str, attempt: int, workflow_run_id: str) -> None:
        error, self.dispatch_error = self.dispatch_error, None
        if error is not None and not self.created_before_error:
            raise error
        self.dispatched.append((run_id, step_id, attempt, workflow_run_id))
        self.status.setdefault(workflow_run_id, "running")
        if error is not None:
            raise error

    async def __call__(self, workflow_run_id: str) -> str:
        self.asked.append(workflow_run_id)
        if self.stall is not None:
            await self.stall.wait()
        status = self.status.get(workflow_run_id, "missing")
        if status == "unreachable":
            raise ConnectionError("workflow api down")
        return status

    def launched(self, run_id: str | None = None) -> list[tuple[str, int]]:
        """The step attempts dispatched, in order; of one run when given."""
        return [
            (step_id, attempt)
            for run, step_id, attempt, _ in self.dispatched
            if run_id is None or run == run_id
        ]

    def child(self, step_id: str, attempt: int) -> str:
        """The workflow run id the attempt was dispatched under."""
        return next(
            child
            for _, step, number, child in self.dispatched
            if (step, number) == (step_id, attempt)
        )


class Coordinators:
    """Coordinator workflows as the runtime sees them: the runs' :class:`Starter`.

    Their statuses live in the :class:`Children`'s map, which answers the runtime's
    ``workflow_status`` for both kinds; a dispatched coordinator runs until told otherwise.
    ``dispatch_error`` and ``created_before_error`` work as the children's do; while ``stall``
    is set, every dispatch waits until it is released, and records nothing until then.
    """

    def __init__(self, children: Children) -> None:
        self.children = children
        self.dispatched: list[tuple[str, str]] = []
        self.dispatch_error: Exception | None = None
        self.created_before_error = False
        self._ids = 0
        self.stall: asyncio.Event | None = None

    def new_run_id(self) -> str:
        self._ids += 1
        return f"wcoordinator_{self._ids}"

    async def dispatch(self, run_id: str, workflow_run_id: str) -> None:
        if self.stall is not None:
            await self.stall.wait()
        error, self.dispatch_error = self.dispatch_error, None
        if error is not None and not self.created_before_error:
            raise error
        self.dispatched.append((run_id, workflow_run_id))
        self.children.status.setdefault(workflow_run_id, "running")
        if error is not None:
            raise error

    def of(self, run_id: str) -> list[str]:
        """The coordinator workflows dispatched for one run, in order, repeats included."""
        return [child for run, child in self.dispatched if run == run_id]
