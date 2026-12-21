"""In-memory live progress tracker for an in-flight evaluation run.

Updated synchronously from the asyncio event loop as generations start, finish, and records upload;
sampled periodically by the heartbeat task to build a compact ``RunProgressSnapshot`` capped at 50
active records.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from mistralai.evaluations.api_models import (
    MAX_ACTIVE_RECORD_PROGRESS,
    ActiveRecordProgress,
    RunProgressSnapshot,
)


@dataclass
class _RecordState:
    input_record_id: str
    total_generations: int
    completed_generations: int = 0
    failed_generations: int = 0
    running_generations: int = 0


class RunProgressTracker:
    """Track generation-level progress across all records of a running evaluation."""

    def __init__(self, *, record_ids: Sequence[str], num_generations: int) -> None:
        self._record_ids: Sequence[str] = record_ids
        self._num_generations: int = num_generations
        self._total_generations: int = len(record_ids) * num_generations
        self._completed_generations: int = 0
        self._failed_generations: int = 0
        self._running_generations: int = 0
        self._active: dict[int, _RecordState] = {}
        self._on_active_change: Callable[[], None] | None = None

    def set_on_active_change(self, callback: Callable[[], None] | None) -> None:
        """Register (or clear) a synchronous hook called whenever the active-record set changes."""
        self._on_active_change = callback

    def generation_started(self, record_index: int) -> None:
        if record_index < 0 or record_index >= len(self._record_ids):
            return
        state = self._active.get(record_index)
        added = state is None
        if state is None:
            state = _RecordState(
                input_record_id=self._record_ids[record_index],
                total_generations=self._num_generations,
            )
            self._active[record_index] = state
        state.running_generations += 1
        self._running_generations += 1
        if added and self._on_active_change is not None:
            self._on_active_change()

    def generation_finished(self, record_index: int, *, failed: bool) -> None:
        state = self._active.get(record_index)
        if state is not None and state.running_generations > 0:
            state.running_generations -= 1
        if self._running_generations > 0:
            self._running_generations -= 1
        if failed:
            self._failed_generations += 1
            if state is not None:
                state.failed_generations += 1
        else:
            self._completed_generations += 1
            if state is not None:
                state.completed_generations += 1

    def record_finished(self, record_index: int) -> None:
        """Drop a record from the active map once its output record has been queued/uploaded."""
        removed = self._active.pop(record_index, None)
        if removed is not None and self._on_active_change is not None:
            self._on_active_change()

    def snapshot(self) -> RunProgressSnapshot:
        active_entries: list[ActiveRecordProgress] = []
        for state in self._active.values():
            if len(active_entries) >= MAX_ACTIVE_RECORD_PROGRESS:
                break
            active_entries.append(
                ActiveRecordProgress(
                    input_record_id=state.input_record_id,
                    completed_generations=state.completed_generations,
                    failed_generations=state.failed_generations,
                    running_generations=state.running_generations,
                    total_generations=state.total_generations,
                )
            )
        return RunProgressSnapshot(
            completed_generations=self._completed_generations,
            failed_generations=self._failed_generations,
            running_generations=self._running_generations,
            total_generations=self._total_generations,
            active_records=active_entries,
            active_records_total=len(self._active),
        )
