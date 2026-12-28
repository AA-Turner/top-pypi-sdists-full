"""Advantage estimators and explicit normalization of River's sum loss."""

import math
from dataclasses import dataclass

import numpy as np

from .batch import TrainingBatch, _Build, _Item, decouple_datum
from .config import Truncation


@dataclass(frozen=True)
class GroupCentered:
    """Subtract each reward group's mean before training.

    Attributes:
        standardize: ``False`` keeps centered rewards; ``True`` divides by
            each group's standard deviation; ``"batch"`` divides all centered
            rewards by their shared batch standard deviation.
        eps: Lower bound on a standard deviation used for division.
    """

    standardize: bool | str = False
    eps: float = 1e-8

    def __post_init__(self):
        if self.standardize not in (False, True, "batch"):
            raise ValueError("standardize must be False, True (group), or batch")
        if self.eps <= 0 or not np.isfinite(self.eps):
            raise ValueError("eps must be finite and positive")

    def __call__(self, rewards, *, min_members):
        batch = [r for group in rewards for r in group if r is not None]
        result = []
        for group in rewards:
            local = [r for r in group if r is not None]
            baseline = local if len(local) >= min_members else batch
            mean = float(np.mean(baseline)) if baseline else 0.0
            scale = (
                max(float(np.std(baseline)), self.eps)
                if baseline and self.standardize is True
                else 1.0
            )
            result.append([0.0 if r is None else (r - mean) / scale for r in group])
        if self.standardize == "batch":
            raw = [
                a
                for group, values in zip(result, rewards, strict=True)
                for a, r in zip(group, values, strict=True)
                if r is not None
            ]
            scale = max(float(np.std(raw)), self.eps) if len(raw) > 1 else 1.0
            result = [[a / scale for a in group] for group in result]
        return result


@dataclass(frozen=True)
class Batchwise:
    """Subtract one mean across the complete training batch.

    Attributes:
        standardize: Divide by the batch standard deviation when true.
        eps: Lower bound on that standard deviation.
    """

    standardize: bool = False
    eps: float = 1e-8

    def __post_init__(self):
        if self.eps <= 0 or not np.isfinite(self.eps):
            raise ValueError("eps must be finite and positive")

    def __call__(self, rewards, *, min_members):
        # A single baseline across every finished member, including carried tails.
        flat = [r for group in rewards for r in group if r is not None]
        mean = float(np.mean(flat)) if flat else 0.0
        scale = max(float(np.std(flat)), self.eps) if flat and self.standardize else 1.0
        return [
            [0.0 if r is None else (r - mean) / scale for r in group]
            for group in rewards
        ]


def reward_values(groups, truncation):
    """Extract per-member scores independently of the advantage estimator."""
    rewards = []
    for group in groups:
        values = []
        for traj in group:
            if traj.dropped:
                if not traj.done or traj.reward is not None:
                    raise ValueError(
                        "dropped trajectories must be terminal and unscored"
                    )
                values.append(None)
                continue
            if not traj.done or traj.reward is None or not np.isfinite(traj.reward):
                raise ValueError(
                    "only completed, scored trajectories can enter training"
                )
            policy = truncation.policy(traj.truncated)
            values.append(
                None
                if policy == "drop_and_exclude_from_baseline"
                else 0.0
                if policy == "zero_reward"
                else traj.reward
            )
        rewards.append(values)
    return rewards


def _training_rewards(groups, truncation, *, estimator, min_members):
    rewards = reward_values(groups, truncation)
    if isinstance(estimator, GroupCentered):
        for group, values in zip(groups, rewards, strict=True):
            if (
                any(traj.dropped for traj in group)
                and sum(value is not None for value in values) < min_members
            ):
                # Error handling must not silently switch an undersized group to
                # a batch baseline. Healthy groups retain their normal semantics.
                values[:] = [None] * len(group)
    return rewards


def _rollout_counts(trajectories):
    """Raw rollout diagnostics; truncation counts need a caller-owned denominator."""
    counts = {
        "rollout/dropped": float(sum(t.dropped for t in trajectories)),
        "rollout/dropped_generated_tokens": float(
            sum(t.generated_tokens for t in trajectories if t.dropped)
        ),
    }
    for cause in {t.truncated for t in trajectories if t.truncated}:
        counts[f"truncated/{cause}"] = sum(t.truncated == cause for t in trajectories)
    for key in {key for t in trajectories for key in t.metrics}:
        counts[f"rollout/{key}"] = sum(t.metrics.get(key, 0) for t in trajectories)
    return counts


