"""Explicit policies for rollout budgets, scheduling, and optimization."""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from typing import Literal

from ..sampling import TransportOptions


def _integer(value, name, minimum=0):
    if type(value) is not int or (minimum is not None and value < minimum):
        bound = "" if minimum is None else f" >= {minimum}"
        raise ValueError(f"{name} must be an integer{bound}")


def _bucket_segment(remaining: int) -> int:
    """Quantize a segment cap downward into shared power-of-2 buckets for >= 256.

    Below 256, returns ``remaining`` verbatim (or ``0`` if non-positive) so
    small budgets and tail segments finish without extra round trips. At or
    above 256, quantizes downward to the largest power of two not exceeding
    ``remaining`` (256, 512, 1024, 2048, 4096, ...) so heterogeneous per-row
    ``segment_tokens`` and remaining budgets coalesce into shared sampling
    batches in both the Python and Rust dispatchers. Segments that return
    ``length`` are resumed, so quantization never shortens a trajectory.
    """
    if remaining <= 0:
        return 0
    if remaining < 256:
        return remaining
    return 1 << (remaining.bit_length() - 1)


class RLConfigurationWarning(UserWarning):
    """An explicitly acknowledged configuration can waste rollout compute."""


def acknowledge_risk(allowed, flag, message):
    if type(allowed) is not bool:
        raise TypeError(f"{flag} must be a boolean")
    if not allowed:
        raise ValueError(f"{message} Set {flag}=True to explicitly allow it.")
    warnings.warn(message, RLConfigurationWarning, stacklevel=3)


@dataclass(frozen=True)
class KVCache:
    """Set how long retained KV may be reused as sampling weights change.

    This policy applies to ``sampling_policy="segment"``. Trajectory-pinned
    sampling uses one policy throughout and keeps same-policy KV.
    Live full-weight training requires ``on_limit="refill"`` and
    ``allow_reprefill=True``; ``RolloutEngine`` uses these defaults when no
    ``kv_cache`` is supplied for a live full-weight model.

    Attributes:
        max_staleness: Maximum policy steps between the retained KV's anchor
            weights and the weights at prefill admission for a new turn. For
            live full-weight runs, publications during the request can widen
            the anchor-to-decoding policy gap beyond this bound without
            rebuilding KV. Returned token policy spans track the actual
            decoding policies; their training staleness is bounded separately
            by ``AsyncTrainer.max_staleness``.
        on_limit: ``"hold"`` keeps sampling at a compatible policy;
            ``"refill"`` moves to current weights and rebuilds the prefix.
        allow_reprefill: Explicit acknowledgement of the prefix-cache miss
            caused by ``on_limit="refill"``.
    """

    max_staleness: int = 0
    on_limit: Literal["hold", "refill"] = "hold"
    allow_reprefill: bool = False

    def __post_init__(self):
        _integer(self.max_staleness, "KV max_staleness")
        if self.max_staleness > 2**32 - 1:
            raise ValueError("KV max_staleness exceeds the wire limit")
        if self.on_limit not in {"hold", "refill"}:
            raise ValueError("KV on_limit must be hold or refill")
        if type(self.allow_reprefill) is not bool:
            raise TypeError("allow_reprefill must be a boolean")
        if self.on_limit == "refill":
            acknowledge_risk(
                self.allow_reprefill,
                "allow_reprefill",
                "Refreshing sampling weights beyond the KV age limit loses prefix reuse and requires a full prefill. "
                + (
                    "With KV max_staleness=0 this happens on every policy change."
                    if self.max_staleness == 0
                    else "Long trajectories may re-prefill repeatedly."
                ),
            )

    def validate_sampling_policy(self, sampling_policy):
        if sampling_policy == "trajectory" and (
            self.max_staleness != 0 or self.on_limit != "hold"
        ):
            raise ValueError(
                "trajectory pinning uses same-policy KV; select segment sampling for KV-age controls"
            )
        if (
            sampling_policy == "segment"
            and self.max_staleness == 0
            and self.on_limit == "hold"
        ):
            raise ValueError(
                "segment sampling needs a positive KV age limit, or explicit on_limit='refill' with allow_reprefill=True"
            )


