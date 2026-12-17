"""Checkpoint bookkeeping any sandbox durability shares, whatever its provider and carried state."""

from typing import Literal, Protocol


class CheckpointNotices(Protocol):
    """What the model is told when its sandbox is replaced, in words that fit what its checkpoints
    keep."""

    @property
    def replacing(self) -> str:
        """Told at the loss, before the replacement exists."""
        ...

    @property
    def lost_saved(self) -> str:
        """The replacement holds a checkpoint taken after the last change."""
        ...

    @property
    def lost_stale(self) -> str:
        """The replacement holds an earlier checkpoint: recent changes may be missing."""
        ...

    @property
    def lost_empty(self) -> str:
        """No checkpoint was saved: the replacement starts empty."""
        ...

    @property
    def fallback(self) -> str:
        """Restoring the checkpoint failed: the replacement starts empty."""
        ...


class SandboxCheckpointNotices(CheckpointNotices, Protocol):
    """The notices of a ``SandboxCheckpoints`` durability, and when it tells each."""

    @property
    def outcome_replaces_replacing(self) -> bool:
        """Whether what the replacement holds, once known, is told instead of ``replacing`` when
        that one is still pending; otherwise it is told after it."""
        ...


class RestoredInPlaceNotices(SandboxCheckpointNotices, Protocol):
    """The notices of a sandbox restored inside its replacement, which may bring back only part of
    the checkpoint, and which a revived Session's first sandbox restores from the Session's last
    checkpoint."""

    @property
    def lost_saved_partial(self) -> str:
        """Part of a checkpoint taken after the last change came back."""
        ...

    @property
    def lost_stale_partial(self) -> str:
        """Part of an earlier checkpoint came back: recent changes may be missing."""
        ...

    @property
    def revived_stale(self) -> str:
        """A revived Session's sandbox holds its last checkpoint: recent changes may be missing."""
        ...

    @property
    def revived_stale_partial(self) -> str:
        """A revived Session's sandbox holds part of its last checkpoint."""
        ...

    @property
    def revived_empty(self) -> str:
        """No checkpoint of the revived Session was found, or restoring it was given up: its sandbox
        starts empty."""
        ...


def supersedes(later_generation: int, earlier_generation: int) -> bool:
    """Whether a checkpoint replaces one taken before it: unless it holds an older change, since at
    the same change the later one also holds what ran unseen in between."""

    return earlier_generation <= later_generation


def loss_kind(holds_last_change: bool) -> Literal["saved", "stale"]:
    """How a lost sandbox with a checkpoint is told: saved only if the checkpoint holds its last
    change."""

    return "saved" if holds_last_change else "stale"


def restored_notice(notices: CheckpointNotices, holds_last_change: bool) -> str:
    """The notice told once a lost sandbox's replacement holds its restored checkpoint."""

    return notices.lost_saved if holds_last_change else notices.lost_stale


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
    "CheckpointNotices",
    "RestoredInPlaceNotices",
    "SandboxCheckpointNotices",
    "abandons_restore",
    "lease_expired",
    "loss_kind",
    "pending_notice",
    "restored_notice",
    "seeded_generation",
    "supersedes",
]
