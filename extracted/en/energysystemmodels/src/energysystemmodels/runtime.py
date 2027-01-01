"""Execution facades.

The process backend is optional and additive: existing synchronous code keeps
working while frontends gain a stable isolation boundary.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from concurrent.futures import Future, ProcessPoolExecutor
from multiprocessing import Pipe
from typing import Optional

from .results import SolveRequest, SolveResult
from .solver import Solver


def _solve_in_worker(
    solver: Solver, request: SolveRequest, progress_sender=None
) -> SolveResult:
    def progress(event):
        if progress_sender is not None:
            try:
                progress_sender.send(event)
            except (BrokenPipeError, EOFError, OSError):
                pass

    try:
        solve_with_progress = getattr(solver, "solve_with_progress", None)
        if callable(solve_with_progress):
            return solve_with_progress(request, progress)
        return solver.solve(request)
    finally:
        if progress_sender is not None:
            try:
                progress_sender.close()
            except OSError:
                pass


class Backend(ABC):
    @abstractmethod
    def submit(self, request: SolveRequest) -> Future:
        raise NotImplementedError

    @abstractmethod
    def shutdown(self, wait: bool = True) -> None:
        raise NotImplementedError


class InProcessBackend(Backend):
    """Compatibility backend implementing the Future-based API synchronously."""

    def __init__(self, solver: Solver):
        self._solver = solver

    def submit(self, request: SolveRequest) -> Future:
        future = Future()
        try:
            future.set_result(self._solver.solve(request))
        except BaseException as exc:
            future.set_exception(exc)
        return future

    def shutdown(self, wait: bool = True) -> None:
        return None


class ProcessBackend(Backend):
    """Run a pickle-friendly solver outside the frontend process."""

    def __init__(self, solver: Solver, max_workers: int = 1):
        self._solver = solver
        self._executor = ProcessPoolExecutor(max_workers=max_workers)

    def submit(self, request: SolveRequest) -> Future:
        return self._executor.submit(
            _solve_in_worker, self._solver, request, None
        )

    def submit_with_progress(self, request: SolveRequest) -> Future:
        """Submit a job exposing a read-only progress pipe on the Future."""
        progress_receiver, progress_sender = Pipe(duplex=False)
        future = self._executor.submit(
            _solve_in_worker, self._solver, request, progress_sender
        )
        future.progress_receiver = progress_receiver
        return future

    def shutdown(self, wait: bool = True) -> None:
        try:
            self._executor.shutdown(wait=wait, cancel_futures=True)
        except TypeError:  # Python 3.7/3.8 compatibility
            self._executor.shutdown(wait=wait)

    def terminate(self) -> None:
        """Stop running workers immediately; this backend is not reusable."""
        terminate_workers = getattr(self._executor, "terminate_workers", None)
        if callable(terminate_workers):
            terminate_workers()
            return
        # Compatibility path for Python versions predating terminate_workers().
        processes = list(
            (getattr(self._executor, "_processes", None) or {}).values()
        )
        for process in processes:
            if process.is_alive():
                process.terminate()
        self.shutdown(wait=False)

    def __enter__(self) -> "ProcessBackend":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.shutdown()