@dataclass(frozen=True)
class ForwardBackwardBatch:
    """Submit forward/backward work while more synchronous rollouts finish.

    Work is submitted when either configured threshold is reached; the final
    smaller chunk is submitted at the step boundary. Complete reward groups
    stay together, so a chunk can exceed a threshold. Token counts include
    the full model input, including prompt context.

    Attributes:
        min_sequences: Submit after this many useful sequences, if set.
        min_tokens: Submit after this many full input tokens, if set.
    """

    min_sequences: int | None = None
    min_tokens: int | None = 8_388_608

    def __post_init__(self):
        if self.min_sequences is None and self.min_tokens is None:
            raise ValueError(
                "ForwardBackwardBatch requires min_sequences or min_tokens"
            )
        for name in ("min_sequences", "min_tokens"):
            value = getattr(self, name)
            if value is not None:
                _integer(value, name, 1)

    def reached(self, sequences: int, tokens: int) -> bool:
        return (self.min_sequences is not None and sequences >= self.min_sequences) or (
            self.min_tokens is not None and tokens >= self.min_tokens
        )


@dataclass(frozen=True)
class Budget:
    """Limits for one trajectory.

    Attributes:
        max_turns: Maximum assistant turns.
        max_generated_tokens: Total generated-token budget across all turns.
        max_context_tokens: Maximum context tokens in the current conditioning run.
        segment_tokens: Maximum tokens requested in one sampling segment.
        final_answer_reserve: Tokens reserved for a final answer after tool use.
        tool_output_tokens: Per-tool-output cap before truncation.
        max_images: Optional cap on images in a trajectory.
        max_turn_tokens: Optional cap on generated tokens in one turn. A
            ``TurnResult`` from ``Env.on_turn`` replaces it for one turn.
    """

    max_turns: int = 8
    max_generated_tokens: int = 32768
    max_context_tokens: int = 131072
    segment_tokens: int = 4096
    final_answer_reserve: int = 0
    tool_output_tokens: int = 4096
    max_images: int | None = None
    max_turn_tokens: int | None = None

    def __post_init__(self):
        for key in (
            "max_turns",
            "max_generated_tokens",
            "max_context_tokens",
            "segment_tokens",
            "tool_output_tokens",
        ):
            _integer(getattr(self, key), key, 1)
        _integer(self.final_answer_reserve, "final_answer_reserve")
        if self.max_turn_tokens is not None:
            _integer(self.max_turn_tokens, "max_turn_tokens", 1)
        if self.max_images is not None:
            _integer(self.max_images, "max_images")
        if (
            not 0
            <= self.final_answer_reserve
            < min(self.max_generated_tokens, self.max_context_tokens)
        ):
            raise ValueError(
                "final_answer_reserve must fit inside generation and context budgets"
            )

    def turn_cap(self, traj) -> int | None:
        """Generated-token cap for the trajectory's current turn."""
        if traj.active_turn_max_tokens is None:
            return self.max_turn_tokens
        return traj.active_turn_max_tokens

    def next_segment(self, traj) -> int:
        remaining = min(
            self.max_generated_tokens - traj.generated_tokens,
            self.max_context_tokens - traj.context_tokens,
        )
        if (
            self.final_answer_reserve
            and not traj.wrap_up
            and remaining > self.final_answer_reserve
        ):
            remaining -= self.final_answer_reserve
        cap = self.turn_cap(traj)
        if cap is not None:
            remaining = min(remaining, cap - len(traj.pending_tokens))
        remaining = min(self.segment_tokens, remaining)
        # Quantize downward into shared buckets, never exceeding the budget.
        # Segments that return length are resumed; quantization does not shorten
        # the trajectory.
        return _bucket_segment(remaining)