def build_batch(
    groups,
    *,
    estimator,
    normalize,
    truncation: Truncation,
    min_members,
    current_step,
    max_staleness,
    defer_normalization=False,
    advantages=None,
    include_loss_mask=False,
    loss=None,
):
    data, metrics = _build_batch(
        groups,
        estimator=estimator,
        normalize=normalize,
        truncation=truncation,
        min_members=min_members,
        current_step=current_step,
        max_staleness=max_staleness,
        defer_normalization=defer_normalization,
        advantages=advantages,
        include_loss_mask=include_loss_mask,
        loss=loss,
    )
    return list(data), metrics


def _build_batch(
    groups,
    *,
    estimator,
    normalize,
    truncation: Truncation,
    min_members,
    current_step,
    max_staleness,
    defer_normalization=False,
    advantages=None,
    include_loss_mask=False,
    loss=None,
):
    """``build_batch`` returning a ``TrainingBatch``: datums built on access.

    Validation that needs only span lengths and policy steps happens here;
    checks on array contents happen when each datum is built.
    """
    if normalize not in {"token", "prompt", "sequence", "batch", "sum"}:
        raise ValueError(
            "normalize must be explicitly 'token', 'prompt', 'sequence', 'batch', or 'sum'"
        )
    rewards = _training_rewards(
        groups, truncation, estimator=estimator, min_members=min_members
    )
    if advantages is None:
        advantages = estimator(rewards, min_members=min_members)
    records, ages, stale, total = [], [], 0, 0
    group_token_counts = []
    for group, group_advantages, group_rewards in zip(
        groups, advantages, rewards, strict=True
    ):
        group_index = len(group_token_counts)
        group_token_counts.append(0)
        for traj, advantage, reward in zip(
            group, group_advantages, group_rewards, strict=True
        ):
            if traj.dropped:
                continue
            # From the saved layout while the trajectory is not loaded.
            for length, policy_step in traj._generated_steps():
                age = current_step - policy_step
                if age < 0:
                    raise ValueError("sample policy step is ahead of trainer weights")
                ages.append(age)
                total += length
                if max_staleness is not None and age > max_staleness:
                    stale += length
            if reward is None or truncation.policy(traj.truncated) == "drop":
                continue
            if not math.isfinite(advantage):
                raise ValueError("advantage must be finite")
            layout = traj._layout(
                current_step=current_step, max_staleness=max_staleness
            )
            n_tokens = float(sum(trained for _, _, trained, _, _ in layout))
            if n_tokens:
                records.append(
                    (traj._datum_source(), advantage, layout, n_tokens, group_index)
                )
                group_token_counts[group_index] += n_tokens
    token_count = sum(group_token_counts)
    group_count = sum(count > 0 for count in group_token_counts)
    build = _Build(
        current_step=current_step,
        max_staleness=max_staleness,
        requirements=None if loss is None else loss.requirements,
        include_loss_mask=include_loss_mask,
        loss=loss,
    )
    items = []
    for source, advantage, layout, count, group_index in records:
        if normalize == "prompt":
            # A completed group's length is known before the batch is ready.
            denominator = group_token_counts[group_index] * (
                1 if defer_normalization else group_count
            )
        elif normalize == "sequence":
            denominator = count * (1 if defer_normalization else len(records))
        elif defer_normalization or normalize == "sum":
            denominator = 1
        elif normalize == "token":
            denominator = token_count
        else:
            denominator = len(records)
        # The datum's advantage at trained positions, as built and divided.
        scaled = np.float32(np.float64(np.float32(advantage)) / denominator)
        for run, length, trained, routing_handle, recovered in layout:
            advantaged = bool(trained and scaled)
            # Keep datums that train any position.
            if advantaged or (include_loss_mask and trained):
                items.append(
                    _Item(
                        source=source,
                        run=run,
                        advantage=advantage,
                        denominator=denominator,
                        length=length,
                        advantaged=advantaged,
                        routing_handle=routing_handle,
                        recovered=recovered,
                        build=build,
                    )
                )
    data = TrainingBatch(items)
    flat = [t for group in groups for t in group]
    flat_rewards = [t.reward for t in flat if not t.dropped]
    scored_advantages = [
        values
        for values, scores in zip(advantages, rewards, strict=True)
        if any(score is not None for score in scores)
    ]
    metrics = {
        "reward/count": float(len(flat_rewards)),
        "train/error_excluded_groups": float(
            sum(
                any(t.dropped for t in group) and not any(r is not None for r in values)
                for group, values in zip(groups, rewards, strict=True)
            )
        ),
        "reward/mean": float(np.mean(flat_rewards)) if flat_rewards else 0.0,
        "reward/std": float(np.std(flat_rewards)) if flat_rewards else 0.0,
        "reward/zero_variance_group_frac": sum(not any(a) for a in scored_advantages)
        / max(1, len(scored_advantages)),
        "staleness/span_age_p50": float(np.percentile(ages, 50)) if ages else 0.0,
        "staleness/span_age_p99": float(np.percentile(ages, 99)) if ages else 0.0,
        "staleness/frac_masked": stale / max(1, total),
        "train/generated_tokens": float(total),
        "train/active_tokens": float(token_count),
        "train/active_sequences": float(len(records)),
        "train/active_groups": float(group_count),
        "train/datums": float(len(data)),
        "length/generated_p50": float(
            np.percentile([t.generated_tokens for t in flat], 50)
        )
        if flat
        else 0.0,
        "length/generated_p99": float(
            np.percentile([t.generated_tokens for t in flat], 99)
        )
        if flat
        else 0.0,
    }
    metrics.update(
        (key, value / len(flat) if key.startswith("truncated/") else value)
        for key, value in _rollout_counts(flat).items()
    )
    return data, metrics


