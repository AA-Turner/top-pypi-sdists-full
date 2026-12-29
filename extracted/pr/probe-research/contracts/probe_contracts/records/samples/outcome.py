"""SampleOutcome: what training did with an attempt, derived on read from the parts, commits and supersedes."""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BeforeValidator

from ...compat import StrEnum


class SampleSplit(StrEnum):
    """Which pass made the attempt: a training rollout, an eval pass, or an SFT example."""

    TRAIN = "train"
    EVAL = "eval"
    SFT = "sft"


class ShownSplit(StrEnum):
    """The split a read shows (never written): the one written (`SampleSplit`), or `unknown` for a stored value this
    build cannot read (a newer build's, after a rollback), so the sample still shows (E1-7). An older reader that does
    not know `unknown` shows it as text."""

    TRAIN = "train"
    EVAL = "eval"
    SFT = "sft"
    UNKNOWN = "unknown"


def to_shown_split(value: str | None) -> ShownSplit:
    """A stored split as a read shows it: none is train (an SDK leaves `train` out), one this build cannot read is
    unknown."""
    try:
        return ShownSplit(value or ShownSplit.TRAIN)
    except ValueError:
        return ShownSplit.UNKNOWN


#: A read's split, tolerant of a value this side does not know (a newer peer's): it reads `unknown`, never fails.
TolerantSplit = Annotated[ShownSplit, BeforeValidator(to_shown_split)]


#: An SFT eval example's key prefix (TRL's SFT recorder, `probe.integrations.trl.rows.make_sft_key`): its split is
#: `eval` so reads count it with the eval pass, but it is a dataset example, not a rollout (D3).
SFT_EVAL_KEY_PREFIX = "sft-eval:"


def is_sft_example(split: SampleSplit | None, key: str) -> bool:
    """Is a generator part with this split and key an SFT example (a training one, or an eval one by its key)? The
    run-type backfill reads it; the live writer marks a run `rl` on train rollouts only
    (`app/runs/samples/writer.py::holds_rollouts`), so an SFT example never does."""
    return split is SampleSplit.SFT or (split is SampleSplit.EVAL and key.startswith(SFT_EVAL_KEY_PREFIX))


class SampleOutcome(StrEnum):
    """Never written by a producer: a read derives it (`derive_outcome`, DESIGN.md "Outcome")."""

    IN_FLIGHT = "in_flight"  # an attempt started (attempt part), not finished
    #: An attempt whose end part came but no final part of its own key: its samples carry other keys (Miles
    #: leaves), or its final part still waits on the step's bundles. Never counted, never in flight.
    ENDED = "ended"
    GENERATED = "generated"  # finished and kept; no trainer has consumed it yet
    CONSUMED = "consumed"  # drained by the trainer; its step has no commit
    TRAINED = "trained"  # consumed AND the consuming step committed
    DROPPED = "dropped"  # with `drop_reason`
    EVAL = "eval"
    SFT = "sft"
    SUPERSEDED = "superseded"  # a later attempt replaced it (a Harbor retry)


class DropReason(StrEnum):
    """Why a finished attempt was not trained on. `filter` is written `filter:<name>`."""

    ZERO_VARIANCE = "zero_variance"
    STALE = "stale"
    ABORTED = "aborted"
    FILTER = "filter"
    OVERSAMPLING = "oversampling"
    INVALID_REWARD = "invalid_reward"
    ERROR = "error"


#: Drops that are a fault: the attempt broke. Any other ran normally and was only not trained on.
FAULT_DROPS = (DropReason.ABORTED, DropReason.INVALID_REWARD, DropReason.ERROR)
FILTER_PREFIX = f"{DropReason.FILTER}:"
_FILTER_NAME = re.compile(r"^[A-Za-z0-9_.\-]{1,64}$")


def validate_drop_reason(value: str) -> str:
    """A drop reason as samples and seals spell it: a fixed reason, or `filter:<name>`."""
    if value.startswith(FILTER_PREFIX) and _FILTER_NAME.match(value[len(FILTER_PREFIX):]):
        return value
    if value != DropReason.FILTER and value in {reason.value for reason in DropReason}:
        return value
    raise ValueError(f"unknown drop reason {value!r}: one of {sorted(r.value for r in DropReason)}, "
                     f"with `filter` written `filter:<name>`")


def derive_outcome(*, is_finished: bool, split: SampleSplit | ShownSplit, drop_reason: str | None = None,
                   is_superseded: bool = False, is_consumed: bool = False,
                   is_committed: bool = False, has_ended: bool = False) -> SampleOutcome:
    """One attempt's outcome. `is_finished` = a final part arrived (`SamplePartIn.is_final`); `has_ended` = an
    attempt end part arrived. An `unknown` split reads by its consumption, as a train attempt's."""
    if is_superseded:
        return SampleOutcome.SUPERSEDED
    if not is_finished:
        return SampleOutcome.ENDED if has_ended else SampleOutcome.IN_FLIGHT
    if drop_reason is not None:
        return SampleOutcome.DROPPED
    if split in (SampleSplit.EVAL, SampleSplit.SFT):
        return SampleOutcome(split.value)
    if is_consumed:
        return SampleOutcome.TRAINED if is_committed else SampleOutcome.CONSUMED
    return SampleOutcome.GENERATED