_BUDGET_FIELDS = tuple(item.name for item in fields(Budget))


def _budget_state(budget: Budget) -> dict[str, int | None]:
    """Serialize only canonical ``Budget`` fields so subclasses round-trip cleanly."""
    return {name: getattr(budget, name) for name in _BUDGET_FIELDS}


@dataclass(frozen=True)
class DynamicSampling:
    """Replace groups without trainable policy signal.

    Attributes:
        max_attempted_group_ratio: Groups examined per batch, as a multiple of
            ``groups_per_step``, before refilling stops. Only rejected groups
            spend this budget: refilling stops once more than
            ``(max_attempted_group_ratio - 1) * groups_per_step`` groups were
            rejected since the previous batch. Lookahead and oversampling do not
            spend it. Groups already sampling still finish and may fill the
            batch.
        min_groups_per_step: Smallest batch to train once the budget is spent.
            ``None`` requires a full ``groups_per_step`` batch; otherwise the
            trainer trains the kept groups if there are at least this many, and
            raises ``SamplingExhausted`` below it.
        keep: Optional extra filter called with each ``CompletedGroup`` that
            already has a trainable signal; return ``False`` to reject it, for
            example to filter on a metric other than the training reward. It
            cannot keep a group without signal. May be sync or async; it runs
            once per completed group, so keep it cheap and deterministic. A
            rejection spends the budget like any other. Checkpointed runs
            fingerprint ``keep.contract()`` if defined, else its qualified name.

    Both limits only decide when sampling gives up, so either may change on
    resume to continue an exhausted run.
    """

    max_attempted_group_ratio: float = 8.0
    min_groups_per_step: int | None = None
    keep: Callable[..., bool] | None = None

    def __post_init__(self):
        if (
            isinstance(self.max_attempted_group_ratio, bool)
            or not isinstance(self.max_attempted_group_ratio, int | float)
            or not math.isfinite(self.max_attempted_group_ratio)
            or self.max_attempted_group_ratio < 1
        ):
            raise ValueError("max_attempted_group_ratio must be finite and >= 1")
        if self.min_groups_per_step is not None:
            _integer(self.min_groups_per_step, "min_groups_per_step", 1)
        if self.keep is not None and not callable(self.keep):
            raise TypeError("DynamicSampling.keep must be callable")


@dataclass(frozen=True)
class Admission:
    """Trainer-owned rollout admission policy.

    ``ahead`` defaults to ``max_staleness`` and cannot exceed it. ``oversample``
    admits extra whole groups within the same staleness cap, hiding stragglers
    even without dynamic sampling. Synchronous admission requires oversample=1.
    ``dynamic_sampling=None`` keeps every group; pass ``DynamicSampling()`` to
    replace groups with no trainable signal.
    """

    max_staleness: int = 2
    ahead: int | None = None
    oversample: float = 1.0
    dynamic_sampling: DynamicSampling | None = None

    def __post_init__(self):
        _integer(self.max_staleness, "max_staleness")
        if self.ahead is not None:
            _integer(self.ahead, "ahead")
            if self.ahead > self.max_staleness:
                raise ValueError("ahead cannot exceed max_staleness")
        if (
            isinstance(self.oversample, bool)
            or not math.isfinite(self.oversample)
            or self.oversample < 1
        ):
            raise ValueError("oversample must be finite and >= 1")
        object.__setattr__(self, "oversample", float(self.oversample))
        if self.max_staleness == 0 and self.oversample != 1:
            raise ValueError("synchronous admission cannot oversample")
        if self.dynamic_sampling is not None and not isinstance(
            self.dynamic_sampling, DynamicSampling
        ):
            raise TypeError("dynamic_sampling must be a DynamicSampling or None")

    @property
    def batches_ahead(self):
        return self.max_staleness if self.ahead is None else self.ahead