def decouple_ppo(data, proximal_logprobs, *, max_importance_weight: float):
    """Correct PPO advantages for the policy used in an async update.

    Scales each advantage by the proximal-to-behavior policy ratio, capped
    by ``max_importance_weight``. See AReaL's decoupled objective:
    https://areal-ai.io/docs/en/algorithms/async.html

    Args:
        data: Training records containing behavior logprobs and advantages.
        proximal_logprobs: Logprobs from the policy used for this update.
        max_importance_weight: Upper bound on the correction ratio.
    """
    output, metrics, _ = _decouple(
        data, proximal_logprobs, max_importance_weight=max_importance_weight
    )
    return output, metrics


def _decouple(data, proximal_logprobs, *, max_importance_weight):
    """``decouple_ppo`` that also counts nonzero corrected advantages.

    A ``TrainingBatch`` stays lazy: its datums apply the correction when
    built. The metrics still read each datum once here.
    """
    if not np.isfinite(max_importance_weight) or max_importance_weight <= 0:
        raise ValueError("max_importance_weight must be finite and positive")
    if proximal_logprobs is None or len(proximal_logprobs) != len(data):
        raise ValueError("forward did not return one proximal logprob row per datum")
    output, ratios, nonzero = [], [], 0
    for datum, row in zip(data, proximal_logprobs, strict=True):
        corrected, ratio = decouple_datum(datum, row, max_importance_weight)
        ratios.extend(ratio.tolist())
        nonzero += int(np.count_nonzero(corrected["advantages"]))
        if not isinstance(data, TrainingBatch):
            output.append(corrected)
    if isinstance(data, TrainingBatch):
        output = data.with_proximal(proximal_logprobs, max_importance_weight)
    return (
        output,
        {
            "loss/behavior_importance_mean": float(np.mean(ratios)) if ratios else 0.0,
            "loss/behavior_importance_capped_frac": sum(
                r >= max_importance_weight for r in ratios
            )
            / max(1, len(ratios)),
        },
        nonzero,
    )


def normalization_scale(normalize, metrics):
    """Global optimizer scale corresponding to ``defer_normalization=True``."""
    if normalize == "token":
        return 1.0 / max(1, metrics["train/active_tokens"])
    if normalize == "prompt":
        return 1.0 / max(1, metrics["train/active_groups"])
    if normalize in {"sequence", "batch"}:
        return 1.0 / max(1, metrics["train/active_sequences"])
    return 1.0


def accumulation_scale(
    groups, *, estimator, truncation, min_members, normalize, metrics
):
    """Finalize positive global factors after all rewards and lengths are known."""
    scale = 1.0
    if isinstance(estimator, GroupCentered) and estimator.standardize == "batch":
        rewards = _training_rewards(
            groups, truncation, estimator=estimator, min_members=min_members
        )
        raw = GroupCentered(eps=estimator.eps)(rewards, min_members=min_members)
        values = [
            a
            for group, rs in zip(raw, rewards, strict=True)
            for a, reward in zip(group, rs, strict=True)
            if reward is not None
        ]
        if len(values) > 1:
            scale /= max(float(np.std(values)), estimator.eps)
    return scale * normalization_scale(normalize, metrics)
