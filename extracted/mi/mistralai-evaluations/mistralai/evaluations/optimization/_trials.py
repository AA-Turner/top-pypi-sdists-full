"""Trial persistence for ``optimize()``: one trial per generation with its code diff, and the
winner's lineage for the change descriptor."""

from __future__ import annotations

from typing import Any

import structlog

from mistralai.evaluations.api_models import CreateOptimizationTrialRequest, PatchOptimizationTrialRequest
from mistralai.evaluations.optimization.describe import CodeChange
from mistralai.evaluations.optimization.diff import FINAL_DIFF_PREFIX, TrialDiff

logger = structlog.get_logger(__name__)


def trial_metadata(gen: str, diff: TrialDiff | None) -> dict[str, Any]:
    """A trial's ``metadata``: its generation, plus its patch when the optimizer sent one."""
    if diff is None:
        return {"gen": gen}
    return {"gen": gen, **diff.metadata()}


class TrialRecorder:
    """Creates one trial per generation, lazily on its first observation, with its diff."""

    def __init__(self, manager: Any, optimization_id: str | None, trials_by_key: dict[str, str]) -> None:
        self._manager = manager
        self._optimization_id = optimization_id
        self.trials_by_key = trials_by_key
        self._diff_stored: set[str] = set()  # generations whose trial already holds a diff
        # Each trial's metadata as last written, since a PATCH replaces it as a whole.
        self._metadata_by_gen: dict[str, dict[str, Any]] = {}

    async def get_or_create(
        self, gen: str, parent_id: str | None, hypothesis: str | None, diff: TrialDiff | None
    ) -> str | None:
        """Get-or-create the trial for this generation; None when the optimization isn't persisted."""
        if self._optimization_id is None:
            return None
        existing = self.trials_by_key.get(gen)
        if existing is not None:
            await self._store_late_diff(existing, gen, diff)
            return existing
        parent_trial_id = self.trials_by_key.get(parent_id) if parent_id is not None else None
        metadata = trial_metadata(gen, diff)
        trial = await self._manager._endpoints.create_optimization_trial(
            self._optimization_id,
            CreateOptimizationTrialRequest(
                algorithm_trial_key=gen,
                parent_trial_id=parent_trial_id,
                hypothesis=hypothesis,
                metadata=metadata,
            ),
        )
        self._metadata_by_gen[gen] = metadata
        trial_id: str = trial.id
        self.trials_by_key[gen] = trial_id
        if diff is not None:
            self._diff_stored.add(gen)
        return trial_id

    async def _store_late_diff(self, trial_id: str, gen: str, diff: TrialDiff | None) -> None:
        """A trial created without a diff gets the first one a later observation brings (best-effort).
        Once a diff is stored, later ones are ignored: first write wins, no extra call."""
        if diff is None or gen in self._diff_stored:
            return
        # Claimed before the call so two concurrent observations do not both write; released on
        # failure so a later observation retries.
        self._diff_stored.add(gen)
        metadata = trial_metadata(gen, diff)
        try:
            await self._manager._endpoints.patch_optimization_trial(
                trial_id, PatchOptimizationTrialRequest(metadata=metadata)
            )
        except Exception as e:
            self._diff_stored.discard(gen)
            logger.warning("Failed to record trial diff", trial_id=trial_id, error=str(e))
            return
        self._metadata_by_gen[gen] = metadata

    async def store_final_diff(self, gen: str | None, final_diff: TrialDiff | None) -> None:
        """Add the optimizer's baseline-to-result patch to the result trial's metadata (best-effort)."""
        if final_diff is None or gen is None:
            return
        trial_id = self.trials_by_key.get(gen)
        if trial_id is None:
            logger.warning("set_final_diff(): no trial for the search's result; the final diff is not stored")
            return
        metadata = {**self._metadata_by_gen.get(gen, {"gen": gen}), **final_diff.metadata(prefix=FINAL_DIFF_PREFIX)}
        try:
            await self._manager._endpoints.patch_optimization_trial(
                trial_id, PatchOptimizationTrialRequest(metadata=metadata)
            )
        except Exception as e:
            logger.warning("Failed to record the final diff", trial_id=trial_id, error=str(e))


class Lineage:
    """What the change descriptor needs to tell the winner's story from the code diffs."""

    def __init__(self) -> None:
        self.parent_by_gen: dict[str, str | None] = {}
        self.hypothesis_by_gen: dict[str, str | None] = {}
        self.diff_by_gen: dict[str, str] = {}
        self.gen_by_run_id: dict[str, str] = {}

    def observe(self, gen: str, parent_id: str | None, hypothesis: str | None, diff: TrialDiff | None) -> None:
        self.parent_by_gen.setdefault(gen, parent_id)
        self.hypothesis_by_gen.setdefault(gen, hypothesis)
        if diff is not None:
            self.diff_by_gen.setdefault(gen, diff.patch)

    def code_changes(self, winner_run_id: str | None) -> list[CodeChange]:
        """The patches from the baseline to the winner, oldest first; empty when none was sent."""
        gen = self.gen_by_run_id.get(winner_run_id) if winner_run_id is not None else None
        changes: list[CodeChange] = []
        seen: set[str] = set()
        while gen is not None and gen not in seen:
            seen.add(gen)
            patch = self.diff_by_gen.get(gen)
            if patch:
                changes.append(CodeChange(gen=gen, hypothesis=self.hypothesis_by_gen.get(gen), patch=patch))
            gen = self.parent_by_gen.get(gen)
        return changes[::-1]