@dataclass(frozen=True)
class Batching:
    """Choose which finished reward groups fill each training batch.

    With ``order="completion"`` (the default) a batch takes the groups that
    finish first, oldest admission first among those finished. When rollouts
    take very different times this favors short rollouts: the first batches of
    a run, and the first batches after a resume, hold mostly the fastest
    groups.

    With ``order="admission"`` a batch takes finished groups in admission
    order, oldest first, from a window of the oldest ``groups_per_step + K``
    outstanding groups, where ``K = floor(max_skipped_group_ratio ×
    groups_per_step)``. A batch therefore passes over at most ``K`` unfinished
    groups admitted before the ones it trains on, and the trainer waits while
    more of the oldest groups are still sampling. The first update therefore
    waits for most of the first groups admitted, which gives the run a
    burn-in.
    Groups the staleness bound requires in a batch are always in its window.
    Groups that finish and wait to train do not count against
    ``Admission.ahead``, so sampling continues while the trainer waits;
    every outstanding group still has to train within ``max_staleness``.
    Resumed groups keep their admission order, including rollouts that
    restart from their reset.

    Attributes:
        order: ``"completion"`` or ``"admission"``.
        max_skipped_group_ratio: Admission order only: unfinished, older
            groups a batch may pass over, as a fraction of
            ``groups_per_step`` (rounded down). ``0`` trains exactly the
            oldest ``groups_per_step`` groups. Values above 1 are allowed and
            widen the window to more than one batch beyond it; the larger the
            ratio, the closer the order is to completion order. Completion
            order ignores it.
    """

    order: Literal["completion", "admission"] = "completion"
    max_skipped_group_ratio: float = 0.25

    def __post_init__(self):
        if self.order not in {"completion", "admission"}:
            raise ValueError("Batching order must be completion or admission")
        ratio = self.max_skipped_group_ratio
        if (
            isinstance(ratio, bool)
            or not isinstance(ratio, int | float)
            or not math.isfinite(ratio)
            or ratio < 0
        ):
            raise ValueError("max_skipped_group_ratio must be finite and >= 0")
        object.__setattr__(self, "max_skipped_group_ratio", float(ratio))

    def skipped_groups(self, groups_per_step):
        """Unfinished groups a batch may pass, or None for completion order."""
        if self.order == "completion":
            return None
        # Round first so that, e.g., 0.29 × 100 gives 29, not 28.
        return math.floor(round(self.max_skipped_group_ratio * groups_per_step, 9))


