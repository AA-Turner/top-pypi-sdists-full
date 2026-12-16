"""Checkpoint bookkeeping kept apart from any sandbox durability's provider and carried state."""

from typing import Literal


def supersedes(later_generation: int, earlier_generation: int) -> bool:
    """Whether a checkpoint replaces one taken before it: unless it holds an older change, since at
    the same change the later one also holds what ran unseen in between."""

    return earlier_generation <= later_generation


def loss_kind(holds_last_change: bool) -> Literal["saved", "stale"]:
    """How a lost sandbox with a checkpoint is told: saved only if the checkpoint holds its last
    change."""

    return "saved" if holds_last_change else "stale"


def abandons_restore(failures: int, attempts: int) -> bool:
    """Whether restoring a checkpoint is given up for an empty sandbox after ``failures``."""

    return failures >= attempts


def seeded_generation(generation: int, checkpoint_generation: int) -> int:
    """The change generation once a run starts from a checkpoint found for it: later checkpoints
    must count as newer."""

    return max(generation, checkpoint_generation)


def lease_expired(now: float, lease_deadline: float, ttl_margin_seconds: float) -> bool:
    """Whether a leased sandbox must be replaced: within the margin of its deadline, too little time
    is left to checkpoint it."""

    return now >= lease_deadline - ttl_margin_seconds


def pending_notice(replacing: str | None, outcome: str | None) -> str | None:
    """The notices not yet delivered, in order: the loss, then what the replacement holds."""

    notices = [text for text in (replacing, outcome) if text]
    return "\n\n".join(notices) if notices else None


__all__ = [
    "abandons_restore",
    "lease_expired",
    "loss_kind",
    "pending_notice",
    "seeded_generation",
    "supersedes",
]