@dataclass(frozen=True)
class Schedule:
    """Client-side sampling batching and queue limits.

    How results come back is set on the client with
    ``river_client.TransportOptions``.

    Attributes:
        window: Seconds to gather ready prompts into a sampling batch.
        max_batch: Maximum prompts in one sampling submission.
        max_batch_bytes: Target upper bound on an expanded submission envelope.
        concurrency: Maximum admitted trajectories.
        max_sample_requests: Maximum outstanding sampling prompts; defaults to
            ``concurrency``.
        max_rpc_workers: Threads for preparation, decoding, and custom blocking
            samplers. Native sampling RPCs use asyncio without occupying threads.
        admit_ahead: Deprecated; use ``Admission.ahead``.
        priority: Ready-queue ordering policy.
        oversample_factor: Deprecated; use ``Admission.oversample``.
        max_poll_rpcs: Deprecated; use ``TransportOptions.max_poll_rpcs``.
            When set, overrides the client's value for this engine.
        stream_window_bytes: Deprecated; use
            ``TransportOptions.stream_window_bytes``. When set, overrides the
            client's value for this engine.
    """

    window: float = 0.01
    # Native sampling transport keeps per-prompt completions independent.
    max_batch: int = 128
    # Target expanded image/token bytes per submission; a larger single prompt
    # travels alone. This bounds envelopes without changing rollout admission.
    max_batch_bytes: int = 256 * 1024 * 1024
    concurrency: int = 256
    max_sample_requests: int | None = (
        None  # native: outstanding prompts; None uses concurrency
    )
    max_rpc_workers: int = 16
    admit_ahead: int | None = None
    priority: Literal["fifo", "predicted_length"] = "fifo"
    oversample_factor: float | None = None
    # Deprecated transport fields from 0.23.0, kept last so positional
    # construction keeps its meaning. None leaves the client's value.
    max_poll_rpcs: int | None = None
    stream_window_bytes: int | None = None

    def __post_init__(self):
        if self.window < 0 or not math.isfinite(self.window):
            raise ValueError("window must be finite and nonnegative")
        for name in ("max_batch", "max_batch_bytes", "concurrency", "max_rpc_workers"):
            _integer(getattr(self, name), name, 1)
        if self.max_sample_requests is not None:
            _integer(self.max_sample_requests, "max_sample_requests", 1)
        if self._transport_overrides:
            TransportOptions(**self._transport_overrides)  # validates
            warnings.warn(
                "Schedule.max_poll_rpcs and stream_window_bytes are deprecated and "
                "will be removed in a future river-client release; use "
                "river_client.Client(transport=river_client.TransportOptions(...)).",
                FutureWarning,
                stacklevel=3,
            )
        if self.admit_ahead is not None:
            _integer(self.admit_ahead, "admit_ahead")
        if self.priority not in {"fifo", "predicted_length"}:
            raise ValueError("unknown scheduling priority")
        if self.oversample_factor is not None and (
            not math.isfinite(self.oversample_factor) or self.oversample_factor < 1
        ):
            raise ValueError("oversample_factor must be finite and >= 1")
        if self.admit_ahead is not None or self.oversample_factor is not None:
            warnings.warn(
                "Schedule.admit_ahead and oversample_factor are deprecated and will "
                "be removed in a future river-client release; use "
                "rl.Admission(ahead=..., oversample=...).",
                FutureWarning,
                stacklevel=3,
            )

    @property
    def _transport_overrides(self) -> dict[str, int]:
        """The deprecated transport fields that were set."""
        return {
            name: getattr(self, name)
            for name in ("max_poll_rpcs", "stream_window_bytes")
            if getattr(self, name) is not None
        }

    @property
    def poll_rpc_limit(self):
        """Deprecated; ``TransportOptions.poll_rpc_limit`` with this schedule."""
        return TransportOptions(max_poll_rpcs=self.max_poll_rpcs).poll_rpc_limit(
            self.sample_request_limit
        )

    @property
    def sample_request_limit(self):
        return (
            self.concurrency
            if self.max_sample_requests is None
            else self.max_sample_requests
        )


@dataclass(frozen=True)
class GroupCompletion:
    """Choose when a reward group can be consumed.

    A deadline is measured in generated tokens and takes effect between
    sampling segments; it cannot interrupt a sample already in progress.

    Attributes:
        mode: ``"wait"`` completes every member; ``"deadline"`` bounds
            stragglers by generated tokens.
        min_members: Minimum completed members needed for a usable group.
        max_straggler_tokens: Token allowance for deadline mode.
        on_stragglers: What to do with unfinished members at that deadline.
    """

    mode: Literal["wait", "deadline"]
    min_members: int = 2
    max_straggler_tokens: int | None = None
    on_stragglers: Literal["truncate", "carry_over", "discard"] = "truncate"

    def __post_init__(self):
        if self.mode not in {"wait", "deadline"} or self.on_stragglers not in {
            "truncate",
            "carry_over",
            "discard",
        }:
            raise ValueError("unknown group completion policy")
        _integer(self.min_members, "min_members", 1)
        if self.max_straggler_tokens is not None and (
            type(self.max_straggler_tokens) is not int or self.max_straggler_tokens < 0
        ):
            raise ValueError("max_straggler_tokens must be a nonnegative integer")
        if self.mode == "deadline" and self.max_straggler_tokens is None:
            raise ValueError("deadline mode requires max_straggler_tokens")
        if self.mode == "wait" and self.max_straggler_tokens is not None:
            raise ValueError("max_straggler_tokens requires deadline mode")


@dataclass(frozen=True)
class Truncation:
    """How truncated trajectories contribute to training.

    Attributes:
        train: Default handling of a truncated trajectory.
        by_cause: Overrides keyed by the trajectory's truncation cause.
    """

    train: Literal[
        "zero_reward", "reward", "drop", "drop_and_exclude_from_baseline"
    ] = "zero_reward"
    by_cause: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if any(
            v not in {"zero_reward", "reward", "drop", "drop_and_exclude_from_baseline"}
            for v in (self.train, *self.by_cause.values())
        ):
            raise ValueError("unknown truncation policy")

    def policy(self, cause: str | None) -> str | None:
        return None if cause is None else self.by_cause.get(cause, self.train)


@dataclass(frozen=True)
class Cosine:
    """Cosine learning-rate multiplier with optional linear warmup.

    Attributes:
        warmup: Number of initial updates used for linear warmup.
        floor: Minimum multiplier after cosine decay.
    """

    warmup: int = 0
    floor: float = 0.0

    def __post_init__(self):
        _integer(self.warmup, "warmup")
        if not 0 <= self.floor <= 1:
            raise ValueError("invalid cosine schedule")

    def __call__(self, step: int, steps: int) -> float:
        if step < self.warmup:
            return (step + 1) / self.warmup
        progress = (step - self.warmup) / max(1, steps - self.warmup - 1)
        return (
            self.floor
            + (1 - self.floor) * (1 + math.cos(math.pi * min(1, progress))) / 2
        )


def cosine(*, warmup=0, floor=0.0):
    """Create a checkpointable cosine learning-rate schedule.

    Args:
        warmup: Number of initial updates used for linear warmup.
        floor: Minimum multiplier after cosine decay.
    """
    return Cosine(warmup, floor)


@dataclass(frozen=True)
class Adam:
    """Optimizer parameters for one trainer update.

    Attributes:
        lr: Base learning rate before the optional schedule multiplier.
        beta1: First-moment decay.
        beta2: Second-moment decay.
        eps: Numerical stability constant.
        weight_decay: Decoupled weight decay.
        grad_clip_norm: Optional global gradient-norm cap.
        schedule: Optional multiplier called with the update index and total
            planned updates; use ``rl.cosine()`` for checkpointable runs.
    """

    lr: float
    beta1: float = 0.9
    beta2: float = 0.95
    eps: float = 1e-8
    weight_decay: float = 0.0
    grad_clip_norm: float | None = None
    schedule: Callable[[int, int], float] | None = None

    def __post_init__(self):
        if (
            not math.isfinite(self.lr)
            or self.lr <= 0
            or not math.isfinite(self.eps)
            or self.eps <= 0
            or not math.isfinite(self.weight_decay)
            or self.weight_decay < 0
        ):
            raise ValueError("invalid Adam configuration")
        if not 0 <= self.beta1 < 1 or not 0 <= self.beta2 < 1:
            raise ValueError("Adam betas must be in [0, 1)")
        if self.grad_clip_norm is not None and (
            not math.isfinite(self.grad_clip_norm) or self.grad_clip_norm <= 0
        ):
            raise ValueError("grad_clip_norm must be finite and positive")

    def kwargs(self, step, steps):
        lr = self.lr * (1.0 if self.schedule is None else self.schedule(step, steps))
        if not math.isfinite(lr) or lr < 0:
            raise ValueError("learning-rate schedule returned an invalid rate")
        return {
            "lr": lr,
            "beta1": self.beta1,
            "beta2": self.beta2,
            "eps": self.eps,
            "weight_decay": self.weight_decay,
            "grad_clip_norm": self.grad_clip_norm,
        }
